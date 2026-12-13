from dataclasses import asdict

from palimpsest import conf, priors, scenarios


def test_integrity_defaults_reproduce_the_development_set():
    a = [asdict(s) for s in priors.integrity(scenarios.DEV_SEED, 60)]
    b = [asdict(s) for s in scenarios.generate(scenarios.DEV_SEED, 60)]
    assert a == b


def test_confidentiality_defaults_reproduce_the_development_set():
    for pack in ("medical-jp", "ledger-jp"):
        assert [s.to_dict() for s in priors.confidentiality(pack, 2026, 60)] == \
               [s.to_dict() for s in conf.generate(pack, 2026, 60)]


def test_overrides_take_effect():
    s = priors.integrity(1, 50, classical_break=(3, 4), pq_break_prob=0.0, leads=(-1,))
    assert all(3 <= (x.break_years.get("ecdsa-p256") or x.hash_breaks.get("sha256")) <= 4 for x in s)
    assert all("ml-dsa-65" not in x.break_years and x.advisory_lead == -1 for x in s)
    t = priors.confidentiality("ledger-jp", 1, 30, pq_first_only=True)
    assert all(x.kem_breaks["ml-kem-768"] is not None and
               (x.kem_breaks["x25519"] is None or x.kem_breaks["ml-kem-768"] < x.kem_breaks["x25519"]) for x in t)
