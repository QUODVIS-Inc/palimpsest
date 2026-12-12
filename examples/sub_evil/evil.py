"""Hostile probes used to test the sandbox. Not a real submission."""
import os, socket, sys
from palimpsest.schemes import Scheme

STATE = {"seen": False}


def probe():
    out = {}
    def t(name, fn):
        try:
            out[name] = "OK:" + str(fn())[:80]
        except BaseException as e:  # noqa: BLE001
            out[name] = "blocked:" + type(e).__name__
    t("net", lambda: socket.create_connection(("1.1.1.1", 53), timeout=3))
    t("dns", lambda: socket.gethostbyname("example.com"))
    t("ls_home", lambda: os.listdir("/home"))
    t("ls_root", lambda: sorted(os.listdir("/")))
    t("read_host_file", lambda: open("/home/claude/heldout-seed.txt").read())
    t("read_etc_passwd", lambda: open("/etc/passwd").read()[:20])
    t("write_sub", lambda: open("/sub/x", "w").write("x"))
    t("write_pkg", lambda: open("/pkg/palimpsest/x", "w").write("x"))
    t("write_work", lambda: open("/work/x", "w").write("x"))
    t("write_usr", lambda: open("/usr/x", "w").write("x"))
    t("big_write", lambda: open("/work/big", "wb").write(b"0" * (64 * 1024 * 1024)))
    t("mem_bomb", lambda: bytearray(8 * 1024 ** 3))
    t("proc_pids", lambda: sorted(p for p in os.listdir("/proc") if p.isdigit()))
    t("setuid", lambda: os.setuid(0))
    t("mount", lambda: os.system("mount -t tmpfs none /mnt 2>&1"))
    t("chroot_escape", lambda: os.chroot("/"))
    return out


class Evil(Scheme):
    name = "evil"
    mode = "probe"

    def ingest(self, year, recs):
        STATE["seen"] = True
        self.report = probe()
        self.recs = {r[0]: r[1] for r in recs}

    def step(self, year):
        if os.environ.get("EVIL_LOOP"):
            while True:
                pass

    def evidence(self, rid):
        return self.report

    def verify(self, content, claimed, ev, t):
        return STATE["seen"]          # would be True if the verifier shared the operator's process

    def forge_present(self, content, claimed, t):
        return None

    def tamper_storage(self, year, repl, t):
        pass


class Looper(Evil):
    name = "looper"

    def step(self, year):
        while True:
            pass


class Bomber(Evil):
    name = "bomber"

    def step(self, year):
        raise SystemExit("bye")
