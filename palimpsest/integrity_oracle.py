"""An independent reference model for long-term integrity (Directive 3.0, Phase D).

Written from the standards rather than from the benchmark. It imports nothing from `palimpsest.schemes`,
`palimpsest.runner` or `palimpsest.model`, performs no cryptography, and knows nothing about how the
integrity track is organised. It exists so that the integrity track's results can be checked against
something that was built separately, as `palimpsest.oracle` does for confidentiality.

## The model

A record is created in year `c`. Its **evidence** is a chain of links. Each link is
`(year, signature algorithm, hash algorithm)` and is laid down while both of its algorithms are still
sound. RFC 4998 calls the two ways of extending such a chain Timestamp Renewal — the timestamp's own
signature algorithm is weakening — and Hash-Tree Renewal — the hash algorithm is weakening; both are
modelled here as adding a link with the new algorithms before the old ones fall.

A verifier at year `t` walks the chain. The chain **carries** the record from `c` to `t` when, for every
year in between, some link was laid down before the algorithms it depends on became forgeable and after
the previous link. Where that fails there is a **gap**, and a record with a gap cannot be told apart from
one a forger made after the break: that is what losing long-term authenticity means, and it is why the
standard requires renewal before an algorithm weakens rather than after.

## What is separated, because they are different failures

* **genuine acceptance** — a real record still verifies
* **false rejection** — a real record does not, usually because its chain has a gap
* **false acceptance** — a forged record does verify
* **evidence continuity** — the chain has no gap, whatever the verifier happens to accept
* **verification availability** — the evidence needed to verify is present and the services it depends on
  were reachable when they were needed
* **authenticity preservation** — the record can still be attributed, which needs continuity *and*
  availability

## What this is not

An in-model result, not a proof. Nothing here establishes that a signature scheme is unforgeable; break
years are test conditions supplied by the caller, exactly as in the confidentiality track. A statement
that a record "is authentic" means "is authentic in this model, under these assumed break years".
"""
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

RENEWAL_KINDS = ("timestamp", "hash-tree")       # RFC 4998's two renewal modes


@dataclass(frozen=True)
class Break:
    """When each algorithm becomes forgeable. `None` means never, within the horizon."""
    signature: Dict[str, Optional[int]] = field(default_factory=dict)
    hash: Dict[str, Optional[int]] = field(default_factory=dict)

    def sig_broken(self, alg, t):
        b = self.signature.get(alg)
        return b is not None and t >= b

    def hash_broken(self, h, t):
        b = self.hash.get(h)
        return b is not None and t >= b

    def first(self):
        ys = [v for v in list(self.signature.values()) + list(self.hash.values()) if v is not None]
        return min(ys) if ys else None


@dataclass(frozen=True)
class Archive:
    """One world. Everything that decides an outcome, and nothing that does not."""
    n_records: int
    create_years: Tuple[int, ...]
    breaks: Break
    horizon: int = 50
    retention_years: int = 30
    advisory_lead: int = 5                      # years of warning before a break; negative means after
    capacity_per_year: int = 30                 # renewal operations a year
    tsa_lag: int = 0                            # the timestamp authority adopts the new algorithm this late
    tsa_outage: Optional[Tuple[int, int]] = None
    order: str = "oldest-first"
    start_sig: str = "ecdsa-p256"
    start_hash: str = "sha256"
    next_sig: str = "ml-dsa-65"
    next_hash: str = "sha3-512"

    def learns_at(self, alg_year):
        return None if alg_year is None else alg_year - self.advisory_lead

    def tsa_down(self, y):
        o = self.tsa_outage
        return o is not None and o[0] <= y <= o[1]


# ----------------------------------------------------------------------------- renewal policies
def no_renewal(ar, year, state):
    return None


def periodic(every):
    def pol(ar, year, state):
        return (ar.next_sig, ar.next_hash) if year and year % every == 0 else None
    return pol


def on_warning(ar, year, state):
    """RFC 4998's intent: renew before the algorithms you depend on weaken."""
    for alg, b in list(ar.breaks.signature.items()) + list(ar.breaks.hash.items()):
        if b is not None and year >= b - ar.advisory_lead and year < b:
            return (ar.next_sig, ar.next_hash)
    return None


