"""Fills the course report template with the project content.
usage: python build_report.py <unpacked_template_dir> <img_dir> <benchmark.json> <full_run_summary.json>

Author: Heba Abu Al-Laban (220203135) - Faculty of IT, Islamic University of Gaza
Course: Cloud and Distributed Systems (SICT 4313), Dr. Rebhi S. Baraka
"""
import json, os, re, shutil, sys
from xml.sax.saxutils import escape
from PIL import Image

D, IMG, BENCH, SAMPLE = sys.argv[1:5]
doc_path = os.path.join(D, "word", "document.xml")
s = open(doc_path, encoding="utf-8").read()
bench = json.load(open(BENCH))
sample = json.load(open(SAMPLE))
rels_path = os.path.join(D, "word", "_rels", "document.xml.rels")
rels = open(rels_path, encoding="utf-8").read()
img_id = [100]


def runs(text, base_rpr=""):
    """**bold**, `code`, [[placeholder]] (yellow highlight)."""
    out = []
    for part in re.split(r"(\*\*.+?\*\*|`.+?`|\[\[.+?\]\])", text):
        if not part:
            continue
        rpr = base_rpr
        if part.startswith("**"):
            part, rpr = part[2:-2], rpr + "<w:b/><w:bCs/>"
        elif part.startswith("`"):
            part, rpr = part[1:-1], rpr + '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/><w:sz w:val="21"/>'
        elif part.startswith("[["):
            part, rpr = part[2:-2], rpr + '<w:highlight w:val="yellow"/>'
        out.append(f'<w:r><w:rPr>{rpr}</w:rPr><w:t xml:space="preserve">{escape(part)}</w:t></w:r>')
    return "".join(out)


def P(text, jc="both", extra=""):
    return (f'<w:p><w:pPr><w:pStyle w:val="NormalWeb"/>{extra}<w:bidi w:val="0"/><w:spacing w:before="80" w:beforeAutospacing="0" '
            f'w:after="80" w:afterAutospacing="0" w:line="276" w:lineRule="auto"/><w:ind w:left="360"/>'
            f'<w:jc w:val="{jc}"/></w:pPr>{runs(text)}</w:p>')


def H2(text):
    return (f'<w:p><w:pPr><w:pStyle w:val="Heading2"/><w:bidi w:val="0"/><w:spacing w:before="240" w:after="80"/>'
            f'<w:ind w:left="360"/></w:pPr>'
            f'{runs(text, "<w:rFonts w:ascii=\"Times New Roman\" w:hAnsi=\"Times New Roman\" w:cs=\"Times New Roman\"/><w:b/><w:color w:val=\"7C3AED\"/>")}</w:p>')


def BUL(items):
    return "".join(
        f'<w:p><w:pPr><w:pStyle w:val="NormalWeb"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="5"/></w:numPr>'
        f'<w:bidi w:val="0"/><w:spacing w:before="20" w:beforeAutospacing="0" w:after="20" w:afterAutospacing="0" w:line="264" w:lineRule="auto"/>'
        f'<w:ind w:left="1080" w:hanging="360"/><w:jc w:val="both"/></w:pPr>{runs(t)}</w:p>' for t in items)


def CODE(code, title=None):
    out = [P(f"*{title}*".replace("*", "**", 0)) if False else ""]
    if title:
        out.append(P(f"**{title}**", extra='<w:keepNext/>'))
    lines = code.strip("\n").split("\n")
    for i, ln in enumerate(lines):
        keep = "<w:keepNext/>" if i < len(lines) - 1 and len(lines) < 25 else ""
        out.append(
            f'<w:p><w:pPr>{keep}<w:shd w:val="clear" w:color="auto" w:fill="F3F4F6"/>'
            f'<w:bidi w:val="0"/><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:ind w:left="432" w:right="72"/>'
            f'<w:jc w:val="left"/></w:pPr><w:r><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>'
            f'<w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr><w:t xml:space="preserve">{escape(ln) if ln else " "}</w:t></w:r></w:p>')
    out.append(P(""))
    return "".join(out)


def CAP(text):
    return (f'<w:p><w:pPr><w:pStyle w:val="NormalWeb"/><w:bidi w:val="0"/><w:spacing w:before="40" w:beforeAutospacing="0" w:after="200" '
            f'w:afterAutospacing="0"/><w:jc w:val="center"/></w:pPr>{runs(text, "<w:i/><w:sz w:val=\"20\"/>")}</w:p>')


fig_no = [0]
tab_no = [0]


def FIG(name, caption, width_in=6.0):
    path = os.path.join(IMG, name)
    os.makedirs(os.path.join(D, "word", "media"), exist_ok=True)
    shutil.copy(path, os.path.join(D, "word", "media", name))
    w, h = Image.open(path).size
    cx = int(width_in * 914400); cy = int(cx * h / w)
    max_cy = int(8.3 * 914400)
    if cy > max_cy:
        cy = max_cy; cx = int(cy * w / h)
    img_id[0] += 1; rid = f"rIdImg{img_id[0]}"
    global rels
    rels = rels.replace("</Relationships>",
                        f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{name}"/></Relationships>')
    fig_no[0] += 1
    drawing = (f'<w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
               f'<wp:docPr id="{img_id[0]}" name="Picture {img_id[0]}"/><wp:cNvGraphicFramePr/>'
               f'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
               f'<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
               f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr>'
               f'<pic:cNvPr id="{img_id[0]}" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill>'
               f'<a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr>'
               f'<a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
               f'</pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing>')
    return (f'<w:p><w:pPr><w:keepNext/><w:bidi w:val="0"/><w:spacing w:before="120" w:after="0"/><w:jc w:val="center"/></w:pPr>'
            f'<w:r>{drawing}</w:r></w:p>' + CAP(f"Figure {fig_no[0]}: {caption}"))


def TABLE(header, rows, widths, caption=None):
    total = sum(widths)
    def cell(t, w, hdr):
        shd = '<w:shd w:val="clear" w:color="auto" w:fill="F3E8FF"/>' if hdr else ""
        rpr = "<w:b/><w:bCs/>" if hdr else ""
        return (f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shd}</w:tcPr><w:p><w:pPr><w:bidi w:val="0"/><w:spacing w:before="20" w:after="20"/>'
                f'<w:jc w:val="left"/></w:pPr>{runs(str(t), rpr + "<w:sz w:val=\"20\"/><w:szCs w:val=\"20\"/>")}</w:p></w:tc>')
    out = ""
    if caption:
        tab_no[0] += 1
        out += CAP(f"Table {tab_no[0]}: {caption}").replace('<w:pStyle w:val="NormalWeb"/>', '<w:pStyle w:val="NormalWeb"/><w:keepNext/>', 1)
    out += (f'<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/><w:bidiVisual w:val="0"/><w:tblW w:w="{total}" w:type="dxa"/><w:jc w:val="center"/>'
            f'<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/>'
            f'</w:tblPr><w:tblGrid>' + "".join(f'<w:gridCol w:w="{w}"/>' for w in widths) + "</w:tblGrid>")
    out += '<w:tr><w:trPr><w:tblHeader/></w:trPr>' + "".join(cell(h, w, True) for h, w in zip(header, widths)) + "</w:tr>"
    for r in rows:
        out += "<w:tr><w:trPr><w:cantSplit/></w:trPr>" + "".join(cell(c, w, False) for c, w in zip(r, widths)) + "</w:tr>"
    return out + "</w:tbl>" + P("")


