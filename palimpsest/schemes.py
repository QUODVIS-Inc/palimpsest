"""Reference archive schemes. Each one is an honest operator plus a verifier.

All schemes expose the same interface:

    ingest(year, records)            operator stores records created in `year`
    step(year)                       operator's yearly maintenance (renewals, anchors)
    evidence(rid)                    evidence a third party would be given for a record
    verify(content, claimed, ev, t)  third-party verifier at year t (sees only evidence + public keys)
    forge_present(content, claimed, t)   adversary builds evidence from recovered keys
    tamper_storage(year, repl, t)    adversary overwrites stored data for `year`

The adversary holds the private keys of every algorithm broken at year t
(key recovery model). It never holds a key of an unbroken algorithm.
"""
import time
from collections import Counter

from . import merkle
from .algs import ALGS, ECDSA, MLDSA, SLH
from .merkle import h


def ser(obj):
    """Deterministic byte serialisation used for hashing structures."""
    if isinstance(obj, bytes):
        return obj
    if isinstance(obj, (int, str)):
        return str(obj).encode()
    if isinstance(obj, dict):
        return b"{" + b",".join(ser(k) + b":" + ser(obj[k]) for k in sorted(obj)) + b"}"
    if isinstance(obj, (list, tuple)):
        return b"[" + b",".join(ser(x) for x in obj) + b"]"
    if obj is None:
        return b"~"
    raise TypeError(type(obj))


