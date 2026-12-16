#!/usr/bin/env python3
"""Recompute the committed research artifacts and compare them with what is in results/ (PAL-20).

    python scripts/check_results.py            # recompute everything in ARTIFACTS, exit 1 on any difference
    python scripts/check_results.py pal19      # one artifact
    python scripts/check_results.py --write    # rewrite results/PROVENANCE.json after deliberately regenerating

Every script is run in a throwaway copy of the tree, so a check never overwrites a committed result. JSON is
compared value by value, with tolerances by unit for the newer artifacts (see UNITS below) and 1e-9 relative for the
older ones. Artifacts in FROZEN are historical and are checked by digest only. results/PROVENANCE.json records, per artifact, the command, the seeds, the input files with their
digests and the digest of the output; a changed input with an unchanged record fails the check.
"""
import hashlib
import json
import math
import pathlib
import platform
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
ORACLE = "palimpsest/integrity_oracle.py"
ARTIFACTS = {
    "pal15": {"inputs": ["scripts/pal15.py", ORACLE], "seeds": "see scripts/pal15.py; the tables use no sampling"},
    "pal16": {"inputs": ["scripts/pal16.py", ORACLE, "tests/data/pal16_disagreements.json"],
              "seeds": {"original_6000": 4, "wide_200000": 20261216}},
    "pal19": {"inputs": ["scripts/pal19.py", ORACLE], "seeds": "none (full enumeration)"},
    "pal21": {"inputs": ["scripts/pal21.py", "scripts/pal19.py", ORACLE], "seeds": "none (full enumeration)"},
    "pal23": {"inputs": ["scripts/pal23.py", ORACLE], "seeds": {"randomised": 23}},
    "pal24": {"inputs": ["scripts/pal24.py", "palimpsest/resources.py"], "seeds": {"agreeable_check": 24}},
    "pal25": {"inputs": ["scripts/pal25.py", "data/pypi_sample/files.csv", "data/measurements/host_primitives.json"], "seeds": {"sample_draw": 25}},
    "pal29": {"inputs": ["scripts/pal29.py", "scripts/pal21.py", "scripts/pal19.py", ORACLE], "seeds": "none (full enumeration)"},
    "pal30": {"inputs": ["scripts/pal30.py", "scripts/pal21.py", "scripts/pal19.py", ORACLE], "seeds": {"resolution": 30}},
    "pal31": {"inputs": ["scripts/pal31.py"], "seeds": {"archives": 31, "bootstrap": 32}},
    "pal32": {"inputs": ["scripts/pal32.py", "scripts/pal31.py"], "seeds": {"archives": 31, "samples": 32}},
    "pal33": {"inputs": ["scripts/pal33.py"], "seeds": {"replicates": 33}},
    "pal35": {"inputs": ["scripts/pal35.py", "scripts/pal31.py", "results/pal31.json"], "seeds": {"archives": 31, "bootstrap": 35}},
    "pal36": {"inputs": ["scripts/pal36.py", "scripts/pal31.py"], "seeds": {"archives": 31}},
    "pal34": {"inputs": ["scripts/pal34.py", "scripts/pal31.py"], "seeds": {"archives": 31, "groups": 34, "optimality_instances": 3401}},
    "pal38": {"inputs": ["scripts/pal38.py", "scripts/pal31.py"], "seeds": {"development": 3801, "evaluation": 31, "bootstrap": 38}},
    "pal31_calibrated": {"inputs": ["scripts/pal31_calibrated.py", "data/pypi_sample/files.csv", "results/pal25.json"], "seeds": {"cells": 39}},
    "pal31_calibrated_v2": {"inputs": ["scripts/pal31_calibrated_v2.py", "scripts/pal31_calibrated.py", "scripts/regime.py", "data/pypi_sample/files.csv", "results/pal25.json"], "seeds": {"cells": 39}},
    "pal31_controls": {"inputs": ["scripts/pal31_controls.py", "palimpsest/resources.py"], "seeds": "none (exact)"},
    "pal39": {"inputs": ["scripts/pal39.py", "scripts/regime.py", "data/pypi_sample/files.csv", "results/pal25.json"], "seeds": {"resamples": 39, "lef": 53}},
    "pal40": {"inputs": ["scripts/pal40.py", "scripts/pal31_calibrated.py", "results/pal31_calibrated.json", "scripts/regime.py", "data/pypi_sample/files.csv", "results/pal25.json"], "seeds": {"cells": 39, "young_archive": 40, "lef": 53}},
    "pal41": {"inputs": ["scripts/pal41.py", "scripts/regime.py", "data/pypi_sample/files.csv", "results/pal25.json"], "seeds": {"lef": 53}},
    "pal42": {"inputs": ["scripts/pal42.py", "scripts/regime.py", "data/pypi_sample/files.csv", "results/pal25.json"], "seeds": {"lef": 53, "within": 42, "between": 43}},
    "pal43": {"inputs": ["scripts/pal43.py", "scripts/regime.py", "data/pypi_sample/files.csv", "results/pal25.json"], "seeds": {"lef": 53, "random": 4301, "weights": 4302}},
    "pal44": {"inputs": ["scripts/pal44.py", "scripts/regime.py", "data/pypi_sample/files.csv", "results/pal25.json"], "seeds": {"lef": 53, "file": 4401, "cluster": 4402, "tails": 4403}},
    "pal45": {"inputs": ["scripts/pal45.py", "scripts/pal31_calibrated.py", "scripts/regime.py", "data/pypi_sample/files.csv", "results/pal25.json"], "seeds": {"lef": 53, "groups": 4501, "sizes": 4502, "retention": 4503}},
    "pal49": {"inputs": ["scripts/pal49.py", "scripts/regime.py", "data/pypi_sample/files.csv", "results/pal25.json"], "seeds": {"object_orders": "[49, k]", "unit_orders": "[4902, k]", "orders": 2000, "historical": [53, 43]}},
}
PROVENANCE = ROOT / "results" / "PROVENANCE.json"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