def code_of(path, start, end):
    lines = open(path).read().split("\n")
    s_i = next(i for i, l in enumerate(lines) if l.startswith(start))
    e_i = next(i for i, l in enumerate(lines[s_i + 1:], s_i + 1) if l.startswith(end)) if end else len(lines)
    return "\n".join(lines[s_i:e_i]).rstrip()


ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
JOB = os.path.join(ROOT, "spark_jobs", "analyze.py")
JOBS = os.path.join(ROOT, "app", "jobs.py")

# ------------------------------------------------------------------ numbers
META, BROWS = bench["meta"], bench["rows"]
B = {r["n"]: r for r in BROWS}
LOCAL = META["mode"] == "local"
T = lambda n, k="total": B[n]["mean"][k]
SP = lambda n, k="total": B[n]["speedup"][k]
EF = lambda n, k="total": B[n]["efficiency"][k]
best_n = max(B, key=lambda n: SP(n))
sm = sample  # summary.json of a full-dataset run
db_, prep_, tk = sm["data_before"], sm["preparation"], sm["tasks"]
lr, lg, km, fp, co = tk["regression"], tk["classification"], tk["kmeans"], tk["fpgrowth"], tk["correlation"]
fmt = lambda x: f"{x:,}"
MB = db_["size_bytes"] / 1048576
# serial fraction estimated from the 2-worker speedup (Amdahl): S2 = 1 / (f + (1-f)/2)
f_serial = max(0.0, min(1.0, 2 / SP(2) - 1))
TASK_NAMES = {"profile": "Profiling", "preparation": "Preparation", "regression": "Lin. Reg.",
              "classification": "Log. Reg.", "kmeans": "K-Means", "fpgrowth": "FP-Growth",
              "correlation": "Correlation"}
JOB_DOC = """jobs/job-db5b9661ac = {
  "dataset_id": "ae2c281a07", "dataset_name": "sample_customers.csv",
  "status": "COMPLETED", "cluster": "local Spark (local[4])",
  "submitted_at": "2026-12-04T20:17:48+00:00", "started_at": "2026-12-04T20:17:48+00:00",
  "finished_at": "2026-12-04T20:18:57+00:00", "error": "",
  "result_prefix": "results/job-db5b9661ac",
  "params": {"prep": ["fill_missing", "drop_duplicates", "filter"], "fill_strategy": "mean",
             "filter": "age >= 18", "tasks": ["regression", "classification", "kmeans",
             "fpgrowth", "correlation"], "target": "monthly_spend", "label": "churn",
             "basket": "basket", "k": 4, "min_support": 0.05} }"""


# ------------------------------------------------------------------ sections (built in document order)
def abstract():
    return (
        P("This report presents **Cloud Spark Analytics**, a cloud-based parallel data processing service. A user "
          "uploads a dataset (CSV, JSON or Parquet) through a web application and immediately sees its basic "
          "information and a preview. The user then selects data preparation operations (handling missing values, "
          "removing duplicates, filtering records, renaming columns) and analytics tasks, and submits a job. The job "
          "is executed in parallel by Apache Spark (PySpark) on a Google Cloud Dataproc cluster. It profiles the "
          "data, prepares it, and runs five Spark MLlib tasks: linear regression and logistic regression "
          "(supervised), K-Means clustering (unsupervised), FP-Growth association rules and correlation analysis. "
          "The user can monitor the job, review the job history, view the results and download every output.")
        + P("The service runs on Google Cloud Platform: Cloud Run hosts the Flask web application, Cloud Storage "
            "keeps the datasets and all outputs, Firestore (a NoSQL database) keeps dataset and job metadata, and "
            "Dataproc provides the Spark cluster. The whole job was measured on a "
            f"{fmt(db_['rows'])}-row dataset ({MB:.0f} MB) with 1, 2, 4 and 8 workers, three runs each. The best "
            f"speedup was **{SP(best_n):.2f}** with {best_n} workers; the report discusses scalability and the "
            "overhead of the cluster.")
    )


def intro():
    return (
        P("Organizations collect more data than a single computer can process in a reasonable time. Cloud computing "
          "gives on-demand access to clusters of machines, and frameworks such as Apache Spark split a job into "
          "tasks that run in parallel on these machines [1], [2]. The goal of this project is to build a "
          "**cloud-based parallel data processing service** that hides this complexity: the user uploads a file, "
          "chooses what to do with it, and reads the results.")
        + P("The service is delivered as Software-as-a-Service (SaaS) through a web browser and is built on "
            "Platform-as-a-Service (PaaS) components: Cloud Run, Cloud Storage, Firestore and Dataproc [3]–[6]. We "
            "followed a cloud-native approach. The web application is stateless and packaged as a Docker container; "
            "all state is kept in managed storage services; and the heavy computation is sent to an elastic Spark "
            "cluster whose size can change. The same code can also run on one computer in a local development mode, "
            "which made development and testing faster.")
        + P("For each job the service produces: (1) data measures computed by Spark before and after preparation "
            "(rows, columns, types, missing values and percentages, distinct values, duplicates, minimum, maximum, "
            "mean, median, standard deviation and dataset size); (2) the prepared dataset saved as Parquet; and "
            "(3) the output of each selected analytics task, saved as its own JSON file. Section 5 reports the "
            "execution time, speedup and efficiency of the Spark job for different cluster sizes.")
    )


