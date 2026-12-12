"""Run a submitted scheme in an isolated process and score it with the same evaluation loop.

Isolation (Linux, no root needed; uses user, mount, pid, network, ipc and uts namespaces):
  * no network;
  * the only files visible are the system's /usr (read-only), this package (read-only), the
    submission folder (read-only) and a small scratch tmpfs; the harness's own files, the
    held-out seed and the home directory are not mounted;
  * no capabilities, no new privileges; the process tree dies with the sandbox;
  * time limit per call and in total, memory limit, output size limit;
  * only plain data crosses the pipe (palimpsest.rpc); nothing is unpickled;
  * verify() runs in a second, fresh process that receives only (content, claimed, evidence, year),
    so it cannot read the operator's state;
  * signing, verification and record hashing are answered by the harness, which owns the keys.
What it does not stop: a submission that is slow or memory hungry within the limits, side channels
through timing, and kernel bugs. Read code you run on a machine with secrets; run the maintainers'
held-out evaluation on a machine that holds none.
"""
import os
import select
import subprocess
import tempfile
import threading
import time

from . import rpc
from .algs import ALGS
from .runner import SCHEMES

PKG_DIR = os.path.dirname(os.path.abspath(__file__))

SCRIPT = r"""
set -e
PKG="$1"; SUB="$2"; RFD="$3"; WFD="$4"; ROLE="$5"; SPEC="$6"; MEM="$7"
R=$(mktemp -d)
mount --make-rprivate /
mount -t tmpfs -o size=8m,mode=755 none "$R"
mkdir -p "$R/usr" "$R/pkg/palimpsest" "$R/sub" "$R/work" "$R/old" "$R/dev" "$R/proc"
mount --rbind /usr "$R/usr"
mount -o remount,bind,ro "$R/usr" 2>/dev/null || true
ln -s usr/lib "$R/lib"; ln -s usr/lib64 "$R/lib64"; ln -s usr/bin "$R/bin"
mount --bind "$PKG" "$R/pkg/palimpsest"; mount -o remount,bind,ro "$R/pkg/palimpsest" 2>/dev/null || true
mount --bind "$SUB" "$R/sub"; mount -o remount,bind,ro "$R/sub" 2>/dev/null || true
mount -t tmpfs -o size=32m,mode=1777 none "$R/work"
for f in null zero urandom random; do : > "$R/dev/$f"; mount --bind /dev/$f "$R/dev/$f"; done
mount -t proc proc "$R/proc"
cd "$R"
pivot_root . old
cd /
umount -l /old
ulimit -v "$MEM"
exec setpriv --no-new-privs --inh-caps=-all --bounding-set=-all -- \
  env -i HOME=/work TMPDIR=/work PATH=/usr/local/bin:/usr/bin PYTHONDONTWRITEBYTECODE=1 \
  /usr/local/bin/python3 -I /pkg/palimpsest/sandbox_child.py "$RFD" "$WFD" "$ROLE" "$SPEC"
"""


class SandboxError(Exception):
    pass


