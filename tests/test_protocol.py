"""Protocol track: real sizes, a network model that behaves like one, and metrics that mean what they say."""
import pytest

from palimpsest import core, protocol
from palimpsest.protocol import HandshakeConfig


def test_sizes_are_measured_from_the_real_implementations():
    assert protocol.SIZES["kem"]["x25519"] == (32, 32)
    assert protocol.SIZES["kem"]["ml-kem-768"] == (1184, 1088)          # FIPS 203
    assert protocol.SIZES["sig"]["ml-dsa-65"][1] == 3309                # FIPS 204
    pk_h, ct_h = protocol.SIZES["kem"]["x-wing-combiner"]
    pk_x, ct_x = protocol.SIZES["kem"]["x25519"]
    pk_m, ct_m = protocol.SIZES["kem"]["ml-kem-768"]
    assert (pk_h, ct_h) == (pk_x + pk_m, ct_x + ct_m)                   # the hybrid carries both


def test_packets_round_up_and_shrink_with_the_mtu():
    assert protocol.packets(1, 1500) == 1
    assert protocol.packets(1460, 1500) == 1 and protocol.packets(1461, 1500) == 2
    assert protocol.packets(5000, 576) > protocol.packets(5000, 1500)


@pytest.mark.parametrize("cfg", protocol.REFERENCE, ids=lambda c: c.name)
def test_a_clean_link_always_succeeds_in_the_ideal_time(cfg):
    cond = {"loss": 0.0, "rtt_ms": 50, "mtu": 1500, "peer_pq": True}
    r = protocol.handshake(cfg, cond, 0)
    assert r["ok"] and r["ms"] == r["clean_ms"] == 50 * (1.5 + r["extra_round_trips"])


def test_bigger_handshakes_need_more_packets_and_more_round_trips():
    cond = {"loss": 0.0, "rtt_ms": 50, "mtu": 1500, "peer_pq": True}
    by = {c.name: protocol.handshake(c, cond, 0) for c in protocol.REFERENCE}
    assert by["classical"]["packets"] < by["hybrid-kem"]["packets"] < by["full-pq"]["packets"] \
        < by["full-pq-slh-dsa"]["packets"]
    assert by["classical"]["extra_round_trips"] == 0 and by["full-pq"]["extra_round_trips"] > 0
    assert by["full-pq-cached-cert"]["bytes"] < by["full-pq"]["bytes"]      # the certificate chain is the bulk


def test_loss_only_delays_and_never_speeds_up():
    cfg = protocol.REFERENCE[0]
    cond = {"loss": 0.0, "rtt_ms": 50, "mtu": 1500, "peer_pq": True}
    clean = protocol.handshake(cfg, cond, 1)["ms"]
    for seed in range(20):
        r = protocol.handshake(cfg, dict(cond, loss=0.2), seed)
        assert (not r["ok"]) or r["ms"] >= clean


def test_a_legacy_peer_either_fails_or_downgrades_and_that_is_recorded():
    cond = {"loss": 0.0, "rtt_ms": 50, "mtu": 1500, "peer_pq": False}
    strict = protocol.handshake([c for c in protocol.REFERENCE if c.name == "hybrid-kem"][0], cond, 0)
    fb = protocol.handshake([c for c in protocol.REFERENCE if c.name == "hybrid-kem-fallback"][0], cond, 0)
    assert not strict["ok"] and strict["reason"] == "no common configuration" and not strict["downgraded"]
    assert fb["ok"] and fb["downgraded"]
    classical = protocol.handshake([c for c in protocol.REFERENCE if c.name == "classical"][0], cond, 0)
    assert classical["ok"] and not classical["downgraded"]               # nothing to downgrade from


def test_summary_thresholds_and_ordering_on_a_small_run():
    d = protocol.run(protocol.REFERENCE, seeds=range(40))
    s = protocol.summarize(d)
    assert set(s) == {c.name for c in protocol.REFERENCE}
    # a bigger handshake tolerates no more loss than a smaller one, and is never faster
    assert s["full-pq-slh-dsa"]["first_try_rate_mean"] < s["full-pq"]["first_try_rate_mean"] \
        < s["hybrid-kem"]["first_try_rate_mean"] < s["classical"]["first_try_rate_mean"] + 1e-9
    assert s["full-pq"]["median_ms_clean"] > s["classical"]["median_ms_clean"]
    assert s["hybrid-kem"]["fails_with_legacy_peer"] and not s["hybrid-kem-fallback"]["fails_with_legacy_peer"]
    assert s["hybrid-kem-fallback"]["downgrade_rate_legacy_peer"] == 1.0
    for r in s.values():
        assert r["loss_tolerance"] is None or r["loss_tolerance"] in protocol.LOSS
        assert set(r["supervisory"]) == set(protocol.SUPERVISORY)


def test_the_track_has_its_own_kind_and_leaderboard():
    from palimpsest import tracks
    k = core.KINDS[("protocol", "config")]
    assert k.leaderboard == "STRESS_PROTOCOL.md" and k is tracks.CONFIG_PROTOCOL
    assert all(x.leaderboard != k.leaderboard for x in core.KINDS.values() if x is not k)
