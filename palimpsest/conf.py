"""Confidentiality track: harvest now, decrypt later (HNDL).

Records are encrypted with AES-256-GCM under a fresh data key; the data key is wrapped for the archive with a
key encapsulation mechanism (KEM). The adversary records ciphertext in transit and steals archive backups. When a
KEM breaks (a scenario says which year), the adversary obtains the decapsulation key of that KEM and tries to
decrypt every copy it holds: real decapsulation, real key derivation, real AES-GCM. A record is exposed when its
plaintext is recovered before `created + sensitivity_years` (set by the scenario pack).

KEMs (all real implementations):
  x25519      ephemeral-static X25519 (DHKEM-style; `cryptography`)
  ml-kem-768  FIPS 203 from PQClean, OpenSSL or kyber-py (palimpsest.impls; PALIMPSEST_MLKEM or --mlkem)
  x-wing-combiner
              X25519 + ML-KEM-768 with the X-Wing combiner of draft-connolly-cfrg-xwing-kem-11 (SHA3-256 over
              ss_M, ss_X, ct_X, pk_X and the label); ciphertext ct_M || ct_X; independent random keys, so not
              interoperable with X-Wing implementations
  x-wing      X-Wing exactly as the draft (palimpsest.impls.XWingSpec), matching its test vectors

The break of a KEM is simulated (the adversary is handed the decapsulation key from that year on); everything
the adversary then does is real cryptography. Nothing models the cost of the attack itself.

    python -m palimpsest.conf --pack medical-jp --out results/conf_medical-jp.json
"""
import hashlib
import json
import os
import random
import time
from collections import Counter
from dataclasses import replace, dataclass, field, asdict
from typing import Dict, Optional, Tuple

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from . import impls
from .packs import PACKS
from .schema import RESULT_SCHEMA, SCENARIO_SCHEMA, TRACKS

X25519, MLKEM, XWING, XWING_SPEC = "x25519", "ml-kem-768", "x-wing-combiner", "x-wing"
XWING_LABEL = bytes.fromhex("5c2e2f2f5e5c")       # "\.//^\"


# ------------------------------------------------------------------ KEMs
def _raw(pk):
    return pk.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


class Kem:
    name = "kem"
    components = ()

    def keygen(self):
        raise NotImplementedError

    def encaps(self, pk):
        raise NotImplementedError

    def decaps(self, sk, ct):
        raise NotImplementedError


class X25519Kem(Kem):
    name, components = X25519, (X25519,)

    def keygen(self):
        sk = X25519PrivateKey.generate()
        return _raw(sk.public_key()), sk.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                                                       serialization.NoEncryption())

    def _kdf(self, ss, ct, pk):
        return HKDF(hashes.SHA256(), 32, salt=None, info=b"palimpsest x25519 kem" + ct + pk).derive(ss)

    def encaps(self, pk):
        e = X25519PrivateKey.generate()
        ct = _raw(e.public_key())
        ss = e.exchange(X25519PublicKey.from_public_bytes(pk))
        return self._kdf(ss, ct, pk), ct

    def decaps(self, sk, ct):
        k = X25519PrivateKey.from_private_bytes(sk)
        ss = k.exchange(X25519PublicKey.from_public_bytes(ct))
        return self._kdf(ss, ct, _raw(k.public_key()))


class MlKem(Kem):
    """ML-KEM-768 from the implementation chosen in palimpsest.impls (PALIMPSEST_MLKEM)."""
    name, components = MLKEM, (MLKEM,)

    def keygen(self):
        return impls.mlkem().keygen()

    def encaps(self, pk):
        return impls.mlkem().encaps(pk)

    def decaps(self, sk, ct):
        return impls.mlkem().decaps(sk, ct)


