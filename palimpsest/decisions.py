"""Selection procedures for a decision under uncertainty (H6).

Each procedure maps an observable summary — history plus belief, never a realised future — to one menu item.
They are given the **same information** and the **same budget**: every procedure that integrates over the
belief sees the same finite weighted set of futures and evaluates the same number of (menu item, future)
pairs, so none can win by sampling more. Wall-clock is reported because a procedure that needs a thousand
times the compute for the same answer is not free even when it ties.

The procedures, and what each is supposed to be good at:

`deadline`             the published migration date; ignores the belief entirely
`certainty-equivalent` collapse the belief to its most likely future, then solve that one exactly
`expected-analytic`    minimise expected exposure under the belief, with the closed form as the model
`robust`               minimise the worst case over the belief's support
`expected-sim`         minimise expected exposure under the belief, with the benchmark's simulator as the
                       model. The procedure H6 exists to test.
`foresight`            a bound, not a candidate: the best menu item knowing the realisation

None of them may call `palimpsest.oracle`, which scores them (PAL-09). `expected-analytic` and `robust` use
`rules.analytic_exact`; `expected-sim` uses `simulator.predict`.
"""
import time

from .rules import analytic_exact
from .simulator import predict as sim_predict

MENU = (["always-x25519", "always-ml-kem", "always-hybrid", "react-on-warning"] +
        [f"migrate-at-{k}" for k in range(10)])
DELIVERY_FLOOR = 0.95


def _policy(name):
    from .oracle import POLICIES, policy_migrate
    if name.startswith("migrate-at-"):
        return policy_migrate(int(name.rsplit("-", 1)[1]))
    return POLICIES[name]


def _analytic_on(case, item):
    info = analytic_exact(case, policy=_policy(item))[1]
    return info["predicted_exposed_share"], info["predicted_delivered_share"]


def _sim_on(case, item):
    from .envs import observable as env_observable
    ex, dl, _lossy = sim_predict(env_observable(case), item)
    return ex, dl


def _pick(scores):
    """Lowest predicted exposure among items that clear the floor; menu order breaks ties."""
    feasible = [(n, e) for n, e, d in scores if d >= DELIVERY_FLOOR]
    pool = feasible or [(n, e) for n, e, _d in scores]
    return min(pool, key=lambda t: (round(t[1], 12), MENU.index(t[0])))[0]


def _integrate(obs, model, how):
    """One pass over (menu item x belief). `how` is "mean" or "worst"."""
    base = obs["_base"]
    out = []
    for item in MENU:
        es, ds = [], []
        for f, w in obs["belief"]:
            ex, dl = model(f.apply(base), item)
            es.append((ex, w))
            ds.append((dl, w))
        if how == "mean":
            e = sum(x * w for x, w in es)
            d = sum(x * w for x, w in ds)
        else:
            e = max(x for x, _ in es)
            d = min(x for x, _ in ds)
        out.append((item, e, d))
    return _pick(out)


def deadline(obs):
    return "migrate-at-5"


def certainty_equivalent(obs):
    f = max(obs["belief"], key=lambda fw: fw[1])[0]
    case = f.apply(obs["_base"])
    return _pick([(i, *_analytic_on(case, i)) for i in MENU])


def expected_analytic(obs):
    return _integrate(obs, _analytic_on, "mean")


def robust(obs):
    return _integrate(obs, _analytic_on, "worst")


def expected_sim(obs):
    return _integrate(obs, _sim_on, "mean")


PROCEDURES = {
    "deadline": deadline,
    "certainty-equivalent": certainty_equivalent,
    "expected-analytic": expected_analytic,
    "robust": robust,
    "expected-sim": expected_sim,
}

# How many (menu item, future) model evaluations each procedure is allowed. Equal by construction except
# for `deadline`, which uses none, and `certainty-equivalent`, which deliberately uses one future.
BUDGET = {"deadline": 0, "certainty-equivalent": len(MENU),
          "expected-analytic": None, "robust": None, "expected-sim": None}


def run(name, group):
    """Return (choice, seconds, model evaluations)."""
    obs = dict(group.observable())
    obs["_base"] = group.base
    n_future = len(obs["belief"])
    evals = {"deadline": 0, "certainty-equivalent": len(MENU)}.get(name, len(MENU) * n_future)
    t0 = time.perf_counter()
    choice = PROCEDURES[name](obs)
    return choice, time.perf_counter() - t0, evals


def foresight(case):
    """A BOUND. The best feasible menu item knowing the realisation. Uses the scorer, and is therefore
    never a candidate."""
    from .oracle import exposure
    best, bex = None, None
    for item in MENU:
        e = exposure(case, _policy(item))
        if e["delivered_share"] < DELIVERY_FLOOR:
            continue
        if bex is None or e["exposed_share"] < bex:
            best, bex = item, e["exposed_share"]
    if best is None:                                     # nothing clears the floor; take the least exposed
        for item in MENU:
            e = exposure(case, _policy(item))
            if bex is None or e["exposed_share"] < bex:
                best, bex = item, e["exposed_share"]
    return best, bex
