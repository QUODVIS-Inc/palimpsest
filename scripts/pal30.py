#!/usr/bin/env python3
"""PAL-30: time resolution, and what policies are allowed to know. Writes results/pal30.json.

    python scripts/pal30.py

Part 1 holds a physical scenario fixed (records, records per year, start time, break time, all real-valued) and
changes only the step of the discrete model. The reference is the continuous-time count.
Part 2 separates a fixed calendar date from the readiness of the timestamp service, on the PAL-19 grid.
Part 3 varies when the operator learns of the break, for oldest-live-first.
"""
import itertools
import json
import math
import pathlib
import random
import statistics
import sys
from fractions import Fraction

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import pal19  # noqa: E402
import pal21  # noqa: E402

# ------------------------------------------------------------------ 1. time resolution
STEPS = {"year": Fraction(1), "month": Fraction(1, 12), "week": Fraction(1, 52), "day": Fraction(1, 365)}
ROUNDING = {
    "conservative": (math.ceil, math.floor),          # start late, break early
    "nearest": (lambda x: math.floor(x + Fraction(1, 2)),) * 2,
    "optimistic": (math.floor, math.ceil),
}


def continuous(n, rate, start, z):
    """Records k = 1..n finish at start + k/rate and count iff that is strictly before z."""
    if z <= start:
        return 0
    return min(n, max(0, math.ceil(rate * (z - start)) - 1))


def discrete(n, rate, start, z, step, rounding):
    """The same scenario on a grid. Capacity is cumulative, floor(rate * step * m) after m steps, so the annual
    throughput is the same at every resolution and no capacity is created or lost by refining the step."""
    f_start, f_break = ROUNDING[rounding]
    m = max(0, f_break(z / step) - f_start(start / step))
    return min(n, math.floor(rate * step * m))


def scenarios(count=20_000, seed=30):
    rng = random.Random(seed)
    n = 10_000
    for _ in range(count):
        full_pass = math.exp(rng.uniform(math.log(7 / 365), math.log(10)))
        rate = Fraction(round(n / full_pass))
        start = Fraction(rng.randrange(0, 5 * 36500), 36500)
        window = Fraction(rng.randrange(1825, 5 * 36500), 36500)
        yield n, rate, start, start + window


def resolution(count=20_000, seed=30):
    scn = list(scenarios(count, seed))
    ref = [continuous(*s) for s in scn]
    short = [s[0] / s[1] < 1 for s in scn]
    out = {"scenarios": count, "seed": seed, "records": 10_000, "full_pass_under_one_year": sum(short),
           "distribution": "full pass log-uniform on 1 week..10 years; start uniform on 0..5 y; window uniform on 0.05..5 y",
           "rows": []}
    for (name, step), rounding in itertools.product(STEPS.items(), ROUNDING):
        got = [discrete(*s, step, rounding) for s in scn]
        err = [abs(g - r) / s[0] for g, r, s in zip(got, ref, scn)]
        srt = sorted(err)
        flips = [(r >= s[0]) != (g >= s[0]) for g, r, s in zip(got, ref, scn)]
        out["rows"].append({
            "step": name, "rounding": rounding,
            "mean_abs_error_points": 100 * statistics.fmean(err), "p95_abs_error_points": 100 * srt[int(.95 * count)],
            "max_abs_error_points": 100 * srt[-1],
            "share_error_over_10_points": sum(e > .10 for e in err) / count,
            "share_full_pass_verdict_flipped": sum(flips) / count,
            "mean_abs_error_points_full_pass_under_one_year": 100 * statistics.fmean(e for e, k in zip(err, short) if k),
            "mean_abs_error_points_full_pass_over_one_year": 100 * statistics.fmean(e for e, k in zip(err, short) if not k)})
    return out


# ------------------------------------------------------------------ 2. calendar date against service readiness
DATE, HORIZON = 5, pal21.HORIZON
READY = (0, 3, 8)


