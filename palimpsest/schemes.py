"""Reference archive schemes. Each one is an operator plus a third-party verifier.

Interface every scheme implements (see also palimpsest/api.py):

    ingest(year, records)               operator stores records created in `year`; records = [(rid, content, year)]
    step(year)                          operator's yearly maintenance (renewals, re-timestamping)
    evidence(rid)                       evidence a third party would be given for a record
    verify(content, claimed, ev, t)     third-party verifier at year t (sees only evidence + public keys + policy)
    forge_present(content, claimed, t)  adversary builds evidence from recovered keys (None if it cannot)
    tamper_storage(year, repl, t)       adversary overwrites stored data for `year`

The adversary holds the private keys of every algorithm broken at year t (key recovery) and,
for a broken hash function, can make colliding records (modelled for the record hash only;
Merkle/tree inner nodes are not attacked). It never holds a key of an unbroken algorithm.
"""
import time
from collections import Counter

from . import ers
from .algs import ALGS, ECDSA, MLDSA
from .model import H1, H2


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


def dig(*parts):
    return ers.hh(H1, *parts)


class Ctx:
    """Keys, operator cost counters, adversary key recovery, record hashing with collisions."""

    def __init__(self, scenario):
        self.sc = scenario
        self._keys = {}
        self.coll = {}             # (hash id, digest of forged content) -> digest of original content
        self.ops = Counter()       # signing operations by algorithm (operator and TSA)
        self.secs = Counter()      # signing wall-clock seconds by algorithm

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

    def rh(self, hid, content):
        """Record hash. A broken hash lets the adversary register colliding content."""
        raw = ers.hh(hid, b"REC", content)
        return self.coll.get((hid, raw), raw)

    def collide(self, hid, orig, new, t):
        if self.sc.hbroken(hid, t):
            self.coll[(hid, ers.hh(hid, b"REC", new))] = ers.hh(hid, b"REC", orig)


class Scheme:
    name = "base"

    def __init__(self, ctx):
        self.ctx, self.sc = ctx, ctx.sc
        self.index = {}
        self.contents = {}

    def remember(self, recs):
        for rid, c, _ in recs:
            self.contents[rid] = c

    def rm(self, content, year, hid=H1):
        return self.ctx.rh(hid, content) + str(year).encode()

    def step(self, year):
        pass

    def tamper_storage(self, year, repl, t):
        raise NotImplementedError


# ------------------------------------------------------------------ S0
class S0(Scheme):
    """One classical signature by the hospital per record. Nothing else.
    lenient: accepts a valid signature regardless of algorithm or hash status.
    strict : rejects once the algorithm or the hash is deprecated."""

    strict = False

    def __init__(self, ctx):
        super().__init__(ctx)
        self.store = {}

    def ingest(self, year, recs):
        self.remember(recs)
        for rid, content, y in recs:
            self.store[rid] = {"sig": self.ctx.sign("hospital", ECDSA, self.rm(content, year)), "year": year}

    def evidence(self, rid):
        return dict(self.store[rid])

    def verify(self, content, claimed, ev, t):
        if not self.ctx.verify("hospital", ECDSA, self.rm(content, claimed), ev["sig"]):
            return False
        return not (self.strict and self.sc.layer_dead(ECDSA, H1, t))

    def forge_present(self, content, claimed, t):
        s = self.ctx.adv_sign("hospital", ECDSA, t, self.rm(content, claimed))
        return None if s is None else {"sig": s, "year": claimed}

    def tamper_storage(self, year, repl, t):
        for rid, new in repl.items():
            self.contents[rid] = new
            s = self.ctx.adv_sign("hospital", ECDSA, t, self.rm(new, year))
            if s is not None:
                self.store[rid] = {"sig": s, "year": year}


class S0Strict(S0):
    strict = True