# Tolerances (PAL-50; docs/RESULT_TOLERANCES.md). For the artifacts in UNIT_CHECKED a float is compared according to
# what it measures. Every other artifact keeps the original rule, 1e-9 relative with 1e-12 absolute.
UNIT_CHECKED = {"pal31_calibrated_v2", "pal39", "pal40", "pal41", "pal42", "pal43", "pal44", "pal45", "pal49"}
FROZEN = {"pal31_calibrated": "historical; not a function of its inputs alone (unstable sort of tied sizes), see ERRATA"}
UNITS = [   # first match wins; matched against the JSON path
    ("configuration", r"\.(lambda|tau_over_W|a_factor|b_factor|created_over_last_years)$"
                      r"|^\$\.(grid|same_phi_same_lambda_different_sizes)\[\d+\]\.phi$"
                      r"|^\$\.skip_counterexample\.(processing_time|retention_end|break_time)"),
    ("points", r"points|_minus_|\.gain_(min|max)$"),
    ("fraction", r"utility|share_of_orders|\.u1[_.]|\.u_base$|\.phi($|\.)|share"),
]
ABSOLUTE = {"points": 1e-8, "fraction": 1e-10}


def unit_of(where):
    for unit, pattern in UNITS:
        if re.search(pattern, where):
            return unit
    return "relative"


def close(want, got, where, by_unit):
    if not by_unit:
        return math.isclose(want, got, rel_tol=1e-9, abs_tol=1e-12)
    unit = unit_of(where)
    if unit == "configuration":
        return want == got
    if unit in ABSOLUTE:
        return abs(want - got) <= ABSOLUTE[unit]
    return math.isclose(want, got, rel_tol=1e-9, abs_tol=1e-12)


def differences(want, got, where="$", by_unit=False):
    if isinstance(want, float) or isinstance(got, float):
        ok = (isinstance(want, (int, float)) and isinstance(got, (int, float))
              and not isinstance(want, bool) and not isinstance(got, bool) and close(want, got, where, by_unit))
        return [] if ok else [f"{where}: committed {want!r}, recomputed {got!r}"]
    if isinstance(want, dict) and isinstance(got, dict):
        out = [f"{where}.{k}: present on one side only" for k in sorted(want.keys() ^ got.keys())]
        for k in want.keys() & got.keys():
            out += differences(want[k], got[k], f"{where}.{k}", by_unit)
        return out
    if isinstance(want, list) and isinstance(got, list):
        if len(want) != len(got):
            return [f"{where}: committed length {len(want)}, recomputed {len(got)}"]
        return [d for i, (a, b) in enumerate(zip(want, got)) for d in differences(a, b, f"{where}[{i}]", by_unit)]
    return [] if type(want) is type(got) and want == got else [f"{where}: committed {want!r}, recomputed {got!r}"]


def compare(name, want, got):
    return differences(want, got, by_unit=name in UNIT_CHECKED)


def recompute(name):
    with tempfile.TemporaryDirectory() as tmp:
        tree = pathlib.Path(tmp) / "tree"
        shutil.copytree(ROOT, tree, ignore=shutil.ignore_patterns(".git", "__pycache__", "logs", "report"))
        out = tree / "results" / f"{name}.json"
        out.unlink(missing_ok=True)      # a script that writes nothing must not pass on the committed copy
        subprocess.run([sys.executable, f"scripts/{name}.py"], cwd=tree, check=True, stdout=subprocess.DEVNULL)
        return json.loads(out.read_text())


def record(name):
    spec = ARTIFACTS[name]
    return {"command": f"python scripts/{name}.py", "seeds": spec["seeds"],
            "inputs": {p: sha256(ROOT / p) for p in spec["inputs"]},
            "output": {f"results/{name}.json": sha256(ROOT / "results" / f"{name}.json")}}


def main(argv):
    if argv == ["--write"]:
        doc = {"environment": {"python": platform.python_version(), "platform": platform.platform(),
                               "requirements.lock": sha256(ROOT / "requirements.lock"),
                               "extra": "pal15 additionally needs numpy and matplotlib; pal31 needs numpy"},
               "source_commit": "the commit that contains this file; input digests below identify the code",
               "artifacts": {n: record(n) for n in ARTIFACTS}}
        PROVENANCE.write_text(json.dumps(doc, indent=2) + "\n")
        return 0
    recorded = json.loads(PROVENANCE.read_text())["artifacts"]
    failed = False
    for name in argv or list(ARTIFACTS):
        path = ROOT / "results" / f"{name}.json"
        if not path.exists():
            problems = [f"results/{name}.json is missing from the checkout"]
        else:
            # a frozen artifact is checked by digest only: its file and its inputs must be the recorded ones
            problems = [] if name in FROZEN else compare(name, json.loads(path.read_text()), recompute(name))
            now = record(name)
            for p, digest in now["inputs"].items():
                if recorded.get(name, {}).get("inputs", {}).get(p) != digest:
                    problems.append(f"{p} has changed since PROVENANCE.json was written")
            if recorded.get(name, {}).get("output") != now["output"]:
                problems.append(f"results/{name}.json is not the file PROVENANCE.json describes")
        print(f"{name}: {('ok (frozen, digest only)' if name in FROZEN else 'ok') if not problems else 'FAILED'}")
        for p in problems[:20]:
            print(f"  {p}")
        failed |= bool(problems)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
