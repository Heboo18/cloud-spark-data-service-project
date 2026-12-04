"""Distributed analysis job executed on the Spark cluster (Dataproc in the cloud,
local[*] for development).

Steps (each one is selected by the user in the web interface):
  1. Read the uploaded dataset (CSV / JSON / Parquet) from Cloud Storage.
  2. Profile the raw data with Spark: rows, columns, types, missing values (count
     and %), distinct values, min / max / mean / std / median, duplicates, size.
  3. Data preparation operations: handle missing values (drop or fill), remove
     duplicate records, filter records, rename columns. The data is profiled
     again after preparation and the prepared data is saved as Parquet.
  4. Analytics / ML tasks with Spark MLlib:
       regression      Linear Regression     (supervised)
       classification  Logistic Regression   (supervised)
       kmeans          K-Means clustering    (unsupervised)
       fpgrowth        FP-Growth association rules
       correlation     feature correlation analysis with the target
  5. Every task result is written to its own JSON file, plus summary.json with
     everything and the time of each stage (used for speedup / efficiency).

spark-submit analyze.py --input gs://bucket/datasets/x.csv \
    --output gs://bucket/results/<job-id> \
    --prep fill_missing,drop_duplicates --tasks regression,kmeans,classification,fpgrowth

Author: Heba Abu Al-Laban (220203135) - Faculty of IT, Islamic University of Gaza
Course: Cloud and Distributed Systems (SICT 4313), Dr. Rebhi S. Baraka
"""
import argparse
import json
import time

from pyspark.sql import SparkSession, functions as F
from pyspark.sql.types import NumericType
from pyspark.ml import Pipeline
from pyspark.ml.feature import VectorAssembler, StandardScaler, Imputer
from pyspark.ml.regression import LinearRegression
from pyspark.ml.classification import LogisticRegression
from pyspark.ml.clustering import KMeans
from pyspark.ml.evaluation import (RegressionEvaluator,
                                   BinaryClassificationEvaluator,
                                   ClusteringEvaluator)
from pyspark.ml.fpm import FPGrowth
from pyspark.ml.stat import Correlation


# ---------------------------------------------------------------- file helpers
def hadoop_fs(spark, path):
    """Hadoop FileSystem for the path: works for gs:// on Dataproc and for local files."""
    jvm = spark.sparkContext._jvm
    p = jvm.org.apache.hadoop.fs.Path(path)
    return p.getFileSystem(spark.sparkContext._jsc.hadoopConfiguration()), p


def write_text(spark, path, text):
    fs, p = hadoop_fs(spark, path)
    out = fs.create(p, True)
    out.write(bytearray(text.encode("utf-8")))
    out.close()


def write_json(spark, path, obj):
    write_text(spark, path, json.dumps(obj, indent=2, default=str))


def file_size(spark, path):
    fs, p = hadoop_fs(spark, path)
    return fs.getContentSummary(p).getLength()


def load(spark, path):
    p = path.lower()
    if p.endswith(".csv"):
        return spark.read.csv(path, header=True, inferSchema=True)
    if p.endswith(".json"):
        return spark.read.json(path)
    if p.endswith(".parquet"):
        return spark.read.parquet(path)
    raise ValueError("Unsupported format: use CSV, JSON or Parquet")


def numeric_cols(df):
    return [f.name for f in df.schema.fields if isinstance(f.dataType, NumericType)]


