"""Fills the course report template with the project content.
usage: python build_report.py <unpacked_template_dir> <img_dir> <benchmark.json> <sample_result.json>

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
B = {r["n"]: r for r in bench}
_rd = os.path.dirname(os.path.abspath(BENCH))
for n, r in B.items():
    runs_ = [json.load(open(os.path.join(_rd, f))) for f in os.listdir(_rd) if f.startswith(f"result_n{n}_r")]
    r["stages"] = {k: sum(x["timings_sec"][k] for x in runs_) / len(runs_) for k in runs_[0]["timings_sec"]}
TXT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "experiment_text.json")))
EXP_ENV, EXP_DISCUSSION_1, EXP_DISCUSSION_2, EXP_DISCUSSION_3 = TXT["env"], TXT["d1"], TXT["d2"], TXT["d3"]
t1 = B[1]["mean"]
st = sample["statistics"]; ml = sample["ml"]
lr, km, lg, fp = ml["linear_regression"], ml["kmeans"], ml["logistic_regression"], ml["fp_growth"]
best = max(bench, key=lambda r: r["speedup"])

# ------------------------------------------------------------------ content
abstract = (
    P("This report presents **Cloud Spark Analytics**, a cloud-based parallel data processing service built for the "
      "Cloud and Distributed Systems course. A user signs in to a web application, uploads a dataset (CSV, JSON, Parquet "
      "or text), and starts an analysis job with one click. The job is executed in parallel by Apache Spark on a "
      "Google Cloud Dataproc cluster. It computes descriptive statistics for every column and runs four Spark MLlib "
      "tasks: linear regression, K-Means clustering, logistic regression and FP-Growth association-rule mining. The "
      "results are shown as a dashboard and can be downloaded as JSON.")
    + P("The system uses Google Cloud Platform services: Cloud Run hosts the Flask web application, Cloud Storage holds "
        "the uploaded datasets and the results, Firestore (a NoSQL document database) stores dataset and job metadata, "
        "and Dataproc provides the managed Spark cluster. We measured the job on a 2-million-row dataset (123 MB) with "
        f"1, 2, 4 and 8 machines. The best speedup was **{best['speedup']:.2f}** with {best['n']} machines. The report "
        "discusses the scalability we observed and the overhead of the cluster.")
)

intro = (
    P("Organizations collect more data than a single computer can process in a reasonable time. Cloud computing gives "
      "on-demand access to clusters of machines, and frameworks such as Apache Spark split a job into tasks that run in "
      "parallel on these machines [1], [2]. The goal of this project is to build a **cloud-based parallel data "
      "processing service** that hides this complexity: the user only uploads a file and reads the results.")
    + P("The service is delivered as Software-as-a-Service (SaaS) through a web browser and is built on "
        "Platform-as-a-Service (PaaS) components: Cloud Run, Cloud Storage, Firestore and Dataproc [3]–[6]. We followed "
        "a cloud-native development approach. The application is stateless and packaged as a Docker container. All "
        "state is kept in managed storage services. The heavy computation is moved to an elastic Spark cluster whose "
        "size can change between 1 and 8 worker machines. The same code also runs on one computer in a local mode, "
        "which made development and testing easier.")
    + P("The results of the service for each uploaded dataset are: (1) a profile of the data (number of rows and "
        "columns, data types, missing values, minimum, maximum, mean, standard deviation, quartiles and the most "
        "frequent categories); (2) a regression model; (3) a customer segmentation by K-Means; (4) a binary classifier; "
        "and (5) frequent itemsets and association rules. Section 5 reports the execution time, speedup and efficiency "
        "of the Spark job on clusters of different sizes.")
)

req = (
    H2("2.1 Program specification")
    + P("The service must allow a user to upload datasets to the cloud, process them in parallel with Apache Spark, apply "
        "machine-learning algorithms, store the results in the cloud, and measure the performance of the distributed "
        "processing with 1, 2, 4 and 8 machines.")
    + H2("2.2 Functional requirements (user stories)")
    + TABLE(["ID", "User story", "Acceptance criteria"], [
        ["US1", "As a user, I want to sign in so that only authorized people can use the service.", "Wrong credentials are rejected; all pages need a session."],
        ["US2", "As a user, I want to upload a dataset (CSV, JSON, Parquet, TXT) to the cloud.", "File is saved in Cloud Storage and listed with name, size and date."],
        ["US3", "As a user, I want to see all my datasets and past jobs.", "Datasets and jobs are read from Firestore and listed newest first."],
        ["US4", "As a user, I want to start a Spark analysis on a dataset with one click.", "A PySpark job is submitted to the Dataproc cluster; a job ID is returned."],
        ["US5", "As a user, I want to follow the job status.", "Status changes SUBMITTED → RUNNING → DONE / FAILED; page refreshes itself."],
        ["US6", "As a user, I want descriptive statistics of every column.", "Rows, columns, types, nulls, min, max, mean, std, quartiles, top values."],
        ["US7", "As a user, I want ML results (regression, clustering, classification, association rules).", "Model quality metrics (RMSE, R², silhouette, AUC, accuracy, confidence, lift) are shown."],
        ["US8", "As a user, I want to download the results.", "A JSON file with all results and stage timings is downloaded."],
        ["US9", "As the developer, I want to measure the job on 1, 2, 4 and 8 machines.", "Benchmark script records time, speedup and efficiency."],
    ], [700, 4300, 4000], "User stories of the service")
    + H2("2.3 Non-functional requirements")
    + BUL(["**Scalability:** processing time should decrease when worker machines are added.",
           "**Elasticity and cost:** the cluster can be resized and is deleted automatically after 30 minutes idle (`--max-idle`).",
           "**Availability:** the web front-end runs on Cloud Run, which restarts and scales containers automatically.",
           "**Security:** login is required, secrets are passed as environment variables, and services use IAM roles with only the needed permissions.",
           "**Portability:** the same code runs locally (`MODE=local`) and in the cloud (`MODE=cloud`)."])
    + H2("2.4 Use cases")
    + FIG("usecase.png", "Use-case diagram", 5.6)
    + H2("2.5 How the service works at different levels of abstraction")
    + P("**User level.** The user sees three steps on one page: upload a dataset, press **Run Spark analysis**, and open the "
        "job to read the results. No knowledge of Spark or the cloud is needed.")
    + P("**Service level.** The web application stores the file in a Cloud Storage bucket and its metadata in "
        "Firestore. When the user starts a job, the application calls the Dataproc Jobs API with the path of the file "
        "and the path where the results must be written. It then polls Dataproc until the job ends and reads the "
        "results JSON from Cloud Storage.")
    + P("**Distributed processing level.** On the cluster, the Spark driver on the master node reads the file as a "
        "DataFrame that is split into partitions. YARN starts executors on the worker machines and each executor "
        "processes some partitions. Aggregations (count, mean, standard deviation, quantiles) are computed as partial "
        "results on each partition and then combined. The MLlib algorithms are iterative: in every iteration each "
        "executor computes gradients or cluster sums for its partitions and the driver combines them [2], [7].")
)

arch = (
    H2("3.1 Overall architecture")
    + P("Figure 2 shows the big picture. The system has four cloud components and a Spark cluster. The web tier and the "
        "processing tier are separate: the web tier is small and always available, while the Spark cluster is large "
        "and can be resized or switched off when it is not needed.")
    + FIG("architecture.png", "Software architecture of the service on Google Cloud Platform", 6.2)
    + TABLE(["Component", "Cloud service", "Responsibility"], [
        ["Web front-end", "Cloud Run (container, Flask + gunicorn)", "Login, upload, list datasets/jobs, submit jobs, show results"],
        ["Object storage", "Cloud Storage bucket", "Datasets (datasets/), results (results/), job code (jobs/analyze.py)"],
        ["Metadata store", "Firestore (NoSQL, document DB)", "Collections datasets and jobs"],
        ["Processing", "Dataproc (Spark 3.5 on YARN)", "Runs analyze.py on 1–8 worker machines"],
        ["Job control", "Dataproc Jobs API", "Submit PySpark job, read job state"],
    ], [1900, 3000, 4100], "Functional components and the cloud services that host them")
    + H2("3.2 Processing flow and ML algorithms")
    + P("Figure 3 shows the flow of the Spark job `analyze.py`. The dataset is read and cached in the memory of the "
        "executors, so that the later stages do not read Cloud Storage again. Descriptive statistics are computed in a "
        "few distributed passes. For the ML stages, the numeric columns become features: missing values are filled "
        "with the column mean (Imputer), the columns are joined into one vector (VectorAssembler) and scaled to unit "
        "variance (StandardScaler). The data is split 80/20 into training and test sets.")
    + FIG("pipeline.png", "Processing flow of the Spark job", 6.2)
    + BUL(["**Linear Regression** predicts a numeric target (default `monthly_spend`). Quality: RMSE and R² on the test set.",
           "**K-Means (k = 4)** groups the records into segments. Quality: silhouette score; we also report cluster sizes and centres.",
           "**Logistic Regression** predicts a binary label (default `churn`). Quality: area under the ROC curve (AUC) and accuracy.",
           "**FP-Growth** [8] finds items that are often bought together in the `basket` column (min. support 5 %, min. confidence 30 %) and produces rules with confidence and lift."])
    + P("Tasks whose column does not exist in the uploaded dataset are skipped, so the service still produces the "
        "statistics for any table.")
    + H2("3.3 Detailed design: classes and modules")
    + TABLE(["Module / class", "Main functions", "Notes"], [
        ["app/main.py (Flask app)", "login, index, upload, run, job, download, healthz", "HTTP routes; login_required decorator"],
        ["app/storage.py: Storage", "upload, read_json, size, uri", "Cloud Storage in cloud mode, local folder in dev mode"],
        ["app/db.py: DB", "put, get, list", "Firestore in cloud mode, JSON file in dev mode"],
        ["app/jobs.py", "submit, refresh", "Dataproc JobControllerClient or local spark-submit"],
        ["app/config.py", "—", "All settings from environment variables"],
        ["spark_jobs/analyze.py", "load, descriptive_stats, ml_tasks, write_json, main", "The distributed PySpark job"],
        ["benchmark/run_benchmark.py", "run_local, run_dataproc, main", "Timing for 1, 2, 4, 8 machines"],
    ], [2600, 3600, 2800], "Modules of the program")
    + P("The `Storage` and `DB` classes follow the adapter pattern: the rest of the program calls the same methods and "
        "does not know whether the data is in the cloud or on the local disk. Figure 4 shows the interaction between "
        "the components for one job.")
    + FIG("sequence.png", "Sequence diagram: upload and analyze a dataset", 6.2)
    + H2("3.4 Data model (NoSQL)")
    + P("Firestore is a document database. We use two collections (Figure 5). A dataset document describes one uploaded "
        "file. A job document describes one run of the Spark job; it references its dataset (one dataset can have many "
        "jobs). The large data itself (datasets and results) is not stored in Firestore, which has a 1 MB document "
        "limit, but in Cloud Storage; the documents only keep the paths.")
    + FIG("datamodel.png", "NoSQL data model in Firestore and layout of the Cloud Storage bucket", 6.0)
    + H2("3.5 User interface design")
    + P("The interface is a small server-rendered web application with three screens: **Login**, **Home** and **Job "
        "result**. The home page follows the order of the work (1. Upload, 2. Datasets, 3. Jobs) so that a new user "
        "knows what to do. Each job has a coloured status badge (yellow = running, green = done, red = failed). The "
        "result page refreshes every 5 seconds while the job is running, and then shows key numbers at the top "
        "(rows, columns, parallelism, total time) followed by one card per analysis. We chose server-side HTML "
        "templates (Jinja2) instead of a JavaScript framework to keep the container small and the start-up time of "
        "Cloud Run short.")
    + H2("3.6 Real-world constraints of the cloud platform")
    + BUL(["Cloud Run limits a request to 32 MB when HTTP/1 is used, so very large uploads should go directly to Cloud Storage with signed URLs (future work); the app limit is set to 1 GB for local use.",
           "Cloud Run instances are stateless and may be stopped at any time; therefore no state is kept in the container.",
           "Dataproc clusters are billed per second while they run, and new projects have a CPU quota (e.g. 24 vCPUs per region in a free-trial project), which limits the largest cluster to about 5 n2-standard-4 machines unless a quota increase is requested.",
           "Creating a cluster takes about 90 seconds and every job has a start-up cost of several seconds (YARN containers, Python workers). This overhead is visible in small datasets.",
           "Firestore documents are limited to 1 MB, which is why results are stored as files in Cloud Storage."])
)

def code_block(path, start, end, title):
    return CODE(code_of(path, start, end), title)

impl = (
    H2("4.1 Technologies")
    + TABLE(["Layer", "Technology"], [
        ["Language", "Python 3.11"], ["Distributed processing", "Apache Spark 3.5 (PySpark, Spark SQL, MLlib)"],
        ["Web", "Flask 3, Jinja2 templates, gunicorn"],
        ["Cloud SDKs", "google-cloud-storage, google-cloud-firestore, google-cloud-dataproc"],
        ["Packaging / deployment", "Docker, gcloud CLI, Cloud Build"],
        ["Test data", "NumPy / pandas generator (data/generate_dataset.py)"],
    ], [3000, 6000], "Technologies used")
    + H2("4.2 Spark job")
    + P("The job reads the file according to its extension and caches it. The descriptive statistics are computed with "
        "Spark SQL aggregate functions; null counts for all columns are computed in a single pass, and quartiles use "
        "`approxQuantile` with 1 % relative error, which is much cheaper than an exact sort on a cluster.")
    + code_block(JOB, "def descriptive_stats", "def ml_tasks", "Listing 1: Distributed descriptive statistics (spark_jobs/analyze.py)")
    + P("The ML part builds a feature pipeline once and re-uses the cached feature DataFrame for all models. The "
        "following listing shows the K-Means and FP-Growth stages.")
    + CODE("""    km = KMeans(k=4, seed=1, featuresCol="features").fit(data)
    pk = km.transform(data)
    out["kmeans"] = {"k": 4, "silhouette": ClusteringEvaluator().evaluate(pk), ...}

    items = df.select(F.array_distinct(F.split(F.col(basket), " ")).alias("items"))
    fp = FPGrowth(itemsCol="items", minSupport=0.05, minConfidence=0.3).fit(items)
    rules = fp.associationRules.orderBy(F.desc("confidence")).limit(10).collect()""",
           "Listing 2: K-Means and FP-Growth with Spark MLlib (shortened)")
    + H2("4.3 Web application and job submission")
    + P("The upload route saves the file in Cloud Storage under `datasets/<id>/<file>` and creates a document in the "
        "`datasets` collection. The run route creates a job document and submits the job to Dataproc:")
    + code_block(JOBS, "def submit", "def refresh", "Listing 3: Submitting the PySpark job to Dataproc (app/jobs.py)")
    + H2("4.4 Implementation of the data model")
    + P("In cloud mode `DB.put` calls `firestore.Client().collection(c).document(id).set(data, merge=True)`, so a job "
        "document is created when the job is submitted and later updated with the status and the finish time. "
        "Example of a stored job document (from a test run in local mode; in the cloud `cluster` holds the Dataproc cluster name):")
    + CODE("""jobs/job-fa56eaea7d = {
  "dataset_id": "9395f5a181", "dataset_name": "sample_customers.csv",
  "status": "DONE", "cluster": "local[4]",
  "submitted_at": "2026-12-04T19:47:35+00:00", "finished_at": "2026-12-04T19:47:53+00:00",
  "result_key": "results/job-fa56eaea7d.json", "error": "" }""", "Listing 4: A job document in Firestore")
    + H2("4.5 Mapping between the program and the cloud platform")
    + TABLE(["Program part", "Runs on / stored in"], [
        ["app/ (Flask) in Docker image", "Cloud Run service cloud-spark-analytics"],
        ["spark_jobs/analyze.py", "gs://<bucket>/jobs/analyze.py, executed by Dataproc"],
        ["Uploaded datasets", "gs://<bucket>/datasets/"],
        ["Results JSON", "gs://<bucket>/results/"],
        ["datasets, jobs metadata", "Firestore (Native mode) collections"],
        ["Settings", "Cloud Run environment variables (MODE, GCS_BUCKET, DATAPROC_CLUSTER, APP_USER/APP_PASS …)"],
        ["Permissions", "Cloud Run service account with Dataproc Editor, Storage Object Admin, Datastore User"],
    ], [3600, 5400], "Mapping of the program to Google Cloud")
    + H2("4.6 Deployment")
    + P("Deployment is automated by `deploy/deploy_gcp.sh`. The main commands are:")
    + CODE("""gcloud services enable dataproc.googleapis.com storage.googleapis.com \\
    firestore.googleapis.com run.googleapis.com cloudbuild.googleapis.com
