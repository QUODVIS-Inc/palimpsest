"""The benchmark's own simulator, as a predictor a selection procedure may use (PAL-09).

Five things must not be the same object:

1. the **simulator** — `palimpsest.conf`, the benchmark proper, wrapped here
2. the **analytic baseline** — `palimpsest.rules`
3. the **selection procedures** — `palimpsest.selectors`
4. the **independent scoring oracle** — `palimpsest.oracle`
5. the **environment generator** — `palimpsest.envs`

Until PAL-09 the procedure named `palimpsest` predicted with the oracle that also scored it, so it could not
lose: it was being marked by its own working. That run is kept as a labelled full-information control, and
the confirmation experiment uses the procedure defined here, which may call (1) and never (4).

**What the simulator cannot represent.** `ConfScenario` has a single `downgrade_share` for the whole run and
no notion of a peer that refuses. The deployment families in `palimpsest.envs` vary support by year and some
of them refuse rather than downgrade. The mapping below is therefore lossy, and `representable` says where.
That loss is not hidden: it is the measurement. A benchmark whose own simulator cannot express the conditions
its users face is worth knowing about, and `H2.md` reports how much it costs.
"""
import statistics

from .conf import PACKS, ConfScenario, run_one

# Menu item -> the scheme in the simulator that stands for it. The simulator has no equivalent of an
# arbitrary migrate-at-k, so those are mapped to the nearest scheme it does have and marked lossy.
SCHEME_FOR = {"always-x25519": "c0_x25519", "always-ml-kem": "c2_mlkem",
              "always-hybrid": "c3_xwing_combiner", "react-on-warning": "c1_x25519_rewrap"}
PACK = "ledger-jp"


def representable(obs, menu_item):
    """Why the simulator cannot express this (environment, menu item), or None if it can."""
    why = []
    if menu_item not in SCHEME_FOR:
        why.append("the simulator has no scheme for a declared migration date")
    if obs.get("on_incompatible") == "refuse":
        why.append("the simulator has no peer that refuses, so every transfer succeeds")
    sup = obs.get("peer_support")
    if sup is not None and len(set(sup[:len(obs["create_years"])])) > 1:
        why.append("the simulator has one downgrade share for the whole run, not a share per year")
    if obs["create_years"] != PACKS[PACK].create_years:
        why.append("the simulator's packs have fixed creation schedules")
    return "; ".join(why) or None


def predict(obs, menu_item, seed=0):
    """Exposure and delivery as the benchmark's own simulator sees them.

    Returns (exposed, delivered, lossy) where `lossy` is the reason the mapping is approximate, or None.
    Never consults `palimpsest.oracle`.
    """
    lossy = representable(obs, menu_item)
    scheme = SCHEME_FOR.get(menu_item, "c3_xwing_combiner")
    sup = obs.get("peer_support")
    years = obs["create_years"]
    share_pq = 1.0 if sup is None else statistics.fmean(
        sup[min(y, len(sup) - 1)] for y in years)
    sc = ConfScenario(name="select", pack=PACK, kem_breaks=dict(obs["breaks"]),
                      advisory_lead=obs["advisory_lead"], capacity_per_year=obs["capacity_per_year"],
                      backup_years=tuple(obs["backup_years"]), seed=seed, horizon=obs["horizon"],
                      sensitivity_years=obs["sensitivity_years"],
                      transit_capture=1.0 if obs["transit"] else 0.0,
                      downgrade_share=1.0 - share_pq)
    m = run_one(sc, scheme)["metrics"]
    # The simulator reports no delivery, because nothing in it can fail to arrive.
    return m["exposed_share"], 1.0, lossy
