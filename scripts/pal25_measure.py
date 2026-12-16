#!/usr/bin/env python3
"""PAL-25: measure evidence-renewal primitives on the current host.

Writes synthetic files into a fresh temporary directory, times them, removes
the directory, and saves every raw sample. Host-specific by construction; CI
does not rerun it and only checks the committed output's integrity.

Cache states:
  ram        bytes already in process memory (no file access)
  page_warm  file read through a warm OS page cache
  page_drop  file read after posix_fadvise(DONTNEED) on that file only; on a
             virtual disk the hypervisor may still cache it, so this is an
             upper bound on what the guest can claim about cold storage
No system-wide cache is dropped.

Fit sizes and held-out sizes for the time model t(s) = a + b*s are fixed below,
before any measurement is taken.
"""

import hashlib
import json
import os
import pathlib
import platform
import shutil
import ssl
import statistics
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "measurements" / "host_primitives.json"
KIB, MIB = 1024, 1024 * 1024
FIT_SIZES = [4 * KIB, 64 * KIB, MIB, 16 * MIB, 256 * MIB]
HELD_OUT_SIZES = [16 * KIB, 256 * KIB, 4 * MIB, 64 * MIB, 512 * MIB]
WARMUP = 3
CHUNK = MIB


def reps_for(size):
    if size <= MIB:
        return 41
    if size <= 16 * MIB:
        return 15
    return 7


def read_file(path, h=None):
    buf = bytearray(CHUNK)
    view = memoryview(buf)
    with open(path, "rb", buffering=0) as f:
        while True:
            n = f.readinto(buf)
            if not n:
                break
            if h is not None:
                h.update(view[:n])


def drop(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
    finally:
        os.close(fd)


def timed(fn, reps, before=None):
    out = []
    for i in range(WARMUP + reps):
        if before:
            before()
        t0 = time.perf_counter()
        fn()
        dt = time.perf_counter() - t0
        if i >= WARMUP:
            out.append(dt)
    return out


def describe(samples):
    s = sorted(samples)
    q = statistics.quantiles(s, n=20, method="inclusive")
    return {"n": len(s), "median_s": statistics.median(s), "p05_s": q[0],
            "p95_s": q[-1], "min_s": s[0], "max_s": s[-1],
            "cv": statistics.stdev(s) / statistics.fmean(s),
            "raw_s": samples}


def merkle(leaves):
    level = leaves
    while len(level) > 1:
        nxt = [hashlib.sha256(level[i] + level[i + 1]).digest()
               for i in range(0, len(level) - 1, 2)]
        if len(level) % 2:
            nxt.append(level[-1])
        level = nxt
    return level[0]


def metadata_roundtrip(n):
    recs = [{"id": i, "size": 12345, "digest": "%064x" % i,
             "token": "%0128x" % i, "not_after": "2040-01-01T00:00:00Z"}
            for i in range(n)]
    json.loads(json.dumps(recs, sort_keys=True))


def form_batches(digests, size=20):
    return [merkle(digests[i:i + size]) for i in range(0, len(digests), size)]


def host():
    cpu = mem = None
    try:
        for line in open("/proc/cpuinfo"):
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
        mem = int(open("/proc/meminfo").readline().split()[1]) * 1024
    except OSError:
        pass
    return {"cpu": cpu, "logical_cores": os.cpu_count(), "memory_bytes": mem,
            "storage": "virtual block device, ext4, inside a Firecracker VM; "
                       "underlying medium unknown",
            "os": platform.platform(), "python": sys.version,
            "openssl": ssl.OPENSSL_VERSION, "hash": "hashlib.sha256",
            "chunk_bytes": CHUNK, "warmup": WARMUP}


def main():
    if OUT.exists():
        sys.exit(f"{OUT} exists; refusing to overwrite recorded measurements")
    work = pathlib.Path(tempfile.mkdtemp(prefix="pal25-"))
    res = {"host": host(), "units": "seconds, bytes",
           "fit_sizes": FIT_SIZES, "held_out_sizes": HELD_OUT_SIZES,
           "single_file": [], "many_vs_few": [], "structures": [],
           "threads": []}
    try:
        for size in sorted(FIT_SIZES + HELD_OUT_SIZES):
            path = work / f"f{size}"
            with open(path, "wb") as f:
                left = size
                while left:
                    n = min(left, CHUNK)
                    f.write(os.urandom(n))
                    left -= n
                f.flush()
                os.fsync(f.fileno())
            reps = reps_for(size)
            data = path.read_bytes()
            conds = {
                "hash_ram": (lambda: hashlib.sha256(data).digest(), None),
                "read_page_warm": (lambda: read_file(path), None),
                "read_hash_page_warm":
                    (lambda: read_file(path, hashlib.sha256()), None),
                "read_page_drop": (lambda: read_file(path), lambda: drop(path)),
                "read_hash_page_drop":
                    (lambda: read_file(path, hashlib.sha256()),
                     lambda: drop(path)),
            }
            for name, (fn, before) in conds.items():
                res["single_file"].append(
                    {"op": name, "size_bytes": size,
                     **describe(timed(fn, reps, before))})
            del data
            path.unlink()
            print("size", size, flush=True)

        for label, count, size in [("many_small", 8192, 16 * KIB),
                                   ("few_large", 2, 64 * MIB)]:
            d = work / label
            d.mkdir()
            paths = []
            for i in range(count):
                p = d / f"{i}"
                with open(p, "wb") as f:
                    f.write(os.urandom(size))
                    f.flush()
                    if count < 100:
                        os.fsync(f.fileno())
                paths.append(p)
            for p in paths:
                fd = os.open(p, os.O_RDONLY)
                os.fsync(fd)
                os.close(fd)

            def run(paths=paths):
                for p in paths:
                    read_file(p, hashlib.sha256())

            def drop_all(paths=paths):
                for p in paths:
                    drop(p)

            for state, before in [("page_warm", None), ("page_drop", drop_all)]:
                res["many_vs_few"].append(
                    {"op": "read_hash_" + state, "layout": label,
                     "files": count, "size_bytes": size,
                     "total_bytes": count * size,
                     **describe(timed(run, 7, before))})
            shutil.rmtree(d)
            print(label, flush=True)

        for n in [10**3, 10**4, 10**5, 10**6]:
            digests = [hashlib.sha256(i.to_bytes(8, "big")).digest()
                       for i in range(n)]
            reps = 15 if n <= 10**5 else 5
            res["structures"].append({"op": "merkle_tree", "items": n,
                **describe(timed(lambda: merkle(digests), reps))})
            res["structures"].append({"op": "batch_formation_20", "items": n,
                **describe(timed(lambda: form_batches(digests), reps))})
            if n <= 10**5:
                res["structures"].append({"op": "metadata_json_roundtrip",
                    "items": n,
                    **describe(timed(lambda: metadata_roundtrip(n), 7))})
            print("items", n, flush=True)

        block = os.urandom(128 * MIB)
        for workers in [1, 2]:
            def run(workers=workers):
                with ThreadPoolExecutor(workers) as ex:
                    list(ex.map(lambda b: hashlib.sha256(b).digest(),
                                [block] * 4))
            res["threads"].append({"op": "hash_ram_4x128MiB", "workers": workers,
                                   **describe(timed(run, 7))})
    finally:
        shutil.rmtree(work)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
