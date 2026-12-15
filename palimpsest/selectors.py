"""Selection procedures for H2.

What is compared is not a policy but a *procedure that picks one*. Every procedure gets the same menu, the
same observable summary and the same decision date, and none may look at an outcome. The menu and the
tie-break order are fixed in `docs/PREREGISTRATION.md`.
"""
from .envs import rebuild
from .oracle import POLICIES, exposure, policy_migrate
from .rules import analytic_exact, analytic_fine

MENU = (["always-x25519", "always-ml-kem", "always-hybrid", "react-on-warning"] +
        [f"migrate-at-{k}" for k in range(10)])
DELIVERY_FLOOR = 0.95


def policy_for(name):
    if name.startswith("migrate-at-"):
        return policy_migrate(int(name.rsplit("-", 1)[1]))
    return POLICIES[name]


def _score(obs, name, predictor):
    """Predicted exposure and delivery for one menu item, from the observable summary alone."""
    case = rebuild(obs)
    pol = policy_for(name)
    if predictor == "oracle":
        e = exposure(case, pol)
        return e["exposed_share"], e["delivered_share"]
    if predictor == "analytic-exact":
        info = analytic_exact(case, policy=pol)[1]
        return info["predicted_exposed_share"], info["predicted_delivered_share"]
    share = analytic_fine(case, policy=pol)[1]["predicted_exposed_share"]
    # the closed form does not model refusal, so delivery is taken from the deployment summary directly
    delivered = 1.0
    if case.on_incompatible == "refuse" and case.peer_support is not None:
        want = [pol.new_wrap(case, y) != "x25519" for y in case.create_years]
        n = sum(case.records_per_year for _ in case.create_years)
        lost = sum(case.records_per_year - round(case.peer_support[min(y, len(case.peer_support) - 1)]
                                                 * case.records_per_year)
                   for y, w in zip(case.create_years, want) if w)
        delivered = (n - lost) / n if n else 1.0
    return share, delivered


def _best(obs, predictor):
    feasible, all_items = [], []
    for name in MENU:
        ex, dl = _score(obs, name, predictor)
        all_items.append((name, ex, dl))
        if dl >= DELIVERY_FLOOR:
            feasible.append((name, ex, dl))
    pool = feasible or all_items                     # if nothing clears the floor, pick on exposure alone
    best = min(pool, key=lambda t: (round(t[1], 12), MENU.index(t[0])))
    return best[0]


# ---------------------------------------------------------------- the procedures
def fixed(name):
    return lambda obs: name


def deadline(obs):
    """Migrate at the published deadline. NIST IR 8547 deprecates quantum-vulnerable key establishment after
    2030 and disallows it after 2035; year 5 of the horizon is 2031."""
    return "migrate-at-5"


def inventory(obs):
    """Start early enough that the backlog drains before the deadline."""
    import math
    backlog = len([c for c in obs["create_years"] if c < 5]) * obs["records_per_year"]
    drain = math.ceil(backlog / obs["capacity_per_year"]) if obs["capacity_per_year"] else 0
    return f"migrate-at-{max(0, min(9, 5 - drain))}"


def sensitivity_first(obs):
    """Hybrid where the content outlasts the assumed break, else classical."""
    zs = [v for v in obs["breaks"].values() if v is not None]
    if not zs:
        return "always-x25519"
    return "always-hybrid" if obs["sensitivity_years"] > min(zs) else "migrate-at-5"


def greedy_analytic(obs):
    """The baseline named in the pre-registration: pick by `rules.analytic_fine`, subject to the floor."""
    return _best(obs, "analytic")


def greedy_exact(obs):
    """POST-HOC, added after the registration in answer to PAL-07. `rules.analytic_exact` carries disjoint
    cohorts and models partial deployment, so it reproduces the oracle exactly everywhere tested. It is the
    strongest closed-form baseline, and it is reported separately from the registered primary comparison
    rather than substituted into it."""
    return _best(obs, "analytic-exact")


def palimpsest_fullinfo(obs):
    """CONTROL, not a candidate in the confirmation experiment (PAL-09).

    This procedure predicts with `palimpsest.oracle`, which is also what scores it. It cannot lose: it is
    marked by its own working. It is kept, unchanged, because the registered primary comparison names it and
    because a full-information control is worth having — it shows what any procedure could achieve if its
    model of the world were exactly right."""
    return _best(obs, "oracle")


def palimpsest_sim(obs):
    """The benchmark proper, as a selection procedure: predicts with `palimpsest.conf` through
    `palimpsest.simulator`, and never consults the scoring oracle. This is the procedure the confirmation
    experiment compares, and where the simulator cannot express an environment it carries that handicap
    rather than being quietly helped out of it."""
    from .simulator import predict
    feasible, every = [], []
    for name in MENU:
        ex, dl, _lossy = predict(obs, name)
        every.append((name, ex, dl))
        if dl >= DELIVERY_FLOOR:
            feasible.append((name, ex, dl))
    pool = feasible or every
    return min(pool, key=lambda t: (round(t[1], 12), MENU.index(t[0])))[0]


SELECTORS = {
    "fixed-classical": fixed("always-x25519"),
    "fixed-mlkem": fixed("always-ml-kem"),
    "fixed-hybrid": fixed("always-hybrid"),
    "react-on-warning": fixed("react-on-warning"),
    "deadline": deadline,
    "inventory": inventory,
    "sensitivity-first": sensitivity_first,
    "greedy-analytic": greedy_analytic,
    "greedy-exact": greedy_exact,
    "palimpsest": palimpsest_fullinfo,
    "palimpsest-sim": palimpsest_sim,
}


def foresight(case):
    """A BOUND, not a candidate: the best menu item knowing the realised stream."""
    best, bex = None, None
    for name in MENU:
        e = exposure(case, policy_for(name))
        if e["delivered_share"] < DELIVERY_FLOOR:
            continue
        if bex is None or e["exposed_share"] < bex:
            best, bex = name, e["exposed_share"]
    return best, bex
