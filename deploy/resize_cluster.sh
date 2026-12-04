#!/usr/bin/env bash
# Resize the Dataproc cluster between experiment runs: ./resize_cluster.sh 4
set -euo pipefail
gcloud dataproc clusters update "${DATAPROC_CLUSTER:-spark-cluster}" \
  --region="${GCP_REGION:-us-central1}" --num-workers="$1"
