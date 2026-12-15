"""Protocol track (1.0.0): does a post-quantum handshake still complete over a degraded network, and does it stay
post-quantum rather than falling back?

Post-quantum keys, ciphertexts and signatures are much larger than the classical ones they replace, so a TLS
handshake that used to fit in a couple of packets no longer does. The cost shows up on lossy or
small-MTU networks, where a bigger flight means more packets, more chances to lose one, and sometimes an extra
round trip before the server may send the rest.

**What is real and what is modelled.** The sizes are real: every public key, ciphertext and signature is produced
by the same implementations the other tracks use (`palimpsest.conf.KEMS`, `palimpsest.algs.ALGS`) and measured,
never assumed. The network is modelled: packets, loss, round-trip time, the initial congestion window and
timer-based retransmission. So this track compares configurations under identical conditions; it does not predict
what a particular deployment will do, and it is not a substitute for measuring a real stack (Open Quantum Safe
and similar testbeds do that).

A submission is a **config**: which key exchange and which certificate algorithms a party offers, and what it
does when the peer does not support them. Configs are ranked on their own leaderboard; they are never compared
with archive schemes or agents.

    python -m palimpsest.protocol                                  # STRESS_PROTOCOL.md for the reference configs
    python -m palimpsest.evaluate config --track protocol --plugin mod:Class
"""
import argparse
import json
import os
from collections import defaultdict
from dataclasses import dataclass, field, replace
from typing import Optional, Tuple

from . import __version__, core
from .algs import ALGS
from .conf import KEMS

PROTOCOL_VERSION = "1"

# ---------------------------------------------------------------- the network model
MTU = (1500, 1280, 576)                 # Ethernet; the IPv6 minimum; a constrained link
LOSS = (0.0, 0.001, 0.003, 0.01, 0.03, 0.05, 0.10, 0.20)   # fine rungs at the low end: a handshake of
#                                                            many packets is already strained by a tenth of a percent
RTT_MS = (10, 50, 200)                  # datacentre, continental, satellite or congested mobile
PEER_PQ = (True, False)                 # does the peer support the post-quantum algorithms?
INITCWND = 10                           # packets the server may send before the first acknowledgement (RFC 6928)
TIMEOUT_MS = 1000                       # retransmission timer; doubles on each loss (RFC 6298, with a 1 s floor)
DEADLINE_MS = 10_000                    # a handshake that takes longer than this is counted as failed
# RFC 6298 puts a floor of one second under the retransmission timer, so a single lost packet costs about a
# second whatever the link. What matters for a bigger handshake is therefore how often it gets through with no
# retransmission at all: that probability falls with every extra packet.
OVERHEAD = 40                           # TCP/IP header bytes per packet
TLS_FIXED = 350                         # the handshake's fixed parts (records, extensions, Finished, nonces)
CERT_FIXED = 450                        # the parts of a certificate that do not depend on the algorithm
GRID_SEEDS = tuple(range(300))          # attempts per condition (loss is random; enough that the ladder is stable)


SIZE_PROBES = 64


def _sizes(probes=SIZE_PROBES):
    """Measure, once, the real sizes of what a handshake carries.

    Sizes are measured from the same implementations the other tracks use, never assumed. One measurement is
    not enough for every algorithm: an ECDSA signature is DER-encoded, and the encoding is 70, 71 or 72 bytes
    depending on whether the random r and s have a high bit set, so a single probe gives a different constant
    on every run. That made this module's input digest unstable and could move a packet count at a boundary.
    Each size is therefore the **worst case over `probes` measurements**, which is what a party must be able
    to carry, and which is reproducible. Fixed-size algorithms are unaffected: the maximum is the only value.
    """
    out = {"kem": {}, "sig": {}}
    for name, k in KEMS.items():
        pk, _sk = k.keygen()
        _ss, ct = k.encaps(pk)
        out["kem"][name] = (len(pk), len(ct))                # KEM sizes are fixed by the specification
    for name, a in ALGS.items():
        try:
            pk, sk = a.keygen()
            out["sig"][name] = (len(pk), max(len(a.sign(sk, b"size probe %d" % i)) for i in range(probes)))
        except Exception:                                    # an implementation that is not installed
            continue
    return out


