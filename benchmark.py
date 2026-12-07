# Performance experiment: run the same Spark job with 1, 2, 4 and 8 workers, 3 times each
# Heba Abu Al-Laban (220203135)
#
# Cloud (Dataproc cluster with 8 workers):
#   python benchmark.py --mode cloud --input gs://BUCKET/datasets/customers_2M.csv --bucket BUCKET
# Local test (n workers = n CPU cores):
#   python benchmark.py --mode local --input customers_2M.csv

import argparse
import subprocess
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

parser = argparse.ArgumentParser()
parser.add_argument("--mode", default="local")
parser.add_argument("--input")
parser.add_argument("--bucket", default="")
parser.add_argument("--cluster", default="spark-cluster")
parser.add_argument("--region", default="us-central1")
parser.add_argument("--runs", type=int, default=3)
args = parser.parse_args()

rows = []
for workers in [1, 2, 4, 8]:
    for run in range(1, args.runs + 1):
        if args.mode == "cloud":
            # the cluster has 8 workers, we tell Spark to use only n executors (one on each worker)
            cmd = ["gcloud", "dataproc", "jobs", "submit", "pyspark", f"gs://{args.bucket}/spark_job.py",
                   f"--cluster={args.cluster}", f"--region={args.region}",
                   f"--properties=spark.dynamicAllocation.enabled=false,spark.executor.instances={workers},"
                   "spark.executor.cores=2,spark.executor.memory=5g",
                   "--", "--input", args.input, "--output", f"gs://{args.bucket}/benchmark/w{workers}_r{run}"]
        else:
            cmd = ["spark-submit", "--master", f"local[{workers}]", "--driver-memory", "4g", "spark_job.py",
                   "--input", args.input, "--output", f"benchmark_out/w{workers}_r{run}"]
        start = time.time()
        subprocess.run(cmd, check=True, capture_output=True)
        seconds = round(time.time() - start, 2)
        print(f"workers={workers} run={run} time={seconds}s")
        rows.append({"workers": workers, "run": run, "seconds": seconds})

# save all runs
df = pd.DataFrame(rows)
df.to_csv("results/benchmark_runs.csv", index=False)

# average, speedup = T1 / Tn, efficiency = speedup / n
avg = df.groupby("workers")["seconds"].mean().round(2).reset_index()
avg.columns = ["workers", "avg_seconds"]
t1 = avg["avg_seconds"][0]
avg["speedup"] = (t1 / avg["avg_seconds"]).round(2)
avg["efficiency"] = (avg["speedup"] / avg["workers"]).round(2)
avg.to_csv("results/benchmark_summary.csv", index=False)
print(avg)

# chart
fig, ax = plt.subplots(1, 2, figsize=(10, 4))
ax[0].bar(avg["workers"].astype(str), avg["avg_seconds"], color="#7C3AED")
ax[0].set_title("Average execution time")
ax[0].set_xlabel("Workers")
ax[0].set_ylabel("Seconds")
ax[1].plot(avg["workers"], avg["speedup"], "o-", color="#EC4899", label="Our speedup")
ax[1].plot(avg["workers"], avg["workers"], "--", color="#FB923C", label="Ideal speedup")
ax[1].set_title("Speedup")
ax[1].set_xlabel("Workers")
ax[1].legend()
plt.tight_layout()
plt.savefig("results/benchmark_chart.png", dpi=150)
print("saved results/benchmark_chart.png")
