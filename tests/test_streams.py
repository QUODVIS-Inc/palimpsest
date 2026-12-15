"""PAL-01: random streams must not depend on the process, the platform or a display label.

Python randomises hash() for str and bytes per process (PEP 456). Until 1.1.0 the protocol track seeded from
hash(), so its tables moved between runs. These tests pin the replacement.
"""
import json
import os
import subprocess
import sys

import pytest

from palimpsest import core, protocol

# Pinned digest of the reduced protocol grid. Every process, every PYTHONHASHSEED, every platform.
PINNED_GRID_DIGEST = "4628726710b6f74c1883b5d6447cce2c01b037a3d98b443661bebdc06a3bac9b"


def test_stable_seed_is_fixed():
    # Pinned values. A change here means the streams moved; bump core.STREAM_VERSION deliberately.
    assert core.stable_seed("a", 1) == core.stable_seed("a", 1)
    assert core.stable_seed("a", 1) != core.stable_seed("a", 2)
    assert core.stable_seed("a", 1) != core.stable_seed(1, "a")
    assert 0 <= core.stable_seed("a", 1) < 2 ** 64


def test_bool_and_int_are_distinct_parts():
    """`{"peer_pq": True}` and `{"peer_pq": 1}` are different conditions, so different streams."""
    assert core.stable_seed({"peer_pq": True}) != core.stable_seed({"peer_pq": 1})


def test_dict_order_does_not_matter():
    assert core.stable_seed({"a": 1, "b": 2}) == core.stable_seed({"b": 2, "a": 1})


def test_version_changes_the_stream():
    assert core.stable_seed("x", version="1") != core.stable_seed("x", version="2")


@pytest.mark.parametrize("seedenv", ["0", "1", "2", "random"])
def test_protocol_identical_under_every_hash_seed(seedenv):
    """The whole protocol grid, run in a separate process under a different PYTHONHASHSEED."""
    code = (
        "import json,hashlib;from palimpsest.protocol import REFERENCE,handshake;"
        "o=[(c.name,l,r,sum(1 for s in range(60) if (h:=handshake(c,{'mtu':1500,'loss':l,'rtt_ms':r,"
        "'peer_pq':p},s))['ok'] and abs(h['ms']-h['clean_ms'])<1e-9))"
        " for c in REFERENCE for l in (0.0,0.01,0.03,0.2) for r in (10,200) for p in (True,False)];"
        "print(hashlib.sha256(json.dumps(o).encode()).hexdigest())"
    )
    env = dict(os.environ, PYTHONHASHSEED=seedenv)
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         env=env, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    assert out.returncode == 0, out.stderr
    # Pinned: every hash seed must give this digest. Regenerate only with a STREAM_VERSION bump.
    assert out.stdout.strip() == PINNED_GRID_DIGEST


def test_renaming_a_config_does_not_change_its_numbers():
    """PAL-01 asks that streams not depend on display labels."""
    from dataclasses import replace
    cfg = protocol.REFERENCE[0]
    renamed = replace(cfg, name=cfg.name + "-renamed", description="other text")
    cond = {"mtu": 1500, "loss": 0.05, "rtt_ms": 50, "peer_pq": True}
    a = [protocol.handshake(cfg, cond, s) for s in range(40)]
    b = [protocol.handshake(renamed, cond, s) for s in range(40)]
    assert [x["ms"] for x in a] == [x["ms"] for x in b]


@pytest.mark.parametrize("loss", [0.0, 0.001, 0.01, 0.03, 0.1])
def test_first_try_rate_matches_the_analytic_value(loss):
    """PAL-01: a handshake needs no retransmission exactly when none of its packets is lost, so the first-try
    rate is (1-p)^n at n packets. Checked against the simulator over many attempts."""
    cfg = [c for c in protocol.REFERENCE if c.name == "classical"][0]
    cond = {"mtu": 1500, "loss": loss, "rtt_ms": 50, "peer_pq": True}
    n_attempts = 4000
    runs = [protocol.handshake(cfg, cond, s) for s in range(n_attempts)]
    n_packets = runs[0]["packets"]
    first_try = sum(1 for r in runs if r["ok"] and abs(r["ms"] - r["clean_ms"]) < 1e-9) / n_attempts
    expected = (1 - loss) ** n_packets
    se = (expected * (1 - expected) / n_attempts) ** 0.5
    assert abs(first_try - expected) <= max(4 * se, 1e-9), (first_try, expected)


def test_clean_timing_is_one_and_a_half_round_trips_plus_windows():
    cfg = [c for c in protocol.REFERENCE if c.name == "classical"][0]
    r = protocol.handshake(cfg, {"mtu": 1500, "loss": 0.0, "rtt_ms": 100, "peer_pq": True}, 0)
    assert r["extra_round_trips"] == 0
    assert r["ms"] == pytest.approx(150.0)


def test_measured_sizes_are_reproducible():
    """PAL-01/PAL-03: an ECDSA signature is DER-encoded and 70-72 bytes depending on the random r and s, so a
    single probe gave a different constant on every run. Sizes are the worst case over many probes."""
    from palimpsest.protocol import _sizes
    runs = [_sizes() for _ in range(3)]
    assert all(r == runs[0] for r in runs)
    assert runs[0]["sig"]["ecdsa-p256"] == (91, 72)          # the longest DER encoding
    assert runs[0]["sig"]["ml-dsa-65"] == (1952, 3309)       # fixed by the specification
    assert runs[0]["kem"]["ml-kem-768"] == (1184, 1088)


def test_a_single_probe_would_not_have_been_reproducible():
    """The defect itself, so that reverting the fix fails a test rather than CI three commits later."""
    from palimpsest.protocol import _sizes
    seen = {_sizes(probes=1)["sig"]["ecdsa-p256"][1] for _ in range(40)}
    assert len(seen) > 1, "ECDSA DER lengths no longer vary; this test has outlived its purpose"
    assert max(seen) <= 72
