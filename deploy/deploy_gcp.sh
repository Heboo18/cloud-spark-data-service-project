#!/usr/bin/env bash
# Author: Heba Abu Al-Laban (220203135) - Faculty of IT, Islamic University of Gaza
# One-time deployment of Cloud Spark Analytics on Google Cloud Platform.
# Prereqs: gcloud CLI logged in (gcloud auth login) and a billing-enabled project.
set -euo pipefail
PROJECT=${GCP_PROJECT:?set GCP_PROJECT}
REGION=${GCP_REGION:-us-central1}
BUCKET=${GCS_BUCKET:-${PROJECT}-spark-data}
WORKERS=${WORKERS:-2}            # primary workers (Dataproc minimum is 2); use 8 for the experiment
MACHINE=${MACHINE:-n2-standard-2}  # 2 vCPU / 8 GB per node; 1 master + 8 workers = 18 vCPU (check your CPU quota)
CLUSTER=${DATAPROC_CLUSTER:-spark-cluster}
APP_PASS=${APP_PASS:?set APP_PASS for the web login}

gcloud config set project "$PROJECT"
gcloud services enable dataproc.googleapis.com storage.googleapis.com \
  firestore.googleapis.com run.googleapis.com cloudbuild.googleapis.com

# 1) Cloud Storage bucket (datasets, results, job code)
gcloud storage buckets create "gs://$BUCKET" --location="$REGION" || true
gcloud storage cp spark_jobs/analyze.py "gs://$BUCKET/jobs/analyze.py"

# 2) Firestore (NoSQL metadata store)
gcloud firestore databases create --location="$REGION" || true

# 3) Dataproc Spark cluster
gcloud dataproc clusters create "$CLUSTER" --region="$REGION" --num-workers="$WORKERS" \
  --master-machine-type="$MACHINE" --worker-machine-type="$MACHINE" \
  --master-boot-disk-size=50GB --worker-boot-disk-size=50GB \
  --image-version=2.2-debian12 --max-idle=30m \
  --enable-component-gateway || true

# 4) Web front-end on Cloud Run
gcloud run deploy cloud-spark-analytics --source . --region="$REGION" \
  --allow-unauthenticated --memory=1Gi \
  --set-env-vars="MODE=cloud,GCP_PROJECT=$PROJECT,GCP_REGION=$REGION,GCS_BUCKET=$BUCKET,DATAPROC_CLUSTER=$CLUSTER,APP_USER=admin,APP_PASS=$APP_PASS,SECRET_KEY=$(openssl rand -hex 16)"

# 5) Let the Cloud Run service account use Dataproc, Storage and Firestore
SA=$(gcloud run services describe cloud-spark-analytics --region="$REGION" --format='value(spec.template.spec.serviceAccountName)')
for ROLE in roles/dataproc.editor roles/storage.objectAdmin roles/datastore.user roles/iam.serviceAccountUser; do
  gcloud projects add-iam-policy-binding "$PROJECT" --member="serviceAccount:$SA" --role="$ROLE" --quiet >/dev/null
done
gcloud run services describe cloud-spark-analytics --region="$REGION" --format='value(status.url)'
