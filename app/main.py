"""Flask web front-end: upload datasets, choose data preparation and analytics
operations, submit Spark jobs, monitor them and view / download the results.

Author: Heba Abu Al-Laban (220203135) - Faculty of IT, Islamic University of Gaza
Course: Cloud and Distributed Systems (SICT 4313), Dr. Rebhi S. Baraka
"""
import os
import uuid
from datetime import datetime, timezone
from functools import wraps

from flask import (Flask, render_template, request, redirect, url_for, session,
                   flash, Response, abort)
from werkzeug.utils import secure_filename

from . import config, jobs
from .db import DB
from .inspect_dataset import quick_info
from .storage import Storage

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024 * 1024  # 1 GB
storage, db = Storage(), DB()

PREP_OPS = {"fill_missing": "Fill missing values (mean / median)",
            "drop_missing": "Drop rows with missing values",
            "drop_duplicates": "Remove duplicate records",
            "filter": "Filter records (Spark SQL condition)",
            "rename": "Rename columns"}
TASKS = {"regression": "Linear Regression – predict a numeric target (supervised)",
         "classification": "Logistic Regression – predict a 0/1 label (supervised)",
         "kmeans": "K-Means clustering – find groups (unsupervised)",
         "fpgrowth": "FP-Growth – frequent itemsets & association rules",
         "correlation": "Correlation analysis – which features relate to the target"}
RESULT_FILES = ["summary.json", "data_summary.json"] + [f"task_{t}.json" for t in TASKS]


@app.template_filter("duration")
def duration(job):
    try:
        a = datetime.fromisoformat(job["started_at"] or job["submitted_at"])
        b = datetime.fromisoformat(job["finished_at"]) if job.get("finished_at") \
            else datetime.now(timezone.utc)
        return f"{(b - a).total_seconds():.0f} s"
    except (TypeError, ValueError, KeyError):
        return ""


@app.template_filter("ts")
def ts(value):
    """2026-12-04T20:17:48+00:00 -> 2026-12-04 20:17:48 UTC"""
    return value.replace("T", " ").replace("+00:00", " UTC") if value else "—"


@app.template_filter("mb")
def mb(n):
    return f"{(n or 0) / 1048576:.2f} MB"


def login_required(f):
    @wraps(f)
    def w(*a, **k):
        if not session.get("user"):
            return redirect(url_for("login"))
        return f(*a, **k)
    return w


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if (request.form.get("username") == config.ADMIN_USER
                and request.form.get("password") == config.ADMIN_PASS):
            session["user"] = config.ADMIN_USER
            return redirect(url_for("index"))
        flash("Invalid username or password")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def index():
    datasets = sorted(db.list("datasets").items(), key=lambda x: x[1]["uploaded_at"], reverse=True)
    job_list = sorted(db.list("jobs").items(), key=lambda x: x[1]["submitted_at"], reverse=True)
    for jid, _ in job_list[:10]:        # refresh unfinished jobs (Dataproc state)
        jobs.refresh(db, jid)
    job_list = sorted(db.list("jobs").items(), key=lambda x: x[1]["submitted_at"], reverse=True)
    return render_template("index.html", datasets=datasets, jobs=job_list, mode=config.MODE)


@app.route("/upload", methods=["POST"])
@login_required
def upload():
    f = request.files.get("file")
    if not f or not f.filename:
        flash("Choose a file first")
        return redirect(url_for("index"))
    name = secure_filename(f.filename)
    ext = name.rsplit(".", 1)[-1].lower()
    if ext not in config.ALLOWED_EXT:
        flash(f"Unsupported type .{ext}. Allowed: {', '.join(sorted(config.ALLOWED_EXT))}")
        return redirect(url_for("index"))
    ds_id = uuid.uuid4().hex[:10]
    key = f"datasets/{ds_id}/{name}"
    path = storage.upload(f, key)
    info = quick_info(storage.read_bytes(key, 65536) or b"", ext)
    db.put("datasets", ds_id, {"id": ds_id, "name": name, "path": path, "format": ext,
                               "size_bytes": storage.size(key), **info,
                               "uploaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    flash(f"Uploaded {name} to {'Cloud Storage' if config.MODE == 'cloud' else 'storage'}")
    return redirect(url_for("dataset", ds_id=ds_id))


@app.route("/dataset/<ds_id>")
@login_required
def dataset(ds_id):
    ds = db.get("datasets", ds_id) or abort(404)
    cols = ds.get("columns", [])
    guess = lambda options, d: next((c for c in options if c in cols), cols[-1] if cols else d)
    defaults = {"target": guess(["monthly_spend", "price", "target", "y"], "monthly_spend"),
                "label": guess(["churn", "label", "class"], "churn"),
                "basket": guess(["basket", "items"], "basket")}
    return render_template("dataset.html", ds=ds, ds_id=ds_id, prep_ops=PREP_OPS,
                           tasks=TASKS, d=defaults)


@app.route("/run/<ds_id>", methods=["POST"])
@login_required
def run(ds_id):
    ds = db.get("datasets", ds_id) or abort(404)
    form = request.form
    params = {"prep": [o for o in PREP_OPS if form.get(f"prep_{o}")],
              "fill_strategy": form.get("fill_strategy", "mean"),
              "filter": form.get("filter", "").strip(),
              "rename": form.get("rename", "").strip(),
              "tasks": [t for t in TASKS if form.get(f"task_{t}")],
              "target": form.get("target", "").strip(), "label": form.get("label", "").strip(),
              "basket": form.get("basket", "").strip(),
              "k": max(2, int(form.get("k") or 4)),
              "min_support": float(form.get("min_support") or 0.05)}
    if not params["tasks"]:
        flash("Select at least one analytics task")
        return redirect(url_for("dataset", ds_id=ds_id))
    job_id = "job-" + uuid.uuid4().hex[:10]
    jobs.submit(db, storage, job_id, ds, params)
    return redirect(url_for("job", job_id=job_id))


@app.route("/job/<job_id>")
@login_required
def job(job_id):
    j = jobs.refresh(db, job_id) or abort(404)
    r = storage.read_json(f"{j['result_prefix']}/summary.json") if j["status"] == "COMPLETED" else None
    return render_template("job.html", job_id=job_id, job=j, r=r, tasks=TASKS, prep_ops=PREP_OPS,
                           out_uri=storage.uri(j["result_prefix"]))


@app.route("/job/<job_id>/file/<name>")
@login_required
def download(job_id, name):
    if name not in RESULT_FILES:
        abort(404)
    j = db.get("jobs", job_id) or abort(404)
    data = storage.read_bytes(f"{j['result_prefix']}/{name}") or abort(404)
    return Response(data, mimetype="application/json",
                    headers={"Content-Disposition": f"attachment; filename={job_id}_{name}"})


@app.route("/healthz")
def health():
    return {"ok": True, "mode": config.MODE}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 8080)), debug=False)
