# Web application for our project (Streamlit)
# Heba Abu Al-Laban (220203135) - SICT 4313 Cloud and Distributed Systems
#
# Run:  streamlit run app.py
#
# In the cloud (Cloud Run) we set the environment variables BUCKET, PROJECT, REGION, CLUSTER.
# Then datasets and results are saved in Cloud Storage, jobs in Firestore,
# and the Spark job runs on Dataproc.
# If BUCKET is empty the app works on the local computer (for testing).

import io
import json
import os
import subprocess
import threading
from datetime import datetime

import pandas as pd
import streamlit as st

BUCKET = os.getenv("BUCKET", "")
PROJECT = os.getenv("PROJECT", "")
REGION = os.getenv("REGION", "us-central1")
CLUSTER = os.getenv("CLUSTER", "spark-cluster")
PASSWORD = os.getenv("APP_PASSWORD", "1234")
LOCAL_FOLDER = os.getenv("LOCAL_FOLDER", "local_data")
CLOUD = BUCKET != ""

st.set_page_config(page_title="Cloud Spark Project", page_icon="✨", layout="wide")


# ---------------------------------------------------------------- storage functions
def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def save_file(data, name):
    """save the uploaded file in Cloud Storage (or local folder) and return its path"""
    if CLOUD:
        from google.cloud import storage
        storage.Client().bucket(BUCKET).blob("datasets/" + name).upload_from_string(data)
        return f"gs://{BUCKET}/datasets/{name}"
    os.makedirs(LOCAL_FOLDER + "/datasets", exist_ok=True)
    path = os.path.abspath(f"{LOCAL_FOLDER}/datasets/{name}")
    with open(path, "wb") as f:
        f.write(data)
    return path


def read_file(path):
    """read a file from Cloud Storage (or local folder), returns bytes or None"""
    try:
        if path.startswith("gs://"):
            from google.cloud import storage
            bucket, name = path[5:].split("/", 1)
            return storage.Client().bucket(bucket).blob(name).download_as_bytes()
        with open(path, "rb") as f:
            return f.read()
    except Exception:
        return None


def result_folder(job_id):
    if CLOUD:
        return f"gs://{BUCKET}/results/{job_id}"
    return os.path.abspath(f"{LOCAL_FOLDER}/results/{job_id}")


# ---------------------------------------------------------------- database (NoSQL) functions
def save_doc(collection, doc_id, data):
    """Firestore in the cloud, a JSON file on the local computer"""
    if CLOUD:
        from google.cloud import firestore
        firestore.Client().collection(collection).document(doc_id).set(data, merge=True)
        return
    os.makedirs(LOCAL_FOLDER, exist_ok=True)
    db_file = f"{LOCAL_FOLDER}/{collection}.json"
    db = json.load(open(db_file)) if os.path.exists(db_file) else {}
    db.setdefault(doc_id, {}).update(data)
    json.dump(db, open(db_file, "w"), indent=2)


def get_docs(collection):
    if CLOUD:
        from google.cloud import firestore
        return {d.id: d.to_dict() for d in firestore.Client().collection(collection).stream()}
    db_file = f"{LOCAL_FOLDER}/{collection}.json"
    return json.load(open(db_file)) if os.path.exists(db_file) else {}


# ---------------------------------------------------------------- Spark job functions
def submit_job(job_id, dataset, options):
    args = ["--input", dataset["path"], "--output", result_folder(job_id),
            "--prep", ",".join(options["prep"]), "--filter", options["filter"],
            "--tasks", ",".join(options["tasks"]), "--target", options["target"],
            "--items", options["items"], "--group", options["group"], "--k", str(options["k"])]
    save_doc("jobs", job_id, {"dataset": dataset["name"], "status": "QUEUED", "submitted": now(),
                              "started": "", "finished": "", "error": "", "options": options})
    if CLOUD:
        # send the job to the Dataproc cluster
        from google.cloud import dataproc_v1
        client = dataproc_v1.JobControllerClient(
            client_options={"api_endpoint": f"{REGION}-dataproc.googleapis.com:443"})
        job = {"placement": {"cluster_name": CLUSTER}, "reference": {"job_id": job_id},
               "pyspark_job": {"main_python_file_uri": f"gs://{BUCKET}/spark_job.py", "args": args}}
        client.submit_job(project_id=PROJECT, region=REGION, job=job)
    else:
        # local test: run spark-submit in the background
        def run():
            save_doc("jobs", job_id, {"status": "RUNNING", "started": now()})
            p = subprocess.run(["spark-submit", "--master", "local[4]", "spark_job.py", *args],
                               capture_output=True, text=True)
            error = ""
            if p.returncode != 0:
                output = (p.stdout + p.stderr).splitlines()
                lines = [l for l in output if "Exception:" in l or "Error:" in l]
                error = "\n".join(lines[-3:])
            save_doc("jobs", job_id, {"status": "COMPLETED" if p.returncode == 0 else "FAILED",
                                      "finished": now(), "error": error})
        threading.Thread(target=run).start()


