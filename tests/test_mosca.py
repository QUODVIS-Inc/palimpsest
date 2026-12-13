"""The simulator against Mosca's inequality (X + Y > Z), where a closed form exists.

Setting: every transfer is recorded, no backup is stolen, a quantum computer breaks X25519 in year Z and nothing
else breaks. A record created in year c under X25519 is then exposed exactly when Z < c + X (X: how long it stays
sensitive). With migration of new records to the hybrid in year M (Y = M years of migration), some record is
exposed exactly when Z < (M - 1) + X: Mosca's 'X + Y > Z, then worry', with the last unprotected record made in
year M - 1. Re-wrapping cannot help here, because the copies were taken in transit before it.
"""
import pytest

from palimpsest import conf
from palimpsest.conf import MLKEM, X25519, ConfScenario
from palimpsest.packs import PACKS, Pack

YEARS = 15


def _pack(x):
    name = f"mosca-x{x}"
    PACKS[name] = Pack(name, "Mosca oracle", retention_years=5, sensitivity_years=x, records_per_year=2,
                       create_years=tuple(range(YEARS)), transit_capture=1.0, backup_thefts=0)
    return name


def _sc(pack, z, m):
    return ConfScenario(f"mosca-{pack}-z{z}-m{m}", pack, {X25519: z, MLKEM: None}, advisory_lead=0,
                        migrate_year=m, capacity_per_year=100, backup_years=(), seed=1)


@pytest.mark.parametrize("x", [1, 3, 8])
@pytest.mark.parametrize("z", [0, 2, 5, 9, 14, 20, 30])
def test_never_migrating_matches_closed_form(x, z):
    c = conf.run_one(_sc(_pack(x), z, None), "c0_x25519")
    expected = sum(1 for cy in range(YEARS) if z < cy + x) / YEARS
    assert c["metrics"]["exposed_share"] == pytest.approx(expected)


@pytest.mark.parametrize("x", [1, 3, 8])
@pytest.mark.parametrize("m", [0, 3, 6, 10])
@pytest.mark.parametrize("z", [0, 2, 5, 9, 14, 20])
def test_policy_migration_is_moscas_inequality(x, m, z):
    c = conf.run_one(_sc(_pack(x), z, m), "c4_policy_migrate")
    expected = sum(1 for cy in range(min(m, YEARS)) if z < cy + x) / YEARS
    assert c["metrics"]["exposed_share"] == pytest.approx(expected)
    worry = m > 0 and x + (m - 1) > z            # X + Y > Z with Y = M - 1 (the last X25519 record)
    assert (c["metrics"]["exposed_share"] > 0) == worry


def test_hybrid_from_start_is_never_exposed_by_a_quantum_computer():
    for z in (0, 5, 20):
        assert conf.run_one(_sc(_pack(8), z, None), "c3_xwing_combiner")["metrics"]["exposed_share"] == 0