def ev_size(obj):
    if obj is None:
        return 0
    if isinstance(obj, bytes):
        return len(obj)
    if isinstance(obj, int):
        return 8
    if isinstance(obj, str):
        return len(obj)
    if isinstance(obj, dict):
        return sum(ev_size(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return sum(ev_size(v) for v in obj)
    raise TypeError(type(obj))


class Ctx:
    """Keys, operator cost counters, adversary key recovery."""

    def __init__(self, scenario):
        self.sc = scenario
        self._keys = {}
        self.ops = Counter()       # operator signing operations by algorithm
        self.secs = Counter()      # operator signing wall-clock seconds by algorithm

    def _key(self, party, alg):
        k = (party, alg)
        if k not in self._keys:
            self._keys[k] = ALGS[alg].keygen()
        return self._keys[k]

    def pub(self, party, alg):
        return self._key(party, alg)[0]

    def sign(self, party, alg, msg):
        t0 = time.perf_counter()
        s = ALGS[alg].sign(self._key(party, alg)[1], msg)
        self.secs[alg] += time.perf_counter() - t0
        self.ops[alg] += 1
        return s

    def verify(self, party, alg, msg, sig):
        return ALGS[alg].verify(self.pub(party, alg), msg, sig)

    def adv_sign(self, party, alg, t, msg):
        """Adversary signature, possible only if `alg` is broken at year t."""
        if not self.sc.broken(alg, t):
            return None
        return ALGS[alg].sign(self._key(party, alg)[1], msg)


def rec_msg(content, year):
    return h(b"REC", content) + str(year).encode()


class Scheme:
    name = "base"

    def __init__(self, ctx):
        self.ctx, self.sc = ctx, ctx.sc
        self.index = {}

    def step(self, year):
        pass

    def tamper_storage(self, year, repl, t):
        raise NotImplementedError


# ------------------------------------------------------------------ S0
class S0(Scheme):
    """One classical signature by the hospital per record. Nothing else.
    lenient: accepts a valid signature regardless of algorithm status.
    strict : rejects once the algorithm is deprecated."""

    strict = False

    def __init__(self, ctx):
        super().__init__(ctx)
        self.store = {}

    def ingest(self, year, recs):
        for rid, content, y in recs:
            self.store[rid] = {"sig": self.ctx.sign("hospital", ECDSA, rec_msg(content, year)), "year": year}

    def evidence(self, rid):
        return dict(self.store[rid])

    def verify(self, content, claimed, ev, t):
        if not self.ctx.verify("hospital", ECDSA, rec_msg(content, claimed), ev["sig"]):
            return False
        return not (self.strict and self.sc.deprecated(ECDSA, t))

    def forge_present(self, content, claimed, t):
        s = self.ctx.adv_sign("hospital", ECDSA, t, rec_msg(content, claimed))
        return None if s is None else {"sig": s, "year": claimed}

    def tamper_storage(self, year, repl, t):
        for rid, new in repl.items():
            s = self.ctx.adv_sign("hospital", ECDSA, t, rec_msg(new, year))
            if s is not None:
                self.store[rid] = {"sig": s, "year": year}


class S0Strict(S0):
    strict = True


# ------------------------------------------------------------------ S1
class S1(Scheme):
    """Timestamp renewal over Merkle aggregates (RFC 4998 style, one signature per
    renewal). The custodian renews when it learns that the algorithm of the newest
    token is broken. The verifier requires every renewal to happen before the
    previous algorithm was deprecated."""

    def __init__(self, ctx):
        super().__init__(ctx)
        self.batches = {}

    def _creation_alg(self, y):
        return ECDSA if not self.sc.learned(ECDSA, y) else self.sc.best_alg(y)

    @staticmethod
    def _last(b):
        return b["ren"][-1][2] if b["ren"] else b["tok"]

    def ingest(self, year, recs):
        leaves = [h(b"REC", c) for _, c, _ in recs]
        rt = merkle.root(leaves)
        alg = self._creation_alg(year)
        sig = self.ctx.sign("custodian", alg, b"T0" + rt + str(year).encode())
        self.batches[year] = {
            "rids": [r for r, _, _ in recs], "leaves": leaves,
            "tok": {"alg": alg, "time": year, "root": rt, "sig": sig}, "ren": [],
        }
        for i, (rid, _, _) in enumerate(recs):
            self.index[rid] = (year, i)

    def step(self, year):
        order = sorted(self.batches)
        if not any(self.sc.learned(self._last(self.batches[y])["alg"], year) for y in order):
            return
        alg = self.sc.best_alg(year)
        leaves = [h(b"TOK", ser(self._last(self.batches[y]))) for y in order]
        rt = merkle.root(leaves)
        tok = {"alg": alg, "time": year, "root": rt,
               "sig": self.ctx.sign("custodian", alg, b"TR" + rt + str(year).encode())}
        for i, y in enumerate(order):
            self.batches[y]["ren"].append((merkle.path(leaves, i), i, tok))

    def evidence(self, rid):
        y, i = self.index[rid]
        b = self.batches[y]
        return {"path0": merkle.path(b["leaves"], i), "idx0": i, "tok0": b["tok"], "ren": list(b["ren"])}

    def verify(self, content, claimed, ev, t):
        c = self.ctx
        t0 = ev["tok0"]
        if not merkle.verify_path(h(b"REC", content), ev["idx0"], ev["path0"], t0["root"]):
            return False
        if t0["time"] != claimed:
            return False
        if not c.verify("custodian", t0["alg"], b"T0" + t0["root"] + str(t0["time"]).encode(), t0["sig"]):
            return False
        prev = t0
        for p, idx, tok in ev["ren"]:
            if not merkle.verify_path(h(b"TOK", ser(prev)), idx, p, tok["root"]):
                return False
            if not c.verify("custodian", tok["alg"], b"TR" + tok["root"] + str(tok["time"]).encode(), tok["sig"]):
                return False
            if tok["time"] < prev["time"]:
                return False
            if self.sc.deprecated(prev["alg"], t) and tok["time"] >= self.sc.dep_year(prev["alg"]):
                return False        # renewed too late: the old layer could already be forged
            prev = tok
        return not self.sc.deprecated(prev["alg"], t)

    def forge_present(self, content, claimed, t):
        leaves = [h(b"REC", content)]
        rt = merkle.root(leaves)
        sig = self.ctx.adv_sign("custodian", ECDSA, t, b"T0" + rt + str(claimed).encode())
        if sig is None:
            return None
        tok0 = {"alg": ECDSA, "time": claimed, "root": rt, "sig": sig}
        ev = {"path0": [], "idx0": 0, "tok0": tok0, "ren": []}
        prev = tok0
        for alg in (MLDSA,):      # extend the chain with every algorithm the adversary can sign with
            lv = [h(b"TOK", ser(prev))]
            r2 = merkle.root(lv)
            s2 = self.ctx.adv_sign("custodian", alg, t, b"TR" + r2 + str(claimed).encode())
            if s2 is None:
                break
            tok = {"alg": alg, "time": claimed, "root": r2, "sig": s2}
            ev["ren"].append(([], 0, tok))
            prev = tok
        return ev

    def tamper_storage(self, year, repl, t):
        b = self.batches[year]
        for rid, new in repl.items():
            b["leaves"][self.index[rid][1]] = h(b"REC", new)
        rt = merkle.root(b["leaves"])
        sig = self.ctx.adv_sign("custodian", ECDSA, t, b"T0" + rt + str(year).encode())
        if sig is not None:
            b["tok"] = {"alg": ECDSA, "time": year, "root": rt, "sig": sig}
            b["ren"] = []          # old renewal layers no longer match; the adversary cannot re-forge them


# ------------------------------------------------------------------ S3 / S3t
class S3(Scheme):
    """Per-record re-signing by the custodian with the newest algorithm.
    S3 (naive): the new layer binds only the record, no time. A verifier cannot tell
    whether a record was already forged when it was re-signed.
    S3t: each layer carries the year; the verifier applies the same renewal-before-
    deprecation rule as S1. Cost: one signature per record per renewal."""

    timed = False

    def __init__(self, ctx):
        super().__init__(ctx)
        self.store = {}

    def ingest(self, year, recs):
        for rid, content, y in recs:
            self.store[rid] = {"content_year": year, "layers": [
                {"party": "hospital", "alg": ECDSA, "time": year,
                 "sig": self.ctx.sign("hospital", ECDSA, self._body(content, year, year, b""))}]}
            self.index[rid] = (year, 0)
        self._contents = getattr(self, "_contents", {})
        for rid, content, _ in recs:
            self._contents[rid] = content

    def _body(self, content, claimed, time_, prev):
        t = time_ if self.timed else 0
        return rec_msg(content, claimed) + b"|" + str(t).encode() + b"|" + prev

    def step(self, year):
        todo = [r for r in sorted(self.store)
                if self.sc.learned(self.store[r]["layers"][-1]["alg"], year)]
        alg = self.sc.best_alg(year)
        for rid in todo[: self.sc.capacity_per_year]:
            st = self.store[rid]
            prev = h(b"LAY", ser(st["layers"][-1]))
            body = self._body(self._contents[rid], st["content_year"], year, prev)
            st["layers"].append({"party": "custodian", "alg": alg, "time": year,
                                 "sig": self.ctx.sign("custodian", alg, body)})

    def evidence(self, rid):
        return {"layers": list(self.store[rid]["layers"])}

    def verify(self, content, claimed, ev, t):
        prev_hash, prev = b"", None
        for lay in ev["layers"]:
            body = self._body(content, claimed, lay["time"], prev_hash)
            if not self.ctx.verify(lay["party"], lay["alg"], body, lay["sig"]):
                return False
            if prev is not None and self.timed:
                if lay["time"] < prev["time"]:
                    return False
                if self.sc.deprecated(prev["alg"], t) and lay["time"] >= self.sc.dep_year(prev["alg"]):
                    return False
            prev = lay
            prev_hash = h(b"LAY", ser(lay))
        if self.timed and ev["layers"][0]["time"] != claimed:
            return False
        return not self.sc.deprecated(prev["alg"], t)

    def forge_present(self, content, claimed, t):
        s = self.ctx.adv_sign("hospital", ECDSA, t, self._body(content, claimed, claimed, b""))
        if s is None:
            return None
        return {"layers": [{"party": "hospital", "alg": ECDSA, "time": claimed, "sig": s}]}

    def tamper_storage(self, year, repl, t):
        for rid, new in repl.items():
            s = self.ctx.adv_sign("hospital", ECDSA, t, self._body(new, year, year, b""))
            if s is not None:
                self.store[rid]["layers"] = [{"party": "hospital", "alg": ECDSA, "time": year, "sig": s}]
                self._contents[rid] = new


class S3Timed(S3):
    timed = True


SCHEMES = {
    "s0_lenient": S0,
    "s0_strict": S0Strict,
    "s1_ers_agg": S1,
    "s3_naive_resign": S3,
    "s3t_resign_timed": S3Timed,
}
