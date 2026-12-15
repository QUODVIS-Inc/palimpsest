"""The decision rules Palimpsest is compared against (H1).

Each rule answers "is this archive at risk?" from metadata a planner has at the decision date. They differ in
what they are allowed to look at, and a comparison is only fair if the strongest of them gets the same inputs
as Palimpsest does. Each rule carries the scope its own authors claim for it; a counterexample to one is a
counterexample to that rule, not to deadline reasoning in general.

The three rules:

`mosca`      The deadline screen. Mosca's inequality: if the time to migrate X plus the time the content must
             stay secret Y exceeds the time until the break Z, there is a problem. Stated in
             doi:10.1109/MSP.2018.3761723 and used in this form by NIST IR 8547's migration dates and by most
             national roadmaps. Its declared scope is the organisation's own forward plan: it asks whether a
             migration finishes in time, and it says nothing about copies already in someone else's hands.

`inventory`  The deadline screen applied to the inventory rather than to the date. A declared migration date
             is not a completed migration: with a renewal capacity of c records a year and an inventory of n,
             the last record is re-wrapped about n/c years after the date. This is the rule a careful planner
             uses, and it is the strongest *deadline* comparator.

`analytic`   A transparent per-record calculation given the same observable metadata Palimpsest gets. For each
             creation year it writes down the wrap on each copy that leaves the archive's control — the
             transfer, and the archive's state at each backup — takes the earliest year all components of that
             wrap are broken, and calls the record exposed if that year falls inside its sensitive period.
             It is a few lines of arithmetic over (years x copies), not a simulation. It is here because if it
             matches the simulator, then whatever the simulator detects came from the inputs, not from
             simulating, and that has to be said plainly.

The rules are scored by `palimpsest.oracle`, never by the benchmark they are being compared with.
"""
import math

from .oracle import COMPONENTS

VERDICT = ("at-risk", "clear")


def _break_year(case, wrap):
    """The first year every component of `wrap` is broken, or None."""
    ys = [case.breaks.get(c) for c in COMPONENTS[wrap]]
    return None if any(y is None for y in ys) else max(ys)


def mosca(case, policy_migrate_year, **_ignored):
    """X + Y > Z, on the declared date. Sees: migration date, sensitivity period, assumed break year."""
    z = _break_year(case, "x25519")
    if z is None:
        return "clear", {"reason": "no break assumed for the classical component"}
    x, y = policy_migrate_year, case.sensitivity_years
    return ("at-risk" if x + y > z else "clear"), {"X": x, "Y": y, "Z": z, "X+Y": x + y}


def inventory(case, policy_migrate_year, **_ignored):
    """Mosca applied to the inventory: the migration finishes about n/c years after the declared date.
    Sees additionally: how many records are held and how many can be renewed a year."""
    z = _break_year(case, "x25519")
    if z is None:
        return "clear", {"reason": "no break assumed for the classical component"}
    # Only records already held when the migration starts need renewing; records created after it are
    # created under the new algorithm. Counting the whole archive would be a strawman.
    backlog = sum(case.records_per_year for c in case.create_years if c < policy_migrate_year)
    drain = math.ceil(backlog / case.capacity_per_year) if case.capacity_per_year and backlog else 0
    if backlog == 0:
        return ("at-risk" if policy_migrate_year + case.sensitivity_years > z else "clear"), \
               {"X": policy_migrate_year, "Y": case.sensitivity_years, "Z": z, "backlog": 0}
    # the last record renewed was created at the latest pre-migration year, so its window starts there
    last_old = max(c for c in case.create_years if c < policy_migrate_year)
    x = policy_migrate_year + drain
    y = case.sensitivity_years
    at_risk = x + y > z and z < last_old + y + drain
    return ("at-risk" if at_risk else "clear"), {"X": x, "Y": y, "Z": z, "backlog": backlog,
                                                 "drain_years": drain, "last_old_year": last_old}