gcloud storage buckets create gs://$BUCKET --location=$REGION
gcloud storage cp spark_jobs/analyze.py gs://$BUCKET/jobs/analyze.py
gcloud firestore databases create --location=$REGION
gcloud dataproc clusters create spark-cluster --region=$REGION --num-workers=$WORKERS \\
    --master-machine-type=n2-standard-4 --worker-machine-type=n2-standard-4 \\
    --image-version=2.2-debian12 --max-idle=30m
gcloud run deploy cloud-spark-analytics --source . --region=$REGION \\
    --allow-unauthenticated --set-env-vars=MODE=cloud,GCS_BUCKET=$BUCKET,...""",
           "Listing 5: Deployment commands (deploy/deploy_gcp.sh)")
    + P("`gcloud run deploy --source .` builds the Docker image with Cloud Build from the `Dockerfile` and deploys it. "
        "Between experiments the cluster is resized with `gcloud dataproc clusters update spark-cluster "
        "--num-workers=N`.")
)

rows = [[f"{n} Machine" + ("s" if n > 1 else ""), f"{B[n]['mean']:.2f}", f"{B[n]['speedup']:.2f}", f"{B[n]['efficiency']:.2f}"] for n in (1, 2, 4, 8)]
stage_rows = []
for n in (1, 2, 4, 8):
    stage_rows.append([str(n)] + [f"{B[n]['stages'][k]:.1f}" for k in
                       ("descriptive_stats", "linear_regression", "kmeans", "logistic_regression", "fp_growth")])

exp_intro = (
    P("**Setup.** The dataset is a synthetic customer dataset generated by `data/generate_dataset.py` with "
      "**2,000,000 rows and 9 columns (123 MB CSV)**, with 1 % missing values in two columns. The complete job "
      "(statistics + 4 ML tasks) was run with 1, 2, 4 and 8 machines. Every configuration was run "
      f"{len(B[1]['times'])} times and the mean is reported. The time is the wall-clock time of `spark-submit`, so it "
      "includes the start-up of Spark. " + EXP_ENV)
)

def exp_after_f():
  return (
    TABLE(["Machines", "Statistics", "Lin. Reg.", "K-Means", "Log. Reg.", "FP-Growth"], stage_rows,
          [1300, 1500, 1500, 1500, 1500, 1500], "Time of each stage in seconds (inside the job)")
    + FIG("speedup.png", "Execution time, speedup and efficiency against the number of machines", 6.2)
    + P("**Performance discussion.** " + EXP_DISCUSSION_1)
    + P("**Scalability.** " + EXP_DISCUSSION_2)
    + P("**Cluster overhead.** " + EXP_DISCUSSION_3)
    + P("**Model results.** On the 20,000-row sample the models give: linear regression "
        f"R² = {lr['r2']} (RMSE = {lr['rmse']}); K-Means silhouette = {km['silhouette']}; logistic regression "
        f"AUC = {lg['auc']} and accuracy = {lg['accuracy']}; FP-Growth found the rules "
        f"bread → milk (confidence {fp['rules'][0]['confidence']}, lift {fp['rules'][0]['lift']}) and coffee → sugar "
        f"(confidence {fp['rules'][1]['confidence']}, lift {fp['rules'][1]['lift']}). These are the relations that "
        "were put into the generated data, which shows that the pipeline works correctly.")
)

support = (
    H2("6.1 Links")
    + BUL(["Program on the cloud: [[https://cloud-spark-analytics-XXXXXXXX.us-central1.run.app]]",
           "Login: username **admin**, password [[<the APP_PASS you set at deployment>]]",
           "GitHub repository: https://github.com/Heboo18/cloud-spark-data-service-project",
           "Video demonstration: [[https://youtu.be/<video-id>]]"])
    + H2("6.2 How to use the program")
    + BUL(["Open the program link and sign in with the username and password above.",
           "In **1. Upload a dataset** click **Choose File**, select a CSV, JSON, Parquet or TXT file and click **Upload**. A test file is in the repository: `data/sample_customers.csv`.",
           "The file appears in **2. Datasets**. Click **Run Spark analysis** next to it.",
           "The job page opens with the status RUNNING and refreshes itself. On a running cluster a small file takes about 30–60 seconds.",
           "When the status is DONE, read the statistics and the ML results, or click **Download results (JSON)**.",
           "Click **Back** to see all previous jobs in **3. Jobs**; any job can be opened again."])
    + FIG("ui_login.png", "Login page", 4.2)
    + FIG("ui_home.png", "Home page: upload, datasets and jobs", 6.0)
    + FIG("ui_job.png", "Job result page with statistics and ML results", 4.6)
    + H2("6.3 Running it yourself")
    + P("Locally (needs Python 3.10+ and Java 17 or 21):")
    + CODE("""pip install -r requirements-dev.txt