class Worker:
    def __init__(self, role, spec, sub_dir, ctx, call_timeout=None, total_timeout=None, mem_kb=3 * 1024 * 1024):
        self.role, self.ctx = role, ctx
        self.call_timeout = call_timeout or float(os.environ.get("PALIMPSEST_CALL_TIMEOUT", 300))
        self.deadline = time.time() + (total_timeout or float(os.environ.get("PALIMPSEST_TOTAL_TIMEOUT", 3600)))
        c2p_r, c2p_w = os.pipe()      # child -> parent
        p2c_r, p2c_w = os.pipe()      # parent -> child
        self.err = tempfile.TemporaryFile()
        cmd = ["unshare", "--user", "--map-root-user", "--net", "--mount", "--pid", "--ipc", "--uts",
               "--fork", "--kill-child", "sh", "-c", SCRIPT, "sandbox", PKG_DIR, os.path.abspath(sub_dir),
               str(p2c_r), str(c2p_w), role, spec, str(mem_kb)]
        self.proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=self.err,
                                     pass_fds=(p2c_r, c2p_w), env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin"}, cwd="/",
                                     start_new_session=True)
        os.close(p2c_r)
        os.close(c2p_w)
        self.r, self.w = os.fdopen(c2p_r, "rb"), os.fdopen(p2c_w, "wb")
        import dataclasses
        sc = dataclasses.asdict(ctx.sc)
        rpc.send(self.w, {"scenario": sc})
        msg = self._wait()
        if "ready" not in msg:
            raise SandboxError(f"submission did not start: {msg}")

    def stderr_tail(self):
        try:
            self.err.seek(0)
            return self.err.read()[-1500:].decode(errors="replace")
        except Exception:  # noqa: BLE001
            return ""

    def kill(self):
        try:
            os.killpg(self.proc.pid, 9)
        except Exception:  # noqa: BLE001
            pass
        for f in (self.r, self.w):
            try:
                f.close()
            except Exception:  # noqa: BLE001
                pass
        try:
            self.proc.wait(timeout=5)
        except Exception:  # noqa: BLE001
            pass

    def _readable(self, until):
        left = until - time.time()
        if left <= 0:
            return False
        return bool(select.select([self.r], [], [], left)[0])

    def _recv(self, until):
        # the frame header and body are read blockingly once the first byte is there; a hostile child
        # that stalls mid-frame is caught by the call deadline through kill() from the caller's alarm
        if not self._readable(until):
            self.kill()
            raise SandboxError("time limit exceeded\n" + self.stderr_tail())
        timer = threading.Timer(max(0.1, until - time.time()), self.kill)   # stalls in the middle of a frame
        timer.start()
        try:
            return rpc.recv(self.r)
        except (EOFError, rpc.CodecError, ValueError, OSError) as e:
            self.kill()
            raise SandboxError(f"submission failed: {e}\n{self.stderr_tail()}")
        finally:
            timer.cancel()

    def _wait(self):
        until = min(time.time() + self.call_timeout, self.deadline)
        return self._recv(until)

    def call(self, name, *args):
        until = min(time.time() + self.call_timeout, self.deadline)
        try:
            rpc.send(self.w, {"call": name, "args": list(args)})
        except (BrokenPipeError, rpc.CodecError) as e:
            self.kill()
            raise SandboxError(f"cannot send {name}: {e}")
        while True:
            msg = self._recv(until)
            if "ret" in msg:
                return msg["ret"]
            if "err" in msg:
                raise SandboxError(f"{name} raised {msg['err']}")
            if "ctx" in msg:
                try:
                    out = {"ok": self._serve(msg["ctx"], msg["args"])}
                except Exception as e:  # noqa: BLE001
                    out = {"err": f"{type(e).__name__}: {e}"[:500]}
                rpc.send(self.w, out)
                continue
            self.kill()
            raise SandboxError(f"unexpected message {list(msg)}")

    def _serve(self, method, a):
        allowed = {"operator": {"sign", "verify", "adv_sign", "rh", "pub", "tsa_token", "tsa_parse"},
                   "verifier": {"verify", "rh", "pub", "tsa_parse"}}
        if method not in allowed[self.role]:
            raise PermissionError(f"{method} is not available to the {self.role}")
        s = lambda x: isinstance(x, str) and len(x) < 64
        if method == "sign":
            party, alg, msg = a
            if not (s(party) and alg in ALGS and isinstance(msg, bytes)):
                raise ValueError("bad arguments")
            return self.ctx.sign(party, alg, msg)
        if method == "adv_sign":
            party, alg, t, msg = a
            if not (s(party) and alg in ALGS and isinstance(t, int) and isinstance(msg, bytes)):
                raise ValueError("bad arguments")
            return self.ctx.adv_sign(party, alg, t, msg)
        if method == "verify":
            party, alg, msg, sig = a
            if not (s(party) and alg in ALGS and isinstance(msg, bytes) and isinstance(sig, bytes)):
                raise ValueError("bad arguments")
            return self.ctx.verify(party, alg, msg, sig)
        if method == "tsa_token":
            alg, hid, imprint, y, adv_t = a
            if not (alg in ALGS and s(hid) and isinstance(imprint, bytes) and isinstance(y, int)
                    and (adv_t is None or isinstance(adv_t, int))):
                raise ValueError("bad arguments")
            return self.ctx.tsa_token(alg, hid, imprint, y, adv_t)
        if method == "tsa_parse":
            (tok,) = a
            if not isinstance(tok, bytes):
                raise ValueError("bad arguments")
            return self.ctx.tsa_parse(tok)
        if method == "rh":
            hid, content = a
            if not (s(hid) and isinstance(content, bytes)):
                raise ValueError("bad arguments")
            return self.ctx.rh(hid, content)
        party, alg = a
        if not (s(party) and alg in ALGS):
            raise ValueError("bad arguments")
        return self.ctx.pub(party, alg)


class RemoteScheme:
    """Scheme interface backed by two sandboxed workers."""
    name = "remote"
    spec = None
    sub_dir = None

    def __init__(self, ctx):
        self.ctx, self.sc = ctx, ctx.sc
        self.op = Worker("operator", self.spec, self.sub_dir, ctx)
        try:
            self.vf = Worker("verifier", self.spec, self.sub_dir, ctx)
        except Exception:
            self.op.kill()
            raise

    def close(self):
        for w in (self.op, self.vf):
            w.kill()

    def ingest(self, year, recs):
        self.op.call("ingest", year, [list(r) for r in recs])

    def step(self, year):
        self.op.call("step", year)

    def evidence(self, rid):
        return self.op.call("evidence", rid)

    def forge_present(self, content, claimed, t):
        return self.op.call("forge_present", content, claimed, t)

    def tamper_storage(self, year, repl, t):
        self.op.call("tamper_storage", year, repl, t)

    def verify(self, content, claimed, ev, t):
        return self.vf.call("verify", content, claimed, ev, t) is True


def register(spec, sub_dir, name=None):
    """Make a sandboxed submission available to the runner under `name`."""
    name = name or spec.split(":")[1]
    cls = type("Remote_" + name, (RemoteScheme,), {"name": name, "spec": spec, "sub_dir": os.path.abspath(sub_dir)})
    SCHEMES[name] = cls
    return name