def analytic(case, policy, **_ignored):
    """Per-record arithmetic over the copies that leave the archive's control. Sees everything Palimpsest sees.

    For each creation year there are at most 1 + |backups| copies: the transfer, and the archive's state at
    each backup. The record is exposed if the earliest year all components of any of those wraps are broken
    falls strictly inside its sensitive period. Returns a verdict and the predicted exposed share."""
    copies = _copy_wraps(case, policy)
    exposed = 0
    for c in case.create_years:
        # a copy cannot be read before it is taken, so its readable year is max(taken, break)
        ys = [max(taken, t) for taken, w in copies.get(c, []) if (t := _break_year(case, w)) is not None]
        if ys and min(ys) < c + case.sensitivity_years:
            exposed += case.records_per_year
    n = len(case.create_years) * case.records_per_year
    share = exposed / n if n else 0.0
    return ("at-risk" if share > 0 else "clear"), {"predicted_exposed_share": share,
                                                   "copies_per_record": {c: len(v) for c, v in sorted(copies.items())}}


def _copy_wraps(case, policy):
    """creation year -> the wrap on each copy that left the archive's control, in the order taken."""
    held, out = {}, {}
    for y in range(case.horizon):
        if y in case.create_years:
            held[y] = policy.new_wrap(case, y)
        target = policy.rewrap_to(case, y) if policy.rewrap_to else None
        if target:                                  # capacity drains the backlog oldest first
            budget = case.capacity_per_year
            for cy in sorted(held):
                if budget < case.records_per_year:
                    break
                if held[cy] != target and case.learned(held[cy], y):
                    held[cy] = target
                    budget -= case.records_per_year
        if y in case.create_years and case.transit:
            out.setdefault(y, []).append((y, "x25519" if y in case.downgrade_years else held[y]))
        if y in case.backup_years:
            for cy, wrap in held.items():
                out.setdefault(cy, []).append((y, wrap))
    return out


def analytic_fine(case, policy, **_ignored):
    """`analytic`, counting records rather than whole creation years.

    `analytic` moves a creation year's records to the new wrap only when a year's renewal budget covers the
    whole year's intake. That is exact whenever every record also left in a transfer, because the transfer
    copy is the weakest one and decides the outcome. It is wrong when there are no transfers and the budget
    is smaller than a year's intake: then a backup catches a creation year part re-wrapped, and rounding to
    whole years misstates the share by up to twenty points. This version carries, per creation year, how many
    records still hold the old wrap, which is still arithmetic over (years x copies) and not a simulation.

    It is the strongest baseline in this file: it is given exactly the metadata Palimpsest is given."""
    y = case.sensitivity_years
    old = {}                        # creation year -> records still on the original wrap
    wrap0, newwrap = {}, {}         # creation year -> original wrap, and the wrap re-wrapped records carry
    earliest = {}                   # creation year -> earliest readable year among copies, per sub-population
    def note(cy, wrap, count, taken):
        t = _break_year(case, wrap)
        if t is not None and count > 0:
            earliest.setdefault(cy, []).append((max(taken, t), count))
    for yr in range(case.horizon):
        if yr in case.create_years:
            wrap0[yr] = policy.new_wrap(case, yr)
            old[yr] = case.records_per_year
            if case.transit:
                note(yr, "x25519" if yr in case.downgrade_years else wrap0[yr], case.records_per_year, yr)
        target = policy.rewrap_to(case, yr) if policy.rewrap_to else None
        if target:
            budget = case.capacity_per_year
            for cy in sorted(old):
                if budget <= 0:
                    break
                if old[cy] and wrap0[cy] != target and case.learned(wrap0[cy], yr):
                    take = min(budget, old[cy])
                    old[cy] -= take
                    newwrap[cy] = target
                    budget -= take
        if yr in case.backup_years:
            for cy in sorted(wrap0):
                note(cy, wrap0[cy], old[cy], yr)
                if cy in newwrap:
                    note(cy, newwrap[cy], case.records_per_year - old[cy], yr)
    exposed = 0
    for cy in case.create_years:
        # a record is exposed if the earliest copy of *it* is readable in time; copies of a creation year are
        # pooled, so take the earliest readable year that covers at least one record of that year
        hits = sorted(earliest.get(cy, []))
        if hits and hits[0][0] < cy + y:
            covered = max(c for t, c in hits if t < cy + y)
            exposed += min(case.records_per_year, covered)
    n = len(case.create_years) * case.records_per_year
    share = exposed / n if n else 0.0
    return ("at-risk" if share > 0 else "clear"), {"predicted_exposed_share": share}


RULES = {"mosca": mosca, "inventory": inventory, "analytic": analytic, "analytic-fine": analytic_fine}