def req():
    return (
        H2("2.1 Program specification")
        + P("The specification asks for a cloud-based data analytics service where users upload datasets, inspect "
            "and prepare the data, and launch analytics and machine-learning tasks using Apache Spark or PySpark. The "
            "Spark workloads must run on a cloud platform, the results must be shown in a user-friendly interface, "
            "and the outputs must be saved in cloud storage. Table 1 maps every requirement to its implementation.")
        + TABLE(["Req.", "Requirement", "Implementation in this project"], [
            ["2.1", "Upload CSV, JSON or Parquet and show basic information", "Upload form; file stored in Cloud Storage; format, size, columns and a 5-record preview are shown at once (app/inspect_dataset.py)"],
            ["2.2", "Store datasets in cloud storage; Spark job reads them and makes outputs available", "gs://bucket/datasets/…; job submitted through the Dataproc Jobs API reads gs:// path; outputs in gs://bucket/results/<job>/"],
            ["2.3", "Job status, start/completion time, errors, job history", "Status QUEUED → RUNNING → COMPLETED / FAILED from Dataproc; times and error kept in Firestore; history table on the home page"],
            ["2.4", "≥ 5 data measures computed by Spark, ≥ 2 data operations, prepared summary", "12 measures per dataset/column; 5 operations (fill missing, drop missing, remove duplicates, filter, rename); summary before and after"],
            ["2.5", "≥ 4 Spark tasks: ≥ 1 supervised, ≥ 1 unsupervised, ≥ 2 more; results shown and saved", "Linear & logistic regression (supervised), K-Means (unsupervised), FP-Growth and correlation analysis; each saved as task_<name>.json"],
            ["3", "Performance with 1, 2, 4, 8 workers, ≥ 3 runs, speedup, efficiency, chart, discussion", "benchmark/run_benchmark.py; Section 5"],
            ["4", "User-friendly interface for the whole workflow", "Flask web application on Cloud Run (Section 3.6, Section 6)"],
        ], [700, 3700, 4600], "Mapping of the specification to the implementation")
        + H2("2.2 Functional requirements (user stories)")
        + TABLE(["ID", "User story", "Acceptance criteria"], [
            ["US1", "As a user, I want to sign in so that only authorized people use the service.", "Wrong credentials are rejected; every page needs a session."],
            ["US2", "As a user, I want to upload a CSV, JSON or Parquet dataset.", "File saved in Cloud Storage; other types are rejected with a message."],
            ["US3", "As a user, I want to see basic information right after upload.", "Format, size, number and names of columns and a preview are shown."],
            ["US4", "As a user, I want to choose data preparation operations.", "Fill or drop missing values, remove duplicates, filter, rename."],
            ["US5", "As a user, I want to choose analytics tasks and their parameters.", "Five tasks with target, label, items column, k and min. support."],
            ["US6", "As a user, I want to monitor my job.", "Status QUEUED / RUNNING / COMPLETED / FAILED, start and end time, duration, error message."],
            ["US7", "As a user, I want to review previous runs.", "Job history table, newest first, every job can be opened again."],
            ["US8", "As a user, I want to see the data measures and the prepared data summary.", "Measures before preparation, operations applied, rows removed, measures after."],
            ["US9", "As a user, I want to see and download the result of every task.", "One card per task with key results; JSON download per task and for the whole job."],
            ["US10", "As the team, we want to measure the job on 1, 2, 4 and 8 workers.", "Benchmark script records times, speedup and efficiency."],
        ], [700, 4300, 4000], "User stories")
        + H2("2.3 Non-functional requirements")
        + BUL(["**Scalability:** the processing time should decrease when workers are added.",
               "**Elasticity and cost:** the cluster can be resized and is deleted automatically after 30 idle minutes (`--max-idle`).",
               "**Availability:** the web front-end runs on Cloud Run, which restarts and scales containers automatically.",
               "**Robustness:** a failing analytics task does not stop the others; its error is saved in its result file.",
               "**Security:** login is required, settings are passed as environment variables, and the services use IAM roles with only the needed permissions.",
               "**Portability:** the same code runs locally (`MODE=local`) and in the cloud (`MODE=cloud`)."])
        + H2("2.4 Use cases")
        + FIG("usecase.png", "Use-case diagram", 5.8)
        + H2("2.5 How the service works at different levels of abstraction")
        + P("**User level.** The user uploads a file, checks the preview, ticks the operations and tasks, presses "
            "**Submit Spark job**, and reads the results when the status becomes COMPLETED. No knowledge of Spark or "
            "of the cloud is needed.")
        + P("**Service level.** The web application stores the file in a Cloud Storage bucket and its metadata in "
            "Firestore. When a job is submitted, it calls the Dataproc Jobs API with the dataset path, the output "
            "folder and the chosen options. It reads the job state from Dataproc, updates Firestore, and when the job "
            "is completed it reads the result files from Cloud Storage.")
        + P("**Distributed processing level.** On the cluster, the Spark driver reads the file as a DataFrame that "
            "is split into partitions. YARN starts executors on the worker machines, and each executor processes some "
            "partitions. Aggregations (counts, means, quantiles, distinct counts) are computed as partial results on "
            "each partition and then combined. The MLlib algorithms are iterative: in every iteration each executor "
            "computes gradients or cluster sums for its partitions and the driver combines them [2], [7].")
    )