def start_and_stop(policy, z, lead, lag, ready):
    if policy == "calendar, exogenous readiness":
        return max(DATE, ready), HORIZON
    if policy == "calendar, warning-dependent readiness":
        return max(DATE, z - lead + lag, 0), HORIZON
    if policy == "warning-driven":
        return max(0, z - lead + lag), z
    if policy == "readiness-only":
        return ready, HORIZON
    raise ValueError(policy)


def macro(policy, ready, lead_filter=None):
    total, n_env = 0.0, 0
    for z, lead, C, lag, R in itertools.product(*pal19.GRID.values()):
        if lead_filter is not None and lead != lead_filter:
            continue
        den = pal21.denominators("M1", z, R)["pre_break_at_risk"]
        if not den:
            continue
        s, e = start_and_stop(policy, z, lead, lag, ready)
        kept = pal21.simulate("M1", "newest-first", None, z, lead, C, lag, R, years=range(s, e))
        total += pal21.split(kept, z, R)["pre_break_at_risk"] / den
        n_env += 1
    return total / n_env, n_env


def calendar():
    out = []
    cases = [("calendar, exogenous readiness", r) for r in READY] + [("calendar, warning-dependent readiness", None),
             ("warning-driven", None)] + [("readiness-only", r) for r in READY]
    for policy, ready in cases:
        value, n_env = macro(policy, ready)
        out.append({"policy": policy, "service_ready_year": ready, "eligible_environments": n_env,
                    "macro_at_risk_continuity": value,
                    "by_warning_lead": {str(L): macro(policy, ready, L)[0] for L in pal19.GRID["lead"]}})
    return out


# ------------------------------------------------------------------ 3. when the operator learns of the break
def oldest_live_first(model, policy, delay, z, lead, C, lag, R):
    """oldest-live-first for an operator who learns of the break in year z + delay (None: never).

    Before that, the only records skipped are those whose retention has ended. From then on, an unrenewed record from
    an earlier year is known to be unrecoverable and is skipped. z is used to set the date of awareness and to score.
    """
    aware = math.inf if delay is None else z + delay
    legacy, safe = pal21.cohorts_of(model, z)
    d = pal21.MODELS[model]
    until = z + d if isinstance(d, int) else z
    kept = {c: (pal21.N if c + R <= HORIZON else 0) for c in safe}
    for c in legacy:
        kept[c] = 0 if pal21.needs_token(c, z, R) or c + R > HORIZON else pal21.N
    left = {c: pal21.N for c in legacy}
    for y in pal21.renewal_years(policy, z, lead, lag, until, "external"):
        budget = C
        for c in sorted(c for c in legacy if c <= y and left[c] and c + R > y and not (y >= aware and c != y)):
            k = min(budget, left[c])
            left[c] -= k
            budget -= k
            if pal21.needs_token(c, z, R) and pal21.usable(c, y, z) and c + R <= HORIZON:
                kept[c] += k
            if not budget:
                break
    return kept


def observability():
    out = []
    for policy in pal19.POLICIES:
        for delay in (0, 1, 3, None):
            row = {"policy": policy, "years_until_operator_knows": "never" if delay is None else delay}
            for model in ("M1", "M0"):
                pre = post = 0
                for cell in itertools.product(*pal19.GRID.values()):
                    s = pal21.split(oldest_live_first(model, policy, delay, *cell), cell[0], cell[4])
                    pre += s["pre_break_at_risk"]
                    post += s["post_break"]
                row[model] = {"pre_break_at_risk_retained": pre, "post_break_retained": post}
            out.append(row)
    return out


def main():
    out = {"resolution": resolution(), "calendar": calendar(), "observability": observability()}
    (ROOT / "results" / "pal30.json").write_text(json.dumps(out, indent=1) + "\n")
    for r in out["resolution"]["rows"]:
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
    for r in out["calendar"]:
        print(r["policy"], r["service_ready_year"], round(100 * r["macro_at_risk_continuity"], 2),
              {k: round(100 * v, 1) for k, v in r["by_warning_lead"].items()})
    for r in out["observability"]:
        print(r)


if __name__ == "__main__":
    main()
