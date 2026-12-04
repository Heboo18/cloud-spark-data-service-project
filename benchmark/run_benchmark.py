"""Performance evaluation: runs the same Spark job (same dataset, same parameters)
with 1, 2, 4 and 8 workers, 3 times each, and computes
    Speedup    S(n) = T(1) / T(n)
    Efficiency E(n) = S(n) / n
for the whole job and for every task separately.

Times are read from the job's own summary.json (timings_sec), i.e. measured inside
Spark from reading the data to the end of the last task, so the start-up of the
spark-submit / gcloud command is not included. The wall-clock time is recorded too.

Dataproc mode (the cloud experiment)
------------------------------------
Create the cluster with 8 workers once, then for n = 1, 2, 4, 8 the job is run with
spark.executor.instances = n and one executor that uses a whole worker machine
(--executor-cores = vCPUs of the machine), with dynamic allocation disabled. This is
the "equivalent worker configuration" allowed by the project specification, because a
standard Dataproc cluster cannot have fewer than 2 primary workers.

  python benchmark/run_benchmark.py --mode dataproc \
      --input gs://BUCKET/datasets/customers_2M.csv --out-prefix gs://BUCKET/benchmark \
      --cluster spark-cluster --region us-central1 --executor-cores 2 --executor-memory 5g

Local mode (development / sanity check, each "worker" = one CPU core)
  python benchmark/run_benchmark.py --mode local --input customers_2M.csv

Author: Heba Abu Al-Laban (220203135) - Faculty of IT, Islamic University of Gaza
Course: Cloud and Distributed Systems (SICT 4313), Dr. Rebhi S. Baraka
"""
import argparse
import csv
import json
import os
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))
JOB = os.path.join(HERE, "..", "spark_jobs", "analyze.py")
JOB_ARGS = ["--prep", "fill_missing,drop_duplicates",
            "--tasks", "regression,classification,kmeans,fpgrowth,correlation",
            "--no-save-prepared"]
STAGES = ["profile", "preparation", "regression", "classification", "kmeans",
          "fpgrowth", "correlation", "total"]


def read_summary(path):
    if path.startswith("gs://"):
        out = subprocess.run(["gcloud", "storage", "cat", path], check=True,
                             capture_output=True, text=True).stdout
        return json.loads(out)
    with open(path) as f:
        return json.load(f)


def run_once(a, n, r):
    out = f"{a.out_prefix.rstrip('/')}/n{n}_r{r}"
    t = time.time()
    if a.mode == "local":
        cmd = ["spark-submit", "--master", f"local[{n}]", "--driver-memory", "6g",
               "--conf", f"spark.sql.shuffle.partitions={max(8, 4 * n)}",
               JOB, "--input", a.input, "--output", out, *JOB_ARGS]
    else:
        props = (f"spark.executor.instances={n},spark.dynamicAllocation.enabled=false,"
                 f"spark.executor.cores={a.executor_cores},spark.executor.memory={a.executor_memory},"
                 f"spark.sql.shuffle.partitions={max(8, 4 * n * a.executor_cores)}")
        cmd = ["gcloud", "dataproc", "jobs", "submit", "pyspark", JOB,
               f"--cluster={a.cluster}", f"--region={a.region}", f"--properties={props}",
               "--", "--input", a.input, "--output", out, *JOB_ARGS]
    subprocess.run(cmd, check=True, capture_output=True)
    wall = time.time() - t
    s = read_summary(f"{out}/summary.json")
    return wall, s["timings_sec"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--mode", choices=["local", "dataproc"], default="local")
    ap.add_argument("--sizes", default="1,2,4,8")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--out-prefix", default=os.path.join(HERE, "results", "runs"))
    ap.add_argument("--report-dir", default=os.path.join(HERE, "results"))
    ap.add_argument("--cluster", default="spark-cluster")
    ap.add_argument("--region", default="us-central1")
    ap.add_argument("--executor-cores", type=int, default=2)
    ap.add_argument("--executor-memory", default="5g")
    a = ap.parse_args()
    os.makedirs(a.report_dir, exist_ok=True)

    rows = []
    for n in [int(x) for x in a.sizes.split(",")]:
        runs = []
        for r in range(a.repeats):
            wall, tim = run_once(a, n, r)
            runs.append({"wall": round(wall, 2), **tim})
            print(f"n={n} run={r + 1}: job={tim['total']:.2f}s wall={wall:.2f}s", flush=True)
        mean = {k: round(sum(x[k] for x in runs) / len(runs), 3) for k in STAGES + ["wall"]}
        rows.append({"n": n, "runs": runs, "mean": mean})
    base = rows[0]["mean"]
    for r in rows:
        r["speedup"] = {k: round(base[k] / r["mean"][k], 3) for k in STAGES}
        r["efficiency"] = {k: round(r["speedup"][k] / r["n"], 3) for k in STAGES}

    meta = {"mode": a.mode, "input": a.input, "repeats": a.repeats, "job_args": JOB_ARGS,
            "executor_cores": a.executor_cores if a.mode == "dataproc" else 1}
    json.dump({"meta": meta, "rows": rows}, open(os.path.join(a.report_dir, "benchmark.json"), "w"),
              indent=2)
    with open(os.path.join(a.report_dir, "benchmark.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["workers", "run_times_sec", "mean_time_sec", "speedup", "efficiency",
                    "mean_wall_sec"])
        for r in rows:
            w.writerow([r["n"], ";".join(f"{x['total']:.2f}" for x in r["runs"]),
                        r["mean"]["total"], r["speedup"]["total"], r["efficiency"]["total"],
                        r["mean"]["wall"]])
    for r in rows:
        print(f"{r['n']} worker(s): T={r['mean']['total']:.2f}s  "
              f"S={r['speedup']['total']:.2f}  E={r['efficiency']['total']:.2f}")


if __name__ == "__main__":
    main()
