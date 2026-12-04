# Cloud Spark Analytics – Cloud-Based Parallel Data Processing Service

SICT 4313 Cloud and Distributed Systems project, Faculty of Information Technology,
The Islamic University of Gaza. Instructor: Dr. Rebhi S. Baraka.

**Team**

| Name | Student ID |
|---|---|
| Heba Abu Al-Laban | 220203135 |
| _(to be added)_ | |
| _(to be added)_ | |

A web service where a user uploads a dataset (CSV / JSON / Parquet / TXT), and the
dataset is processed in parallel by **Apache Spark on Google Cloud Dataproc**:
descriptive statistics + four Spark MLlib tasks (Linear Regression, K-Means,
Logistic Regression, FP-Growth). Results are stored in **Cloud Storage**, job/dataset
metadata in **Firestore (NoSQL)**, and the web UI runs on **Cloud Run**.

```
app/            Flask web app (UI, upload, job submission, results)
spark_jobs/     analyze.py – the distributed PySpark job
benchmark/      run_benchmark.py – 1/2/4/8 machine timing, speedup, efficiency
deploy/         deploy_gcp.sh, resize_cluster.sh
data/           generate_dataset.py + sample_customers.csv (20k rows)
docs/           make_diagrams.py + img/ (report figures and screenshots)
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

Upload `data/sample_customers.csv` and press **Run Spark analysis**.

Run the Spark job directly:

```bash
spark-submit --master 'local[4]' spark_jobs/analyze.py --input data/sample_customers.csv --output out.json
```

## Deploy on Google Cloud

```bash
export GCP_PROJECT=your-project-id APP_PASS=your-password WORKERS=2
./deploy/deploy_gcp.sh          # prints the public Cloud Run URL at the end
```

The script enables the APIs, creates the bucket, Firestore DB, a Dataproc cluster
and deploys the web app to Cloud Run.

## Performance experiment (1, 2, 4, 8 machines)

```bash
python data/generate_dataset.py --rows 2000000 --out customers_2M.csv
# local mode (each machine = 1 executor core)
python benchmark/run_benchmark.py --input customers_2M.csv --mode local
# on Dataproc: upload the file to the bucket, resize the cluster to n workers
# (./deploy/resize_cluster.sh n) and run with --mode dataproc --sizes n
```

Results are written to `benchmark/results/benchmark.csv`.

## Columns expected by the ML tasks

The job runs on any tabular dataset (statistics always run). ML tasks use the
numeric columns as features; defaults are `--target monthly_spend` (regression),
`--label churn` (classification) and `--basket basket` (space-separated items for
FP-Growth). Tasks whose column is missing are skipped.