class XWing(Kem):
    """X25519 + ML-KEM-768 with the X-Wing combiner and ciphertext layout, ML-KEM from the chosen implementation,
    independent random keys (not the draft's key generation). Private key: sk_x || pk_x || ML-KEM dk."""
    name, components = XWING, (X25519, MLKEM)

    def keygen(self):
        pk_x, sk_x = X25519Kem().keygen()
        pk_m, sk_m = impls.mlkem().keygen()
        return pk_m + pk_x, sk_x + pk_x + sk_m

    @staticmethod
    def combiner(ss_m, ss_x, ct_x, pk_x):
        return hashlib.sha3_256(ss_m + ss_x + ct_x + pk_x + XWING_LABEL).digest()

    def encaps(self, pk):
        pk_m, pk_x = pk[:1184], pk[1184:]
        e = X25519PrivateKey.generate()
        ct_x = _raw(e.public_key())
        ss_x = e.exchange(X25519PublicKey.from_public_bytes(pk_x))
        ss_m, ct_m = impls.mlkem().encaps(pk_m)
        return self.combiner(ss_m, ss_x, ct_x, pk_x), ct_m + ct_x

    def decaps(self, sk, ct):
        sk_x, pk_x, sk_m = sk[:32], sk[32:64], sk[64:]
        ct_m, ct_x = ct[:1088], ct[1088:]
        ss_m = impls.mlkem().decaps(sk_m, ct_m)
        ss_x = X25519PrivateKey.from_private_bytes(sk_x).exchange(X25519PublicKey.from_public_bytes(ct_x))
        return self.combiner(ss_m, ss_x, ct_x, pk_x)


class XWingSpecKem(Kem):
    """X-Wing exactly as draft-connolly-cfrg-xwing-kem-11 (palimpsest.impls.XWingSpec, checked against the draft's
    test vectors). Pure Python ML-KEM underneath, so slower."""
    name, components = XWING_SPEC, (X25519, MLKEM)

    def __init__(self):
        self._x = None

    @property
    def x(self):
        if self._x is None:
            self._x = impls.XWingSpec()
        return self._x

    def keygen(self):
        return self.x.keygen()

    def encaps(self, pk):
        return self.x.encaps(pk)

    def decaps(self, sk, ct):
        return self.x.decaps(sk, ct)


KEMS = {X25519: X25519Kem(), MLKEM: MlKem(), XWING: XWing(), XWING_SPEC: XWingSpecKem()}


# ------------------------------------------------------------------ scenario
@dataclass(frozen=True)
class ConfScenario:
    name: str
    pack: str
    kem_breaks: Dict[str, Optional[int]]        # component -> first year its decapsulation keys are recoverable
    advisory_lead: int = 3                      # operator learns of a break this many years before it (negative: after)
    migrate_year: Optional[int] = None          # policy date: from this year new records use x-wing (policy schemes)
    capacity_per_year: int = 100                # re-wrap operations per year
    backup_years: Tuple[int, ...] = ()          # years in which the adversary copies the archive
    seed: int = 0
    horizon: int = 60
    sensitivity_years: Optional[int] = None     # overrides the pack's value (sensitivity analysis)
    transit_capture: Optional[float] = None     # overrides the pack's value (stress sets: the strong adversary)
    downgrade_share: float = 0.0                # share of transfers negotiated down to X25519 (peer without PQ support)
    adaptive_backups: int = 0                   # backup copies timed by an adversary who sees the archive's state

    def broken(self, comp, t):
        b = self.kem_breaks.get(comp)
        return b is not None and t >= b

    def kem_broken(self, kem, t):
        return all(self.broken(c, t) for c in KEMS[kem].components)

    def learned(self, comp, y):
        b = self.kem_breaks.get(comp)
        return b is not None and y >= b - self.advisory_lead

    def kem_learned(self, kem, y):
        """Operator treats a KEM as unsafe once any component is known to break (conservative)."""
        return any(self.learned(c, y) for c in KEMS[kem].components)

    def to_dict(self):
        d = asdict(self)
        d["backup_years"] = list(self.backup_years)
        return d


def generate(pack_name, seed, n):
    """Seeded scenarios for a pack. A cryptographically relevant quantum computer arrives in 75% of scenarios and
    breaks X25519 in years 6-20 (as ECDSA in the integrity track's generator); in the rest X25519 never breaks.
    ML-KEM-768 breaks in 35% of scenarios (years 8-45, a cryptanalytic surprise), independently. Hybrid KEMs only
    differ from ML-KEM alone where ML-KEM breaks and X25519 does not (yet): these priors are the author's."""
    pk = PACKS[pack_name]
    rng = random.Random(f"{pack_name}:{seed}")
    out = []
    for i in range(n):
        xb = rng.randint(6, 20)
        if rng.random() < 0.25:
            xb = None
        mb = rng.randint(8, 45) if rng.random() < 0.35 else None
        backups = tuple(sorted(rng.sample(range(1, 30), pk.backup_thefts)))
        out.append(ConfScenario(
            f"c-{pack_name}-{seed}-{i:03d}", pack_name, {X25519: xb, MLKEM: mb},
            advisory_lead=rng.choice([-4, -2, 0, 2, 3, 5, 8, 12]),
            migrate_year=rng.choice([4, 4, 9, 9, 14]),          # 2030, 2035, 2040 if year 0 is 2026
            capacity_per_year=rng.choice([5, 10, 30, 100, 300]),
            backup_years=backups, seed=rng.randrange(1 << 30)))
    return out


