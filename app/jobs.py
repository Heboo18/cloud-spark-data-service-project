"""Submits the Spark analysis job to Dataproc (cloud) or a local spark-submit (dev).

Author: Heba Abu Al-Laban (220203135) - Faculty of IT, Islamic University of Gaza
Course: Cloud and Distributed Systems (SICT 4313), Dr. Rebhi S. Baraka
"""
import subprocess
import threading
from datetime import datetime, timezone
from . import config


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def submit(db, storage, job_id, dataset):
    result_key = f"results/{job_id}.json"
    out_uri = storage.uri(result_key)
    args = ["--input", dataset["path"], "--output", out_uri]
    db.put("jobs", job_id, {"status": "SUBMITTED", "submitted_at": now(),
                            "result_key": result_key, "dataset_id": dataset["id"],
                            "dataset_name": dataset["name"]})
    if config.MODE == "cloud":
        from google.cloud import dataproc_v1
        client = dataproc_v1.JobControllerClient(
            client_options={"api_endpoint": f"{config.REGION}-dataproc.googleapis.com:443"})
        job = {"placement": {"cluster_name": config.CLUSTER},
               "reference": {"job_id": job_id},
               "pyspark_job": {"main_python_file_uri": f"gs://{config.BUCKET}/jobs/analyze.py",
                               "args": args}}
        client.submit_job(project_id=config.PROJECT_ID, region=config.REGION, job=job)
        db.put("jobs", job_id, {"status": "RUNNING", "cluster": config.CLUSTER})
    else:
        def run():
            db.put("jobs", job_id, {"status": "RUNNING", "cluster": config.SPARK_MASTER})
            p = subprocess.run(["spark-submit", "--master", config.SPARK_MASTER,
                                config.JOB_SCRIPT, *args], capture_output=True, text=True)
            db.put("jobs", job_id, {"status": "DONE" if p.returncode == 0 else "FAILED",
                                    "finished_at": now(),
                                    "error": p.stderr[-2000:] if p.returncode else ""})
        threading.Thread(target=run, daemon=True).start()


def refresh(db, storage, job_id):
    """In cloud mode poll Dataproc for the final state of the job."""
    job = db.get("jobs", job_id)
    if config.MODE != "cloud" or job["status"] in ("DONE", "FAILED"):
        return job
    from google.cloud import dataproc_v1
    client = dataproc_v1.JobControllerClient(
        client_options={"api_endpoint": f"{config.REGION}-dataproc.googleapis.com:443"})
    j = client.get_job(project_id=config.PROJECT_ID, region=config.REGION, job_id=job_id)
    state = j.status.state.name
    if state == "DONE":
        db.put("jobs", job_id, {"status": "DONE", "finished_at": now()})
    elif state in ("ERROR", "CANCELLED"):
        db.put("jobs", job_id, {"status": "FAILED", "finished_at": now(),
                                "error": j.status.details})
    return db.get("jobs", job_id)
