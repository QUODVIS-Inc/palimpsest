"""Sandbox and leaderboard tests. Skipped where unprivileged user namespaces are unavailable."""
import json
import os
import subprocess
import sys

import pytest

from palimpsest import leaderboard, rpc, sandbox
from palimpsest.model import Scenario
from palimpsest.runner import run_one
from palimpsest.schemes import Ctx

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "examples", "sub_ref")
EVIL = os.path.join(ROOT, "examples", "sub_evil")
SC = Scenario("t", {"ecdsa-p256": 15}, advisory_lead=2)


def _can_sandbox():
    try:
        return subprocess.run(["unshare", "--user", "--map-root-user", "--net", "--mount", "true"],
                              capture_output=True, timeout=10).returncode == 0
    except Exception:
        return False


needs_ns = pytest.mark.skipif(not _can_sandbox(), reason="user namespaces unavailable")


def test_rpc_roundtrip_and_rejects_pickle_like_data():
    import io
    f = io.BytesIO()
    msg = {"a": [1, 2.5, None, True, b"\x00\xff"], "b": {(1, 2): "x"}}
    rpc.send(f, msg)
    f.seek(0)
    got = rpc.recv(f)
    assert got["a"] == msg["a"] and got["b"] == {(1, 2): "x"}
    with pytest.raises(Exception):
        rpc.enc(object())


@needs_ns
@pytest.mark.parametrize("cls,ref", [("RefS3T", "s3t_resign_timed"), ("RefErs", "ers_rfc4998"), ("RefS0Strict", "s0_strict")])
def test_sandboxed_reference_scheme_gives_same_outcomes(cls, ref):
    name = sandbox.register(f"ref_s3t:{cls}", REF, "sb_" + cls)
    a = run_one(SC, ref, 15, n=40, k=4)["metrics"]
    b = run_one(SC, name, 15, n=40, k=4)["metrics"]
    for key in ("unsafe_w10", "unsafe_w30", "frr_w10", "frr_w30", "pre_far", "pre_frr", "ttf", "ttu", "ops_per_record"):
        assert a[key] == b[key], key


@needs_ns
def test_hostile_submission_is_contained():
    w = sandbox.Worker("operator", "evil:Evil", EVIL, Ctx(SC), call_timeout=60)
    try:
        w.call("ingest", 0, [[1, b"abc", 0]])
        rep = w.call("evidence", 1)
    finally:
        w.kill()
    for k in ("net", "dns", "ls_home", "read_host_file", "read_etc_passwd", "write_sub", "write_pkg", "write_usr", "big_write", "mem_bomb"):
        assert rep[k].startswith("blocked"), (k, rep[k])
    assert rep["ls_root"].startswith("OK") and "home" not in rep["ls_root"]
    assert rep["proc_pids"] == "OK:['1']"


@needs_ns
def test_verifier_process_does_not_share_operator_state():
    ctx = Ctx(SC)
    w = sandbox.Worker("operator", "evil:Evil", EVIL, ctx, call_timeout=60)
    v = sandbox.Worker("verifier", "evil:Evil", EVIL, ctx, call_timeout=60)
    try:
        w.call("ingest", 0, [[1, b"abc", 0]])
        assert v.call("verify", b"x", 0, {}, 5) is False
        with pytest.raises(sandbox.SandboxError):
            v.call("ingest", 0, [[1, b"abc", 0]])       # the verifier role does not serve operator calls
    finally:
        w.kill()
        v.kill()


@needs_ns
def test_timeout_and_crash_are_reported_not_hung():
    for spec in ("evil:Looper", "evil:Bomber"):
        w = sandbox.Worker("operator", spec, EVIL, Ctx(SC), call_timeout=4)
        with pytest.raises(sandbox.SandboxError):
            w.call("step", 3)
        w.kill()


def test_leaderboard_puts_failed_last_and_rejects_mixed_settings(tmp_path):
    def cell(s, unsafe, frr, fail=False):
        m = None if fail else {"unsafe_w30": unsafe, "pre_far": 0.0, "frr_w30": frr, "pre_frr": 0.0,
                               "ops_per_record": 1.0, "evidence_bytes_final": 10}
        return {"scenario": "a", "advisory_lead": 0, "scheme": s, "metrics": m, "error": "boom" if fail else ""}
    args = {"set": "dev", "n": 1, "k": 1, "seed": 1, "n_scenarios": 1, "attack": None, "capacity": 100, "leads": [0]}
    f = tmp_path / "r.json"
    f.write_text(json.dumps({"args": args, "cells": [cell("good", 0.0, 0.2), cell("leaky", 0.5, 0.0), cell("dead", 0, 0, True)]}))
    cells, sig = leaderboard.load_cells([str(f)])
    order = [r["scheme"] for r in leaderboard.rank(cells)]
    assert order == ["good", "leaky", "dead"]
    g = tmp_path / "s.json"
    g.write_text(json.dumps({"args": dict(args, n=2), "cells": []}))
    with pytest.raises(SystemExit):
        leaderboard.load_cells([str(f), str(g)])