def named(pack_name):
    """Hand-made cases, one property each."""
    S = lambda nm, b, **kw: ConfScenario(f"{nm}", pack_name, b, **kw)
    return [
        S("x25519-early", {X25519: 8, MLKEM: None}, advisory_lead=3, migrate_year=4, backup_years=(5, 12)),
        S("x25519-late", {X25519: 20, MLKEM: None}, advisory_lead=3, migrate_year=4, backup_years=(5, 12)),
        S("no-warning", {X25519: 10, MLKEM: None}, advisory_lead=-3, migrate_year=14, backup_years=(5, 12)),
        S("mlkem-surprise", {X25519: 15, MLKEM: 12}, advisory_lead=0, migrate_year=4, backup_years=(5, 12)),
        S("mlkem-flaw-no-crqc", {X25519: None, MLKEM: 12}, advisory_lead=0, migrate_year=4, backup_years=(5, 12)),
        S("both-break", {X25519: 10, MLKEM: 25}, advisory_lead=3, migrate_year=4, backup_years=(5, 30)),
        S("slow-rewrap", {X25519: 12, MLKEM: None}, advisory_lead=5, migrate_year=9, capacity_per_year=5, backup_years=(5, 11)),
    ]


def _age_order(rid):
    """Renewal order: oldest record first. Ids are "r{year}-{index}", and sorting them as strings would put
    year 10 before year 2 (PAL-18)."""
    year, _, index = rid.lstrip("r").partition("-")
    return (int(year), index) if year.isdigit() else (float("inf"), rid)


# ------------------------------------------------------------------ context and schemes
class Ctx:
    """Archive key pairs per KEM, operation counters, and the adversary's key oracle."""

    def __init__(self, sc):
        self.sc = sc
        self._keys = {}
        self.ops, self.secs = Counter(), Counter()

    def keys(self, kem):
        if kem not in self._keys:
            self._keys[kem] = KEMS[kem].keygen()
        return self._keys[kem]

    def wrap(self, kem, dek, aad):
        t0 = time.perf_counter()
        ss, ct = KEMS[kem].encaps(self.keys(kem)[0])
        self.secs[kem] += time.perf_counter() - t0
        self.ops[kem] += 1
        nonce = os.urandom(12)
        return {"kem": kem, "ct": ct, "nonce": nonce, "wdek": AESGCM(ss).encrypt(nonce, dek, aad)}

    def unwrap(self, w, aad, sk=None):
        ss = KEMS[w["kem"]].decaps(sk if sk is not None else self.keys(w["kem"])[1], w["ct"])
        return AESGCM(ss).decrypt(w["nonce"], w["wdek"], aad)

    def wrap_uncounted(self, kem, dek, aad):
        """A wrap made by someone else (the peer of a downgraded transfer): not the archive's cost."""
        ops, secs = Counter(self.ops), Counter(self.secs)
        w = self.wrap(kem, dek, aad)
        self.ops, self.secs = ops, secs
        return w

    def adversary_sk(self, kem, t):
        """The adversary's copy of the archive's decapsulation key for `kem`, if every component is broken at t."""
        if not self.sc.kem_broken(kem, t):
            return None
        return self.keys(kem)[1]


def seal(ctx, kem, rid, content):
    dek = AESGCM.generate_key(256)
    nonce = os.urandom(12)
    aad = rid.encode()
    return {"rid": rid, "nonce": nonce, "ct": AESGCM(dek).encrypt(nonce, content, aad), "wrap": ctx.wrap(kem, dek, aad)}


def open_(ctx, obj, sk=None):
    aad = obj["rid"].encode()
    dek = ctx.unwrap(obj["wrap"], aad, sk)
    return AESGCM(dek).decrypt(obj["nonce"], obj["ct"], aad)


