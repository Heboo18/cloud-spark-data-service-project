"""Flask web front-end: upload datasets, launch Spark jobs, view/download results.

Author: Heba Abu Al-Laban (220203135) - Faculty of IT, Islamic University of Gaza
Course: Cloud and Distributed Systems (SICT 4313), Dr. Rebhi S. Baraka
"""
import json
import os
import uuid
from functools import wraps
from datetime import datetime, timezone

from flask import (Flask, render_template, request, redirect, url_for, session,
                   flash, Response, abort)
from werkzeug.utils import secure_filename

from . import config
from .storage import Storage
from .db import DB
from . import jobs

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024 * 1024  # 1 GB
storage, db = Storage(), DB()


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
    return render_template("index.html", datasets=datasets, jobs=job_list, mode=config.MODE)


@app.route("/upload", methods=["POST"])
@login_required
def upload():
    f = request.files.get("file")
    if not f or not f.filename:
        flash("Choose a file first"); return redirect(url_for("index"))
    name = secure_filename(f.filename)
    ext = name.rsplit(".", 1)[-1].lower()
    if ext not in config.ALLOWED_EXT:
        flash(f"Unsupported type .{ext}. Allowed: {', '.join(sorted(config.ALLOWED_EXT))}")
        return redirect(url_for("index"))
    ds_id = uuid.uuid4().hex[:10]
    key = f"datasets/{ds_id}/{name}"
    path = storage.upload(f, key)
    db.put("datasets", ds_id, {"id": ds_id, "name": name, "path": path, "format": ext,
                               "size_bytes": storage.size(key),
                               "uploaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    flash(f"Uploaded {name}")
    return redirect(url_for("index"))


@app.route("/run/<ds_id>", methods=["POST"])
@login_required
def run(ds_id):
    ds = db.get("datasets", ds_id) or abort(404)
    job_id = "job-" + uuid.uuid4().hex[:10]
    jobs.submit(db, storage, job_id, ds)
    return redirect(url_for("job", job_id=job_id))


@app.route("/job/<job_id>")
@login_required
def job(job_id):
    j = jobs.refresh(db, storage, job_id) or abort(404)
    result = storage.read_json(j["result_key"]) if j["status"] == "DONE" else None
    return render_template("job.html", job_id=job_id, job=j, r=result)


@app.route("/job/<job_id>/download")
@login_required
def download(job_id):
    j = db.get("jobs", job_id) or abort(404)
    r = storage.read_json(j["result_key"]) or abort(404)
    return Response(json.dumps(r, indent=2), mimetype="application/json",
                    headers={"Content-Disposition": f"attachment; filename={job_id}.json"})


@app.route("/healthz")
def health():
    return {"ok": True, "mode": config.MODE}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 8080)), debug=False)
