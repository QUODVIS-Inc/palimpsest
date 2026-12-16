#!/usr/bin/env python3
"""PAL-25: draw a sample of file sizes from the public PyPI Simple JSON API.

The selection rule is fixed here, and committed before the first run:

1. read the full project list from https://pypi.org/simple/ ;
2. sort the normalized project names lexicographically;
3. draw N_PROJECTS names without replacement with random.Random(SEED);
4. for every drawn project take every file the index lists for it (no filter
   on size, type, age or yanked status);
5. a project that cannot be read after RETRIES attempts is counted as failed
   and is not replaced.

Only numeric or categorical columns are kept: ordinal of the project in the
draw, size in bytes, upload year, file kind, yanked flag. Project names, file
names, URLs and author fields are not written to disk.

This script needs the network and is not run by CI. The committed CSV and its
manifest are the artifact; tests check them against each other.
"""

import csv
import datetime
import hashlib
import json
import pathlib
import random
import re
import sys
import time
import urllib.request

SEED = 25
N_PROJECTS = 1500
RETRIES = 3
PAUSE_S = 0.25
INDEX = "https://pypi.org/simple/"
ACCEPT = "application/vnd.pypi.simple.v1+json"
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "pypi_sample"


def get(url):
    last = None
    for attempt in range(RETRIES):
        try:
            req = urllib.request.Request(url, headers={"Accept": ACCEPT})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001 - counted and reported
            last = e
            time.sleep(2 * (attempt + 1))
    raise last


def kind(filename):
    if filename.endswith(".whl"):
        return "wheel"
    if filename.endswith((".tar.gz", ".tar.bz2", ".zip", ".tgz", ".tar")):
        return "sdist"
    return "other"


def main():
    csv_path = OUT / "files.csv"
    if csv_path.exists():
        sys.exit("files.csv exists; refusing to overwrite a recorded sample")
    OUT.mkdir(parents=True, exist_ok=True)
    started = datetime.datetime.now(datetime.timezone.utc)
    index = get(INDEX)
    names = sorted({re.sub(r"[-_.]+", "-", p["name"]).lower()
                    for p in index["projects"]})
    draw = random.Random(SEED).sample(names, N_PROJECTS)

    rows, failed, empty, missing_size = [], 0, 0, 0
    for i, name in enumerate(draw):
        try:
            page = get(f"{INDEX}{name}/")
        except Exception:  # noqa: BLE001
            failed += 1
            continue
        files = page.get("files", [])
        if not files:
            empty += 1
        for f in files:
            if not isinstance(f.get("size"), int):
                missing_size += 1
                continue
            year = (f.get("upload-time") or "")[:4]
            rows.append((i, f["size"], year, kind(f["filename"]),
                         int(bool(f.get("yanked")))))
        if (i + 1) % 100 == 0:
            print(i + 1, "projects,", len(rows), "files,", failed, "failed",
                  flush=True)
        time.sleep(PAUSE_S)

    with open(csv_path, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["project", "size_bytes", "upload_year", "kind", "yanked"])
        w.writerows(rows)
    manifest = {
        "name": "PyPI file-size sample",
        "source_url": INDEX,
        "api": ACCEPT,
        "api_version": index.get("meta", {}).get("api-version"),
        "retrieved_utc_start": started.isoformat(timespec="seconds"),
        "retrieved_utc_end": datetime.datetime.now(
            datetime.timezone.utc).isoformat(timespec="seconds"),
        "selection": {"seed": SEED, "projects_drawn": N_PROJECTS,
                      "projects_in_index": len(names),
                      "rule": "uniform without replacement over sorted "
                              "normalized names; all listed files kept"},
        "counts": {"files": len(rows),
                   "total_bytes": sum(r[1] for r in rows),
                   "projects_failed": failed, "projects_without_files": empty,
                   "files_missing_size": missing_size,
                   "files_missing_upload_time": sum(1 for r in rows if not r[2])},
        "available_attributes": ["size", "upload year", "file kind", "yanked"],
        "missing_attributes": ["retention deadline", "renewal deadline",
                               "protection scheme", "evidence grouping",
                               "business value"],
        "license": "no dataset license is stated for index metadata; package "
                   "contents were not downloaded and are under their "
                   "uploaders' own licenses",
        "terms_url": "https://policies.python.org/pypi.org/Terms-of-Service/",
        "known_bias": ["software distribution files, not records",
                       "no institutional appraisal or retention process",
                       "only projects still listed on the retrieval date",
                       "file counts per project are heavy-tailed, so a few "
                       "projects can dominate the file-level distribution"],
        "tier": "size observed; retention must be simulated (Tier 4)",
        "files_csv_sha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(),
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest["counts"], indent=2))


if __name__ == "__main__":
    main()