class ConfScheme:
    """ingest(year, recs) -> objects sent in transit; step(year) for maintenance; store holds the archive."""
    name = "base"
    kem = X25519

    def __init__(self, ctx):
        self.ctx, self.sc = ctx, ctx.sc
        self.store = {}

    def kem_for_new(self, year):
        return self.kem

    def ingest(self, year, recs):
        sent = []
        for rid, content in recs:
            obj = seal(self.ctx, self.kem_for_new(year), rid, content)
            self.store[rid] = obj
            sent.append(obj)
        return sent

    def step(self, year):
        pass

    def rewrap(self, year, target):
        """Re-wrap data keys of records whose KEM the operator now distrusts (capacity-limited). The data key and
        the record ciphertext stay the same, so copies taken earlier keep their old wrap."""
        todo = [rid for rid, o in sorted(self.store.items(), key=lambda kv: _age_order(kv[0]))
                if o["wrap"]["kem"] != target and self.sc.kem_learned(o["wrap"]["kem"], year)]
        for rid in todo[: self.sc.capacity_per_year]:
            o = self.store[rid]
            aad = rid.encode()
            dek = self.ctx.unwrap(o["wrap"], aad)
            self.store[rid] = dict(o, wrap=self.ctx.wrap(target, dek, aad))


class C0Classical(ConfScheme):
    """X25519 only, never migrates."""
    name, kem = "c0_x25519", X25519


class C1ClassicalRewrap(ConfScheme):
    """X25519; once the operator learns of the X25519 break, new records use X-Wing and stored records are re-wrapped."""
    name, kem = "c1_x25519_rewrap", X25519

    def kem_for_new(self, year):
        return XWING if self.sc.kem_learned(X25519, year) else X25519

    def step(self, year):
        if self.sc.kem_learned(X25519, year):
            self.rewrap(year, XWING)


class C2MlKem(ConfScheme):
    """ML-KEM-768 only, from the start."""
    name, kem = "c2_mlkem", MLKEM


class C3XWing(ConfScheme):
    """X-Wing hybrid from the start."""
    name, kem = "c3_xwing_combiner", XWING


class C4PolicyMigrate(ConfScheme):
    """X25519 until the policy year, then X-Wing for new records and re-wrapping of stored ones."""
    name, kem = "c4_policy_migrate", X25519

    def kem_for_new(self, year):
        return XWING if self.sc.migrate_year is not None and year >= self.sc.migrate_year else X25519

    def step(self, year):
        if self.sc.migrate_year is not None and year >= self.sc.migrate_year:
            todo = [rid for rid, o in sorted(self.store.items(), key=lambda kv: _age_order(kv[0]))
                    if o["wrap"]["kem"] != XWING]
            for rid in todo[: self.sc.capacity_per_year]:
                o = self.store[rid]
                aad = rid.encode()
                dek = self.ctx.unwrap(o["wrap"], aad)
                self.store[rid] = dict(o, wrap=self.ctx.wrap(XWING, dek, aad))


class C5MlKemRewrap(ConfScheme):
    """ML-KEM-768 alone; if the operator learns of an ML-KEM break, re-wraps to X-Wing (whose X25519 half may be broken)."""
    name, kem = "c5_mlkem_rewrap", MLKEM

    def kem_for_new(self, year):
        return XWING if self.sc.kem_learned(MLKEM, year) else MLKEM

    def step(self, year):
        if self.sc.kem_learned(MLKEM, year):
            self.rewrap(year, XWING)


class C6XWingSpec(ConfScheme):
    """X-Wing as specified (draft-connolly-cfrg-xwing-kem-11) from the start."""
    name, kem = "c6_xwing_spec", XWING_SPEC


CONF_SCHEMES = {c.name: c for c in (C0Classical, C1ClassicalRewrap, C2MlKem, C3XWing, C4PolicyMigrate, C5MlKemRewrap,
                                    C6XWingSpec)}


# ------------------------------------------------------------------ runner
def load_plugin(spec):
    """Register an external ConfScheme subclass given as module:Class; returns its name. Runs in-process (no
    sandbox, unlike the integrity track): only run code you trust."""
    import importlib
    mod, cls = spec.split(":")
    c = getattr(importlib.import_module(mod), cls)
    if not issubclass(c, ConfScheme):
        raise TypeError(f"{spec} is not a palimpsest.conf.ConfScheme")
    CONF_SCHEMES[c.name] = c
    return c.name


def make_records(pack, seed):
    rng = random.Random(seed)
    out = {}
    for y in pack.create_years:
        out[y] = [(f"r{y}-{i:04d}", b"SYNTHETIC-RECORD|" + f"{y}-{i}|".encode() + rng.randbytes(96))
                  for i in range(pack.records_per_year)]
    return out


