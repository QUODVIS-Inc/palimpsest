"""The parts of Palimpsest that belong to no particular track: how a stress set is built and read, how an entry is
compared with references, how a worst case is searched for, and how a report card is written.

Every track (integrity, confidentiality, and the protocol track added in 1.0.0) is a set of conditions crossed on
a grid, an outcome measured in each, and a leaderboard per kind of submission. This module holds that shape, so a
new track supplies only its own scenario generator, its own runner and its own outcome; the design decisions that
make the results trustworthy — every condition tried rather than a guess at which is likely, named scenarios that
are not forecasts, a threshold instead of an average as the headline, variance shares to show what decided the
outcome, regret against the best reference rather than raw failure, intervals and paired tests — are made once,
here, and the tracks inherit them.

Nothing in this module knows about cryptography.
"""
import itertools
import math
import random
from collections import defaultdict

ENGINE_VERSION = "1"


# ------------------------------------------------------------------ submission kinds
class Kind:
    """A kind of submission: what it is, how it is run, which leaderboard it appears on. Kinds never share a
    leaderboard, so a model is never ranked against a protocol configuration or a scheme."""

    def __init__(self, name, track, what, interface, command, leaderboard):
        self.name, self.track, self.what = name, track, what
        self.interface, self.command, self.leaderboard = interface, command, leaderboard

    def __repr__(self):
        return f"Kind({self.name!r}, track={self.track!r})"


KINDS = {}


def register_kind(k):
    KINDS[(k.track, k.name)] = k
    return k


# ------------------------------------------------------------------ grids
def grid(factors):
    """Every combination of the given factors. `factors` is an ordered mapping name -> values; the result is a list
    of dicts. This is the ImageNet-C move: run every condition rather than the ones thought likely."""
    names = list(factors)
    return [dict(zip(names, combo)) for combo in itertools.product(*(factors[n] for n in names))]


def name_condition(prefix, cond, order=None):
    """A stable, readable name for one condition, so that results can be joined back to the grid by name."""
    keys = order or list(cond)
    parts = []
    for k in keys:
        v = cond[k]
        parts.append(f"{k}={v}" if not isinstance(v, bool) else (k if v else f"no-{k}"))
    return prefix + "-" + "-".join(parts)


def threshold(worst_by_level, levels, good=lambda v: v == 0):
    """The mildest level from which the outcome is good at every harsher level, reading `levels` as increasing
    severity reversed: used for 'safe from year Z onwards'. Returns None if no such level exists.

    `worst_by_level` maps level -> worst outcome over every other condition. Taking the worst, not the mean, is
    what makes the headline a guarantee over the grid rather than an average over it."""
    out = None
    for lv in reversed(list(levels)):
        if good(worst_by_level[lv]):
            out = lv
        else:
            break
    return out


def factor_importance(rows, factors, key="y"):
    """Share of the variance of `key` explained by each factor alone (its main effect; on a full factorial grid
    this is the first-order Sobol index). Returns {factor: share}; all zero if the outcome never varies."""
    ys = [r[key] for r in rows]
    if not ys:
        return {f: 0.0 for f in factors}
    mean = sum(ys) / len(ys)
    tot = sum((y - mean) ** 2 for y in ys) / len(ys)
    out = {}
    for f in factors:
        groups = defaultdict(list)
        for r in rows:
            groups[r[f]].append(r[key])
        between = sum(len(g) * (sum(g) / len(g) - mean) ** 2 for g in groups.values()) / len(ys)
        out[f] = between / tot if tot > 0 else 0.0
    return out


# ------------------------------------------------------------------ statistics
def wilson(k, n, z=1.96):
    """Wilson score interval for a proportion: k successes out of n."""
    if n == 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (p, max(0.0, c - h), min(1.0, c + h))