def arch():
    return (
        H2("3.1 Overall architecture")
        + P("Figure 2 shows the big picture. The web tier and the processing tier are separated: the web tier is small "
            "and always available, while the Spark cluster is large and can be resized or switched off when it is "
            "not needed. Spark is the processing engine inside the Dataproc cluster.")
        + FIG("architecture.png", "Software architecture of the service on Google Cloud Platform", 6.2)
        + TABLE(["Component", "Cloud service", "Responsibility"], [
            ["Web front-end", "Cloud Run (Docker container: Flask + gunicorn)", "Login, upload, dataset inspection, job form, monitoring, history, results, downloads"],
            ["Object storage", "Cloud Storage bucket", "datasets/, results/<job>/ (all outputs), jobs/analyze.py"],
            ["Metadata store", "Firestore (NoSQL document database)", "Collections datasets and jobs"],
            ["Processing", "Dataproc cluster (Spark 3.5 on YARN)", "Runs spark_jobs/analyze.py on the workers"],
            ["Job control", "Dataproc Jobs API", "Submit the PySpark job, read its state and times"],
        ], [1900, 3100, 4000], "Functional components and the cloud services that host them")
        + H2("3.2 Cloud platform and configuration")
        + TABLE(["Setting", "Value"], [
            ["Platform / region", "Google Cloud Platform, us-central1"],
            ["Dataproc image", "2.2-debian12 (Apache Spark 3.5, Python 3.11, YARN)"],
            ["Cluster", "1 master + N workers, n2-standard-2 (2 vCPU, 8 GB RAM), 50 GB disk; N = 2 for daily use, 8 for the experiment"],
            ["Idle deletion", "--max-idle=30m (cluster is deleted when not used)"],
            ["Cloud Run", "1 GiB memory, gunicorn 2 workers × 4 threads, public URL with login"],
            ["Storage", "One regional bucket for datasets, outputs and job code"],
            ["NoSQL database", "Firestore in Native mode"],
            ["Permissions", "Cloud Run service account: Dataproc Editor, Storage Object Admin, Datastore User"],
        ], [2600, 6400], "Cloud platform configuration")
        + H2("3.3 Data flow, preparation and analytics tasks")
        + P("Figure 3 shows the flow inside the Spark job `analyze.py`. The dataset is read from Cloud Storage and "
            "cached in the memory of the executors so that later stages do not read it again. The data is profiled, "
            "the selected preparation operations are applied, the data is profiled again and the prepared data is "
            "written back to Cloud Storage as Parquet. For the ML tasks the numeric columns become features: missing "
            "values are filled (Imputer), the columns are joined into one vector (VectorAssembler) and scaled "
            "(StandardScaler). Supervised tasks use an 80/20 train/test split.")
        + FIG("pipeline.png", "Data flow of the Spark job", 6.2)
        + P("**Data preparation operations** (the user selects any of them):")
        + BUL(["**Fill missing values** – numeric columns with the column mean or median, text columns with 'unknown'.",
               "**Drop missing values** – remove rows that contain a null value.",
               "**Remove duplicates** – `dropDuplicates()` over all columns.",
               "**Filter records** – any Spark SQL condition written by the user, e.g. `age >= 18 AND income > 0`.",
               "**Rename columns** – pairs written as `old:new`."])
        + P("**Analytics and machine-learning tasks:**")
        + BUL(["**Linear Regression** (supervised) predicts a numeric target. Results: coefficients, R², RMSE, MAE and sample predictions.",
               "**Logistic Regression** (supervised) predicts a 0/1 label. Results: AUC, accuracy and the confusion matrix.",
               "**K-Means** (unsupervised) groups the records into k clusters. Results: silhouette score, cluster sizes and the average of every feature in each cluster.",
               "**FP-Growth** [8] finds items that appear together in an items column. Results: frequent itemsets and association rules with confidence and lift.",
               "**Correlation analysis** (feature analysis) computes the Pearson correlation matrix with Spark MLlib and ranks the features by their correlation with the target."])
        + P("If a task is not suitable for an uploaded dataset (for example, there is no 0/1 label or no items column), "
            "the task is skipped and the reason is written in its result, as the specification requires.")
        + H2("3.4 Detailed design: modules and classes")
        + TABLE(["Module / class", "Main functions", "Notes"], [
            ["app/main.py (Flask)", "login, index, upload, dataset, run, job, download", "HTTP routes; login_required decorator; template filters"],
            ["app/inspect_dataset.py", "quick_info", "Columns and preview from the first 64 KB of the file"],
            ["app/storage.py: Storage", "upload, read_bytes, read_json, size, uri", "Cloud Storage in cloud mode, local folder in dev mode"],
            ["app/db.py: DB", "put, get, list", "Firestore in cloud mode, JSON file in dev mode"],
            ["app/jobs.py", "build_args, submit, refresh", "Dataproc JobControllerClient or local spark-submit; state mapping"],
            ["spark_jobs/analyze.py", "load, profile, prepare, task_* (5), write_json, main", "The distributed PySpark job"],
            ["benchmark/run_benchmark.py", "run_once, main", "1/2/4/8-worker experiment"],
        ], [2600, 3400, 3000], "Modules of the program")
        + P("`Storage` and `DB` follow the adapter pattern: the rest of the program calls the same methods and does not "
            "know whether the data is in the cloud or on the local disk. Figure 4 shows the interaction of the "
            "components for one job.")
        + FIG("sequence.png", "Sequence diagram: upload, configure and run a job", 6.2)
        + H2("3.5 Data model (NoSQL)")
        + P("Firestore is a document database. We use two collections (Figure 5). A dataset document describes one "
            "uploaded file, including its columns and preview. A job document describes one run: its options, status, "
            "times and error. One dataset can have many jobs. Large data (datasets and outputs) is not kept in "
            "Firestore, which limits a document to 1 MB, but in Cloud Storage; the documents keep only the paths.")
        + FIG("datamodel.png", "NoSQL data model in Firestore and layout of the Cloud Storage bucket", 6.2)
        + H2("3.6 User interface design")
        + P("The interface is a server-rendered web application with four screens: **Login**, **Home** (upload, "
            "datasets, job history), **Dataset** (basic information, preview and the job form) and **Job** (status, "
            "times, data measures, preparation summary and one card per task). The home page follows the order of the "
            "work (1. Upload, 2. Datasets, 3. Job history). The job form has two columns, data preparation and "
            "analytics, and column parameters are drop-down lists filled with the columns of the uploaded file, so the "
            "user cannot type a wrong name. Status badges use colours (purple = queued, orange = running, green = "
            "completed, red = failed). While a job is queued or running, the job page refreshes every 5 seconds. "
            "We used server-side Jinja2 templates instead of a JavaScript framework to keep the container small and "
            "the start-up of Cloud Run fast. The colour theme (purple #7C3AED, pink #EC4899, orange #FB923C) is used "
            "in the application and in the figures of this report.")
        + H2("3.7 Real-world constraints of the cloud platform")
        + BUL(["Cloud Run limits an HTTP/1 request to 32 MB, so larger files should be uploaded directly to Cloud Storage with signed URLs (future work).",
               "A standard Dataproc cluster needs at least 2 primary workers, so the 1-worker configuration is made by limiting Spark to one executor (Section 5.1).",
               "New projects have a vCPU quota (often 24 per region). 1 master + 8 n2-standard-2 workers use 18 vCPUs, which fits this quota.",
               "Creating a cluster takes about 90 seconds and every job has a start-up cost of several seconds (YARN containers, Python workers).",
               "Cloud Run instances are stateless and can stop at any time, so no state is kept in the container.",
               "Firestore documents are limited to 1 MB, which is why results are stored as files in Cloud Storage."])
    )


