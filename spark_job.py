# Spark job for our project: Cloud-Based Parallel Data Processing Service
# Heba Abu Al-Laban (220203135) - SICT 4313 Cloud and Distributed Systems
#
# This file runs on the Dataproc cluster (Google Cloud).
# It reads the dataset from Cloud Storage, prepares the data, runs 4 tasks
# and saves every result as a JSON file in Cloud Storage.
#
# Example:
#   spark-submit spark_job.py --input gs://my-bucket/datasets/data.csv --output gs://my-bucket/results/job1

import argparse
import json
import time

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.ml.feature import VectorAssembler
from pyspark.ml.regression import LinearRegression
from pyspark.ml.clustering import KMeans
from pyspark.ml.evaluation import RegressionEvaluator, ClusteringEvaluator
from pyspark.ml.fpm import FPGrowth

# ---------- read the arguments ----------
parser = argparse.ArgumentParser()
parser.add_argument("--input")
parser.add_argument("--output")
parser.add_argument("--prep", default="drop_missing,drop_duplicates")  # data operations
parser.add_argument("--filter", default="")                           # e.g. age >= 18
parser.add_argument("--tasks", default="regression,kmeans,fpgrowth,groupby")
parser.add_argument("--target", default="monthly_spend")  # column to predict
parser.add_argument("--items", default="basket")          # column with items for FP-Growth
parser.add_argument("--group", default="city")            # column for group by
parser.add_argument("--k", type=int, default=4)           # number of clusters
args = parser.parse_args()

spark = SparkSession.builder.appName("CloudSparkProject").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")


def save_json(data, path):
    # save a python dict as a JSON file (works with gs:// and with local folders)
    text = json.dumps(data, indent=2, default=str)
    jvm = spark.sparkContext._jvm
    p = jvm.org.apache.hadoop.fs.Path(path)
    fs = p.getFileSystem(spark.sparkContext._jsc.hadoopConfiguration())
    out = fs.create(p, True)
    out.write(bytearray(text.encode("utf-8")))
    out.close()


def numeric_columns(df):
    return [c for c, t in df.dtypes if t in ("int", "bigint", "double", "float") and c != "customer_id"]


times = {}
start = time.time()

# ---------- 1. read the dataset ----------
if args.input.endswith(".csv"):
    df = spark.read.csv(args.input, header=True, inferSchema=True)
elif args.input.endswith(".json"):
    df = spark.read.json(args.input)
else:
    df = spark.read.parquet(args.input)
df.cache()

# ---------- 2. data measures (calculated by Spark) ----------
t = time.time()
rows = df.count()
missing = df.select([F.sum(F.col(c).isNull().cast("int")).alias(c) for c in df.columns]).first().asDict()
distinct = df.select([F.countDistinct(c).alias(c) for c in df.columns]).first().asDict()
duplicates = rows - df.dropDuplicates().count()
describe = df.describe(numeric_columns(df)).toPandas().set_index("summary").to_dict()

measures = {
    "rows": rows,
    "columns": len(df.columns),
    "column_types": dict(df.dtypes),
    "missing_values": missing,
    "distinct_values": distinct,
    "duplicate_rows": duplicates,
    "statistics": describe,  # count, mean, stddev, min, max for every numeric column
}
times["measures"] = round(time.time() - t, 2)

# ---------- 3. data preparation ----------
t = time.time()
done = []
if "drop_missing" in args.prep:
    df = df.dropna()
    done.append("removed rows with missing values")
if "drop_duplicates" in args.prep:
    df = df.dropDuplicates()
    done.append("removed duplicate rows")
if "filter" in args.prep and args.filter:
    df = df.filter(args.filter)
    done.append("filter: " + args.filter)
df.cache()
rows_after = df.count()
preparation = {"operations": done, "rows_before": rows, "rows_after": rows_after}
times["preparation"] = round(time.time() - t, 2)
save_json({"measures": measures, "preparation": preparation}, args.output + "/data_summary.json")

results = {}

# ---------- 4. task 1: Linear Regression (supervised) ----------
if "regression" in args.tasks:
    t = time.time()
    features = [c for c in numeric_columns(df) if c != args.target]
    data = VectorAssembler(inputCols=features, outputCol="features", handleInvalid="skip").transform(df)
    train, test = data.randomSplit([0.8, 0.2], seed=1)
    model = LinearRegression(featuresCol="features", labelCol=args.target).fit(train)
    pred = model.transform(test)
    ev = RegressionEvaluator(labelCol=args.target)
    results["regression"] = {
        "target": args.target,
        "features": features,
        "coefficients": dict(zip(features, [round(x, 3) for x in model.coefficients])),
        "r2": round(ev.evaluate(pred, {ev.metricName: "r2"}), 3),
        "rmse": round(ev.evaluate(pred, {ev.metricName: "rmse"}), 3),
    }
    times["regression"] = round(time.time() - t, 2)
    save_json(results["regression"], args.output + "/task_regression.json")

# ---------- 5. task 2: K-Means clustering (unsupervised) ----------
if "kmeans" in args.tasks:
    t = time.time()
    features = numeric_columns(df)
    data = VectorAssembler(inputCols=features, outputCol="features", handleInvalid="skip").transform(df)
    model = KMeans(k=args.k, seed=1).fit(data)
    pred = model.transform(data)
    sizes = pred.groupBy("prediction").count().orderBy("prediction").collect()
    results["kmeans"] = {
        "k": args.k,
        "features": features,
        "silhouette": round(ClusteringEvaluator().evaluate(pred), 3),
        "cluster_sizes": {str(r["prediction"]): r["count"] for r in sizes},
        "centers": [[round(float(x), 2) for x in c] for c in model.clusterCenters()],
    }
    times["kmeans"] = round(time.time() - t, 2)
    save_json(results["kmeans"], args.output + "/task_kmeans.json")

# ---------- 6. task 3: FP-Growth (association rules) ----------
if "fpgrowth" in args.tasks and args.items in df.columns:
    t = time.time()
    baskets = df.select(F.array_distinct(F.split(args.items, " ")).alias("items"))
    model = FPGrowth(itemsCol="items", minSupport=0.05, minConfidence=0.3).fit(baskets)
    rules = model.associationRules.orderBy(F.desc("confidence")).limit(10).collect()
    results["fpgrowth"] = {
        "rules": [{"if": r["antecedent"], "then": r["consequent"],
                   "confidence": round(r["confidence"], 3), "lift": round(r["lift"], 3)} for r in rules],
    }
    times["fpgrowth"] = round(time.time() - t, 2)
    save_json(results["fpgrowth"], args.output + "/task_fpgrowth.json")

# ---------- 7. task 4: Group by aggregation ----------
if "groupby" in args.tasks and args.group in df.columns:
    t = time.time()
    g = df.groupBy(args.group).agg(F.count("*").alias("count"),
                                   F.round(F.avg(args.target), 2).alias("avg_" + args.target))
    results["groupby"] = {"group_by": args.group,
                          "table": [r.asDict() for r in g.orderBy(F.desc("count")).collect()]}
    times["groupby"] = round(time.time() - t, 2)
    save_json(results["groupby"], args.output + "/task_groupby.json")

times["total"] = round(time.time() - start, 2)

# ---------- 8. save everything in one file ----------
save_json({"measures": measures, "preparation": preparation, "results": results, "times": times},
          args.output + "/summary.json")
print("finished, times:", times)
spark.stop()