# ------------------------------------------------------------------ S3 family
class S3(Scheme):
    """Per-record re-signing with the newest algorithm and hash.
    S3  (naive): the new layer binds only the record, no time. A verifier cannot tell
                 whether a record was already forged when it was re-signed.
    S3t (timed): each layer carries the year; the verifier requires every renewal to precede
                 the deprecation of the previous layer's algorithm and hash.
    LTA        : like S3t, but renewals are issued by an external timestamp authority that
                 adopts new algorithms `tsa_lag` years later (PAdES-LTA style document timestamps)."""

    timed = False
    renew_party = "custodian"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.store = {}

    def _body(self, content, claimed, time_, prev, hid):
        t = time_ if self.timed else 0
        return self.rm(content, claimed, hid) + b"|" + str(t).encode() + b"|" + prev

    def ingest(self, year, recs):
        self.remember(recs)
        for rid, content, y in recs:
            self.store[rid] = {"layers": [
                {"party": "hospital", "alg": ECDSA, "hid": H1, "time": year,
                 "sig": self.ctx.sign("hospital", ECDSA, self._body(content, year, year, b"", H1))}]}

    def step(self, year):
        lag = self.sc.tsa_lag if self.renew_party == "tsa" else 0
        alg, hid = self.sc.cur_alg(year, lag), self.sc.best_hash(year)
        todo = []
        for rid in sorted(self.store):
            last = self.store[rid]["layers"][-1]
            due = self.sc.learned(last["alg"], year) or self.sc.hlearned(last["hid"], year)
            if due and (alg, hid) != (last["alg"], last["hid"]):
                todo.append(rid)
        for rid in todo[: self.sc.capacity_per_year]:
            st = self.store[rid]
            prev = dig(b"LAY", ser(st["layers"][-1]))
            body = self._body(self.contents[rid], self._claimed(rid), year, prev, hid)
            st["layers"].append({"party": self.renew_party, "alg": alg, "hid": hid, "time": year,
                                 "sig": self.ctx.sign(self.renew_party, alg, body)})

    def _claimed(self, rid):
        return self.store[rid]["layers"][0]["time"]

    def evidence(self, rid):
        return {"layers": list(self.store[rid]["layers"])}

    def verify(self, content, claimed, ev, t):
        prev, prev_hash = None, b""
        for lay in ev["layers"]:
            body = self._body(content, claimed, lay["time"], prev_hash, lay["hid"])
            if not self.ctx.verify(lay["party"], lay["alg"], body, lay["sig"]):
                return False
            if prev is not None and self.timed:
                if lay["time"] < prev["time"]:
                    return False
                d = self.sc.layer_dep(prev["alg"], prev["hid"])
                if d is not None and d <= t and lay["time"] >= d:
                    return False
            prev, prev_hash = lay, dig(b"LAY", ser(lay))
        if self.timed and ev["layers"][0]["time"] != claimed:
            return False
        return not self.sc.layer_dead(prev["alg"], prev["hid"], t)

    def forge_present(self, content, claimed, t):
        s = self.ctx.adv_sign("hospital", ECDSA, t, self._body(content, claimed, claimed, b"", H1))
        if s is None:
            return None
        return {"layers": [{"party": "hospital", "alg": ECDSA, "hid": H1, "time": claimed, "sig": s}]}

    def tamper_storage(self, year, repl, t):
        for rid, new in repl.items():
            self.contents[rid] = new
            s = self.ctx.adv_sign("hospital", ECDSA, t, self._body(new, year, year, b"", H1))
            if s is not None:
                self.store[rid]["layers"] = [{"party": "hospital", "alg": ECDSA, "hid": H1, "time": year, "sig": s}]


class S3Timed(S3):
    timed = True


class Lta(S3Timed):
    renew_party = "tsa"

    def step(self, year):
        if self.sc.tsa_down(year):
            return                           # renewals are TSA tokens: nothing can be issued during an outage
        super().step(year)


# ------------------------------------------------------------------ ERS (RFC 4998 reading)
def tsmsg(root, hid, time_):
    return b"TS|" + root + b"|" + hid.encode() + b"|" + str(time_).encode()