def code_block(path, start, end, title):
    return CODE(code_of(path, start, end), title)


INSPECT = os.path.join(ROOT, "app", "inspect_dataset.py")


def dataproc_shot():
    fig_no[0] += 1
    return (P("`gcloud run deploy --source .` builds the Docker image with Cloud Build from the `Dockerfile` and "
              f"deploys it. Figure {fig_no[0]} shows the Spark job on the Dataproc console.")
            + P("[[Insert screenshot: Dataproc → Jobs page showing the job running / succeeded on the cluster]]", jc="center")
            + CAP(f"Figure {fig_no[0]}: Spark job running on Google Cloud Dataproc"))


def impl():
    return (
        H2("4.1 Technologies")
        + TABLE(["Layer", "Technology"], [
            ["Language", "Python 3.11"], ["Distributed processing", "Apache Spark 3.5 (PySpark, Spark SQL, MLlib)"],
            ["Web", "Flask 3, Jinja2 templates, gunicorn"],
            ["Cloud SDKs", "google-cloud-storage, google-cloud-firestore, google-cloud-dataproc"],
            ["Packaging / deployment", "Docker, gcloud CLI, Cloud Build"],
            ["Test data", "NumPy / pandas generator (data/generate_dataset.py)"],
        ], [3000, 6000], "Technologies used")
        + H2("4.2 Dataset upload and validation")
        + P("The upload route accepts only .csv, .json and .parquet files, stores the file in Cloud Storage under "
            "`datasets/<id>/<file>` and reads only the first 64 KB back to show the columns and a preview "
            "immediately, even for very large files. The full statistics are computed later by Spark.")
        + code_block(INSPECT, "def quick_info", None, "Listing 1: Basic information after upload (app/inspect_dataset.py)")
        + H2("4.3 Data measures with Spark")
        + P("`profile()` computes the measures in a few distributed passes. Missing and distinct values of all "
            "columns are computed in **one** aggregation; distinct counts use `approx_count_distinct` and medians use "
            "`approxQuantile` with 1 % error, which avoid expensive exact sorts on a cluster.")
        + code_block(JOB, "def profile", "# ---", "Listing 2: Data measures computed by Spark (spark_jobs/analyze.py)")
        + H2("4.4 Data preparation operations")
        + code_block(JOB, "def prepare", "# ---", "Listing 3: Data preparation operations")
        + H2("4.5 Analytics and machine-learning tasks")
        + P("Each task is a function that receives the prepared DataFrame and returns a dictionary of results. The "
            "main function runs the selected tasks one by one, measures the time of each, and writes each result to "
            "`task_<name>.json` in the output folder. Listing 4 shows the K-Means task as an example.")
        + code_block(JOB, "def task_kmeans", "def task_fpgrowth", "Listing 4: K-Means task with cluster profiles")
        + H2("4.6 Job submission and monitoring")
        + P("The options of the web form are turned into command-line arguments of `analyze.py`, and the job is "
            "submitted to the Dataproc cluster. The state reported by Dataproc is mapped to the four states shown to "
            "the user, and the start time is taken from the job's status history.")
        + code_block(JOBS, "def submit", "STATE_MAP", "Listing 5: Submitting the PySpark job (app/jobs.py)")
        + code_block(JOBS, "STATE_MAP", None, "Listing 6: Reading the job state from Dataproc (app/jobs.py)")
        + H2("4.7 Implementation of the data model")
        + P("In cloud mode `DB.put` calls `firestore.Client().collection(c).document(id).set(data, merge=True)`, so a "
            "job document is created when the job is submitted and later updated with the status and times. A job "
            "document from a test run (local mode; in the cloud `cluster` holds the Dataproc cluster name):")
        + CODE(JOB_DOC, "Listing 7: A job document")
        + H2("4.8 Mapping between the program and the cloud platform")
        + TABLE(["Program part", "Runs on / stored in"], [
            ["app/ (Flask) in Docker image", "Cloud Run service cloud-spark-analytics"],
            ["spark_jobs/analyze.py", "gs://<bucket>/jobs/analyze.py, executed by Dataproc"],
            ["Uploaded datasets", "gs://<bucket>/datasets/<id>/<file>"],
            ["Job outputs", "gs://<bucket>/results/<job>/ summary.json, data_summary.json, task_*.json, prepared_data.parquet"],
            ["datasets, jobs metadata", "Firestore (Native mode) collections"],
            ["Settings", "Cloud Run environment variables (MODE, GCS_BUCKET, DATAPROC_CLUSTER, APP_USER, APP_PASS …)"],
        ], [3300, 5700], "Mapping of the program to Google Cloud")
        + H2("4.9 Deployment")
        + P("Deployment is automated by `deploy/deploy_gcp.sh`. The main commands are:")
        + CODE("""gcloud services enable dataproc.googleapis.com storage.googleapis.com \\
    firestore.googleapis.com run.googleapis.com cloudbuild.googleapis.com
gcloud storage buckets create gs://$BUCKET --location=$REGION
gcloud storage cp spark_jobs/analyze.py gs://$BUCKET/jobs/analyze.py
gcloud firestore databases create --location=$REGION
gcloud dataproc clusters create spark-cluster --region=$REGION --num-workers=$WORKERS \\
    --master-machine-type=n2-standard-2 --worker-machine-type=n2-standard-2 \\
    --image-version=2.2-debian12 --max-idle=30m
gcloud run deploy cloud-spark-analytics --source . --region=$REGION \\
    --allow-unauthenticated --set-env-vars=MODE=cloud,GCS_BUCKET=$BUCKET,...""",
               "Listing 8: Deployment commands (deploy/deploy_gcp.sh)")
        + dataproc_shot()
        + H2("4.10 Testing")
        + TABLE(["Test", "Steps", "Result"], [
            ["Login", "Wrong password; open a page without login", "Message 'Invalid username or password'; redirected to the login page"],
            ["Upload validation", "Upload a .txt file", "Rejected: 'Unsupported type .txt. Allowed: csv, json, parquet'"],
            ["CSV / JSON / Parquet", "Run a job on the same data in the three formats", "All completed with the same rows and columns"],
            ["Preparation", "Fill missing + remove duplicates + filter age >= 18 on 20,100 rows", "100 duplicates removed; 0 missing values after; 20,000 rows"],
            ["All tasks", "Run the five tasks from the web form", "COMPLETED; five result cards and five task files"],
            ["Failing job", "Filter with a wrong column name (agee > 3)", "Status FAILED with the Spark AnalysisException shown"],
            ["Known patterns", "Generated data contains bread→milk and coffee→sugar", "FP-Growth found both rules (Section 5.4)"],
            ["Performance", "Same job with 1, 2, 4, 8 workers, 3 runs each", "Section 5"],
        ], [1900, 3500, 3600], "Test cases and results")
    )


