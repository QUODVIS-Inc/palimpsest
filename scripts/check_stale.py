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
from palimpsest import core, estimates, implcheck, protocol, stress, stress_integrity   # noqa: E402,F401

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
}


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
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
