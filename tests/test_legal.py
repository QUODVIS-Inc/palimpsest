from palimpsest.algs import ECDSA, MLDSA
from palimpsest.legal import legal_scenarios, YEAR0
from palimpsest.model import Scenario


def test_policy_date_overrides_margin():
    sc = Scenario("t", {ECDSA: 15}, verifier_margin=3, policy_dep=((ECDSA, 5),))
    assert sc.dep_year(ECDSA) == 5
    assert sc.deprecated(ECDSA, 5) and not sc.deprecated(ECDSA, 4)


def test_policy_without_break_still_deprecates():
    sc = Scenario("t", {}, policy_dep=((ECDSA, 7),))
    assert sc.dep_year(ECDSA) == 7 and sc.first_break() is None


def test_operator_follows_policy_only_when_asked():
    a = Scenario("a", {ECDSA: 20}, advisory_lead=0, policy_dep=((ECDSA, 6),), follow_policy=True)
    b = Scenario("b", {ECDSA: 20}, advisory_lead=0, policy_dep=((ECDSA, 6),))
    assert a.learned(ECDSA, 5) and a.cur_alg(5) == MLDSA
    assert not b.learned(ECDSA, 5) and b.cur_alg(5) == ECDSA


def test_old_scenarios_unchanged():
    sc = Scenario("t", {ECDSA: 15}, advisory_lead=2, verifier_margin=0)
    assert sc.dep_year(ECDSA) == 15 and sc.learned(ECDSA, 13) and not sc.learned(ECDSA, 12)


def test_legal_set_shape():
    scs = legal_scenarios()
    assert len(scs) == 5 * 10 * 3
    s = next(x for x in scs if x.name.startswith("nist-deprecate-2031|break2031"))
    assert s.break_years[ECDSA] == 2031 - YEAR0 and s.dep_year(ECDSA) == 2031 - YEAR0
    assert all(not x.follow_policy for x in scs if x.name.startswith("exact"))


def test_jurisdictions_point_to_known_profiles():
    from palimpsest.legal import JURISDICTIONS, PROFILES
    ids = {p[0] for p in PROFILES}
    assert all(pid in ids for _, _, pid in JURISDICTIONS)
    assert {j for j, _, _ in JURISDICTIONS} >= {"UK NCSC", "Japan NCO", "Canada Cyber Centre", "Australia ASD"}
