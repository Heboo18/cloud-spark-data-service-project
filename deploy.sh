#!/bin/bash
# Deploy our project on Google Cloud
# Heba Abu Al-Laban (220203135)
#
# Before running: install gcloud, run "gcloud auth login" and create a project with billing.
# Usage:  bash deploy.sh my-project-id my-password

PROJECT=$1
PASSWORD=$2
REGION=us-central1
BUCKET=$PROJECT-spark-data
CLUSTER=spark-cluster

gcloud config set project $PROJECT
gcloud services enable dataproc.googleapis.com storage.googleapis.com firestore.googleapis.com run.googleapis.com cloudbuild.googleapis.com

# 1. Cloud Storage bucket for datasets, results and the Spark job file
gcloud storage buckets create gs://$BUCKET --location=$REGION
gcloud storage cp spark_job.py gs://$BUCKET/spark_job.py

# 2. Firestore database (NoSQL) for datasets and jobs information
gcloud firestore databases create --location=$REGION

# 3. Dataproc cluster (Spark): 1 master + 2 workers, deleted after 30 minutes without work
gcloud dataproc clusters create $CLUSTER --region=$REGION --num-workers=2 \
  --master-machine-type=n2-standard-2 --worker-machine-type=n2-standard-2 \
  --master-boot-disk-size=50GB --worker-boot-disk-size=50GB \
  --image-version=2.2-debian12 --max-idle=30m

# 4. Web application on Cloud Run
gcloud run deploy spark-web-app --source . --region=$REGION --allow-unauthenticated --memory=1Gi \
  --set-env-vars=BUCKET=$BUCKET,PROJECT=$PROJECT,REGION=$REGION,CLUSTER=$CLUSTER,APP_PASSWORD=$PASSWORD

# 5. Give the web application permission to use Dataproc, Storage and Firestore
NUMBER=$(gcloud projects describe $PROJECT --format='value(projectNumber)')
ACCOUNT=$NUMBER-compute@developer.gserviceaccount.com
for ROLE in roles/dataproc.editor roles/storage.objectAdmin roles/datastore.user; do
  gcloud projects add-iam-policy-binding $PROJECT --member=serviceAccount:$ACCOUNT --role=$ROLE
done

echo "Done! The link of the website:"
gcloud run services describe spark-web-app --region=$REGION --format='value(status.url)'
