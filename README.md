# Cloud Spark Analytics – Cloud-Based Parallel Data Processing Service

SICT 4313 Cloud and Distributed Systems project, Faculty of Information Technology,
The Islamic University of Gaza. Instructor: Dr. Rebhi S. Baraka.

**Team**

| Name | Student ID |
|---|---|
| Heba Abu Al-Laban | 220203135 |
| _(to be added)_ | |
| _(to be added)_ | |

A web service where a user uploads a dataset (CSV / JSON / Parquet), inspects it, chooses
data preparation operations and analytics tasks, and submits a job that is executed in
parallel by **Apache Spark on Google Cloud Dataproc**. Outputs are saved in **Cloud
Storage**, dataset/job metadata in **Firestore (NoSQL)**, and the web UI runs on **Cloud Run**.

## Features

| Spec | Feature |
|---|---|
| 2.1 | Upload CSV, JSON (one record per line) or Parquet; format, size, columns and a preview are shown right away |
| 2.2 | Datasets in Cloud Storage; the Spark job reads them from `gs://` and writes all outputs to `gs://<bucket>/results/<job>/` |
| 2.3 | Job status QUEUED → RUNNING → COMPLETED / FAILED, submitted/started/finished time, duration, error message, job history |
| 2.4 | Spark data measures (rows, columns, types, missing count and %, distinct, duplicates, min, max, mean, median, std, size) before and after preparation; operations: fill missing (mean/median), drop missing, remove duplicates, filter (Spark SQL), rename columns; prepared data saved as Parquet |
| 2.5 | Linear Regression and Logistic Regression (supervised), K-Means (unsupervised), FP-Growth association rules, correlation analysis; every task saved as `task_<name>.json` |
| 3 | `benchmark/run_benchmark.py`: 1/2/4/8 workers, 3 runs each, speedup and efficiency per task |

```
app/            Flask web app (UI, upload, job form, monitoring, results)
spark_jobs/     analyze.py – the distributed PySpark job
benchmark/      run_benchmark.py, plot_results.py, results/
deploy/         deploy_gcp.sh, resize_cluster.sh
data/           generate_dataset.py + sample_customers.csv (20,100 rows)
docs/           Project_Report.docx, build_report.py, make_diagrams.py, img/
Dockerfile      container for Cloud Run
```

## Run locally (no cloud account needed)

Requires Python 3.10+ and Java 17/21.

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements-dev.txt
APP_PASS=test123 SPARK_MASTER='local[4]' python -m app.main
# open http://localhost:8080  (user: admin / password: test123)
```

Upload `data/sample_customers.csv`, choose the operations and press **Submit Spark job**.

Run the Spark job directly:

```bash
spark-submit --master 'local[4]' spark_jobs/analyze.py --input data/sample_customers.csv \
  --output out --prep fill_missing,drop_duplicates --tasks regression,classification,kmeans,fpgrowth,correlation
```

## Deploy on Google Cloud

```bash
export GCP_PROJECT=your-project-id APP_PASS=your-password WORKERS=2
./deploy/deploy_gcp.sh          # prints the public Cloud Run URL at the end
```

The script enables the APIs, creates the bucket, the Firestore database, a Dataproc
cluster (n2-standard-2 machines) and deploys the web app to Cloud Run.

## Performance experiment (1, 2, 4, 8 workers)

```bash
python data/generate_dataset.py --rows 2000000 --out customers_2M.csv
gcloud storage cp customers_2M.csv gs://$GCS_BUCKET/datasets/customers_2M.csv
./deploy/resize_cluster.sh 8                     # 1 master + 8 workers = 18 vCPU
python benchmark/run_benchmark.py --mode dataproc \
  --input gs://$GCS_BUCKET/datasets/customers_2M.csv --out-prefix gs://$GCS_BUCKET/benchmark \
  --executor-cores 2 --executor-memory 5g
python benchmark/plot_results.py
./deploy/resize_cluster.sh 2                     # back to the normal size
```

With 8 workers in the cluster, each configuration n limits Spark to n executors that each
use a whole worker (dynamic allocation off) – the "equivalent worker configuration" of the
specification, since a Dataproc cluster cannot have fewer than 2 workers.
`--mode local` runs the same experiment on one machine (one core = one worker).

## Rebuild the report

```bash
python docs/make_diagrams.py
python docs/build_report.py <unpacked-template-dir> docs/img benchmark/results/benchmark.json <summary.json of a full run>
```