def update_status(job_id, job):
    """ask Dataproc about the job state (only in the cloud)"""
    if not CLOUD or job["status"] in ("COMPLETED", "FAILED"):
        return
    from google.cloud import dataproc_v1
    client = dataproc_v1.JobControllerClient(
        client_options={"api_endpoint": f"{REGION}-dataproc.googleapis.com:443"})
    j = client.get_job(project_id=PROJECT, region=REGION, job_id=job_id)
    state = j.status.state.name
    new = {}
    if state == "RUNNING" and not job["started"]:
        new = {"status": "RUNNING", "started": now()}
    elif state == "DONE":
        new = {"status": "COMPLETED", "finished": now()}
    elif state in ("ERROR", "CANCELLED"):
        new = {"status": "FAILED", "finished": now(), "error": j.status.details}
    if new:
        save_doc("jobs", job_id, new)


def preview(data, name):
    """first rows of the uploaded file with pandas (fast, only for showing)"""
    try:
        if name.endswith(".csv"):
            return pd.read_csv(io.BytesIO(data), nrows=5)
        if name.endswith(".json"):
            return pd.read_json(io.BytesIO(data), lines=True, nrows=5)
        return pd.read_parquet(io.BytesIO(data)).head(5)
    except Exception:
        return None


# ---------------------------------------------------------------- login
st.title("✨ Cloud-Based Parallel Data Processing Service")
st.caption("Upload a dataset, prepare it and analyze it with Apache Spark on Google Cloud Dataproc")

if "ok" not in st.session_state:
    st.session_state.ok = False
if not st.session_state.ok:
    pw = st.text_input("Password", type="password")
    if st.button("Login"):
        if pw == PASSWORD:
            st.session_state.ok = True
            st.rerun()
        else:
            st.error("Wrong password")
    st.stop()

tab1, tab2, tab3 = st.tabs(["1. Upload dataset", "2. Run Spark job", "3. Jobs and results"])

# ---------------------------------------------------------------- tab 1: upload
with tab1:
    file = st.file_uploader("Choose a CSV, JSON or Parquet file", type=["csv", "json", "parquet"])
    if file is not None and st.button("Upload"):
        data = file.getvalue()
        path = save_file(data, file.name)
        df = preview(data, file.name)
        columns = list(df.columns) if df is not None else []
        save_doc("datasets", file.name, {"name": file.name, "path": path, "size_mb": round(len(data) / 1e6, 2),
                                         "columns": columns, "uploaded": now()})
        st.success(f"Uploaded to {path}")
        c1, c2, c3 = st.columns(3)
        c1.metric("File size", f"{len(data) / 1e6:.2f} MB")
        c2.metric("Columns", len(columns))
        c3.metric("Format", file.name.split(".")[-1].upper())
        if df is not None:
            st.write("First 5 rows:")
            st.dataframe(df)
            st.write("Column types:", dict(df.dtypes.astype(str)))

    st.subheader("Uploaded datasets")
    datasets = get_docs("datasets")
    if datasets:
        st.dataframe(pd.DataFrame(datasets.values())[["name", "size_mb", "uploaded", "path"]])

# ---------------------------------------------------------------- tab 2: run a job
with tab2:
    datasets = get_docs("datasets")
    if not datasets:
        st.info("Upload a dataset first")
    else:
        name = st.selectbox("Dataset", list(datasets.keys()))
        ds = datasets[name]
        cols = ds["columns"] or ["monthly_spend"]

        st.subheader("Data preparation")
        prep = []
        if st.checkbox("Remove rows with missing values", value=True):
            prep.append("drop_missing")
        if st.checkbox("Remove duplicate rows", value=True):
            prep.append("drop_duplicates")
        filter_text = ""
        if st.checkbox("Filter rows"):
            prep.append("filter")
            filter_text = st.text_input("Condition (Spark SQL)", "age >= 18")

        st.subheader("Analytics tasks")
        tasks = []
        if st.checkbox("Linear Regression (supervised)", value=True):
            tasks.append("regression")
        if st.checkbox("K-Means clustering (unsupervised)", value=True):
            tasks.append("kmeans")
        if st.checkbox("FP-Growth association rules", value=True):
            tasks.append("fpgrowth")
        if st.checkbox("Group by aggregation", value=True):
            tasks.append("groupby")

        def pick(label, default):
            return st.selectbox(label, cols, index=cols.index(default) if default in cols else 0)

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            target = pick("Target column (regression)", "monthly_spend")
        with c2:
            items = pick("Items column (FP-Growth)", "basket")
        with c3:
            group = pick("Group by column", "city")
        with c4:
            k = st.number_input("Number of clusters (k)", 2, 10, 4)

        if st.button("Submit Spark job", type="primary"):
            job_id = "job-" + datetime.now().strftime("%Y%m%d-%H%M%S")
            submit_job(job_id, ds, {"prep": prep, "filter": filter_text, "tasks": tasks, "target": target,
                                    "items": items, "group": group, "k": int(k)})
            st.success(f"Job {job_id} submitted. Open tab 3 to follow it.")

