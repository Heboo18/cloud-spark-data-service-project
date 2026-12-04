"""Draws the report diagrams with matplotlib.

Author: Heba Abu Al-Laban (220203135) - Faculty of IT, Islamic University of Gaza
Course: Cloud and Distributed Systems (SICT 4313), Dr. Rebhi S. Baraka
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = os.path.join(os.path.dirname(__file__), "img")
os.makedirs(OUT, exist_ok=True)
# Sunset Pop palette: purple #7C3AED, pink #EC4899, orange #FB923C, background #FDF4FF
C = {"user": "#FDF4FF", "run": "#EDE9FE", "gcs": "#FCE7F3", "fs": "#FFEDD5",
     "dp": "#F5D0FE", "edge": "#4C1D95"}


def box(ax, x, y, w, h, text, color, fs=10, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=color, ec=C["edge"], lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", wrap=True)


def arrow(ax, x1, y1, x2, y2, label="", fs=8.5, off=(0, 0.12)):
    ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="-|>", color=C["edge"], lw=1.3))
    if label:
        ax.text((x1 + x2) / 2 + off[0], (y1 + y2) / 2 + off[1], label, ha="center", fontsize=fs,
                color="#1e293b", bbox=dict(fc="white", ec="none", pad=1))


def architecture():
    fig, ax = plt.subplots(figsize=(12, 7.2)); ax.set_xlim(0, 12); ax.set_ylim(0, 7.2); ax.axis("off")
    ax.add_patch(FancyBboxPatch((2.6, 0.2), 9.2, 6.8, boxstyle="round,pad=0.02", fc="#FDF4FF", ec="#C084FC", ls="--"))
    ax.text(7.2, 6.75, "Google Cloud Platform (project, region us-central1)", ha="center", fontsize=11, color="#475569")
    box(ax, 0.2, 3.2, 1.9, 1.2, "User\n(web browser)", C["user"], 11, True)
    box(ax, 3.0, 3.0, 2.6, 1.6, "Cloud Run\nFlask web app\n(UI + REST, gunicorn)", C["run"], 10, True)
    box(ax, 6.6, 4.9, 2.4, 1.3, "Cloud Storage\nbucket\ndatasets/ results/ jobs/", C["gcs"], 9.5, True)
    box(ax, 6.6, 0.6, 2.4, 1.3, "Firestore (NoSQL)\ndatasets, jobs\ncollections", C["fs"], 9.5, True)
    # dataproc cluster
    ax.add_patch(FancyBboxPatch((9.4, 1.0), 2.25, 4.9, boxstyle="round,pad=0.02", fc=C["dp"], ec=C["edge"]))
    ax.text(10.52, 5.55, "Dataproc cluster\n(Apache Spark 3.5)", ha="center", fontsize=10, fontweight="bold")
    box(ax, 9.6, 4.2, 1.85, 0.7, "Master: Driver\n+ YARN RM", "white", 8.5)
    for i, y in enumerate([3.2, 2.45, 1.7]):
        box(ax, 9.6, y, 1.85, 0.55, f"Worker {i+1 if i<2 else 'n'}: executors", "white", 8.5)
    ax.text(10.52, 1.25, "n = 1, 2, 4, 8", ha="center", fontsize=8.5, style="italic")
    box(ax, 6.6, 2.75, 2.4, 1.3, "Dataproc Jobs API\n(submit PySpark job,\npoll status)", "#FBCFE8", 9.5, True)
    arrow(ax, 2.1, 3.95, 3.0, 3.95, "HTTPS", off=(0, 0.15))
    arrow(ax, 3.0, 3.65, 2.1, 3.65, "HTML/JSON", off=(0, -0.3))
    arrow(ax, 5.6, 4.3, 6.6, 5.4, "upload / read\nresults", off=(-0.2, 0.15))
    arrow(ax, 5.6, 3.3, 6.6, 1.4, "metadata", off=(-0.15, 0))
    arrow(ax, 5.6, 3.8, 6.6, 3.4, "submit", off=(0, 0.1))
    arrow(ax, 9.0, 3.4, 9.6, 4.5, "")
    arrow(ax, 9.4, 5.2, 9.0, 5.45, "read data /\nwrite JSON", off=(0.05, 0.3))
    fig.tight_layout(); fig.savefig(f"{OUT}/architecture.png", dpi=170); plt.close(fig)


def pipeline():
    steps = ["Read dataset\nfrom GCS\n(CSV/JSON/Parquet)\n+ cache",
             "Profile data\nrows, types,\nmissing %, distinct,\nmin/max/mean/median",
             "Preparation\n(user selected)\nfill/drop missing,\nduplicates, filter,\nrename",
             "Profile again\n+ save prepared\ndata (Parquet)",
             "Feature pipeline\nImputer →\nVectorAssembler →\nStandardScaler"]
    fig, ax = plt.subplots(figsize=(12, 5.2)); ax.set_xlim(0, 12); ax.set_ylim(0, 5.2); ax.axis("off")
    for i, s in enumerate(steps):
        box(ax, 0.1 + i * 2.05, 3.2, 1.8, 1.6, s, C["run"] if i != 2 else C["gcs"], 8.8)
        if i: arrow(ax, 0.1 + i * 2.05 - 0.25, 4.0, 0.1 + i * 2.05, 4.0)
    ml = [("Linear Regression\nR², RMSE, MAE", 0.1), ("Logistic Regression\nAUC, accuracy", 2.5),
          ("K-Means (k)\nsilhouette, profiles", 4.9), ("FP-Growth\nitemsets, rules", 7.3),
          ("Correlation\nwith target", 9.7)]
    for t, x in ml:
        box(ax, x, 1.4, 2.1, 1.0, t, C["dp"], 8.8)
        arrow(ax, 9.1, 3.2, x + 1.05, 2.4)
    box(ax, 2.8, 0.05, 6.4, 0.8, "task_<name>.json + data_summary.json + summary.json (timings) → Cloud Storage → Web UI", C["fs"], 9, True)
    for t, x in ml:
        arrow(ax, x + 1.05, 1.4, 6.0, 0.85)
    fig.tight_layout(); fig.savefig(f"{OUT}/pipeline.png", dpi=170); plt.close(fig)


def datamodel():
    fig, ax = plt.subplots(figsize=(12.5, 4.6)); ax.set_xlim(0, 12.5); ax.set_ylim(0, 4.6); ax.axis("off")
    def coll(x, title, fields, color, w=3.2):
        h = 0.36 * (len(fields) + 1)
        y = 4.3 - h
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02", fc=color, ec=C["edge"]))
        ax.text(x + w / 2, 4.3 - 0.2, title, ha="center", va="center", fontweight="bold")
        for i, f in enumerate(fields):
            ax.text(x + 0.15, 4.3 - 0.55 - i * 0.36, f, va="center", fontsize=8.8, family="monospace")
        return y
    coll(0.2, "datasets/{datasetId}", ["id: string", "name: string", "path: gs://…", "format: csv|json|parquet",
                                        "size_bytes: int", "columns: [string]", "preview: [[…]]", "uploaded_at: timestamp"], C["fs"])
    coll(3.9, "jobs/{jobId}", ["dataset_id: string (ref)", "dataset_name: string", "status: QUEUED|RUNNING|",
                               "   COMPLETED|FAILED", "params: {prep, tasks, k…}", "cluster: string",
                               "submitted/started/finished_at", "result_prefix: results/{jobId}", "error: string"], C["fs"])
    coll(8.1, "Cloud Storage bucket", ["datasets/{id}/{file}", "results/{jobId}/summary.json", "results/{jobId}/data_summary.json", "results/{jobId}/task_*.json", "results/{jobId}/prepared_data.parquet", "jobs/analyze.py"], C["gcs"], 4.2)
    arrow(ax, 3.9, 3.6, 3.4, 3.6, "1 : N", off=(0, 0.12))
    arrow(ax, 7.1, 2.3, 8.1, 3.0, "")
    ax.text(6.25, 0.35, "datasets.path and jobs.result_prefix point to objects in the Cloud Storage bucket", ha="center", fontsize=9, style="italic")
    fig.tight_layout(); fig.savefig(f"{OUT}/datamodel.png", dpi=170); plt.close(fig)


def sequence():
    actors = ["User", "Web app\n(Cloud Run)", "Cloud\nStorage", "Firestore", "Dataproc\n(Spark)"]
    xs = [1, 3.2, 5.4, 7.6, 9.8]
    fig, ax = plt.subplots(figsize=(11.5, 6.4)); ax.set_xlim(0, 11); ax.set_ylim(0, 6.4); ax.axis("off")
    for a, x in zip(actors, xs):
        box(ax, x - 0.8, 5.6, 1.6, 0.7, a, C["run"], 9.5, True)
        ax.plot([x, x], [0.2, 5.6], color="#C084FC", ls="--", lw=1)
    msgs = [(0, 1, "1. login + upload file"), (1, 2, "2. store dataset"), (1, 3, "3. save metadata + preview"),
            (0, 1, "4. choose preparation + tasks, submit"), (1, 4, "5. submit PySpark job (Jobs API)"),
            (1, 3, "6. job status = QUEUED"), (4, 2, "7. read data; write prepared data + task results"),
            (1, 4, "8. poll state → RUNNING → DONE"), (1, 3, "9. status = COMPLETED, times"),
            (1, 2, "10. read summary.json"), (1, 0, "11. results page + downloads")]
    y = 5.25
    for a, b, t in msgs:
        arrow(ax, xs[a], y, xs[b], y)
        ax.text((xs[a] + xs[b]) / 2, y + 0.08, t, ha="center", fontsize=8.3)
        y -= 0.46
    fig.tight_layout(); fig.savefig(f"{OUT}/sequence.png", dpi=170); plt.close(fig)


def usecase():
    fig, ax = plt.subplots(figsize=(10, 5)); ax.set_xlim(0, 10); ax.set_ylim(0, 5); ax.axis("off")
    ax.text(0.9, 2.2, "☺", fontsize=40, ha="center"); ax.text(0.9, 1.6, "Analyst", ha="center", fontweight="bold")
    ax.add_patch(FancyBboxPatch((2.4, 0.2), 7.3, 4.6, boxstyle="round,pad=0.02", fc="#FDF4FF", ec=C["edge"]))
    ax.text(6.05, 4.55, "Cloud Spark Analytics", ha="center", fontweight="bold")
    ucs = ["UC1 Sign in", "UC2 Upload & inspect dataset", "UC3 Choose data preparation",
           "UC4 Choose analytics / ML tasks & submit", "UC5 Monitor job status",
           "UC6 Review job history", "UC7 View data measures & results", "UC8 Download outputs"]
    from matplotlib.patches import Ellipse
    for i, u in enumerate(ucs):
        x, y = 6.05, 4.1 - i * 0.53
        ax.add_patch(Ellipse((x, y), 4.2, 0.45, fc=C["run"], ec=C["edge"]))
        ax.text(x, y, u, ha="center", va="center", fontsize=9)
        ax.plot([1.2, x - 2.1], [2.4, y], color=C["edge"], lw=0.8)
    fig.tight_layout(); fig.savefig(f"{OUT}/usecase.png", dpi=170); plt.close(fig)


if __name__ == "__main__":
    architecture(); pipeline(); datamodel(); sequence(); usecase()
    print("diagrams written to", OUT)
