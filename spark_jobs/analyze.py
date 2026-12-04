"""Distributed analysis job executed on the Spark cluster (Dataproc in the cloud,
local[*] for development).

It reads an uploaded dataset (CSV / JSON / Parquet / TXT) from Cloud Storage,
computes descriptive statistics and runs four ML tasks with Spark MLlib:
  1. Linear Regression      (predict a numeric target)
  2. K-Means clustering      (customer segmentation)
  3. Logistic Regression     (binary classification)
  4. FP-Growth               (frequent itemsets / association rules)
Results are written as one JSON document to the output path and the elapsed
time of every stage is recorded so that speedup/efficiency can be computed.

spark-submit analyze.py --input gs://bucket/datasets/x.csv --output gs://bucket/results/<job>.json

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


def load(spark, path):
    p = path.lower()
    if p.endswith(".csv"):
        return spark.read.csv(path, header=True, inferSchema=True)
    if p.endswith(".json"):
        return spark.read.json(path)
    if p.endswith(".parquet"):
        return spark.read.parquet(path)
    # plain text -> one column "value"
    return spark.read.text(path)


def descriptive_stats(df):
    num_cols = [f.name for f in df.schema.fields if isinstance(f.dataType, NumericType)]
    cat_cols = [f.name for f in df.schema.fields if f.name not in num_cols]
    rows = df.count()
    # one distributed pass for null counts
    nulls = df.select([F.sum(F.col(c).isNull().cast("int")).alias(c)
                       for c in df.columns]).first().asDict()
    stats = {}
    if num_cols:
        aggs = []
        for c in num_cols:
            aggs += [F.min(c).alias(f"{c}__min"), F.max(c).alias(f"{c}__max"),
                     F.mean(c).alias(f"{c}__mean"), F.stddev(c).alias(f"{c}__std")]
        r = df.agg(*aggs).first().asDict()
        quart = df.approxQuantile(num_cols, [0.25, 0.5, 0.75], 0.01)
        for i, c in enumerate(num_cols):
            stats[c] = {k: (round(r[f"{c}__{k}"], 4) if r[f"{c}__{k}"] is not None else None)
                        for k in ["min", "max", "mean", "std"]}
            stats[c].update(dict(zip(["q1", "median", "q3"], quart[i])))
    top_values = {}
    for c in cat_cols[:5]:
        top = df.groupBy(c).count().orderBy(F.desc("count")).limit(5).collect()
        top_values[c] = [{"value": str(t[0]), "count": t[1]} for t in top]
    return {"rows": rows, "columns": len(df.columns),
            "schema": {f.name: f.dataType.simpleString() for f in df.schema.fields},
            "nulls": nulls, "numeric": stats, "top_values": top_values}


def ml_tasks(df, target, label, basket):
    num_cols = [f.name for f in df.schema.fields if isinstance(f.dataType, NumericType)]
    feats = [c for c in num_cols if c not in (target, label) and not c.endswith("_id")]
    out, times = {}, {}
    if not feats:
        return out, times
    imp = Imputer(inputCols=feats, outputCols=[f"{c}_i" for c in feats])
    asm = VectorAssembler(inputCols=[f"{c}_i" for c in feats], outputCol="raw")
    sc = StandardScaler(inputCol="raw", outputCol="features")
    prep = Pipeline(stages=[imp, asm, sc]).fit(df)
    data = prep.transform(df).cache()
    train, test = data.randomSplit([0.8, 0.2], seed=7)

    if target in df.columns:
        t = time.time()
        d_tr = train.dropna(subset=[target]); d_te = test.dropna(subset=[target])
        m = LinearRegression(featuresCol="features", labelCol=target, maxIter=20).fit(d_tr)
        p = m.transform(d_te)
        ev = RegressionEvaluator(labelCol=target)
        out["linear_regression"] = {
            "target": target, "features": feats,
            "coefficients": [round(x, 4) for x in m.coefficients],
            "intercept": round(m.intercept, 4),
            "rmse": round(ev.evaluate(p, {ev.metricName: "rmse"}), 4),
            "r2": round(ev.evaluate(p, {ev.metricName: "r2"}), 4)}
        times["linear_regression"] = round(time.time() - t, 3)

    t = time.time()
    km = KMeans(k=4, seed=1, featuresCol="features").fit(data)
    pk = km.transform(data)
    sizes = pk.groupBy("prediction").count().orderBy("prediction").collect()
    out["kmeans"] = {"k": 4, "silhouette": round(ClusteringEvaluator().evaluate(pk), 4),
                     "cluster_sizes": {str(r[0]): r[1] for r in sizes},
                     "centers": [[round(float(x), 3) for x in c] for c in km.clusterCenters()]}
    times["kmeans"] = round(time.time() - t, 3)

    if label in df.columns:
        t = time.time()
        lr = LogisticRegression(featuresCol="features", labelCol=label, maxIter=20).fit(train)
        p = lr.transform(test)
        auc = BinaryClassificationEvaluator(labelCol=label).evaluate(p)
        acc = p.filter(F.col(label) == F.col("prediction")).count() / max(p.count(), 1)
        out["logistic_regression"] = {"label": label, "auc": round(auc, 4),
                                      "accuracy": round(acc, 4)}
        times["logistic_regression"] = round(time.time() - t, 3)

    if basket in df.columns:
        t = time.time()
        items = df.select(F.array_distinct(F.split(F.col(basket), " ")).alias("items"))
        fp = FPGrowth(itemsCol="items", minSupport=0.05, minConfidence=0.3).fit(items)
        rules = fp.associationRules.orderBy(F.desc("confidence")).limit(10).collect()
        freq = fp.freqItemsets.orderBy(F.desc("freq")).limit(10).collect()
        out["fp_growth"] = {
            "frequent_itemsets": [{"items": r["items"], "freq": r["freq"]} for r in freq],
            "rules": [{"if": r["antecedent"], "then": r["consequent"],
                       "confidence": round(r["confidence"], 3), "lift": round(r["lift"], 3)}
                      for r in rules]}
        times["fp_growth"] = round(time.time() - t, 3)
    data.unpersist()
    return out, times


def write_json(spark, path, obj):
    text = json.dumps(obj, indent=2, default=str)
    if path.startswith("gs://"):
        from google.cloud import storage
        bucket, blob = path[5:].split("/", 1)
        storage.Client().bucket(bucket).blob(blob).upload_from_string(
            text, content_type="application/json")
    else:
        import os
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--target", default="monthly_spend")
    ap.add_argument("--label", default="churn")
    ap.add_argument("--basket", default="basket")
    ap.add_argument("--skip-ml", action="store_true")
    a = ap.parse_args()

    spark = SparkSession.builder.appName("CloudSparkAnalytics").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    t0 = time.time()
    df = load(spark, a.input).cache()
    t = time.time()
    stats = descriptive_stats(df)
    times = {"descriptive_stats": round(time.time() - t, 3)}
    ml = {}
    if not a.skip_ml and "value" not in df.columns:
        ml, mt = ml_tasks(df, a.target, a.label, a.basket)
        times.update(mt)
    times["total"] = round(time.time() - t0, 3)
    result = {"input": a.input, "parallelism": spark.sparkContext.defaultParallelism,
              "master": spark.sparkContext.master, "statistics": stats, "ml": ml,
              "timings_sec": times}
    write_json(spark, a.output, result)
    print(json.dumps(times))
    spark.stop()


if __name__ == "__main__":
    main()