# ---------------------------------------------------------------- tab 3: jobs and results
with tab3:
    st.button("🔄 Refresh")
    jobs = get_docs("jobs")
    for job_id, job in jobs.items():
        update_status(job_id, job)
    jobs = get_docs("jobs")
    if not jobs:
        st.info("No jobs yet")
    else:
        table = pd.DataFrame([{"job": j, "dataset": v["dataset"], "status": v["status"], "submitted": v["submitted"],
                               "started": v["started"], "finished": v["finished"]} for j, v in jobs.items()])
        st.subheader("Job history")
        st.dataframe(table.sort_values("submitted", ascending=False), hide_index=True)

        job_id = st.selectbox("Show job", sorted(jobs.keys(), reverse=True))
        job = jobs[job_id]
        st.write(f"**Status:** {job['status']}  |  **Submitted:** {job['submitted']}  |  "
                 f"**Started:** {job['started'] or '-'}  |  **Finished:** {job['finished'] or '-'}")
        o = job["options"]
        st.write(f"**Preparation:** {', '.join(o['prep']) or '-'}  |  **Tasks:** {', '.join(o['tasks'])}")

        if job["status"] == "FAILED":
            st.error(job["error"] or "The job failed")
        elif job["status"] != "COMPLETED":
            st.info("The job is not finished yet, press Refresh")
        else:
            raw = read_file(result_folder(job_id) + "/summary.json")
            s = json.loads(raw)
            m, p, r = s["measures"], s["preparation"], s["results"]

            st.subheader("Data measures (calculated by Spark)")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Rows", f"{m['rows']:,}")
            c2.metric("Columns", m["columns"])
            c3.metric("Duplicate rows", m["duplicate_rows"])
            c4.metric("Total time", f"{s['times']['total']} s")
            info = pd.DataFrame({"type": m["column_types"], "missing": m["missing_values"],
                                 "distinct": m["distinct_values"]})
            st.dataframe(info)
            st.write("Statistics of numeric columns:")
            st.dataframe(pd.DataFrame(m["statistics"]).astype(float).round(2))

            st.subheader("Data preparation")
            st.write(", ".join(p["operations"]) or "nothing")
            st.write(f"Rows before: **{p['rows_before']:,}** → rows after: **{p['rows_after']:,}**")

            if "regression" in r:
                st.subheader("Task 1: Linear Regression")
                st.write(f"Predict **{r['regression']['target']}** — R² = **{r['regression']['r2']}**, "
                         f"RMSE = **{r['regression']['rmse']}**")
                st.dataframe(pd.Series(r["regression"]["coefficients"], name="coefficient"))
            if "kmeans" in r:
                st.subheader("Task 2: K-Means clustering")
                st.write(f"k = {r['kmeans']['k']}, silhouette = **{r['kmeans']['silhouette']}**")
                st.bar_chart(pd.Series(r["kmeans"]["cluster_sizes"], name="customers"), color="#7C3AED")
            if "fpgrowth" in r:
                st.subheader("Task 3: FP-Growth association rules")
                st.dataframe(pd.DataFrame([{"if": ", ".join(x["if"]), "then": ", ".join(x["then"]),
                                            "confidence": x["confidence"], "lift": x["lift"]}
                                           for x in r["fpgrowth"]["rules"]]))
            if "groupby" in r:
                st.subheader("Task 4: Group by " + r["groupby"]["group_by"])
                g = pd.DataFrame(r["groupby"]["table"]).set_index(r["groupby"]["group_by"])
                st.dataframe(g)
                st.bar_chart(g.iloc[:, 1], color="#EC4899")

            st.subheader("Download results")
            for f in ["summary.json", "data_summary.json"] + [f"task_{t}.json" for t in r]:
                data = read_file(result_folder(job_id) + "/" + f)
                if data:
                    st.download_button("⬇ " + f, data, file_name=f"{job_id}_{f}", key=job_id + f)

st.divider()
st.caption("Made by Heba Abu Al-Laban (220203135) · Faculty of IT · Islamic University of Gaza · SICT 4313")
