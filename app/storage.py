"""Object storage abstraction: Google Cloud Storage (cloud) or local folder (dev).

Author: Heba Abu Al-Laban (220203135) - Faculty of IT, Islamic University of Gaza
Course: Cloud and Distributed Systems (SICT 4313), Dr. Rebhi S. Baraka
"""
import json
import os
from . import config


class Storage:
    def __init__(self):
        if config.MODE == "cloud":
            from google.cloud import storage
            self.bucket = storage.Client(project=config.PROJECT_ID).bucket(config.BUCKET)
        else:
            os.makedirs(config.LOCAL_DIR, exist_ok=True)

    def uri(self, key):
        if config.MODE == "cloud":
            return f"gs://{config.BUCKET}/{key}"
        return os.path.abspath(os.path.join(config.LOCAL_DIR, key))

    def upload(self, fileobj, key):
        if config.MODE == "cloud":
            self.bucket.blob(key).upload_from_file(fileobj)
        else:
            path = self.uri(key)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            fileobj.save(path) if hasattr(fileobj, "save") else open(path, "wb").write(fileobj.read())
        return self.uri(key)

    def read_json(self, key):
        try:
            if config.MODE == "cloud":
                blob = self.bucket.blob(key)
                return json.loads(blob.download_as_text()) if blob.exists() else None
            with open(self.uri(key)) as f:
                return json.load(f)
        except FileNotFoundError:
            return None

    def size(self, key):
        if config.MODE == "cloud":
            b = self.bucket.get_blob(key)
            return b.size if b else 0
        return os.path.getsize(self.uri(key))