def exp_intro():
    if LOCAL:
        env = ("**Configuration used for the measurements in this version of the report:** Spark 3.5.3 in local "
               "cluster mode (`--master local[n]`) on a virtual machine with 4 vCPUs (Intel Xeon 2.3 GHz) and 15 GB "
               "RAM, where one worker = one executor core. [[Replace with the Dataproc measurements: run "
               "benchmark/run_benchmark.py --mode dataproc on the 8-worker cluster and rebuild the report.]]")
    else:
        env = (f"**Configuration:** Dataproc cluster with 1 master and 8 n2-standard-2 workers. For n = 1, 2, 4, 8 the "
               f"job was run with `spark.executor.instances = n`, one executor of {META['executor_cores']} cores per "
               "worker machine and dynamic allocation disabled. This is the equivalent worker configuration allowed "
               "by the specification, since a standard Dataproc cluster cannot have fewer than 2 workers.")
    return (
        H2("5.1 Dataset and experimental setup")
        + TABLE(["Property", "Value"], [
            ["Source", "Synthetic retail-customer dataset generated by data/generate_dataset.py (seed 42, reproducible)"],
            ["Size", f"{fmt(db_['rows'])} rows, {db_['columns']} columns, {MB:.1f} MB (CSV)"],
            ["Columns", "customer_id, age, income, visits, tenure_months, city, monthly_spend, churn (0/1), basket (items)"],
            ["Data quality", f"~1 % missing values in income and visits; {fmt(db_['duplicates'])} duplicate records (0.5 %)"],
            ["Why this dataset", "It has a numeric target, a 0/1 label and a basket column, so all tasks apply; known relations were planted so that the results can be checked"],
        ], [2200, 6800], "Dataset used in the experiments")
        + P("Every configuration ran the **same job with the same parameters**: preparation (fill missing values, "
            "remove duplicates) and all five tasks. Each configuration was run "
            f"**{META['repeats']} times** and the average is reported. The time is measured inside the Spark job, "
            "from reading the data to the end of the last task, and every stage is timed separately, so the speedup "
            "can also be computed for each task. " + env)
        + H2("5.2 Results")
    )


def exp_rows():
    return [[f"{n} Machine" + ("s" if n > 1 else ""), f"{T(n):.2f}", f"{SP(n):.2f}", f"{EF(n):.2f}"] for n in (1, 2, 4, 8)]


def exp_after():
    stage_tab = tab_no[0] + 2          # runs table comes first, then the stage table
    stage_keys = ["profile", "preparation", "regression", "classification", "kmeans", "fpgrowth", "correlation"]
    stage_rows = [[TASK_NAMES[k]] + [f"{T(n, k):.1f} s / {SP(n, k):.2f}×" for n in (1, 2, 4, 8)] for k in stage_keys]
    runs_rows = [[str(n)] + [f"{x['total']:.2f}" for x in B[n]["runs"]] + [f"{T(n):.2f}"] for n in (1, 2, 4, 8)]
    km_fast = SP(4, "kmeans")
    worst = min(stage_keys, key=lambda k: SP(4, k))
    if LOCAL:
        reason8 = ("Moving from 4 to 8 workers brings no gain here because the host has only 4 physical cores: the "
                   "extra executors compete for the same CPUs and memory bandwidth while scheduling costs grow. On a "
                   "real cluster every added worker brings its own CPUs, but the serial part still limits the gain.")
    else:
        reason8 = ("With 8 workers each executor receives a smaller part of the data, so the fixed costs (task "
                   "scheduling, shuffles over the network, driver-side work between iterations) become a larger "
                   "share of the time.")
    return (
        TABLE(["Workers", "Run 1 (s)", "Run 2 (s)", "Run 3 (s)", "Average (s)"], runs_rows,
              [1500, 1800, 1800, 1800, 2100], "Execution time of every run")
        + TABLE(["Stage / task", "1 worker", "2 workers", "4 workers", "8 workers"], stage_rows,
                [1800, 1800, 1800, 1800, 1800], "Average time and speedup of each stage and task")
        + FIG("speedup.png", "Execution time, speedup and efficiency against the number of workers", 6.2)
        + H2("5.3 Discussion of performance and scalability")
        + P(f"**Performance.** The average time of the whole job drops from {T(1):.1f} s with 1 worker to "
            f"{T(2):.1f} s with 2 workers (speedup {SP(2):.2f}) and {T(4):.1f} s with 4 workers (speedup {SP(4):.2f}); "
            f"with 8 workers it is {T(8):.1f} s (speedup {SP(8):.2f}). Efficiency falls from 1.00 to {EF(2):.2f}, "
            f"{EF(4):.2f} and {EF(8):.2f}. Table {stage_tab} shows that the iterative ML tasks scale best (K-Means reaches "
            f"{km_fast:.2f}× with 4 workers), while {TASK_NAMES[worst]} scales least ({SP(4, worst):.2f}×) because it is "
            "dominated by reading and parsing the CSV file, shuffles and collecting results to the driver.")
        + P(f"**Scalability.** Scaling is effective up to {best_n} workers but clearly sub-linear. By Amdahl's law [9] "
            "the serial part of the job limits the speedup: schema inference over the CSV, driver-side work between "
            "ML iterations, model fitting steps on the driver and collecting results are not parallel. From the "
            f"2-worker result the serial fraction is about f ≈ {f_serial:.2f}, which limits the speedup to about "
            f"{1 / f_serial if f_serial > 0 else float('inf'):.1f} even with unlimited workers. " + reason8)
        + P("**Cluster overhead.** Adding workers also adds overhead: more tasks to schedule, more shuffle data for "
            "duplicate removal, distinct counts, group-by and FP-Growth, more network traffic, and more partial "
            "results that the driver must combine in every iteration. When the data per worker becomes small, this "
            "fixed cost dominates and efficiency drops. On Dataproc there is extra overhead outside the job: cluster "
            "creation (about 90 s) and YARN container start-up for every job. For a dataset of this size, 2–4 workers "
            "give the best balance between time and cost; larger datasets are needed to use 8 workers efficiently.")
        + H2("5.4 Results of the analytics tasks")
        + P(f"The following results were produced by the job on the full dataset of {fmt(db_['rows'])} rows (after "
            f"preparation {fmt(prep_['rows_after'])} rows).")
        + TABLE(["Task", "Key results"], [
            ["Linear Regression → monthly_spend", f"R² = {lr['r2']}, RMSE = {lr['rmse']}, MAE = {lr['mae']}; strongest features: income ({lr['coefficients'].get('income')}) and visits ({lr['coefficients'].get('visits')}) (standardized coefficients)"],
            ["Logistic Regression → churn", f"AUC = {lg['auc']}, accuracy = {lg['accuracy']}. The label is imbalanced (about 8 % churn), so accuracy alone is misleading; AUC is the better measure"],
            ["K-Means (k = 4)", f"Silhouette = {km['silhouette']}; cluster sizes " + ", ".join(f"{k}: {fmt(v)}" for k, v in km['cluster_sizes'].items())],
            ["FP-Growth", "; ".join(f"{', '.join(r['if'])} → {', '.join(r['then'])} (conf. {r['confidence']}, lift {r['lift']})" for r in fp['rules'][:2])],
            ["Correlation with monthly_spend", "; ".join(f"{c['feature']} {c['correlation']}" for c in co['correlation_with_target'][:4])],
        ], [2600, 6400], "Outputs of the analytics tasks on the full dataset")
        + P("The regression, the association rules and the correlation analysis found exactly the relations that "
            "were planted in the generated data (spend depends mainly on income and visits; bread → milk; "
            "coffee → sugar), which confirms that the pipeline computes correct results.")
    )