# ---------------------------------------------------------------- 2. profiling
def profile(df):
    """Data measures computed in parallel by Spark (one aggregation pass per group)."""
    rows = df.count()
    nums = numeric_cols(df)
    # missing values and distinct values for all columns in ONE pass
    agg = df.agg(*([F.sum(F.col(c).isNull().cast("int")).alias(f"n__{c}") for c in df.columns]
                   + [F.approx_count_distinct(c).alias(f"d__{c}") for c in df.columns])).first().asDict()
    columns = {}
    for f in df.schema.fields:
        miss = agg[f"n__{f.name}"] or 0
        columns[f.name] = {"type": f.dataType.simpleString(), "missing": miss,
                           "missing_pct": round(100 * miss / rows, 2) if rows else 0,
                           "distinct": agg[f"d__{f.name}"]}
    if nums:
        aggs = []
        for c in nums:
            aggs += [F.min(c).alias(f"{c}__min"), F.max(c).alias(f"{c}__max"),
                     F.mean(c).alias(f"{c}__mean"), F.stddev(c).alias(f"{c}__std")]
        r = df.agg(*aggs).first().asDict()
        med = df.approxQuantile(nums, [0.5], 0.01)
        for i, c in enumerate(nums):
            for k in ["min", "max", "mean", "std"]:
                v = r[f"{c}__{k}"]
                columns[c][k] = round(float(v), 4) if v is not None else None
            columns[c]["median"] = med[i][0] if med[i] else None
    duplicates = rows - df.dropDuplicates().count()
    return {"rows": rows, "columns": len(df.columns), "duplicates": duplicates,
            "column_info": columns}


# ---------------------------------------------------------------- 3. preparation
def prepare(df, ops, filter_expr, rename, fill_strategy):
    applied = []
    before = df.count()
    if "drop_missing" in ops:
        df = df.dropna()
        applied.append("Dropped rows that contain missing values")
    if "fill_missing" in ops:
        nums = [c for c in numeric_cols(df)]
        fills = {}
        if nums:
            if fill_strategy == "median":
                vals = df.approxQuantile(nums, [0.5], 0.01)
                fills = {c: v[0] for c, v in zip(nums, vals) if v}
            else:
                row = df.agg(*[F.mean(c).alias(c) for c in nums]).first().asDict()
                fills = {c: v for c, v in row.items() if v is not None}
        texts = [f.name for f in df.schema.fields if f.dataType.simpleString() == "string"]
        df = df.fillna(fills)
        if texts:
            df = df.fillna("unknown", subset=texts)
        applied.append(f"Filled missing numeric values with the column {fill_strategy}; "
                       f"missing text with 'unknown'")
    if "drop_duplicates" in ops:
        df = df.dropDuplicates()
        applied.append("Removed duplicate records")
    if "filter" in ops and filter_expr:
        df = df.filter(filter_expr)
        applied.append(f"Filtered records where: {filter_expr}")
    if "rename" in ops and rename:
        for pair in rename.split(","):
            if ":" in pair:
                old, new = [x.strip() for x in pair.split(":", 1)]
                if old in df.columns:
                    df = df.withColumnRenamed(old, new)
                    applied.append(f"Renamed column {old} -> {new}")
    after = df.count()
    return df, {"operations": applied, "rows_before": before, "rows_after": after,
                "rows_removed": before - after}


# ---------------------------------------------------------------- 4. analytics
def feature_data(df, exclude):
    feats = [c for c in numeric_cols(df) if c not in exclude and not c.lower().endswith("_id")
             and c.lower() != "id"]
    if not feats:
        return None, []
    imp = Imputer(inputCols=feats, outputCols=[f"{c}_i" for c in feats])
    asm = VectorAssembler(inputCols=[f"{c}_i" for c in feats], outputCol="raw")
    sc = StandardScaler(inputCol="raw", outputCol="features")
    data = Pipeline(stages=[imp, asm, sc]).fit(df).transform(df).cache()
    return data, feats


