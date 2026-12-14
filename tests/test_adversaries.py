"""The adversaries added in 0.9.0, the X sweep and the harm measure."""
from dataclasses import replace

import pytest

from palimpsest import conf
from palimpsest.conf import HALF_LIVES, MLKEM, X25519, X_GRID

SC = [s for s in conf.named("ledger-jp") if s.name == "x25519-early"][0]
SCHEMES = ["c0_x25519", "c1_x25519_rewrap", "c3_xwing_combiner", "c4_policy_migrate"]


@pytest.mark.parametrize("scheme", SCHEMES)
def test_defaults_are_unchanged_by_the_new_fields(scheme):
    a = conf.run_one(SC, scheme)["metrics"]
    b = conf.run_one(replace(SC, downgrade_share=0.0, adaptive_backups=0), scheme)["metrics"]
    assert a["exposed_share"] == b["exposed_share"] and a["owner_availability"] == b["owner_availability"]


@pytest.mark.parametrize("scheme", SCHEMES)
def test_exposed_by_x_matches_the_pack_period_and_grows_with_x(scheme):
    m = conf.run_one(SC, scheme)["metrics"]
    assert m["exposed_by_x"][10] == m["exposed_share"]                 # ledger-jp: sensitivity 10 years
    v = [m["exposed_by_x"][x] for x in X_GRID]
    assert v == sorted(v) and all(0 <= x <= 1 for x in v)


@pytest.mark.parametrize("scheme", SCHEMES)
def test_harm_falls_as_value_decays_faster(scheme):
    m = conf.run_one(SC, scheme)["metrics"]
    h = [m["harm_by_half_life"][k] for k in sorted(HALF_LIVES)]
    assert h == sorted(h)                                              # shorter half-life, less value left
    assert h[-1] <= m["exposed_by_x"][X_GRID[-1]] + 1e-9               # harm never exceeds "everything is sensitive"


def test_downgrade_only_affects_transfers_not_the_archive():
    sc = replace(SC, downgrade_share=1.0, transit_capture=1.0, backup_years=())
    a = conf.run_one(sc, "c3_xwing_combiner")
    b = conf.run_one(replace(sc, downgrade_share=0.0), "c3_xwing_combiner")
    assert a["metrics"]["exposed_share"] > b["metrics"]["exposed_share"] == 0
    assert a["metrics"]["final_kems"] == b["metrics"]["final_kems"]     # stored records keep the hybrid wrap
    assert a["metrics"]["owner_availability"] == 1.0
    assert a["metrics"]["kem_ops_per_record"] == b["metrics"]["kem_ops_per_record"]   # not the archive's cost


def test_downgrade_cannot_hurt_a_scheme_that_already_uses_x25519():
    sc = replace(SC, transit_capture=1.0, backup_years=())
    a = conf.run_one(replace(sc, downgrade_share=1.0), "c0_x25519")["metrics"]["exposed_share"]
    assert a == conf.run_one(sc, "c0_x25519")["metrics"]["exposed_share"]


def test_adaptive_backups_pick_years_and_are_at_least_as_bad_as_fixed_ones():
    sc = replace(SC, backup_years=(), adaptive_backups=2, transit_capture=0.0)
    c = conf.run_one(sc, "c4_policy_migrate")
    assert len(c["backup_years"]) == 2 and all(1 <= y < 30 for y in c["backup_years"])
    fixed = max(conf.run_one(replace(sc, backup_years=(y,), adaptive_backups=0), "c4_policy_migrate")
                ["metrics"]["exposed_share"] for y in range(1, 30))
    assert c["metrics"]["exposed_share"] >= fixed - 1e-12
    assert conf.run_one(sc, "c4_policy_migrate")["backup_years"] == c["backup_years"]      # deterministic


def test_adaptive_adversary_targets_the_scheme_it_faces():
    sc = replace(SC, backup_years=(), adaptive_backups=1, transit_capture=0.0)
    assert conf.run_one(sc, "c4_policy_migrate")["backup_years"] != conf.run_one(sc, "c1_x25519_rewrap")["backup_years"]
