"""Deliberately broken schemes, used to test whether Palimpsest detects known faults (mutation testing).

Each mutant changes one thing in a reference scheme. A useful benchmark should score every
mutant that is really less safe or less available differently from its parent."""
from contextlib import contextmanager

from palimpsest.schemes import S3Timed, Ers


@contextmanager
def patched(obj, name, fn):
    """Shadow a method of a (frozen) Scenario instance for the duration of one call."""
    object.__setattr__(obj, name, fn)
    try:
        yield
    finally:
        object.__delattr__(obj, name)


class M1NoDeprecationCheck(S3Timed):
    """S3t whose verifier forgets the rule 'a renewal must come before the previous layer's deprecation'."""
    name = "m1_no_dep_check"

    def verify(self, content, claimed, ev, t):
        with patched(self.sc, "layer_dep", lambda alg, hid: None):
            return super().verify(content, claimed, ev, t)


class M2NoFinalDeadCheck(S3Timed):
    """S3t whose verifier accepts a chain whose newest layer is already dead."""
    name = "m2_no_final_dead"

    def verify(self, content, claimed, ev, t):
        with patched(self.sc, "layer_dead", lambda alg, hid, tt: False):
            return super().verify(content, claimed, ev, t)


class M3NeverRenew(S3Timed):
    """S3t whose operator never renews (yearly maintenance is skipped)."""
    name = "m3_never_renew"

    def step(self, year):
        pass


class M4AcceptAll(S3Timed):
    """Verifier that accepts every claim."""
    name = "m4_accept_all"

    def verify(self, content, claimed, ev, t):
        return True


class M5RejectAll(S3Timed):
    """Verifier that rejects every claim."""
    name = "m5_reject_all"

    def verify(self, content, claimed, ev, t):
        return False


class M6SlowRenewal(S3Timed):
    """S3t whose operator renews at most 5 records a year whatever the scenario capacity."""
    name = "m6_slow_renewal"

    def step(self, year):
        cap = self.sc.capacity_per_year
        object.__setattr__(self.sc, "capacity_per_year", min(cap, 5))
        try:
            super().step(year)
        finally:
            object.__setattr__(self.sc, "capacity_per_year", cap)


class M7OffByOne(S3Timed):
    """S3t whose verifier allows a renewal made in the deprecation year itself (>= becomes >)."""
    name = "m7_off_by_one"

    def verify(self, content, claimed, ev, t):
        orig = self.sc.layer_dep

        def shifted(alg, hid):
            d = orig(alg, hid)
            return None if d is None else d + 1
        with patched(self.sc, "layer_dep", shifted):
            return super().verify(content, claimed, ev, t)


class M8ErsNoRenewal(Ers):
    """RFC 4998 archive whose operator never renews timestamps or hash trees."""
    name = "m8_ers_no_renewal"

    def step(self, y):
        pass


MUTANTS = {
    "m1_no_dep_check": ("s3t_resign_timed", M1NoDeprecationCheck, "safety"),
    "m2_no_final_dead": ("s3t_resign_timed", M2NoFinalDeadCheck, "safety"),
    "m3_never_renew": ("s3t_resign_timed", M3NeverRenew, "availability"),
    "m4_accept_all": ("s3t_resign_timed", M4AcceptAll, "safety"),
    "m5_reject_all": ("s3t_resign_timed", M5RejectAll, "availability"),
    "m6_slow_renewal": ("s3t_resign_timed", M6SlowRenewal, "availability"),
    "m7_off_by_one": ("s3t_resign_timed", M7OffByOne, "safety"),
    "m8_ers_no_renewal": ("ers_rfc4998", M8ErsNoRenewal, "availability"),
}
