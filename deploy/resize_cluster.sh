#!/usr/bin/env bash
# Author: Heba Abu Al-Laban (220203135) - Faculty of IT, Islamic University of Gaza
# Resize the Dataproc cluster between experiment runs: ./resize_cluster.sh 4
set -euo pipefail
gcloud dataproc clusters update "${DATAPROC_CLUSTER:-spark-cluster}" \
  --region="${GCP_REGION:-us-central1}" --num-workers="$1"
