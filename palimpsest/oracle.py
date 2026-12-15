"""An independent event-ledger oracle for confidentiality (H1).

This module computes, from first principles, which records an adversary can read. It exists so that the
benchmark's answer can be checked against something that was written separately: it imports nothing from
`palimpsest.conf`, calls no scheme class, performs no cryptography, and knows nothing about how the simulator
is organised. It is a ledger of events and a set of rules over them:

* A record created in year `y` is wrapped under whatever key-establishment algorithm the policy uses that year.
* A copy of the object as it was at some moment is taken by the adversary at a transit event or a backup event.
  A copy keeps the wrap it had when it was taken; re-wrapping the archive later does not reach it.
* A copy is readable from the first year in which **every component** of its wrapping algorithm is broken.
  A hybrid of two components is readable only when both are.
* A record is **exposed** if some copy of it becomes readable strictly before `created + sensitivity_years`.
  Equality is not exposure: content that stops being sensitive in the year it is read was not lost.

Everything else — capacity, warning leads, downgrades — enters only through which wrap a copy carries.

The oracle is used three ways: on hand-worked cases small enough to check by eye; against the simulator on
conditions where capture is certain or impossible, so that no random draw can differ between the two; and as
the scorer for the baseline decision rules in `palimpsest.rules`, which must not be scored by the thing they
are being compared with.
"""
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

# Component algorithms. A wrap names the components it depends on; it is readable when all of them are broken.
COMPONENTS = {
    "x25519": ("x25519",),
    "ml-kem-768": ("ml-kem-768",),
    "x-wing-combiner": ("x25519", "ml-kem-768"),
}


@dataclass(frozen=True)
class Case:
    """One world, described without reference to any simulator object."""
    create_years: Tuple[int, ...]
    records_per_year: int
    sensitivity_years: int
    breaks: Dict[str, Optional[int]]               # component -> first year it is broken, None: never
    advisory_lead: int = 0                         # the operator learns `lead` years before the break
    capacity_per_year: int = 10 ** 9
    transit: bool = True                           # every transfer is copied by the adversary
    backup_years: Tuple[int, ...] = ()
    downgrade_years: Tuple[int, ...] = ()          # transfers in these years are negotiated down to x25519
    horizon: int = 60
    # Partial deployment (H2). `peer_support[y]` is the share of that year's transfers whose peer can do
    # post-quantum key establishment; None means every peer can. What happens to the rest is
    # `on_incompatible`: "downgrade" sends under x25519, "refuse" does not send at all, so the record is
    # never accepted and counts as undelivered rather than as protected. The share is an ASSUMPTION: no
    # deployment survey is used anywhere in this repository.
    peer_support: Optional[Tuple[float, ...]] = None
    on_incompatible: str = "downgrade"
    # PAL-11. The dominance theorem needs three assumptions; these two switches drop one each, so that the
    # conditions under which the theorem fails can be exhibited rather than only described.
    # `capture_rule`: "always" is assumption A2, the copy schedule does not depend on the policy. "pq-only"
    # drops it: an adversary that retains a transfer only when it carries post-quantum key establishment,
    # because that is what looks worth keeping.
    # `combiner`: "sound" is the lattice assumption, a hybrid is readable only when every component is
    # broken. "unsound" drops it: a combiner that leaks the shared secret when any component falls, which is
    # what a badly built one does.
    capture_rule: str = "always"
    combiner: str = "sound"

    def captured(self, wrap):
        return self.capture_rule != "pq-only" or "ml-kem-768" in COMPONENTS[wrap]

    def capable(self, year, index):
        """Deterministic, so that every policy meets the same peers in the same order."""
        if self.peer_support is None:
            return True
        share = self.peer_support[min(year, len(self.peer_support) - 1)]
        return index < round(share * self.records_per_year)

    def broken(self, comp, t):
        b = self.breaks.get(comp)
        return b is not None and t >= b

    def readable(self, wrap, t):
        parts = COMPONENTS[wrap]
        if self.combiner == "unsound":
            return any(self.broken(c, t) for c in parts)
        return all(self.broken(c, t) for c in parts)

    def learned(self, wrap, y):
        """The operator distrusts a wrap once any component of it is known to be heading for a break."""
        return any(self.breaks.get(c) is not None and y >= self.breaks[c] - self.advisory_lead
                   for c in COMPONENTS[wrap])