def task_regression(df, a):
    if a.target not in df.columns:
        return {"skipped": f"target column '{a.target}' not found"}
    data, feats = feature_data(df.dropna(subset=[a.target]), {a.target, a.label})
    train, test = data.randomSplit([0.8, 0.2], seed=7)
    m = LinearRegression(featuresCol="features", labelCol=a.target, maxIter=20).fit(train)
    p = m.transform(test)
    ev = RegressionEvaluator(labelCol=a.target)
    sample = p.select(a.target, "prediction").limit(10).collect()
    return {"algorithm": "Linear Regression (Spark MLlib)", "type": "supervised",
            "target": a.target, "features": feats,
            "coefficients": dict(zip(feats, [round(x, 4) for x in m.coefficients])),
            "intercept": round(m.intercept, 4),
            "rmse": round(ev.evaluate(p, {ev.metricName: "rmse"}), 4),
            "mae": round(ev.evaluate(p, {ev.metricName: "mae"}), 4),
            "r2": round(ev.evaluate(p, {ev.metricName: "r2"}), 4),
            "sample_predictions": [{"actual": r[0], "predicted": round(r[1], 2)} for r in sample]}


def task_classification(df, a):
    if a.label not in df.columns:
        return {"skipped": f"label column '{a.label}' not found"}
    data, feats = feature_data(df.dropna(subset=[a.label]), {a.target, a.label})
    data = data.withColumn(a.label, F.col(a.label).cast("double"))
    train, test = data.randomSplit([0.8, 0.2], seed=7)
    m = LogisticRegression(featuresCol="features", labelCol=a.label, maxIter=20).fit(train)
    p = m.transform(test)
    auc = BinaryClassificationEvaluator(labelCol=a.label).evaluate(p)
    cm = p.groupBy(a.label, "prediction").count().collect()
    total = sum(r["count"] for r in cm)
    correct = sum(r["count"] for r in cm if r[a.label] == r["prediction"])
    return {"algorithm": "Logistic Regression (Spark MLlib)", "type": "supervised",
            "label": a.label, "features": feats, "auc": round(auc, 4),
            "accuracy": round(correct / max(total, 1), 4),
            "confusion_matrix": [{"actual": r[a.label], "predicted": r["prediction"],
                                  "count": r["count"]} for r in cm]}


def task_kmeans(df, a):
    data, feats = feature_data(df, {a.target, a.label})
    if data is None:
        return {"skipped": "no numeric columns"}
    km = KMeans(k=a.k, seed=1, featuresCol="features").fit(data)
    pk = km.transform(data)
    sizes = pk.groupBy("prediction").count().orderBy("prediction").collect()
    # cluster profile in original units (mean of every feature per cluster)
    prof = pk.groupBy("prediction").agg(*[F.round(F.mean(c), 2).alias(c) for c in feats]) \
        .orderBy("prediction").collect()
    return {"algorithm": "K-Means (Spark MLlib)", "type": "unsupervised", "k": a.k,
            "features": feats, "silhouette": round(ClusteringEvaluator().evaluate(pk), 4),
            "cluster_sizes": {str(r[0]): r[1] for r in sizes},
            "cluster_profiles": [r.asDict() for r in prof]}


def task_fpgrowth(df, a):
    if a.basket not in df.columns:
        return {"skipped": f"basket column '{a.basket}' not found"}
    items = df.select(F.array_distinct(F.split(F.col(a.basket), " ")).alias("items")) \
        .filter(F.size("items") > 0)
    fp = FPGrowth(itemsCol="items", minSupport=a.min_support, minConfidence=0.3).fit(items)
    rules = fp.associationRules.orderBy(F.desc("confidence")).limit(10).collect()
    freq = fp.freqItemsets.orderBy(F.desc("freq")).limit(10).collect()
    return {"algorithm": "FP-Growth (Spark MLlib)", "type": "association rules",
            "min_support": a.min_support, "min_confidence": 0.3,
            "frequent_itemsets": [{"items": r["items"], "freq": r["freq"]} for r in freq],
            "rules": [{"if": r["antecedent"], "then": r["consequent"],
                       "confidence": round(r["confidence"], 3), "lift": round(r["lift"], 3)}
                      for r in rules]}