X_GRID = (1, 2, 5, 10, 20, 50, 100)            # sensitivity periods for which exposure is also reported
HALF_LIVES = (2, 10, 50)                         # value half-lives (years) for the harm measure
SINGLE = (X25519, MLKEM)                         # KEMs that one break defeats


def _adaptive_years(sc, scheme_name, k):
    """The years an adversary with insider knowledge copies the archive: the k years (1-29) after maintenance in
    which the most stored records are protected by a single algorithm. Ties go to the earlier year."""
    probe = replace(sc, adaptive_backups=0, backup_years=(), downgrade_share=0.0, transit_capture=0.0)
    counts = run_one(probe, scheme_name, _probe=True)
    best = sorted(range(1, 30), key=lambda y: (-counts.get(y, 0), y))[:k]
    return tuple(sorted(best))


def run_one(sc, scheme_name, _probe=False):
    if sc.adaptive_backups and not _probe:
        sc = replace(sc, backup_years=tuple(sorted(set(sc.backup_years) |
                                                   set(_adaptive_years(sc, scheme_name, sc.adaptive_backups)))),
                     adaptive_backups=0)
    pack = PACKS[sc.pack]
    ctx = Ctx(sc)
    s = CONF_SCHEMES[scheme_name](ctx)
    recs = make_records(pack, sc.seed)
    truth, created = {}, {}
    rng = random.Random(sc.seed ^ 0x5EED)
    captured = []                          # (capture year, channel, rid, object copy)
    learn_year = swap_year = None
    single_by_year = {}
    drng = random.Random(sc.seed ^ 0xD0)    # separate stream: results without downgrades are unchanged
    for y in range(sc.horizon):
        if y in recs:
            sent = s.ingest(y, recs[y])
            for rid, c in recs[y]:
                truth[rid], created[rid] = c, y
            for o in sent:
                down = sc.downgrade_share > 0 and drng.random() < sc.downgrade_share and o["wrap"]["kem"] != X25519
                if down:       # the transfer itself was protected only by X25519; the stored copy is unchanged
                    aad = o["rid"].encode()
                    o = dict(o, wrap=ctx.wrap_uncounted(X25519, ctx.unwrap(o["wrap"], aad), aad))
                if rng.random() < (pack.transit_capture if sc.transit_capture is None else sc.transit_capture):
                    captured.append((y, "transit", o["rid"], o))
        # time to crypto-swap: from the year the operator learns that a KEM in use will break (every component of
        # it) to the first year in which no stored record uses such a KEM (0: swapped in the same year)
        doomed = lambda k: all(sc.learned(c, y) for c in KEMS[k].components)
        if learn_year is None and any(doomed(o["wrap"]["kem"]) for o in s.store.values()):
            learn_year = y
        s.step(y)
        if learn_year is None and any(doomed(o["wrap"]["kem"]) for o in s.store.values()):
            learn_year = y
        if learn_year is not None and swap_year is None and s.store and \
                not any(doomed(o["wrap"]["kem"]) for o in s.store.values()):
            swap_year = y
        single_by_year[y] = sum(1 for o in s.store.values() if o["wrap"]["kem"] in SINGLE)
        if y in sc.backup_years:
            for rid, o in s.store.items():
                captured.append((y, "backup", rid, dict(o)))
    if _probe:
        return single_by_year
    # the adversary tries again whenever its capability or its holdings change
    events = sorted({b for b in sc.kem_breaks.values() if b is not None} | {c[0] for c in captured})
    # the first year each record's plaintext is recovered (events ascend, so the first success is the earliest);
    # whether that counts as exposure depends on how long the content stays sensitive, so any X can be read off
    decrypted = {}                         # rid -> (year, channel)
    attempts = success = 0
    for t in events:
        for (cy, ch, rid, o) in captured:
            if cy > t or rid in decrypted:
                continue
            sk = ctx.adversary_sk(o["wrap"]["kem"], t)
            if sk is None:
                continue
            attempts += 1
            try:
                pt = open_(ctx, o, sk)
            except Exception:
                continue
            if pt == truth[rid]:
                success += 1
                decrypted[rid] = (t, ch)
    X = sc.sensitivity_years or pack.sensitivity_years
    exposed = {rid: v for rid, v in decrypted.items() if v[0] < created[rid] + X}
    # owner availability: every record decryptable with the archive's current keys at the end of retention
    avail = 0
    for rid, o in s.store.items():
        try:
            avail += open_(ctx, o) == truth[rid]
        except Exception:
            pass
    n = len(truth)
    wrap_bytes = sum(len(o["wrap"]["ct"]) + len(o["wrap"]["wdek"]) + 12 for o in s.store.values()) / n
    final_kems = Counter(o["wrap"]["kem"] for o in s.store.values())
    out = {
        "scenario": sc.name, "pack": sc.pack, "scheme": scheme_name, "advisory_lead": sc.advisory_lead,
        "kem_breaks": sc.kem_breaks, "migrate_year": sc.migrate_year, "capacity": sc.capacity_per_year,
        "backup_years": list(sc.backup_years), "downgrade_share": sc.downgrade_share,
        "metrics": {
            "exposed_share": len(exposed) / n,
            "exposed_transit": sum(1 for v in exposed.values() if v[1] == "transit") / n,
            "exposed_backup": sum(1 for v in exposed.values() if v[1] == "backup") / n,
            "first_exposure_year": min((v[0] for v in exposed.values()), default=None),
            "exposed_by_x": {x: sum(1 for rid, v in decrypted.items() if v[0] < created[rid] + x) / n
                             for x in X_GRID},
            # harm: the value left when the plaintext is recovered, value halving every h years (1 = fresh)
            "harm_by_half_life": {h: round(sum(0.5 ** ((v[0] - created[rid]) / h) for rid, v in decrypted.items()) / n, 4)
                                  for h in HALF_LIVES},
            "captured_copies": len(captured), "decrypt_attempts": attempts, "decrypt_success": success,
            "owner_availability": avail / n,
            "time_to_crypto_swap": (None if learn_year is None else
                                    (swap_year - learn_year if swap_year is not None else "not within horizon")),
            "wrap_bytes_per_record": round(wrap_bytes, 1),
            "kem_ops_per_record": round(sum(ctx.ops.values()) / n, 3),
            "final_kems": dict(final_kems),
        },
        "kem_secs": {k: round(v, 4) for k, v in ctx.secs.items()},
    }
    if hasattr(s, "agent_stats"):                  # agent track: calls, invalid actions, tokens, decision log
        out["agent"] = s.agent_stats()
    return out


