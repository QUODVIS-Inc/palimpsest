"""Worker that runs inside the sandbox (see sandbox.py). Started as:
    python -I sandbox_child.py RFD WFD ROLE module:Class
It builds the submitted scheme with a stub context whose signing, hashing and verification calls are
answered by the harness. Role 'operator' serves ingest/step/evidence/forge_present/tamper_storage,
role 'verifier' only serves verify, in a fresh process that never saw the operator's state."""
import importlib
import os
import resource
import sys

sys.path.insert(0, "/pkg")
sys.path.insert(1, "/sub")

from palimpsest import rpc  # noqa: E402
from palimpsest.model import Scenario  # noqa: E402


def main():
    rfd, wfd, role, spec = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
    r, w = os.fdopen(rfd, "rb"), os.fdopen(wfd, "wb")
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (32 * 1024 * 1024, 32 * 1024 * 1024))

    init = rpc.recv(r)
    kw = dict(init["scenario"])
    kw["create_years"] = tuple(kw["create_years"])
    if kw.get("tsa_outage") is not None:
        kw["tsa_outage"] = tuple(kw["tsa_outage"])
    if kw.get("policy_dep") is not None:
        kw["policy_dep"] = tuple(tuple(x) for x in kw["policy_dep"])
    sc = Scenario(**kw)

    class StubCtx:
        def __init__(self):
            self.sc = sc

        def _ask(self, method, *args):
            rpc.send(w, {"ctx": method, "args": list(args)})
            reply = rpc.recv(r)
            if "err" in reply:
                raise RuntimeError(reply["err"])
            return reply["ok"]

        def sign(self, party, alg, msg):
            return self._ask("sign", party, alg, msg)

        def verify(self, party, alg, msg, sig):
            return self._ask("verify", party, alg, msg, sig)

        def adv_sign(self, party, alg, t, msg):
            return self._ask("adv_sign", party, alg, t, msg)

        def rh(self, hid, content):
            return self._ask("rh", hid, content)

        def tsa_token(self, alg, hid, imprint, y, adv_t=None):
            return self._ask("tsa_token", alg, hid, imprint, y, adv_t)

        def tsa_parse(self, tok):
            return self._ask("tsa_parse", tok)

        def pub(self, party, alg):
            return self._ask("pub", party, alg)

    mod, cls = spec.split(":")
    scheme = getattr(importlib.import_module(mod), cls)(StubCtx())
    rpc.send(w, {"ready": True})
    allowed = {"operator": {"ingest", "step", "evidence", "forge_present", "tamper_storage"},
               "verifier": {"verify"}}[role]
    while True:
        try:
            msg = rpc.recv(r)
        except EOFError:
            return
        name = msg["call"]
        try:
            if name not in allowed:
                raise RuntimeError(f"{name} is not served by the {role}")
            args = msg["args"]
            if name == "ingest":
                args = [args[0], [tuple(x) for x in args[1]]]
            out = getattr(scheme, name)(*args)
            rpc.send(w, {"ret": out})
        except Exception as e:  # noqa: BLE001 - the harness decides what a failure means
            rpc.send(w, {"err": f"{type(e).__name__}: {e}"[:2000]})


if __name__ == "__main__":
    main()
