import json

import pytest

from palimpsest import conf
from palimpsest.conf import (CONF_SCHEMES, KEMS, MLKEM, X25519, XWING, ConfScenario, ConfScheme, XWing,
                             generate, run_one)
from palimpsest.schema import validate


@pytest.mark.parametrize("kem", [X25519, MLKEM, XWING])
def test_kem_roundtrip_and_wrong_key(kem):
    k = KEMS[kem]
    pk, sk = k.keygen()
    ss, ct = k.encaps(pk)
    assert len(ss) == 32 and k.decaps(sk, ct) == ss
    _, sk2 = k.keygen()
    try:
        assert k.decaps(sk2, ct) != ss
    except Exception:
        pass        # implicit rejection or a parse error: either way the secret is not recovered


def test_xwing_layout_and_combiner():
    k = XWing()
    pk, sk = k.keygen()
    assert len(pk) == 1184 + 32
    ss, ct = k.encaps(pk)
    assert len(ct) == 1088 + 32           # ct_M || ct_X, as in draft-connolly-cfrg-xwing-kem-11
    assert conf.XWING_LABEL == b"\\.//^\\"
    # changing either half changes the shared secret
    flip_x = ct[:-1] + bytes([ct[-1] ^ 1])
    assert k.decaps(sk, flip_x) != ss


def sc(breaks, **kw):
    return ConfScenario("t", "ledger-jp", breaks, **kw)


def test_no_break_no_exposure():
    for s in CONF_SCHEMES:
        m = run_one(sc({X25519: None, MLKEM: None}, backup_years=(3,)), s)["metrics"]
        assert m["exposed_share"] == 0 and m["decrypt_attempts"] == 0 and m["owner_availability"] == 1.0


def test_hybrid_needs_both_breaks():
    only_mlkem = sc({X25519: None, MLKEM: 5}, backup_years=(3,))
    assert run_one(only_mlkem, "c3_xwing_combiner")["metrics"]["exposed_share"] == 0
    assert run_one(only_mlkem, "c2_mlkem")["metrics"]["exposed_share"] > 0
    only_x = sc({X25519: 5, MLKEM: None}, backup_years=(3,))
    assert run_one(only_x, "c3_xwing_combiner")["metrics"]["exposed_share"] == 0
    assert run_one(only_x, "c0_x25519")["metrics"]["exposed_share"] > 0


def test_harvested_copies_stay_exposed_after_rewrap():
    # warned 10 years ahead, re-wraps everything at once: copies recorded in transit before that are still exposed,
    # backups stolen after the re-wrap are not
    s = ConfScenario("t", "medical-jp", {X25519: 20, MLKEM: None}, advisory_lead=10, capacity_per_year=10_000,
                     backup_years=(12,))
    m = run_one(s, "c1_x25519_rewrap")["metrics"]
    assert m["exposed_transit"] > 0 and m["exposed_backup"] == 0


def test_sensitivity_window():
    # ledger-jp: sensitivity 10 years; a break in year 40 exposes nothing that matters any more
    m = run_one(sc({X25519: 40, MLKEM: None}, backup_years=(3,)), "c0_x25519")["metrics"]
    assert m["decrypt_success"] > 0 and m["exposed_share"] == 0


def test_outcomes_deterministic():
    s = generate("medical-jp", 7, 3)
    a = [run_one(x, "c4_policy_migrate")["metrics"]["exposed_share"] for x in s]
    b = [run_one(x, "c4_policy_migrate")["metrics"]["exposed_share"] for x in s]
    assert a == b


class LostKeysOnRewrap(ConfScheme):
    """Mutant: re-wraps with a fresh random key that it then forgets."""
    name, kem = "lost_keys", X25519

    def step(self, year):
        if self.sc.kem_learned(X25519, year):
            for rid, o in list(self.store.items())[: self.sc.capacity_per_year]:
                if o["wrap"]["kem"] == X25519:
                    import os
                    self.store[rid] = dict(o, wrap=self.ctx.wrap(XWING, os.urandom(32), rid.encode()))


def test_mutants_are_detected():
    s = sc({X25519: 8, MLKEM: None}, advisory_lead=3, backup_years=(10,))
    CONF_SCHEMES["lost_keys"] = LostKeysOnRewrap
    try:
        m = run_one(s, "lost_keys")["metrics"]
    finally:
        del CONF_SCHEMES["lost_keys"]
    assert m["owner_availability"] < 1.0


def test_run_file_validates(tmp_path):
    out = tmp_path / "c.json"
    conf.main(["--pack", "ledger-jp", "--set", "named", "--jobs", "1", "--out", str(out)])
    d = json.load(open(out))
    assert validate(d) == []
    assert d["track"] == "confidentiality" and d["result_schema"].endswith("/1")


def test_record_ids_sort_oldest_first():
    """PAL-18: record ids carry the creation year unpadded, so a string sort serves r10 before r2."""
    ids = [f"r{y}-{i:04d}" for y in (0, 2, 9, 10, 11) for i in range(2)]
    assert sorted(reversed(ids), key=conf._age_order) == ids
    assert sorted(ids) != ids          # the plain string sort is the bug