SIZES = _sizes()


@dataclass(frozen=True)
class HandshakeConfig:
    """What a party offers, and what it does when the peer cannot do it. This is the submission."""
    name: str
    kem: str = "x-wing-combiner"                 # key exchange offered
    leaf_sig: str = "ml-dsa-65"                  # signature on the end-entity certificate
    ca_sig: str = "ml-dsa-65"                    # signature on the intermediate certificate
    chain: int = 2                               # certificates sent (leaf + intermediates)
    fallback_kem: Optional[str] = None           # used when the peer has no post-quantum support; None: fail
    fallback_sig: Optional[str] = None
    send_cert: bool = True                       # False: the certificate is already cached by the peer
    description: str = ""

    def effective(self, peer_pq):
        """What is actually negotiated with this peer, and whether that is a downgrade."""
        pq = self.kem in ("ml-kem-768", "x-wing-combiner", "x-wing") or self.leaf_sig.startswith(("ml-dsa", "slh-dsa"))
        if peer_pq or not pq:
            return self.kem, self.leaf_sig, self.ca_sig, False, True
        if self.fallback_kem is None:
            return None, None, None, False, False            # no common configuration: the connection fails
        return self.fallback_kem, self.fallback_sig or "ecdsa-p256", self.fallback_sig or "ecdsa-p256", True, True

    def stream_identity(self, peer_pq):
        """What this config actually puts on the wire against this peer. The random stream is keyed on this, so
        it does not depend on `name`, `description`, or on options that the negotiation did not reach."""
        kem, leaf, ca, downgraded, ok = self.effective(peer_pq)
        return {"kem": kem, "leaf_sig": leaf, "ca_sig": ca, "chain": self.chain,
                "send_cert": self.send_cert, "downgraded": downgraded, "ok": ok}

    def flights(self, peer_pq):
        """Bytes in each direction, in the order they are sent: client hello, server flight, client finish.
        Returns None if no configuration is common to both parties."""
        kem, leaf, ca, downgraded, ok = self.effective(peer_pq)
        if not ok:
            return None, downgraded
        pk, ct = SIZES["kem"][kem]
        client_hello = TLS_FIXED + pk
        server = TLS_FIXED + ct
        if self.send_cert:
            leaf_pk, leaf_sig = SIZES["sig"][leaf]
            ca_pk, ca_sig = SIZES["sig"][ca]
            server += CERT_FIXED + leaf_pk + leaf_sig          # the end-entity certificate
            server += (self.chain - 1) * (CERT_FIXED + ca_pk + ca_sig)
            server += leaf_sig                                 # CertificateVerify
        return (client_hello, server, TLS_FIXED), downgraded


