#!/usr/bin/env python3
"""Run the structural probes on Palimpsest's own confidentiality track, and on two synthetic controls.

The controls matter: a probe that flags everything is useless. One control is a benchmark built to have a
dominant constant (it should flag) and one is built not to (it should not).

    python scripts/audit_demo.py      # writes AUDIT.md
"""
import itertools
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from palimpsest import core                                             # noqa: E402
from palimpsest.audit import Adapter, run_all                           # noqa: E402
from palimpsest.oracle import Case, POLICIES, exposure, policy_migrate  # noqa: E402
from palimpsest.rules import analytic_exact                             # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
MENU = (["always-x25519", "always-ml-kem", "always-hybrid", "react-on-warning"] +
        [f"migrate-at-{k}" for k in range(10)])


def _policy(a):
    return policy_migrate(int(a.rsplit("-", 1)[1])) if a.startswith("migrate-at-") else POLICIES[a]


def palimpsest_adapter():
    rng = random.Random(3)
    worlds = []
    for _ in range(120):
        worlds.append(Case(create_years=tuple(range(15)), records_per_year=10,
                           sensitivity_years=rng.choice([5, 10, 20]),
                           breaks={"x25519": rng.choice([None, 6, 10, 16, 22]),
                                   "ml-kem-768": rng.choice([None, None, 12, 20])},
                           advisory_lead=rng.choice([0, 3]),
                           capacity_per_year=rng.choice([3, 10, 150]),
                           transit=rng.random() < 0.8,
                           backup_years=tuple(sorted(rng.sample(range(20), rng.choice([0, 1, 3])))),
                           horizon=60,
                           peer_support=tuple([rng.choice([0.0, 0.5, 1.0])] * 60),
                           on_incompatible=rng.choice(["downgrade", "refuse"])))
    return Adapter(
        name="Palimpsest confidentiality track",
        actions=MENU, worlds=worlds,
        score=lambda w, a: exposure(w, _policy(a))["exposed_share"],
        feasible=lambda w, a: exposure(w, _policy(a))["delivered_share"] >= 0.95,
        # the observable summary a selection procedure is given in H2
        observable=lambda w: (w.sensitivity_years, w.capacity_per_year, w.advisory_lead, w.transit,
                              w.on_incompatible, tuple(sorted(w.breaks.items(), key=str)),
                              w.backup_years, w.peer_support[:1]),
        cheap_model=lambda w, a: analytic_exact(w, policy=_policy(a))[1]["predicted_exposed_share"])


def control_with_a_dominant_constant():
    """Objective monotone in an ordered action set, environment indifferent to the action."""
    worlds = list(range(40))
    strength = {a: i for i, a in enumerate(["weak", "medium", "strong"])}
    return Adapter(name="control: dominant constant by construction",
                   actions=list(strength), worlds=worlds,
                   score=lambda w, a: max(0, (w % 7) - strength[a]),
                   observable=lambda w: w % 7)


def control_without_one():
    """A world that reacts to the action: the strong action is detected and punished half the time."""
    worlds = list(range(40))
    return Adapter(name="control: the environment reacts to the action",
                   actions=["quiet", "loud"], worlds=worlds,
                   score=lambda w, a: (0 if w % 2 else 3) if a == "loud" else 1,
                   observable=lambda w: "unknown")


def main():
    L, w = [], None
    w = L.append
    w("# Structural audit\n")
    w("Five probes from `palimpsest/audit.py`, run on this benchmark and on two controls. A probe that")
    w("flags everything is useless, so one control is built to have a dominant constant and must flag, and")
    w("one is built so the environment reacts to the action and must not.\n")
    for ad, bound in ((palimpsest_adapter(),
                       lambda ww: min((exposure(ww, _policy(a))["exposed_share"] for a in MENU
                                       if exposure(ww, _policy(a))["delivered_share"] >= 0.95),
                                      default=0.0)),
                      (control_with_a_dominant_constant(), None),
                      (control_without_one(), None)):
        w(f"## {ad.name}\n")
        w(f"{len(ad.worlds)} worlds, {len(ad.actions)} constant actions.\n")
        w("| probe | verdict | finding |")
        w("| --- | --- | --- |")
        for v in run_all(ad, bound):
            w(f"| `{v.probe}` | {'flag' if not v.passed else 'clear'} | {v.headline} |")
        w("")
    w("## Reading the Palimpsest row\n")
    w("`dominant-constant` flags, and `docs/THEOREM.md` explains why it must: the action set is ordered by")
    w("which components a wrap depends on and the objective is monotone in that order.")
    w("`closed-form-equivalence` flags, which says the simulation is not where the value is.")
    w("`constraint-gaming` flags, which is the delivery-floor artefact that made two different comparisons")
    w("read backwards before the registered endpoint caught them.")
    w("`observable-determinism` reports that every world has its own summary here, so on this adapter it")
    w("cannot separate a deterministic task from an uncertain one; `H456.md` is the version of that")
    w("question with a belief, and there the answer is that the H2 task was deterministic.\n")
    w(core.provenance_block("python scripts/audit_demo.py",
                            ["palimpsest.audit", "palimpsest.oracle", "palimpsest.rules"], {}))
    (ROOT / "AUDIT.md").write_text("\n".join(L) + "\n")
    print("wrote AUDIT.md")


if __name__ == "__main__":
    main()
