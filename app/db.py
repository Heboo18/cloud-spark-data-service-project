"""NoSQL metadata store: Cloud Firestore (cloud) or a JSON file (dev).

Collections:
  datasets/{id}: name, path, size_bytes, format, uploaded_at
  jobs/{id}:     dataset_id, status (SUBMITTED|RUNNING|DONE|FAILED), cluster,
                 submitted_at, finished_at, result_path, dataproc_job_id

Author: Heba Abu Al-Laban (220203135) - Faculty of IT, Islamic University of Gaza
Course: Cloud and Distributed Systems (SICT 4313), Dr. Rebhi S. Baraka
"""
import json
import os
import threading
from . import config

_lock = threading.Lock()


class DB:
    def __init__(self):
        if config.MODE == "cloud":
            from google.cloud import firestore
            self.fs = firestore.Client(project=config.PROJECT_ID)
        else:
            os.makedirs(config.LOCAL_DIR, exist_ok=True)
            self.path = os.path.join(config.LOCAL_DIR, "db.json")
            if not os.path.exists(self.path):
                self._save({"datasets": {}, "jobs": {}})

    def _load(self):
        with open(self.path) as f:
            return json.load(f)

    def _save(self, d):
        with open(self.path, "w") as f:
            json.dump(d, f, indent=2)

    def put(self, coll, doc_id, data):
        if config.MODE == "cloud":
            self.fs.collection(coll).document(doc_id).set(data, merge=True)
            return
        with _lock:
            d = self._load()
            d.setdefault(coll, {}).setdefault(doc_id, {}).update(data)
            self._save(d)

    def get(self, coll, doc_id):
        if config.MODE == "cloud":
            s = self.fs.collection(coll).document(doc_id).get()
            return s.to_dict() if s.exists else None
        return self._load().get(coll, {}).get(doc_id)

    def list(self, coll):
        if config.MODE == "cloud":
            return {d.id: d.to_dict() for d in self.fs.collection(coll).stream()}
        return self._load().get(coll, {})