APP_PASS=test123 SPARK_MASTER='local[4]' python -m app.main     # http://localhost:8080""")
    + P("On Google Cloud: `export GCP_PROJECT=<id> APP_PASS=<password>` and run `./deploy/deploy_gcp.sh`; the script "
        "prints the public URL. The README file in the repository gives all details.")
)

concl = (
    P("We built and deployed a cloud-based parallel data processing service. Users upload a dataset through a web "
      "page, and the dataset is analyzed by Apache Spark on a managed cluster. The program produces descriptive "
      "statistics and the results of four MLlib algorithms, and it keeps all data and metadata in cloud storage "
      "services (Cloud Storage and the NoSQL database Firestore). Separating the light web tier (Cloud Run) from the "
      "heavy processing tier (Dataproc) makes the system cheap when it is idle and able to grow when the data grows.")
    + P("The experiments show that Spark reduces the processing time when machines are added, but the gain is less "
        "than linear because of the serial parts of the job and the cost of coordination. "
        f"The best result was a speedup of {best['speedup']:.2f} with {best['n']} machines.")
    + P("**Issues to resolve and recommendations:**")
    + BUL(["Upload large files directly from the browser to Cloud Storage with signed URLs to avoid the Cloud Run request size limit.",
           "Replace the single admin account with Firebase Authentication or Google Identity so that each user sees only their own datasets.",
           "Let the user choose the target, label and basket columns and the algorithm parameters (k, support) in the UI.",
           "Use Dataproc Serverless or cluster autoscaling so that the cluster size follows the load automatically.",
           "Convert uploaded CSV files to Parquet once; columnar files are read much faster in later jobs.",
           "Use larger datasets (tens of GB) for the experiments; then the start-up overhead is a smaller part of the time and the speedup is closer to linear."])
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
refs_xml = "".join(P(f"[{i}] {r}", jc="left") for i, r in enumerate(refs, 1))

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
                    "Conclusion": concl, "References": refs_xml}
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
        for r in rows:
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
        tab_no[0] += 1
        pieces.append(exp_intro + CAP(f"Table {tab_no[0]}: Spark distributed processing – execution time, speedup and efficiency").replace('<w:pStyle w:val="NormalWeb"/>', '<w:pStyle w:val="NormalWeb"/><w:keepNext/>', 1)
                      + tbl + "".join(formula).replace('<w:color w:val="333333"/>', "") + exp_after_f())
    else:
        pieces.append(content_by_title[title])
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