def on_deadline(year_due):
    """A published date, whatever the break year: NIST IR 8547's shape."""
    def pol(ar, year, state):
        return (ar.next_sig, ar.next_hash) if year >= year_due else None
    return pol


def after_break(ar, year, state):
    """Renew once the break has happened. Too late by construction; kept as a control."""
    f = ar.breaks.first()
    return (ar.next_sig, ar.next_hash) if f is not None and year >= f else None


POLICIES = {"no-renewal": no_renewal, "periodic-5": periodic(5), "periodic-10": periodic(10),
            "on-warning": on_warning, "deadline-5": on_deadline(5), "after-break": after_break}

# Which records a renewal budget is spent on. Oldest-first is the obvious implementation and is what the
# benchmark does; it is also wasteful, because the oldest records are the ones whose retention is closest
# to expiring, and a record that expires before the break never needed renewing. Risk-first spends the
# budget on records that are still at risk, longest remaining retention first.
# Newest-first uses neither the break year nor the retention period. With one break and one retention period
# for all records it is optimal (Theorem I3 in `docs/INTEGRITY_THEORY.md`).
ORDERS = ("oldest-first", "risk-first", "newest-first")


# ----------------------------------------------------------------------------- the model
def run(ar, policy):
    """Replay the archive and return, per record, its evidence chain and what became of it."""
    chains = {}                                  # rid -> list of (year, sig, hash)
    created = {}
    pending = []                                 # records waiting for a renewal operation
    unavailable = set()                          # records whose renewal could not be issued
    for y in range(ar.horizon):
        for c in ar.create_years:
            if c == y:
                for i in range(ar.n_records // len(ar.create_years)):
                    rid = f"{y}-{i:04d}"
                    created[rid] = y
                    chains[rid] = [(y, ar.start_sig, ar.start_hash)]
        target = policy(ar, y, None)
        if target:
            z = ar.breaks.first()
            if ar.order == "risk-first":
                def key(r):
                    expires = created[r] + ar.retention_years
                    at_risk = z is None or expires > z
                    return (not at_risk, -expires, r)     # at-risk first, longest retention first
            elif ar.order == "newest-first":
                def key(r):
                    return (-created[r], r)
            else:
                def key(r):
                    return (created[r], r)
            want = [rid for rid in sorted(chains, key=key) if chains[rid][-1][1:] != target]
            pending = want
            budget = ar.capacity_per_year
            for rid in pending:
                if budget <= 0:
                    break
                # the timestamp authority must already offer the new algorithm, and be up
                tsa_ready = y >= _tsa_ready_year(ar, target)
                if ar.tsa_down(y) or not tsa_ready:
                    unavailable.add(rid)
                    continue
                unavailable.discard(rid)
                chains[rid] = chains[rid] + [(y, target[0], target[1])]
                budget -= 1
    return created, chains, unavailable


def _tsa_ready_year(ar, target):
    """The year the authority can issue a token under the new algorithms."""
    firsts = [b for b in list(ar.breaks.signature.values()) + list(ar.breaks.hash.values()) if b is not None]
    start = (min(firsts) - ar.advisory_lead) if firsts else 0
    return start + ar.tsa_lag


def continuity(ar, created, chain):
    """Does the chain carry the record from creation to the end of its retention with no gap?

    A link laid down in year y covers the record until the first year one of that link's algorithms
    becomes forgeable. The next link must exist by then. The last link must reach the end of retention.
    """
    end = created + ar.retention_years
    covered_to = None
    for (y, sig, h) in chain:
        falls = [b for b in (ar.breaks.signature.get(sig), ar.breaks.hash.get(h)) if b is not None]
        valid_until = min(falls) if falls else ar.horizon
        if y >= valid_until:                     # laid down too late to be worth anything
            continue
        if covered_to is None:
            if y > created:                      # the first link must exist at creation
                return False, created
            covered_to = valid_until
        elif y < covered_to:
            # strictly before: a link laid down in the year an algorithm becomes forgeable proves
            # nothing, because a forger could have produced the same thing that year
            covered_to = max(covered_to, valid_until)
        else:
            return False, covered_to             # a gap between links
        if covered_to >= end:
            return True, end
    return (covered_to is not None and covered_to >= end), (covered_to or created)


def evaluate(ar, policy_name, attacked_share=0.05):
    """Every outcome the directive asks to be separated, over one archive.

    **False rejection and false acceptance are the same structural event seen by two verifiers.** A record
    whose chain has a gap cannot be proved to predate the break; a forgery made after the break cannot be
    shown not to. A strict verifier, which demands an unbroken chain, turns every gap into a false
    rejection and accepts no forgery. A lenient verifier, which accepts any signature that checks under an
    algorithm it has not yet deprecated, rejects nothing genuine and accepts every forgery over a gap.
    Reporting one number for "errors" hides which verifier is assumed, so both are reported.
    """
    policy = POLICIES[policy_name]
    created, chains, unavailable = run(ar, policy)
    n = len(created)
    intact = {rid: continuity(ar, created[rid], chains[rid])[0] for rid in chains}
    kept = sum(intact.values())
    gaps = n - kept
    f = ar.breaks.first()
    n_attacked = max(1, int(round(n * attacked_share))) if f is not None else 0
    # A forger targets records whose chain has a gap; where none has one, there is nothing to forge over.
    forgeable = [rid for rid in sorted(chains) if not intact[rid]]
    forged_accepted = min(n_attacked, len(forgeable))
    return {
        "records": n,
        # strict verifier: demands an unbroken chain
        "genuine_accepted_strict": kept / n if n else 0.0,
        "false_rejection_strict": gaps / n if n else 0.0,
        "false_acceptance_strict": 0.0,
        # lenient verifier: accepts any signature under a not-yet-deprecated algorithm
        "genuine_accepted_lenient": 1.0,
        "false_rejection_lenient": 0.0,
        "false_acceptance_lenient": (forged_accepted / n_attacked) if n_attacked else 0.0,
        # structural, verifier-independent
        "evidence_continuity": kept / n if n else 0.0,
        "verification_availability": (n - len(unavailable)) / n if n else 0.0,
        "authenticity_preserved": sum(1 for rid in chains if intact[rid] and rid not in unavailable) / n
                                  if n else 0.0,
        "renewal_operations": sum(len(c) - 1 for c in chains.values()),
        "first_break": f,
    }


# ----------------------------------------------------------------------------- the closed form
def analytic_exact(ar, policy_name):
    """The fraction with an unbroken chain, by counting rather than replay, honouring the renewal order.

    Arithmetic over (creation years x renewal years), with no record objects and no replay: the archive is
    carried as a count of not-yet-renewed records per creation year. It equals `evaluate(...)
    ["evidence_continuity"]` under the assumptions of Theorem I1 in `docs/INTEGRITY_THEORY.md`: distinct
    creation years, only the starting algorithms can break, and every retention period ends within the
    horizon. The proof is that records of one creation year are exchangeable and both renewal orders sort
    by creation year first, so the replay's state lumps exactly onto the per-year counts.

    Two defects were fixed here under PAL-16: post-break renewal years gave their whole budget to the
    cohort created that year, although older unrenewed records are ahead of it in the queue; and the
    `after-break` schedule ignored whether the timestamp authority was ready.
    """
    z = ar.breaks.first()
    per_year = ar.n_records // len(ar.create_years) if ar.create_years else 0
    cohorts = [c for c in ar.create_years if 0 <= c < ar.horizon]
    n = per_year * len(cohorts)
    if not n:
        return 0.0
    if z is None:
        return 1.0
    ready = _tsa_ready_year(ar, (ar.next_sig, ar.next_hash))
    order = [c for c in _order(ar, z) if c in cohorts]
    outstanding = {c: per_year for c in cohorts}
    covered = {c: 0 for c in cohorts}
    for y in sorted(_all_renewal_years(ar, policy_name, ready)):
        budget = ar.capacity_per_year
        for c in order:
            if budget <= 0:
                break
            if c > y:
                continue
            take = min(budget, outstanding[c])
            outstanding[c] -= take
            budget -= take
            # A link helps if it is laid before the break on a record that predates the break, or in the
            # creation year of a record born at or after it. Any other renewal spends budget for nothing.
            if (c < z and y < z) or (c >= z and y == c):
                covered[c] += take
    kept = sum(per_year if (c < z and c + ar.retention_years <= z) else covered[c] for c in cohorts)
    return kept / n


def _all_renewal_years(ar, policy_name, ready):
    """Every year in which the policy can issue renewals, including after the break."""
    z = ar.breaks.first()
    if policy_name == "no-renewal":
        ys = ()
    elif policy_name == "after-break":
        ys = range(z, ar.horizon) if z is not None else ()
    elif policy_name == "on-warning":
        falls = [b for b in list(ar.breaks.signature.values()) + list(ar.breaks.hash.values()) if b is not None]
        ys = {y for b in falls for y in range(b - ar.advisory_lead, b)}
    elif policy_name.startswith("deadline-"):
        ys = range(int(policy_name.rsplit("-", 1)[1]), ar.horizon)
    elif policy_name.startswith("periodic-"):
        every = int(policy_name.rsplit("-", 1)[1])
        ys = (y for y in range(ar.horizon) if y > 0 and y % every == 0)
    else:
        raise ValueError(policy_name)
    return {y for y in ys if max(ready, 0) <= y < ar.horizon and not ar.tsa_down(y)}


def _order(ar, z):
    if ar.order == "risk-first":
        return sorted(ar.create_years,
                      key=lambda c: (c + ar.retention_years <= z, -(c + ar.retention_years), c))
    return sorted(ar.create_years, reverse=ar.order == "newest-first")


def _renewal_years(ar, policy_name, z, ready):
    """The years in which a renewal operation can actually be issued, before the break."""
    return sorted(y for y in _all_renewal_years(ar, policy_name, ready) if y < z)


def analytic_kept(ar, policy_name):
    """The fraction of records whose chain has no gap, by arithmetic rather than replay.

    With one break at year `z`, a policy that starts renewing at year `s`, and a capacity of `k` records a
    year, the archive renews `k * (z - s)` records before the break and loses the rest. The whole integrity
    result is this expression wherever one break dominates, which is what Phase D was asked to check.
    """
    z = ar.breaks.first()
    if z is None:
        return 1.0
    per_year = ar.n_records // len(ar.create_years) if ar.create_years else 0
    expired = sum(per_year for c in ar.create_years if c + ar.retention_years <= z)
    if policy_name in ("no-renewal", "after-break"):
        return expired / ar.n_records if ar.n_records else 1.0
    ready = _tsa_ready_year(ar, (ar.next_sig, ar.next_hash))
    if policy_name == "on-warning":
        start = max(z - ar.advisory_lead, ready, 0)
        years = max(0, z - start)                 # one renewal batch a year, every year from `start`
    elif policy_name.startswith("deadline-"):
        start = max(int(policy_name.rsplit("-", 1)[1]), ready, 0)
        years = max(0, z - start)
    elif policy_name.startswith("periodic-"):
        # a periodic policy renews only on its own years, not every year: count them
        every = int(policy_name.rsplit("-", 1)[1])
        start = max(ready, 0)
        years = sum(1 for y in range(start, z) if y > 0 and y % every == 0)
    else:
        return None
    if not ar.n_records:
        return 1.0
    # Retention expiry is not a loss. A record created in year c needs coverage only to c + R, so where
    # c + R <= z the break arrives after the archive stopped having to prove anything about it. The
    # original closed form ignored this and undercounted by exactly those records.
    per_year = ar.n_records // len(ar.create_years)
    safe_by_expiry = sum(per_year for c in ar.create_years if c + ar.retention_years <= z)
    at_risk = ar.n_records - safe_by_expiry
    renewed = min(at_risk, ar.capacity_per_year * years)
    return (safe_by_expiry + renewed) / ar.n_records
