"""Submits the Spark job to Dataproc (cloud) or to a local spark-submit (dev)
and keeps the job status in the NoSQL database.

Status values: QUEUED -> RUNNING -> COMPLETED | FAILED

Author: Heba Abu Al-Laban (220203135) - Faculty of IT, Islamic University of Gaza
Course: Cloud and Distributed Systems (SICT 4313), Dr. Rebhi S. Baraka
"""
import subprocess
import threading
from datetime import datetime, timezone
from . import config


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def build_args(dataset, out_uri, p):
    """Turns the options chosen in the web form into analyze.py arguments."""
    args = ["--input", dataset["path"], "--output", out_uri,
            "--prep", ",".join(p["prep"]), "--fill-strategy", p["fill_strategy"],
            "--tasks", ",".join(p["tasks"]), "--target", p["target"],
            "--label", p["label"], "--basket", p["basket"], "--k", str(p["k"]),
            "--min-support", str(p["min_support"])]
    if p.get("filter"):
        args += ["--filter", p["filter"]]
    if p.get("rename"):
        args += ["--rename", p["rename"]]
    return args


def _dataproc():
    from google.cloud import dataproc_v1
    return dataproc_v1.JobControllerClient(
        client_options={"api_endpoint": f"{config.REGION}-dataproc.googleapis.com:443"})


def submit(db, storage, job_id, dataset, params):
    out_key = f"results/{job_id}"
    args = build_args(dataset, storage.uri(out_key), params)
    db.put("jobs", job_id, {"status": "QUEUED", "submitted_at": now(), "started_at": None,
                            "finished_at": None, "error": "", "result_prefix": out_key,
                            "dataset_id": dataset["id"], "dataset_name": dataset["name"],
                            "params": params})
    if config.MODE == "cloud":
        job = {"placement": {"cluster_name": config.CLUSTER},
               "reference": {"job_id": job_id},
               "pyspark_job": {"main_python_file_uri": f"gs://{config.BUCKET}/jobs/analyze.py",
                               "args": args}}
        _dataproc().submit_job(project_id=config.PROJECT_ID, region=config.REGION, job=job)
        db.put("jobs", job_id, {"cluster": f"Dataproc: {config.CLUSTER}"})
    else:
        def run():
            db.put("jobs", job_id, {"status": "RUNNING", "started_at": now(),
                                    "cluster": f"local Spark ({config.SPARK_MASTER})"})
            p = subprocess.run(["spark-submit", "--master", config.SPARK_MASTER,
                                config.JOB_SCRIPT, *args], capture_output=True, text=True)
            err = ""
            if p.returncode:
                out = (p.stdout + "\n" + p.stderr).splitlines()
                lines = [l for l in out if ("Exception" in l or "Error" in l)
                         and " INFO " not in l and " WARN " not in l]
                err = "\n".join(lines[-3:]) or "\n".join(out[-15:])
            db.put("jobs", job_id, {"status": "COMPLETED" if p.returncode == 0 else "FAILED",
                                    "finished_at": now(), "error": err})
        threading.Thread(target=run, daemon=True).start()


STATE_MAP = {"PENDING": "QUEUED", "SETUP_DONE": "QUEUED", "RUNNING": "RUNNING",
             "DONE": "COMPLETED", "ERROR": "FAILED", "CANCELLED": "FAILED",
             "CANCEL_PENDING": "FAILED", "CANCEL_STARTED": "FAILED"}


def refresh(db, job_id):
    """Cloud mode: read the real job state from the Dataproc Jobs API."""
    job = db.get("jobs", job_id)
    if not job or config.MODE != "cloud" or job["status"] in ("COMPLETED", "FAILED"):
        return job
    j = _dataproc().get_job(project_id=config.PROJECT_ID, region=config.REGION, job_id=job_id)
    status = STATE_MAP.get(j.status.state.name, job["status"])
    upd = {"status": status}
    hist = list(j.status_history) + [j.status]
    run = next((h for h in hist if h.state.name == "RUNNING"), None)
    if run and not job.get("started_at"):
        upd["started_at"] = run.state_start_time.isoformat(timespec="seconds")
    if status in ("COMPLETED", "FAILED"):
        upd["finished_at"] = j.status.state_start_time.isoformat(timespec="seconds")
        if status == "FAILED":
            upd["error"] = j.status.details or j.status.state.name
    db.put("jobs", job_id, upd)
    return db.get("jobs", job_id)
