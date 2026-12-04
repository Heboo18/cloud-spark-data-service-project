"""Quick dataset information shown right after upload (requirement 2.1).

Only the first 64 KB are read, so this is instant even for very large files;
the full profile of the data is computed later by Spark on the cluster.

Author: Heba Abu Al-Laban (220203135) - Faculty of IT, Islamic University of Gaza
Course: Cloud and Distributed Systems (SICT 4313), Dr. Rebhi S. Baraka
"""
import csv
import io
import json


def quick_info(head_bytes, fmt, n=5):
    info = {"columns": [], "preview": [], "note": ""}
    text = head_bytes.decode("utf-8", errors="replace")
    lines = text.splitlines()
    if len(head_bytes) >= 65536 and lines:
        lines = lines[:-1]                  # last line may be cut in the middle
    if fmt == "csv":
        rows = list(csv.reader(io.StringIO("\n".join(lines))))
        if rows:
            info["columns"] = rows[0]
            info["preview"] = rows[1:n + 1]
    elif fmt == "json":
        recs = []
        for ln in lines:
            ln = ln.strip().rstrip(",")
            if ln.startswith("{"):
                try:
                    recs.append(json.loads(ln))
                except ValueError:
                    pass
            if len(recs) >= n:
                break
        if recs:
            info["columns"] = list(recs[0].keys())
            info["preview"] = [[str(r.get(c, "")) for c in info["columns"]] for r in recs]
        else:
            info["note"] = "JSON Lines format expected (one record per line)."
    else:
        info["note"] = "Parquet is a binary format: columns are shown after the Spark profiling step."
    return info