@dataclass
class Policy:
    """What the archive does, as two functions of the year. Written out rather than inherited, so that a
    policy here cannot accidentally share code with the scheme it stands for."""
    name: str
    new_wrap: object                               # (case, year) -> wrap name for records created that year
    rewrap_to: object = None                       # (case, year) -> wrap name to re-wrap towards, or None


def _never(case, year):
    return None


POLICIES = {
    "always-x25519": Policy("always-x25519", lambda c, y: "x25519", _never),
    "always-ml-kem": Policy("always-ml-kem", lambda c, y: "ml-kem-768", _never),
    "always-hybrid": Policy("always-hybrid", lambda c, y: "x-wing-combiner", _never),
    "react-on-warning": Policy(
        "react-on-warning",
        lambda c, y: "x-wing-combiner" if c.learned("x25519", y) else "x25519",
        lambda c, y: "x-wing-combiner" if c.learned("x25519", y) else None),
}


def policy_migrate(migrate_year):
    """X25519 until a declared date, then the hybrid, re-wrapping what is distrusted."""
    return Policy(f"migrate-at-{migrate_year}",
                  lambda c, y: "x-wing-combiner" if y >= migrate_year else "x25519",
                  lambda c, y: "x-wing-combiner" if y >= migrate_year else None)


def ledger(case, policy):
    """Replay the world and return every copy the adversary holds, as (taken_year, channel, rid, wrap)."""
    store = {}                                     # rid -> wrap currently in the archive
    created = {}                                   # every record the archive was asked to accept
    undelivered = set()
    copies = []
    for y in range(case.horizon):
        if y in case.create_years:                 # new records arrive and are transferred in
            for i in range(case.records_per_year):
                rid = f"{y}-{i:04d}"
                created[rid] = y                   # intended, whether or not the transfer succeeds
                want = policy.new_wrap(case, y)
                ok = case.capable(y, i) or want == "x25519"
                if not ok and case.on_incompatible == "refuse":
                    undelivered.add(rid)           # never accepted: not exposed, and not available either
                    continue
                store[rid] = want
                if case.transit:
                    # the transfer itself may be negotiated down; the stored copy keeps the strong wrap
                    sent = "x25519" if (y in case.downgrade_years or not ok) else want
                    if case.captured(sent):
                        copies.append((y, "transit", rid, sent))
        target = policy.rewrap_to(case, y) if policy.rewrap_to else None
        if target:                                 # maintenance: re-wrap what is distrusted, within capacity
            # Oldest record first. Until this was fixed the order was `sorted(store)`, which sorts the record
            # ids as strings, so "10-0000" came before "2-0000" and the archive renewed its eleventh year
            # before its third. Nothing in the model intends that; it was an artefact of how an id is
            # written. It is visible only where capacity drains a creation year part-way and a copy is taken
            # mid-drain, which is the same narrow regime as everything else in this corner, but it is a
            # defect in the thing every other result is checked against, so it is fixed and everything that
            # depends on it has been regenerated.
            todo = [rid for rid in sorted(store, key=lambda r: (created[r], r))
                    if store[rid] != target and case.learned(store[rid], y)]
            for rid in todo[:case.capacity_per_year]:
                store[rid] = target
        if y in case.backup_years:                 # the whole archive as it stands now
            for rid in sorted(store):
                if case.captured(store[rid]):
                    copies.append((y, "backup", rid, store[rid]))
    return created, copies, undelivered


def exposure(case, policy):
    """Which records are exposed, and when. No cryptography, no simulator."""
    created, copies, undelivered = ledger(case, policy)
    first = {}                                     # rid -> (year readable, channel)
    for taken, channel, rid, wrap in copies:
        for t in range(max(taken, 0), case.horizon):
            if case.readable(wrap, t):
                if rid not in first or t < first[rid][0]:
                    first[rid] = (t, channel)
                break
    exposed = {rid: v for rid, v in first.items() if v[0] < created[rid] + case.sensitivity_years}
    n = len(created)
    return {"n_records": n, "n_copies": len(copies), "exposed": exposed, "decrypted": first,
            "undelivered": len(undelivered), "delivered_share": (n - len(undelivered)) / n if n else 0.0,
            "exposed_share": len(exposed) / n if n else 0.0,
            "exposed_transit": sum(1 for v in exposed.values() if v[1] == "transit") / n if n else 0.0,
            "exposed_backup": sum(1 for v in exposed.values() if v[1] == "backup") / n if n else 0.0,
            "first_exposure_year": min((v[0] for v in exposed.values()), default=None)}