def support():
    return (
        H2("6.1 Links")
        + BUL(["Program on the cloud: [[https://cloud-spark-analytics-XXXXXXXX.us-central1.run.app]]",
               "Login: username **admin**, password [[<the APP_PASS set at deployment>]]",
               "GitHub repository: https://github.com/Heboo18/cloud-spark-data-service-project",
               "Video demonstration: [[https://youtu.be/<video-id>]]"])
        + H2("6.2 How to use the program")
        + BUL(["Open the program link and sign in with the username and password above.",
               "In **1. Upload a dataset** click **Choose File**, select a CSV, JSON (one record per line) or Parquet file and click **Upload**. A test file is in the repository: `data/sample_customers.csv`.",
               "The **Dataset** page opens with the format, size, columns and a preview of the first records.",
               "Under **Data preparation** tick the operations you need (for filter, write a condition such as `age >= 18`; for rename, write `old:new`).",
               "Under **Analytics & machine learning** tick the tasks and choose the target, label and items columns from the lists, then press **Submit Spark job**.",
               "The job page shows QUEUED, then RUNNING, and refreshes itself. When the status is COMPLETED, the data measures, the preparation summary and one card per task are shown.",
               "Use the **Download** buttons to get all results or the file of one task. If the job FAILED, the error message is shown.",
               "Go back to the home page to see the **Job history**; any previous job can be opened again."])
        + FIG("ui_login.png", "Login page", 4.0)
        + FIG("ui_home.png", "Home page: upload, datasets and job history", 5.8)
        + FIG("ui_dataset.png", "Dataset page: basic information, preview and job form", 5.0)
        + FIG("ui_running.png", "Job page while the Spark job is running", 5.4)
        + FIG("ui_job.png", "Results of a completed job", 3.6)
        + FIG("ui_failed.png", "A failed job with its error message", 5.4)
        + H2("6.3 Running it yourself")
        + P("Locally (needs Python 3.10+ and Java 17 or 21):")
        + CODE("""pip install -r requirements-dev.txt
APP_PASS=test123 SPARK_MASTER='local[4]' python -m app.main     # http://localhost:8080""")
        + P("On Google Cloud: `export GCP_PROJECT=<id> APP_PASS=<password>` and run `./deploy/deploy_gcp.sh`; the "
            "script prints the public URL. The README file in the repository gives all details.")
    )


def concl():
    return (
        P("We built a cloud-based parallel data processing service. Users upload a dataset, inspect it, choose data "
          "preparation and analytics operations, and the work is executed by Apache Spark on a managed cluster. "
          "The service computes data measures before and after preparation, saves the prepared data, runs "
          "supervised, unsupervised and association-rule tasks, and keeps every output in cloud storage and every "
          "job in a NoSQL database. Separating the light web tier (Cloud Run) from the heavy processing tier "
          "(Dataproc) keeps the system cheap when idle and able to grow when the data grows.")
        + P(f"The experiments show that Spark reduces the processing time when workers are added, but the gain is "
            f"less than linear because of serial parts of the job and coordination costs. The best result was a "
            f"speedup of {SP(best_n):.2f} with {best_n} workers.")
        + P("**Issues to resolve and recommendations:**")
        + BUL(["Upload large files directly from the browser to Cloud Storage with signed URLs to avoid the Cloud Run request limit.",
               "Replace the single account with Firebase Authentication so that each user sees only their own datasets and jobs.",
               "Support text and PDF files by converting them to a table of words before analysis (optional in the specification).",
               "Use Dataproc Serverless or autoscaling so that the cluster size follows the load automatically.",
               "Convert uploaded CSV files to Parquet once; columnar files are read much faster in later jobs.",
               "Use larger datasets (tens of GB) so that start-up overhead is a smaller part of the time and the speedup is closer to linear.",
               "Handle the imbalanced churn label with class weights to improve the classifier for the minority class."])
    )