def task_correlation(df, a):
    """Feature analysis: Pearson correlation of every numeric column with the target."""
    cols = [c for c in numeric_cols(df) if not c.lower().endswith("_id") and c.lower() != "id"]
    if len(cols) < 2:
        return {"skipped": "needs at least two numeric columns"}
    v = VectorAssembler(inputCols=cols, outputCol="v", handleInvalid="skip").transform(df.select(cols))
    m = Correlation.corr(v, "v").head()[0].toArray()
    tgt = a.target if a.target in cols else cols[-1]
    ti = cols.index(tgt)
    with_target = sorted(({"feature": c, "correlation": round(float(m[i][ti]), 4)}
                          for i, c in enumerate(cols) if c != tgt),
                         key=lambda x: -abs(x["correlation"]))
    return {"algorithm": "Pearson correlation (Spark MLlib Statistics)", "type": "feature analysis",
            "target": tgt, "correlation_with_target": with_target,
            "matrix": {"columns": cols, "values": [[round(float(x), 3) for x in row] for row in m]}}


TASKS = {"regression": task_regression, "classification": task_classification,
         "kmeans": task_kmeans, "fpgrowth": task_fpgrowth, "correlation": task_correlation}


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True, help="output folder (gs://... or local)")
    ap.add_argument("--prep", default="", help="comma list: drop_missing,fill_missing,drop_duplicates,filter,rename")
    ap.add_argument("--fill-strategy", default="mean", choices=["mean", "median"])
    ap.add_argument("--filter", default="", help="Spark SQL condition, e.g. age >= 18")
    ap.add_argument("--rename", default="", help="old:new,old2:new2")
    ap.add_argument("--tasks", default="regression,classification,kmeans,fpgrowth")
    ap.add_argument("--target", default="monthly_spend")
    ap.add_argument("--label", default="churn")
    ap.add_argument("--basket", default="basket")
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--min-support", type=float, default=0.05)
    ap.add_argument("--no-save-prepared", action="store_true")
    a = ap.parse_args()
    out = a.output.rstrip("/")
    ops = [x for x in a.prep.split(",") if x]
    tasks = [x for x in a.tasks.split(",") if x]

    spark = SparkSession.builder.appName("CloudSparkAnalytics").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    timings = {}
    t0 = time.time()

    t = time.time()
    raw = load(spark, a.input)
    size = file_size(spark, a.input)
    raw = raw.cache()
    before = profile(raw)
    before["size_bytes"] = size
    timings["profile"] = round(time.time() - t, 3)

    t = time.time()
    df, prep_info = prepare(raw, ops, a.filter, a.rename, a.fill_strategy)
    df = df.cache()
    after = profile(df) if ops else None
    if ops and not a.no_save_prepared:
        df.write.mode("overwrite").parquet(f"{out}/prepared_data.parquet")
        prep_info["prepared_data_path"] = f"{out}/prepared_data.parquet"
    timings["preparation"] = round(time.time() - t, 3)
    write_json(spark, f"{out}/data_summary.json",
               {"before": before, "preparation": prep_info, "after": after})

    results = {}
    for name in tasks:
        t = time.time()
        try:
            results[name] = TASKS[name](df, a)
        except Exception as e:  # one failing task must not lose the others
            results[name] = {"error": str(e)[:500]}
        timings[name] = round(time.time() - t, 3)
        results[name]["time_sec"] = timings[name]
        write_json(spark, f"{out}/task_{name}.json", results[name])
    timings["total"] = round(time.time() - t0, 3)

    summary = {"input": a.input, "master": spark.sparkContext.master,
               "parallelism": spark.sparkContext.defaultParallelism,
               "parameters": vars(a), "data_before": before, "preparation": prep_info,
               "data_after": after, "tasks": results, "timings_sec": timings}
    write_json(spark, f"{out}/summary.json", summary)
    print(json.dumps(timings))
    spark.stop()


if __name__ == "__main__":
    main()