class Ers(Scheme):
    """Archive timestamp chains after RFC 4998, with an external timestamp authority (TSA).

    * reduced hash trees with sorted-concatenation groups (section 4)
    * timestamp renewal: hash of the previous timeStamp is timestamped in a new ArchiveTimeStamp
      of the same chain, same hash function, batched over many records (section 5.2)
    * hash-tree renewal: new chain, new hash function, leaf = H(H(data) || H(all earlier chains)) (section 5.2)
    * verification follows section 5.3: each ArchiveTimeStamp must be valid when the next one is made;
      a new chain must start before the previous chain became invalid; the last one must be valid now.

    This is the author's reading of the RFC; it is not byte-compatible with ASN.1 DER evidence
    records and has not been tested against another implementation."""

    def __init__(self, ctx):
        super().__init__(ctx)
        self.hist = {}     # rid -> list of chain objects (chains are shared between records)

    def _tok(self, root, hid, y):
        alg = self.sc.cur_alg(y, self.sc.tsa_lag)
        return {"alg": alg, "time": y, "root": root, "sig": self.ctx.sign("tsa", alg, tsmsg(root, hid, y))}

    def ingest(self, year, recs):
        self.remember(recs)
        hid = self.sc.best_hash(year)
        levels = ers.build([self.ctx.rh(hid, c) for _, c, _ in recs], hid)
        chain = {"hid": hid, "ats": [{"levels": levels, "idx": {rid: i for i, (rid, _, _) in enumerate(recs)},
                                      "tok": self._tok(ers.root(levels), hid, year)}]}
        for rid, _, _ in recs:
            self.hist[rid] = [chain]

    def evidence(self, rid):
        chains = []
        for c in self.hist[rid]:
            ats = []
            for a in c["ats"]:
                i = a["idx"][rid] if isinstance(a["idx"], dict) else a["idx"]
                ats.append({"lists": ers.reduce(a["levels"], i), "tok": a["tok"]})
            chains.append({"hid": c["hid"], "ats": ats})
        return {"chains": chains}

    def step(self, y):
        sc = self.sc
        if sc.tsa_down(y):
            return                           # no tokens, no renewals during a TSA outage
        last = list({id(h[-1]): h[-1] for h in self.hist.values()}.values())
        if any(sc.hlearned(c["hid"], y) for c in last):
            nh = sc.best_hash(y)
            rids = sorted(self.hist)
            leaves = [ers.hh(nh, self.ctx.rh(nh, self.contents[r]), ers.hh(nh, ser(self.evidence(r)["chains"])))
                      for r in rids]
            levels = ers.build(leaves, nh)
            chain = {"hid": nh, "ats": [{"levels": levels, "idx": {r: i for i, r in enumerate(rids)},
                                         "tok": self._tok(ers.root(levels), nh, y)}]}
            for r in rids:
                self.hist[r].append(chain)
            return
        tsa_alg = sc.cur_alg(y, sc.tsa_lag)
        due = [c for c in last if sc.learned(c["ats"][-1]["tok"]["alg"], y) and tsa_alg != c["ats"][-1]["tok"]["alg"]]
        for hid in sorted({c["hid"] for c in due}):
            cs = [c for c in due if c["hid"] == hid]
            levels = ers.build([ers.hh(hid, ser(c["ats"][-1]["tok"])) for c in cs], hid)
            tok = self._tok(ers.root(levels), hid, y)
            for i, c in enumerate(cs):
                c["ats"].append({"levels": levels, "idx": i, "tok": tok})

    def verify(self, content, claimed, ev, t):
        sc, ctx = self.sc, self.ctx
        chains = ev["chains"]
        for ci, ch in enumerate(chains):
            hid, ats = ch["hid"], ch["ats"]
            for ai, a in enumerate(ats):
                tok = a["tok"]
                if not ctx.verify("tsa", tok["alg"], tsmsg(tok["root"], hid, tok["time"]), tok["sig"]):
                    return False
                if ci == 0 and ai == 0:
                    leaf = ctx.rh(hid, content)
                    if tok["time"] != claimed:
                        return False
                elif ai == 0:
                    leaf = ers.hh(hid, ctx.rh(hid, content), ers.hh(hid, ser(chains[:ci])))
                    pch = chains[ci - 1]
                    pt = pch["ats"][-1]["tok"]
                    d = sc.layer_dep(pt["alg"], pch["hid"])
                    if tok["time"] < pt["time"] or (d is not None and tok["time"] >= d):
                        return False
                else:
                    prev = ats[ai - 1]["tok"]
                    leaf = ers.hh(hid, ser(prev))
                    d = sc.layer_dep(prev["alg"], hid)
                    if tok["time"] < prev["time"] or (d is not None and tok["time"] >= d):
                        return False
                if not ers.check(leaf, a["lists"], tok["root"], hid):
                    return False
        lastc = chains[-1]
        lt = lastc["ats"][-1]["tok"]
        return not sc.layer_dead(lt["alg"], lastc["hid"], t)

    def forge_present(self, content, claimed, t):
        algs = [a for a in (ECDSA, MLDSA) if self.sc.broken(a, t)]
        if not algs:
            return None
        hid = H1
        levels = ers.build([self.ctx.rh(hid, content)], hid)
        root0 = ers.root(levels)
        tok = {"alg": algs[0], "time": claimed, "root": root0,
               "sig": self.ctx.adv_sign("tsa", algs[0], t, tsmsg(root0, hid, claimed))}
        ats = [{"lists": ers.reduce(levels, 0), "tok": tok}]
        for alg in algs[1:]:
            lv = ers.build([ers.hh(hid, ser(tok))], hid)
            r2 = ers.root(lv)
            tok = {"alg": alg, "time": claimed, "root": r2,
                   "sig": self.ctx.adv_sign("tsa", alg, t, tsmsg(r2, hid, claimed))}
            ats.append({"lists": ers.reduce(lv, 0), "tok": tok})
        return {"chains": [{"hid": hid, "ats": ats}]}

    def tamper_storage(self, year, repl, t):
        alg = next((a for a in (ECDSA, MLDSA) if self.sc.broken(a, t)), None)
        for rid, new in repl.items():
            self.contents[rid] = new
            if alg is None:
                continue                      # hash collision only: genuine evidence stays in place
            hid = self.hist[rid][0]["hid"]
            levels = ers.build([self.ctx.rh(hid, new)], hid)
            r0 = ers.root(levels)
            tok = {"alg": alg, "time": year, "root": r0,
                   "sig": self.ctx.adv_sign("tsa", alg, t, tsmsg(r0, hid, year))}
            self.hist[rid] = [{"hid": hid, "ats": [{"levels": levels, "idx": 0, "tok": tok}]}]


SCHEMES = {
    "s0_lenient": S0,
    "s0_strict": S0Strict,
    "s3_naive_resign": S3,
    "s3t_resign_timed": S3Timed,
    "lta_per_record": Lta,
    "ers_rfc4998": Ers,
}