def boot(xs, B=2000, seed=0):
    """Bootstrap percentile interval for a mean."""
    if not xs:
        return (0.0, 0.0, 0.0)
    rng = random.Random(seed)
    n = len(xs)
    ms = sorted(sum(xs[rng.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return (sum(xs) / n, ms[int(0.025 * B)], ms[int(0.975 * B) - 1])


def paired_p(a, b):
    """Two-sided exact sign test on paired values (no SciPy needed). Returns (n_differing, p)."""
    d = [x - y for x, y in zip(a, b) if x != y]
    n = len(d)
    if n == 0:
        return 0, 1.0
    k = sum(1 for v in d if v > 0)
    tail = sum(math.comb(n, i) for i in range(0, min(k, n - k) + 1)) / 2 ** n
    return n, min(1.0, 2 * tail)


def fmt(ci, p=2):
    return f"{ci[0]:.{p}f} [{ci[1]:.{p}f}, {ci[2]:.{p}f}]"


def mean(v):
    return sum(v) / len(v) if v else 0.0


# ------------------------------------------------------------------ worst-case search
def optimize(sample, neighbour, evaluate, budget=150, seed=0, random_share=0.6):
    """Look for the condition of highest score: random sampling, then hill climbing from the best point found.

    `evaluate` returns a dict with a numeric "regret". Regret is measured against the best reference *in the same
    condition*, so a condition that defeats every entry is not reported as a weakness of one of them. Returns the
    worst condition found and how many were tried. Finding nothing is evidence, never a proof."""
    rng = random.Random(seed)
    n_random = max(1, int(budget * random_share))
    best, tried = None, 0
    for i in range(n_random):
        r = evaluate(sample(rng), i)
        tried += 1
        if best is None or r["regret"] > best["regret"]:
            best = r
    for i in range(n_random, budget):
        r = evaluate(neighbour(best["params"], rng), i)
        tried += 1
        if r["regret"] > best["regret"]:
            best = r
    best["evaluations"] = tried
    best["seed"] = seed
    return best


# ------------------------------------------------------------------ report cards
def table(columns, rows, highlight=None):
    """A markdown table; `highlight` is a value in the first column to show in bold (the entry being evaluated)."""
    out = ["| " + " | ".join(columns) + " |", "|" + " --- |" * len(columns)]
    for r in rows:
        cells = [f"**{r[0]}**" if highlight is not None and r[0] == highlight else str(r[0])] + [str(c) for c in r[1:]]
        out.append("| " + " | ".join(cells) + " |")
    return out


def write_card(meta, card, report_version="1"):
    """The five parts every report card has, whatever the track: what was evaluated, scores, placement, diagnosis
    with the evidence behind it, and the limits of the evaluation. Returns the markdown as a list of lines."""
    L = [f"# Palimpsest report: `{meta['submission']}`", "",
         f"* Submission type: **{meta['kind']}** (leaderboard: {meta['leaderboard']})",
         f"* Track: {meta['track']}" + (f", pack `{meta['pack']}`" if meta.get("pack") else "")
         + f"; set: {meta['set']}; {card['n_scenarios']} scenarios",
         f"* Palimpsest {meta['version']}, report format {report_version}, engine {ENGINE_VERSION}"
         + (f"; implementations {meta['implementations']}" if meta.get("implementations") else "")
         + (f"; agent API {meta['agent_api_version']}" if meta.get("agent_api_version") else "")
         + (f", LLM prompt version {meta['prompt_version']}" if meta.get("prompt_version") else ""), "",
         "## Scores", ""]
    L += table(["metric", "value"], card["headline"])
    if card.get("placement"):
        pl = card["placement"]
        L += ["", f"## Placement: {pl['rank']} of {pl['of']} (with the reference entries)", ""]
        L += table(pl["columns"], pl["table"], highlight=meta.get("submission_name"))
    if card.get("comparisons"):
        L += ["", "Paired comparison with each reference (exact sign test over scenarios):", ""]
        for c in card["comparisons"]:
            tests = "; ".join(f"{k}: differ in {v['differ']}, p = {v['p']:.3g}"
                              for k, v in c.items() if isinstance(v, dict))
            L.append(f"* vs `{c['reference']}`: **{c['verdict']}** ({tests})")
    for extra in card.get("sections", []):
        L += ["", f"## {extra['title']}", ""] + ([extra["text"]] if extra.get("text") else [])
        if extra.get("columns"):
            L += [""] + table(extra["columns"], extra["rows"], highlight=meta.get("submission_name"))
    L += ["", "## Diagnosis and suggestions", ""]
    if not card["diagnosis"]:
        L.append("No weakness found beyond what the reference entries share.")
    for sev, code, title, evid, fix in card["diagnosis"]:
        L += [f"### [{sev}] {code}: {title}", "", f"* Evidence: {evid}", f"* Suggestion: {fix}", ""]
    if card.get("evidence"):
        L += ["## Evidence (scenarios behind the numbers)", ""]
        for k, rows in card["evidence"].items():
            L.append(f"**{k.replace('_', ' ')}**: {len(rows)} shown")
            L += [f"* `{r}`" for r in rows] + [""]
    L += ["## Limits of this evaluation", ""] + [f"* {x}" for x in card["limits"]] + [""]
    return L
