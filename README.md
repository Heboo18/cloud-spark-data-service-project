# Cloud-Based Parallel Data Processing Service

Project of **SICT 4313 Cloud and Distributed Systems** – Faculty of IT, Islamic University of Gaza.
Instructor: Dr. Rebhi S. Baraka.

| Name | Student ID |
|---|---|
| Heba Abu Al-Laban | 220203135 |
| (to be added) | |
| (to be added) | |

## What it does

A website where the user:
1. uploads a dataset (CSV, JSON or Parquet) and sees its basic information,
2. chooses data preparation operations and analytics tasks,
3. submits a job that **Apache Spark** runs on a **Google Cloud Dataproc** cluster,
4. follows the job status (QUEUED, RUNNING, COMPLETED, FAILED) and sees and downloads the results.

Datasets and results are saved in **Cloud Storage**, information about datasets and jobs
in **Firestore** (NoSQL) and the website runs on **Cloud Run**.

## Files

| File | What it is |
|---|---|
| `app.py` | the website (Streamlit) |
| `spark_job.py` | the Spark job: data measures, preparation and 4 tasks |
| `benchmark.py` | performance experiment with 1, 2, 4 and 8 workers |
| `generate_data.py` | makes a synthetic customers dataset |
| `deploy.sh` | creates everything on Google Cloud |
| `Dockerfile`, `requirements.txt` | to run the website on Cloud Run |
| `data/sample_customers.csv` | small dataset for testing (20,100 rows) |
| `results/` | benchmark results and chart |
| `screenshots/` | screenshots of the website |
| `report/` | the project report (Word and PDF) and its diagrams |

## Spark tasks

1. **Linear Regression** (supervised): predict `monthly_spend`
2. **K-Means** (unsupervised): group customers into k clusters
3. **FP-Growth**: association rules from the shopping baskets
4. **Group by**: number of customers and average spend for each city

## Run on my computer

Needs Python and Java.

```bash
pip install -r requirements.txt pyspark matplotlib
```

```bash
streamlit run app.py
```

Open http://localhost:8501, the password is `1234`.

## Deploy on Google Cloud

```bash
bash deploy.sh my-project-id my-password
```

## Performance experiment

```bash
python generate_data.py --rows 2000000 --out customers_2M.csv
gcloud storage cp customers_2M.csv gs://my-project-id-spark-data/datasets/
gcloud dataproc clusters update spark-cluster --region=us-central1 --num-workers=8
python benchmark.py --mode cloud --input gs://my-project-id-spark-data/datasets/customers_2M.csv --bucket my-project-id-spark-data
```

Dataproc needs at least 2 workers, so we use a cluster with 8 workers and tell Spark to use
only 1, 2, 4 or 8 executors (one executor on each worker).
