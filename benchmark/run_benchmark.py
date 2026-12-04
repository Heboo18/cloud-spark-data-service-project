"""Measures execution time of the Spark job for 1, 2, 4 and 8 machines and
computes Speedup = T1/Tn and Efficiency = Speedup/n.

Local (development) mode – each "machine" is one Spark executor core:
  python benchmark/run_benchmark.py --input data/customers.csv --mode local

Dataproc mode – resizes the cluster to n workers (n=1 is a single-node cluster
is approximated by 2 workers with spark.executor.instances=1) and submits the job:
  python benchmark/run_benchmark.py --input gs://BUCKET/datasets/customers.csv --mode dataproc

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


def run_local(n, inp, out):
    t = time.time()
    subprocess.run(["spark-submit", "--master", f"local[{n}]",
                    "--conf", f"spark.sql.shuffle.partitions={max(8, 4 * n)}",
                    "--driver-memory", "6g", JOB, "--input", inp, "--output", out],
                   check=True, capture_output=True)
    return time.time() - t


def run_dataproc(n, inp, out, cluster, region):
    # executors are pinned to n so that 1 machine = 1 executor host
    t = time.time()
    subprocess.run(["gcloud", "dataproc", "jobs", "submit", "pyspark", JOB,
                    f"--cluster={cluster}", f"--region={region}",
                    f"--properties=spark.executor.instances={n},spark.dynamicAllocation.enabled=false",
                    "--", "--input", inp, "--output", out], check=True)
    return time.time() - t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--mode", choices=["local", "dataproc"], default="local")
    ap.add_argument("--sizes", default="1,2,4,8")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--out-dir", default=os.path.join(HERE, "results"))
    ap.add_argument("--cluster", default="spark-cluster")
    ap.add_argument("--region", default="us-central1")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    rows = []
    for n in [int(x) for x in a.sizes.split(",")]:
        times = []
        for r in range(a.repeats):
            out = os.path.join(a.out_dir, f"result_n{n}_r{r}.json") if a.mode == "local" \
                else a.input.rsplit("/", 2)[0] + f"/results/bench_n{n}_r{r}.json"
            dt = run_local(n, a.input, out) if a.mode == "local" else \
                run_dataproc(n, a.input, out, a.cluster, a.region)
            times.append(dt)
            print(f"n={n} run={r} time={dt:.2f}s", flush=True)
        rows.append({"n": n, "times": times, "mean": sum(times) / len(times)})
    t1 = rows[0]["mean"]
    for r in rows:
        r["speedup"] = t1 / r["mean"]
        r["efficiency"] = r["speedup"] / r["n"]
    with open(os.path.join(a.out_dir, "benchmark.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["machines", "run_times_sec", "mean_time_sec", "speedup", "efficiency"])
        for r in rows:
            w.writerow([r["n"], ";".join(f"{x:.2f}" for x in r["times"]),
                        f"{r['mean']:.2f}", f"{r['speedup']:.2f}", f"{r['efficiency']:.2f}"])
    json.dump(rows, open(os.path.join(a.out_dir, "benchmark.json"), "w"), indent=2)
    for r in rows:
        print(f"{r['n']} machine(s): T={r['mean']:.2f}s  S={r['speedup']:.2f}  E={r['efficiency']:.2f}")


if __name__ == "__main__":
    main()
