# Author: Heba Abu Al-Laban (220203135) - Faculty of IT, Islamic University of Gaza
# Course: Cloud and Distributed Systems (SICT 4313), Dr. Rebhi S. Baraka
import os

# MODE=cloud -> Google Cloud Storage + Firestore + Dataproc
# MODE=local -> local folder + JSON file DB + local spark-submit (for development)
MODE = os.getenv("MODE", "local")
PROJECT_ID = os.getenv("GCP_PROJECT", "")
REGION = os.getenv("GCP_REGION", "us-central1")
BUCKET = os.getenv("GCS_BUCKET", "")
CLUSTER = os.getenv("DATAPROC_CLUSTER", "spark-cluster")
LOCAL_DIR = os.getenv("LOCAL_DIR", os.path.join(os.path.dirname(__file__), "..", "local_store"))
SPARK_MASTER = os.getenv("SPARK_MASTER", "local[*]")
JOB_SCRIPT = os.getenv("JOB_SCRIPT", os.path.join(os.path.dirname(__file__), "..", "spark_jobs", "analyze.py"))
ADMIN_USER = os.getenv("APP_USER", "admin")
ADMIN_PASS = os.getenv("APP_PASS", "change-me")
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret")
ALLOWED_EXT = {"csv", "json", "parquet", "txt"}
