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
import json
import pathlib
import os
import hashlib
import itertools
import math
import random
from collections import defaultdict


# ---------------------------------------------------------------- deterministic random streams
#
# Python's built-in hash() is randomised per process for str and bytes (PEP 456), so any random stream seeded
# from it differs between runs unless PYTHONHASHSEED is pinned. Everything in this benchmark that draws random
# numbers seeds from `stable_seed` instead, which depends only on the values passed to it.
#
# Stream sharing. `stable_seed` mixes its parts through one digest rather than combining them with XOR, so two
# different (config, condition, attempt) triples get unrelated streams; with XOR they can cancel and share one.
# Streams are shared *deliberately* in exactly one place: the same `attempt` index under the same condition is
# reused across configs, so configs are compared on paired draws. Pass the structural identity of a submission,
# never its display label, so that renaming a submission does not change its numbers.
#
# STREAM_VERSION is part of every digest. Bump it only when the streams are meant to change; results carry it so
# a table can be matched to the stream that produced it.
STREAM_VERSION = "1"


def _canonical(obj):
    """A JSON-stable rendering of `obj`. Booleans are kept distinct from the integers they equal."""
    if isinstance(obj, bool):
        return ["bool", obj]
    if isinstance(obj, float) and obj.is_integer():
        return ["float", repr(obj)]
    if isinstance(obj, float):
        return ["float", repr(obj)]
    if isinstance(obj, (list, tuple)):
        return [_canonical(x) for x in obj]
    if isinstance(obj, dict):
        return {str(k): _canonical(v) for k, v in sorted(obj.items(), key=lambda kv: str(kv[0]))}
    return obj


def stable_seed(*parts, version=STREAM_VERSION):
    """A 64-bit seed derived from `parts` by digest. Identical in every process and on every platform."""
    payload = json.dumps(["palimpsest-stream", version, [_canonical(p) for p in parts]],
                         sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return int.from_bytes(hashlib.blake2b(payload.encode("utf-8"), digest_size=8).digest(), "big")


def stable_rng(*parts, version=STREAM_VERSION):
    """A `random.Random` on the stream `stable_seed(*parts)` names."""
    return random.Random(stable_seed(*parts, version=version))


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


def input_digest(module_names, constants=None):
    """A digest of everything a generated document depends on: the source of the modules that produce it and
    the constants that parametrise it (PAL-03). Recorded in the document, so a reader can tell which inputs
    produced it and CI can tell when a document has gone stale."""
    import importlib
    import inspect
    h = hashlib.sha256()
    for name in sorted(module_names):
        mod = importlib.import_module(name)
        h.update(name.encode())
        h.update(hashlib.sha256(inspect.getsource(mod).encode()).digest())
    h.update(json.dumps(_canonical(constants or {}), sort_keys=True, separators=(",", ":")).encode())
    return h.hexdigest()


def git_commit():
    import subprocess
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10,
                           cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        d = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, timeout=10,
                           cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        if r.returncode:
            return None, False
        return r.stdout.strip(), bool(d.stdout.strip())
    except Exception:                                            # noqa: BLE001
        return None, False


def provenance_block(command, module_names, constants=None, extra=None):
    """The footer every generated document carries (PAL-03): what produced it, from which inputs, and the one
    command that reproduces it. `input-digest` is what CI compares to find a document whose inputs have moved
    on without it being regenerated."""
    commit, dirty = git_commit()
    dig = input_digest(module_names, constants)
    L = ["", "---", "", "## Provenance", "",
         f"* Regenerate with `{command}`",
         f"* Producing commit `{(commit or 'unknown')[:7]}`{' (working tree had uncommitted changes)' if dirty else ''}",
         f"* Engine version {ENGINE_VERSION}, stream version {STREAM_VERSION}",
         f"* Input digest `{dig}` over {', '.join(sorted(module_names))} and the constants below"]
    for k, v in sorted((constants or {}).items()):
        L.append(f"  * `{k}` = `{v}`")
    for line in (extra or []):
        L.append(f"* {line}")
    L.append("")
    L.append("The digest covers the source of those modules and these constants. `python scripts/check_stale.py`")
    L.append("recomputes it and fails if this document was not regenerated after its inputs changed.")
    L.append("")
    return "\n".join(L)


def read_input_digest(path):
    """The digest recorded in a generated document, or None."""
    import re
    try:
        m = re.search(r"Input digest `([0-9a-f]{64})`", pathlib.Path(path).read_text())
    except OSError:
        return None
    return m.group(1) if m else None


def threshold_detail(worst_by_level, levels, good=lambda v: v == 0):
    """`threshold`, with what the grid can and cannot say about it (PAL-05).

    The stress grids step in twos, so "safe from year Z" always means "from the earliest *tested* year Z such
    that every tested year at or after Z passes". Untested years between the rungs are not claims. This returns
    that value together with:

    value        the threshold, or None if no tested level qualifies
    tested       the levels actually tried, in order
    step         the spacing, when the levels are evenly spaced; otherwise None
    bracket      (last failing tested level, value): the threshold lies somewhere in this half-open interval
    censored     "left" if the mildest tested level already passes (the true threshold may be milder, outside
                 the grid), "right" if no tested level passes, None otherwise
    monotone     whether failure is a downward-closed set, i.e. once it passes it keeps passing. The threshold
                 is only a summary of the whole curve when this holds; when it is False the curve must be read.
    """
    lv = list(levels)
    ok = {l: bool(good(worst_by_level[l])) for l in lv}
    value = threshold(worst_by_level, lv, good)
    steps = {b - a for a, b in zip(lv, lv[1:])} if len(lv) > 1 else set()
    first_pass = next((i for i, l in enumerate(lv) if ok[l]), None)
    monotone = first_pass is not None and all(ok[l] for l in lv[first_pass:])
    if value is None:
        censored, bracket = "right", (lv[-1], None)
    elif value == lv[0]:
        censored, bracket = "left", (None, value)
    else:
        censored, bracket = None, (lv[lv.index(value) - 1], value)
    return {"value": value, "tested": lv, "step": steps.pop() if len(steps) == 1 else None,
            "bracket": bracket, "censored": censored, "monotone": monotone}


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