refs = [
    'M. Zaharia et al., "Resilient Distributed Datasets: A Fault-Tolerant Abstraction for In-Memory Cluster Computing," in Proc. 9th USENIX NSDI, 2012, pp. 15–28.',
    'Apache Software Foundation, "Spark 3.5 Documentation: RDD, SQL and MLlib Guides." [Online]. Available: https://spark.apache.org/docs/3.5.3/',
    'Google Cloud, "Dataproc documentation." [Online]. Available: https://cloud.google.com/dataproc/docs',
    'Google Cloud, "Cloud Run documentation." [Online]. Available: https://cloud.google.com/run/docs',
    'Google Cloud, "Cloud Storage documentation." [Online]. Available: https://cloud.google.com/storage/docs',
    'Google Cloud, "Firestore documentation." [Online]. Available: https://cloud.google.com/firestore/docs',
    'X. Meng et al., "MLlib: Machine Learning in Apache Spark," Journal of Machine Learning Research, vol. 17, no. 34, pp. 1–7, 2016.',
    'J. Han, J. Pei and Y. Yin, "Mining Frequent Patterns without Candidate Generation," in Proc. ACM SIGMOD, 2000, pp. 1–12.',
    'G. M. Amdahl, "Validity of the single processor approach to achieving large scale computing capabilities," in Proc. AFIPS Spring Joint Computer Conference, 1967, pp. 483–485.',
    'Pallets Projects, "Flask documentation (3.0.x)." [Online]. Available: https://flask.palletsprojects.com/',
]


def refs_xml():
    return "".join(P(f"[{i}] {r}", jc="left") for i, r in enumerate(refs, 1))


# ------------------------------------------------------------------ cover: student names
_TNR = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
_old_names = ('<w:r><w:rPr>' + _TNR + '</w:rPr><w:t xml:space="preserve">Student1 name (ID),        '
              'Student2 name (ID),        Student3 name (ID)</w:t></w:r>')
_new_names = ('<w:r><w:rPr>' + _TNR + '<w:b/></w:rPr><w:t xml:space="preserve">Heba Abu Al-Laban (220203135)</w:t></w:r>'
              '<w:r><w:rPr>' + _TNR + '</w:rPr><w:t xml:space="preserve">,        </w:t></w:r>'
              '<w:r><w:rPr>' + _TNR + '<w:highlight w:val="yellow"/></w:rPr><w:t xml:space="preserve">Student2 name (ID)</w:t></w:r>'
              '<w:r><w:rPr>' + _TNR + '</w:rPr><w:t xml:space="preserve">,        </w:t></w:r>'
              '<w:r><w:rPr>' + _TNR + '<w:highlight w:val="yellow"/></w:rPr><w:t xml:space="preserve">Student3 name (ID)</w:t></w:r>')
assert _old_names in s
s = s.replace(_old_names, _new_names, 1)

# ------------------------------------------------------------------ splice into template
body_start = s.index("<w:body>") + len("<w:body>")
body = s[body_start:]
blocks = list(re.finditer(r"<w:p[ >].*?</w:p>|<w:tbl>.*?</w:tbl>", body, re.S))


def text(x):
    return "".join(re.findall(r"<w:t[^>]*>([^<]*)", x))


# map heading index -> replacement content; instruction paragraphs are removed
heads = [i for i, b in enumerate(blocks) if 'w:val="Heading1"' in b.group(0)]
content_by_title = {"Abstract": abstract, "Introduction": intro, "Cloud Program/Service Requirements": req,
                    "Architecture and Design": arch, "Implementation": impl, "User Support": support,
                    "Conclusion": concl, "References": refs_xml}   # functions, called in document order
pieces = [body[:blocks[0].start()]]
for hi, h in enumerate(heads):
    if hi == 0:
        pieces.append("".join(b.group(0) for b in blocks[:h]))
    hb = blocks[h].group(0)
    title = text(hb).strip()
    pieces.append(hb)
    end = heads[hi + 1] if hi + 1 < len(heads) else len(blocks)
    section = blocks[h + 1:end]
    if title == "Experiments and Evaluation":
        tbl = next(b.group(0) for b in section if b.group(0).startswith("<w:tbl>"))
        # fill the template's own table
        intro_xml = exp_intro()
        tab_no[0] += 1
        main_cap = tab_no[0]
        for r in exp_rows():
            label = r[0]
            tr_m = re.search(r"<w:tr [^>]*>(?:(?!</w:tr>).)*?" + re.escape(label) + r"</w:t>.*?</w:tr>", tbl, re.S)
            tr = tr_m.group(0)
            cells = re.findall(r"<w:tc>.*?</w:tc>", tr, re.S)
            new_tr = tr
            for c_xml, val in zip(cells[1:], r[1:]):
                new_c = re.sub(r"(<w:p [^>]*>)(.*?)(</w:p>)",
                               lambda m: m.group(1) + '<w:pPr><w:bidi w:val="0"/><w:jc w:val="center"/></w:pPr>'
                               + f"<w:r><w:t>{val}</w:t></w:r>" + m.group(3), c_xml, count=1, flags=re.S)
                new_tr = new_tr.replace(c_xml, new_c, 1)
            tbl = tbl.replace(tr, new_tr, 1)
        tbl = tbl.replace("<w:tblPr><w:tblW", '<w:tblPr><w:bidiVisual w:val="0"/><w:tblW', 1)
        tbl = re.sub(r"<w:pPr><w:jc ", '<w:pPr><w:bidi w:val="0"/><w:jc ', tbl)
        formula = [b.group(0) for b in section if "Speedup = T" in text(b.group(0)) or "Efficiency = Speedup" in text(b.group(0))]
        pieces.append(intro_xml + CAP(f"Table {main_cap}: Spark distributed processing – execution time, speedup and efficiency").replace('<w:pStyle w:val="NormalWeb"/>', '<w:pStyle w:val="NormalWeb"/><w:keepNext/>', 1)
                      + tbl + "".join(formula).replace('<w:color w:val="333333"/>', "") + exp_after())
    else:
        pieces.append(content_by_title[title]())
pieces.append(body[blocks[-1].end():])
s = s[:body_start] + "".join(pieces)
open(doc_path, "w", encoding="utf-8").write(s)
open(rels_path, "w", encoding="utf-8").write(rels)
ct_path = os.path.join(D, "[Content_Types].xml")
ct = open(ct_path, encoding="utf-8").read()
if 'Extension="png"' not in ct:
    ct = ct.replace("<Default Extension=\"xml\"", '<Default Extension="png" ContentType="image/png"/><Default Extension="xml"', 1)
open(ct_path, "w", encoding="utf-8").write(ct)
print("figures:", fig_no[0], "tables:", tab_no[0])