def packets(nbytes, mtu):
    payload = max(1, mtu - OVERHEAD)
    return max(1, -(-nbytes // payload))


def _deliver(n_packets, one_way_ms, loss, rng, elapsed):
    """Deliver `n_packets` and wait until none is outstanding, retransmitting what is lost when the timer fires.
    Returns the new elapsed time, or None past the deadline."""
    timeout = TIMEOUT_MS
    while True:
        elapsed += one_way_ms
        lost = sum(1 for _ in range(n_packets) if rng.random() < loss)
        if not lost:
            return elapsed if elapsed <= DEADLINE_MS else None
        elapsed += timeout                       # the sender waits for the retransmission timer, then resends
        timeout = min(timeout * 2, 8 * TIMEOUT_MS)
        n_packets = lost
        if elapsed > DEADLINE_MS:
            return None


def windows_needed(n_packets, cwnd=INITCWND):
    return max(1, -(-n_packets // cwnd))


def handshake(cfg, cond, seed):
    """One handshake attempt over the modelled network. `cond` is a condition of the grid.

    Timing, with nothing lost: half a round trip for the client's hello, half for the server's flight, and half
    for the client's finish (1.5 round trips, measured to the server's view of completion), plus one full round
    trip for every congestion window after the first, because the server must wait to be acknowledged.
    """
    fl, downgraded = cfg.flights(cond["peer_pq"])
    # One independent stream per (what is actually on the wire, condition, attempt). Keyed on the negotiated
    # structure rather than cfg.name, so renaming a config leaves its numbers untouched; see core.stable_seed
    # for why the parts are digested rather than XORed, and for which streams are shared on purpose.
    rng = core.stable_rng("protocol.handshake", cfg.stream_identity(cond["peer_pq"]), cond, seed)
    if fl is None:
        return {"ok": False, "reason": "no common configuration", "ms": None, "clean_ms": 0.0,
                "downgraded": False, "bytes": 0, "packets": 0, "extra_round_trips": 0}
    ch, sv, cf = fl
    mtu, rtt = cond["mtu"], cond["rtt_ms"]
    pk_ch, pk_sv, pk_cf = packets(ch, mtu), packets(sv, mtu), packets(cf, mtu)
    extra = windows_needed(pk_sv) - 1
    clean = 1.5 * rtt + extra * rtt
    out = {"clean_ms": clean, "downgraded": downgraded, "bytes": ch + sv + cf,
           "packets": pk_ch + pk_sv + pk_cf, "extra_round_trips": extra}
    t = 0.0
    t = _deliver(pk_ch, rtt / 2, cond["loss"], rng, t)                       # client hello
    if t is not None:
        for w in range(extra + 1):                                           # server flight, window by window
            n = min(INITCWND, pk_sv - w * INITCWND)
            t = _deliver(n, rtt / 2 if w == 0 else rtt, cond["loss"], rng, t)
            if t is None:
                break
    if t is not None:
        t = _deliver(pk_cf, rtt / 2, cond["loss"], rng, t)                   # client finished
    if t is None:
        return {"ok": False, "reason": "deadline", "ms": None, **out}
    return {"ok": True, "reason": "", "ms": t, **out}


# ---------------------------------------------------------------- reference configs and the grid
REFERENCE = [
    HandshakeConfig("classical", kem="x25519", leaf_sig="ecdsa-p256", ca_sig="ecdsa-p256",
                    description="X25519 and ECDSA P-256: what is deployed today, and what a quantum computer breaks."),
    HandshakeConfig("pq-kem-only", kem="ml-kem-768", leaf_sig="ecdsa-p256", ca_sig="ecdsa-p256",
                    description="ML-KEM-768 for key exchange, classical certificates: the usual first migration "
                                "step, since key exchange is what harvest-now-decrypt-later attacks."),
    HandshakeConfig("hybrid-kem", kem="x-wing-combiner", leaf_sig="ecdsa-p256", ca_sig="ecdsa-p256",
                    description="X-Wing (X25519 + ML-KEM-768) key exchange, classical certificates."),
    HandshakeConfig("hybrid-kem-fallback", kem="x-wing-combiner", leaf_sig="ecdsa-p256", ca_sig="ecdsa-p256",
                    fallback_kem="x25519", fallback_sig="ecdsa-p256",
                    description="As hybrid-kem, but falls back to X25519 with a peer that has no post-quantum "
                                "support: it always connects, and the confidentiality track shows what that costs."),
    HandshakeConfig("full-pq", kem="x-wing-combiner", leaf_sig="ml-dsa-65", ca_sig="ml-dsa-65",
                    description="Post-quantum key exchange and certificates."),
    HandshakeConfig("full-pq-cached-cert", kem="x-wing-combiner", leaf_sig="ml-dsa-65", ca_sig="ml-dsa-65",
                    send_cert=False,
                    description="Full post-quantum, with the certificate chain already known to the peer "
                                "(suppressed or cached): what certificate size alone costs."),
    HandshakeConfig("full-pq-slh-dsa", kem="x-wing-combiner", leaf_sig="slh-dsa-sha2-128f", ca_sig="ml-dsa-65",
                    description="A hash-based signature on the end-entity certificate: conservative security, "
                                "17 KB per signature."),
]

FACTORS = ("loss", "rtt_ms", "mtu", "peer_pq")


def grid():
    return core.grid({"loss": LOSS, "rtt_ms": RTT_MS, "mtu": MTU, "peer_pq": PEER_PQ})


SUPERVISORY = {
    "sup-clean-datacentre": {"loss": 0.0, "rtt_ms": 10, "mtu": 1500, "peer_pq": True},
    "sup-mobile": {"loss": 0.03, "rtt_ms": 200, "mtu": 1500, "peer_pq": True},
    "sup-constrained-link": {"loss": 0.05, "rtt_ms": 50, "mtu": 576, "peer_pq": True},
    "sup-legacy-peer": {"loss": 0.01, "rtt_ms": 50, "mtu": 1500, "peer_pq": False},
}
SUPERVISORY_NOTES = {
    "sup-clean-datacentre": "No loss, 10 ms round trip, 1500-byte MTU, peer supports post-quantum.",
    "sup-mobile": "3% loss, 200 ms round trip, 1500-byte MTU, peer supports post-quantum.",
    "sup-constrained-link": "5% loss, 50 ms round trip, 576-byte MTU, peer supports post-quantum.",
    "sup-legacy-peer": "1% loss, 50 ms round trip, 1500-byte MTU, peer has no post-quantum support.",
}


def run(configs, seeds=GRID_SEEDS):
    cells = []
    for cfg in configs:
        for cond in grid():
            rs = [handshake(cfg, cond, s) for s in seeds]
            ok = [r for r in rs if r["ok"]]
            cells.append({"config": cfg.name, "scenario": core.name_condition("p", cond, FACTORS), **cond,
                          "attempts": len(rs), "success_rate": len(ok) / len(rs),
                          "first_try_rate": sum(1 for r in ok if r["ms"] <= r["clean_ms"] + 1e-9) / len(rs),
                          "median_ms": sorted(r["ms"] for r in ok)[len(ok) // 2] if ok else None,
                          "clean_ms": rs[0]["clean_ms"],
                          "downgrade_rate": sum(1 for r in rs if r["downgraded"]) / len(rs),
                          "bytes": rs[0]["bytes"], "packets": rs[0]["packets"],
                          "extra_round_trips": rs[0]["extra_round_trips"], "reason": rs[0]["reason"]})
        for name, cond in SUPERVISORY.items():
            rs = [handshake(cfg, cond, s) for s in seeds]
            ok = [r for r in rs if r["ok"]]
            cells.append({"config": cfg.name, "scenario": name, **cond, "attempts": len(rs),
                          "success_rate": len(ok) / len(rs),
                          "first_try_rate": sum(1 for r in ok if r["ms"] <= r["clean_ms"] + 1e-9) / len(rs),
                          "median_ms": sorted(r["ms"] for r in ok)[len(ok) // 2] if ok else None,
                          "clean_ms": rs[0]["clean_ms"],
                          "downgrade_rate": sum(1 for r in rs if r["downgraded"]) / len(rs),
                          "bytes": rs[0]["bytes"], "packets": rs[0]["packets"],
                          "extra_round_trips": rs[0]["extra_round_trips"], "reason": rs[0]["reason"]})
    return {"version": __version__, "protocol_version": PROTOCOL_VERSION, "track": "protocol",
            "sizes": SIZES, "grid": {"loss": LOSS, "rtt_ms": RTT_MS, "mtu": MTU, "peer_pq": PEER_PQ,
                                     "seeds": len(seeds), "initcwnd": INITCWND, "deadline_ms": DEADLINE_MS},
            "configs": [{"name": c.name, "description": c.description, **{k: getattr(c, k) for k in
                         ("kem", "leaf_sig", "ca_sig", "chain", "fallback_kem", "send_cert")}} for c in configs],
            "cells": cells}


THRESHOLD_OK = 0.95                                  # a handshake rate below this is treated as a failed condition


def summarize(run_data):
    rows = defaultdict(list)
    sup = defaultdict(dict)
    for c in run_data["cells"]:
        if c["scenario"].startswith("sup-"):
            sup[c["config"]][c["scenario"]] = c
        else:
            rows[c["config"]].append(c)
    out = {}
    for cfg, R in rows.items():
        pq = [q for q in R if q["peer_pq"]]
        # the harshest loss rate up to which every condition still connects, and still connects in time:
        # core.threshold on the reversed severity axis
        worst_by_loss = {l: min((q["success_rate"] for q in pq if q["loss"] == l), default=0.0) for l in LOSS}
        worst_budget = {l: min((q["first_try_rate"] for q in pq if q["loss"] == l), default=0.0) for l in LOSS}
        tol = core.threshold(worst_by_loss, tuple(reversed(LOSS)), good=lambda v: v >= THRESHOLD_OK)
        tol_b = core.threshold(worst_budget, tuple(reversed(LOSS)), good=lambda v: v >= THRESHOLD_OK)
        clean = [q for q in pq if q["loss"] == 0.0]
        out[cfg] = {
            "loss_tolerance": tol,
            "loss_tolerance_first_try": tol_b,
            "success_rate_mean": core.mean([q["success_rate"] for q in pq]),
            "first_try_rate_mean": core.mean([q["first_try_rate"] for q in pq]),
            "first_try_by_loss": {l: core.mean([q["first_try_rate"] for q in pq if q["loss"] == l]) for l in LOSS},
            "first_try_by_mtu": {m: core.mean([q["first_try_rate"] for q in pq if q["mtu"] == m]) for m in MTU},
            "success_by_loss": {l: core.mean([q["success_rate"] for q in pq if q["loss"] == l]) for l in LOSS},
            "success_by_mtu": {m: core.mean([q["success_rate"] for q in pq if q["mtu"] == m]) for m in MTU},
            "median_ms_clean": core.mean([q["median_ms"] for q in clean if q["median_ms"] is not None]),
            "median_ms_mean": core.mean([q["median_ms"] for q in pq if q["median_ms"] is not None]),
            "handshake_bytes": max(q["bytes"] for q in pq),
            "packets": max(q["packets"] for q in pq),
            "extra_round_trips": max(q["extra_round_trips"] for q in pq),
            "downgrade_rate_legacy_peer": core.mean([q["downgrade_rate"] for q in R if not q["peer_pq"]]),
            "fails_with_legacy_peer": all(q["success_rate"] == 0 for q in R if not q["peer_pq"]),
            "factor_importance": core.factor_importance(
                [dict(q, y=q["first_try_rate"]) for q in R], FACTORS),
            "supervisory": {k: {"success_rate": v["success_rate"], "first_try_rate": v["first_try_rate"],
                                "median_ms": v["median_ms"],
                                "downgraded": v["downgrade_rate"]} for k, v in sup[cfg].items()},
        }
    return out


def write_md(summ, run_data, path="STRESS_PROTOCOL.md"):
    L = ["# Protocol track: handshakes over a degraded network", "",
         f"Palimpsest {__version__}, protocol sets version {PROTOCOL_VERSION}. Generated by "
         "`python -m palimpsest.protocol`.", "",
         "**Real sizes, modelled network.** Every key, ciphertext and signature below was produced by the same "
         "implementations the other tracks use and measured; the network (packets, loss, round-trip time, initial "
         "congestion window, retransmission timers) is a model. Use this to compare configurations under identical "
         "conditions, not to predict a deployment: a real stack has to be measured on a real testbed.", "",
         f"Every combination of loss {LOSS}, round-trip time {RTT_MS} ms, MTU {MTU} bytes and a peer that does or "
         f"does not support post-quantum algorithms, {len(GRID_SEEDS)} attempts each: {len(grid())} conditions per "
         f"config. A handshake is failed if it is not complete within {DEADLINE_MS / 1000:.0f} s. The server may "
         f"send {INITCWND} packets before the first acknowledgement (RFC 6928), so a larger server flight costs a "
         "round trip even on a perfect link.", "",
         "* **Loss tolerance**: the highest loss rate at which at least {:.0%} of handshakes still succeed in "
         "every condition (worst case over round-trip time and MTU), reported twice: *first try* (no packet lost, "
         "so no retransmission) and *at all* (within the deadline). The first-try figure is the headline. A lost "
         "packet costs about a second whatever the link, because the retransmission timer has a one-second floor "
         "(RFC 6298), and the chance of losing one grows with every extra packet a larger handshake "
         "needs.".format(THRESHOLD_OK),
         "* **Extra round trips**: round trips added because the server's flight does not fit in the initial "
         "congestion window.",
         "* **Downgrade with a legacy peer**: share of connections to a peer without post-quantum support that "
         "fall back to classical cryptography. A config that neither falls back nor connects is marked *fails*; "
         "one that falls back is protected only as well as what it fell back to (see `STRESS.md`).", "",
         "## Measured sizes", "",
         "| algorithm | public key | ciphertext or signature |", "| --- | --- | --- |"]
    for k, (pk, ct) in run_data["sizes"]["kem"].items():
        L.append(f"| `{k}` (KEM) | {pk:,} B | {ct:,} B |")
    for k, (pk, sg) in run_data["sizes"]["sig"].items():
        L.append(f"| `{k}` (signature) | {pk:,} B | {sg:,} B |")
    lo = f"below {min(l for l in LOSS if l > 0):.1%}"
    pct = lambda v: lo if v is None else (f"{v:.1%}" if v < 0.01 else f"{v:.0%}")
    order = sorted(summ, key=lambda c: (-summ[c]["first_try_rate_mean"],
                                        summ[c]["median_ms_mean"], c))
    L += ["", "## Results", "",
          "| config | loss tolerance (first try) | loss tolerance (at all) | first try (mean) | "
          "handshake | packets | extra round trips | median ms (clean / mean) | legacy peer |",
          "|" + " --- |" * 9]
    for c in order:
        r = summ[c]
        legacy = "fails" if r["fails_with_legacy_peer"] else (f"downgrades {r['downgrade_rate_legacy_peer']:.0%}"
                                                              if r["downgrade_rate_legacy_peer"] > 0 else "unaffected")
        L.append(f"| `{c}` | {pct(r['loss_tolerance_first_try'])} | {pct(r['loss_tolerance'])} | "
                 f"{r['first_try_rate_mean']:.2f} | {r['handshake_bytes']:,} B | {r['packets']} | "
                 f"{r['extra_round_trips']} | {r['median_ms_clean']:.0f} / {r['median_ms_mean']:.0f} | {legacy} |")
    L += ["", "**Handshakes that need no retransmission, by loss** (peer supports post-quantum; mean over "
          "round-trip times and MTUs). Retransmission hides most loss from the success rate and charges it as a "
          "second of delay instead, so this is where a larger handshake is paid for:", "",
          "| config | " + " | ".join(f"{l:.1%}" if 0 < l < 0.01 else f"{l:.0%}" for l in LOSS) + " |", "|" + " --- |" * (len(LOSS) + 1)]
    for c in order:
        L.append(f"| `{c}` | " + " | ".join(f"{summ[c]['first_try_by_loss'][l]:.2f}" for l in LOSS) + " |")
    L += ["", "**Success rate (completed at all, within 10 s) by loss:**", "",
          "| config | " + " | ".join(f"{l:.1%}" if 0 < l < 0.01 else f"{l:.0%}" for l in LOSS) + " |", "|" + " --- |" * (len(LOSS) + 1)]
    for c in order:
        L.append(f"| `{c}` | " + " | ".join(f"{summ[c]['success_by_loss'][l]:.2f}" for l in LOSS) + " |")
    L += ["", "**No retransmission needed, by MTU** (peer supports post-quantum; a smaller MTU means more "
          "packets for the same handshake):", "",
          "| config | " + " | ".join(f"{m} B" for m in MTU) + " |", "|" + " --- |" * (len(MTU) + 1)]
    for c in order:
        L.append(f"| `{c}` | " + " | ".join(f"{summ[c]['first_try_by_mtu'][m]:.2f}" for m in MTU) + " |")
    L += ["", "**What decides the outcome** (share of the variance of the first-try rate explained by each "
          "factor alone):", "", "| config | " + " | ".join(FACTORS) + " |", "|" + " --- |" * (len(FACTORS) + 1)]
    for c in order:
        fi = summ[c]["factor_importance"]
        L.append(f"| `{c}` | " + " | ".join(f"{fi[f]:.0%}" for f in FACTORS) + " |")
    L += ["", "**Supervisory scenarios** (fixed, not forecasts): share needing no retransmission, median ms.", "",
          "| config | " + " | ".join(k[4:] for k in SUPERVISORY) + " |", "|" + " --- |" * (len(SUPERVISORY) + 1)]
    for c in order:
        sp = summ[c]["supervisory"]
        L.append(f"| `{c}` | " + " | ".join(
            f"{sp[k]['first_try_rate']:.2f}" + (f", {sp[k]['median_ms']:.0f} ms" if sp[k]["median_ms"] else "")
            + (", downgraded" if sp[k]["downgraded"] else "") for k in SUPERVISORY) + " |")
    L += ["", "## Configs", ""]
    for c in run_data["configs"]:
        L.append(f"* `{c['name']}`: {c['description']}")
    L += ["", "## Supervisory scenarios", ""] + [f"* `{k}`: {v}" for k, v in SUPERVISORY_NOTES.items()] + [
        "", "## Limits", "",
        "* The network is a model: one bottleneck, independent packet loss, no competing traffic, no middlebox "
        "that drops large or unknown handshakes, no QUIC, no session resumption, no TCP fast open.",
        "* Real stacks differ in how they fragment, when they retransmit and what they do with a flight that does "
        "not fit; measure them on a testbed (Open Quantum Safe and similar) before drawing deployment conclusions.",
        "* Sizes are real but the fixed overheads (records, extensions, certificate fields) are estimates, the same "
        "for every config, so they shift every row equally.",
        "* Loss tolerance is reported on a fixed ladder of loss rates; the true threshold lies between two rungs.", ""]
    L.append(core.provenance_block("python -m palimpsest.protocol", ['palimpsest.protocol', 'palimpsest.core'],
              {"mtu": MTU, "loss": LOSS, "rtt_ms": RTT_MS, "peer_pq": PEER_PQ, "initcwnd": INITCWND,
              "timeout_ms": TIMEOUT_MS, "deadline_ms": DEADLINE_MS, "attempts": len(GRID_SEEDS), "sizes": SIZES}))
    open(path, "w").write("\n".join(L))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="results/protocol.json")
    ap.add_argument("--md", default="STRESS_PROTOCOL.md")
    ap.add_argument("--from-results", action="store_true")
    ap.add_argument("--attempts", type=int, default=len(GRID_SEEDS),
                    help="handshake attempts per condition (fewer is faster and noisier)")
    a = ap.parse_args(argv)
    if a.from_results:
        d = json.load(open(a.out))
    else:
        d = run(REFERENCE, seeds=range(a.attempts))
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        json.dump(d, open(a.out, "w"), default=str)
    summ = summarize(d)
    json.dump(summ, open(a.out.replace(".json", "_summary.json"), "w"), indent=1, default=str)
    write_md(summ, d, a.md)
    print("cells", len(d["cells"]))


if __name__ == "__main__":
    main()
