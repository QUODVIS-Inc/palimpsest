#!/usr/bin/env python3
"""PAL-03: fail if a generated document was not regenerated after its inputs changed.

Every generated document carries an input digest over the source of the modules that produce it and the
constants that parametrise it. This recomputes each one and compares. It does not rerun the experiments, so it
is cheap enough for CI; it catches the case that produced the 1.1.0 mismatch, where the protocol tables were
regenerated and the README prose quoting them was not.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from palimpsest import (audit, core, decisions, estimates, implcheck, protocol, rules, simulator,
                        stress, stress_integrity, uncertain)   # noqa: E402,F401

ROOT = pathlib.Path(__file__).resolve().parent.parent

DOCS = {
    "STRESS_PROTOCOL.md": (["palimpsest.protocol", "palimpsest.core"],
                           lambda: {"mtu": protocol.MTU, "loss": protocol.LOSS, "rtt_ms": protocol.RTT_MS,
                                    "peer_pq": protocol.PEER_PQ, "initcwnd": protocol.INITCWND,
                                    "timeout_ms": protocol.TIMEOUT_MS, "deadline_ms": protocol.DEADLINE_MS,
                                    "attempts": len(protocol.GRID_SEEDS), "sizes": protocol.SIZES}),
    "STRESS.md": (["palimpsest.stress", "palimpsest.conf", "palimpsest.core"],
                  lambda: {"z_grid": stress.Z_GRID, "leads": stress.LEADS, "capacities": stress.CAPACITIES,
                           "families": stress.FAMILIES, "adversaries": stress.ADVERSARIES,
                           "downgrade_share": stress.DOWNGRADE_SHARE, "sup_keys": stress.SUP_KEYS}),
    "STRESS_INTEGRITY.md": (["palimpsest.stress_integrity", "palimpsest.core"],
                            lambda: {"z_grid": stress_integrity.Z_GRID, "leads": stress_integrity.LEADS,
                                     "capacities": stress_integrity.CAPACITIES,
                                     "tsa_lags": stress_integrity.TSA_LAGS,
                                     "families": stress_integrity.FAMILIES,
                                     "n_records": stress_integrity.N_RECORDS,
                                     "k_attacked": stress_integrity.K_ATTACKED}),
    "IMPLEMENTATIONS.md": (["palimpsest.implcheck", "palimpsest.core"], dict),
    "ESTIMATES.md": (["palimpsest.estimates", "palimpsest.core"], dict),
    "H1.md": (["palimpsest.oracle", "palimpsest.rules"], lambda: _h1_consts()),
    "DOMINANCE.md": (["palimpsest.oracle"], lambda: _pal06_consts()),
    "H2.md": (["palimpsest.envs", "palimpsest.selectors", "palimpsest.oracle", "palimpsest.rules"],
              lambda: _h2_consts()),
    "H456.md": (["palimpsest.uncertain", "palimpsest.decisions", "palimpsest.oracle",
                 "palimpsest.rules", "palimpsest.simulator"], lambda: _h456_consts()),
    "AUDIT.md": (["palimpsest.audit", "palimpsest.oracle", "palimpsest.rules"], dict),
}


def _doc_consts(name, keys):
    """The constants a generated document recorded, read back from its own Provenance section, so the check
    does not have to rerun the experiment to know what it was parametrised by."""
    import re
    text = (ROOT / name).read_text()
    out = {}
    for k in keys:
        m = re.search(rf"^  \* `{re.escape(k)}` = `(.*)`$", text, re.M)
        if m is None:
            return None
        v = m.group(1)
        try:
            out[k] = eval(v, {"__builtins__": {}}, {})          # values this file wrote itself
        except Exception:                                        # noqa: BLE001
            out[k] = v
    return out


def _h1_consts():
    return _doc_consts("H1.md", ["break_year", "migrate_year", "sweep_conditions"]) or {}


def _pal06_consts():
    return _doc_consts("DOMINANCE.md", ["small_worlds", "violations"]) or {}


def _h2_consts():
    return _doc_consts("H2.md", ["delivery_floor", "manifest", "min_useful_gain", "per_family", "pilot_n"]) or {}


def _h456_consts():
    return _doc_consts("H456.md", ["groups", "manifest", "min_useful_gain", "realisations"]) or {}


def manifest_errors():
    """PAL-12: the other constants are read back from the document, so a corrupted one agrees with itself.
    A split manifest can be recomputed cheaply, so it is."""
    import importlib.util
    import json
    import re
    from collections import Counter

    from palimpsest.envs import manifest
    summ = json.loads((ROOT / "results" / "h2_summary.json").read_text())
    want = manifest(dict(Counter(r["family"] for r in summ["confirmation"])))
    spec = importlib.util.spec_from_file_location("_h456", ROOT / "scripts" / "h456.py")
    h456 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(h456)
    h2doc = (ROOT / "H2.md").read_text()
    found = {"results/h2_summary.json": (summ["manifest"], want)}
    for label, text, pat, expected in (
            ("H2.md header", h2doc, r"Split manifest `([^`]*)`", want),
            ("H2.md provenance", h2doc, r"^  \* `manifest` = `([^`]*)`$", want),
            ("H456.md provenance", (ROOT / "H456.md").read_text(), r"^  \* `manifest` = `([^`]*)`$", h456.manifest())):
        m = re.search(pat, text, re.M)
        found[label] = (m.group(1) if m else None, expected)
    out = []
    for label, (got, expected) in found.items():
        if not (isinstance(got, str) and re.fullmatch(r"[0-9a-f]{64}", got)):
            out.append(f"{label}: manifest is not a 64-character hex string: {got!r}")
        elif got != expected:
            out.append(f"{label}: manifest {got} does not match the regenerated split {expected}")
    return out


def main():
    bad = []
    for name, (mods, consts) in sorted(DOCS.items()):
        path = ROOT / name
        want = core.input_digest(mods, consts())
        got = core.read_input_digest(path)
        if got is None:
            bad.append((name, "no input digest recorded", ""))
        elif got != want:
            bad.append((name, got[:12], want[:12]))
        else:
            print(f"ok     {name}  {got[:12]}")
    for name, got, want in bad:
        print(f"STALE  {name}  recorded {got}  current {want}", file=sys.stderr)
    if bad:
        print("\nRegenerate the documents above, or explain the change. "
              "The command is in each document's Provenance section.", file=sys.stderr)
    errors = manifest_errors()
    for e in errors:
        print(f"MANIFEST  {e}", file=sys.stderr)
    if not errors:
        print("ok     split manifests match their regenerated values")
    return 1 if bad or errors else 0


if __name__ == "__main__":
    sys.exit(main())