def main(argv=None):
    import argparse
    from concurrent.futures import ProcessPoolExecutor
    ap = argparse.ArgumentParser(description="Palimpsest confidentiality track (HNDL)")
    ap.add_argument("--pack", choices=sorted(PACKS), default="medical-jp")
    ap.add_argument("--set", choices=["named", "dev"], default="dev")
    ap.add_argument("--n-scenarios", type=int, default=60)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--schemes", nargs="+", default=None)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--out", default=None)
    ap.add_argument("--mlkem", choices=list(impls.MLKEM_IMPLS), default=None,
                    help="ML-KEM-768 implementation; outcomes must not depend on it")
    a = ap.parse_args(argv)
    if a.mlkem:
        os.environ["PALIMPSEST_MLKEM"] = a.mlkem
    scs = named(a.pack) if a.set == "named" else generate(a.pack, a.seed, a.n_scenarios)
    schemes = a.schemes or list(CONF_SCHEMES)
    jobs = [(sc, s) for sc in scs for s in schemes]
    with ProcessPoolExecutor(a.jobs) as ex:
        cells = list(ex.map(_run, jobs))
    cells.sort(key=lambda c: (c["scenario"], c["scheme"]))
    out = a.out or f"results/conf_{a.set}_{a.pack}.json"
    from . import __version__
    json.dump({"version": __version__, "track": "confidentiality", "result_schema": RESULT_SCHEMA,
               "implementations": {"ml-kem-768": os.environ.get("PALIMPSEST_MLKEM", "pqclean"), "x-wing": "kyberpy (spec)"},
               "scenario_schema": SCENARIO_SCHEMA, "pack": PACKS[a.pack].to_dict(),
               "args": vars(a), "scenarios": [sc.to_dict() for sc in scs], "cells": cells},
              open(out, "w"), indent=1, default=lambda b: b.hex() if isinstance(b, bytes) else str(b))
    print(f"wrote {out} {len(cells)} cells")


def _run(job):
    return run_one(*job)


assert "confidentiality" in TRACKS

if __name__ == "__main__":
    main()
