"""Build RFC 4998 evidence records as real DER with palimpsest.der and give them to the BSI ERVerifyTool.

    pip install asn1crypto cryptography
    python -I conformance/ers_der_check.py <built clone of BSI ERVerifyTool>

The records follow the process of palimpsest.schemes.Ers (reduced hash tree of a batch, timestamp
renewal by hashing the previous token, hash-tree renewal into a new chain whose leaf is
H(H(data) || H(earlier chains))), but with RFC encodings: plain data hashes and DER tokens. The
timestamps are real RFC 3161 tokens signed by one simulated authority with ECDSA P-256. The tool is
run with its default profile and cannot check certificate paths or revocation offline, so the report
major result is never 'valid'; what is compared is the hash-tree part of the verdict and the
signature-math part. Prints one line per case and exits 1 if a case differs from what is expected."""
import datetime as dt, os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from palimpsest import der, ers
from palimpsest.algs import ALGS, ECDSA


def run_tool(root, er, data):
    with tempfile.TemporaryDirectory() as d:
        fe, fd = os.path.join(d, "r.ers"), os.path.join(d, "d.bin")
        open(fe, "wb").write(er)
        open(fd, "wb").write(data)
        out = subprocess.run([os.path.join(root, "cli/build/install/ErVerifyTool-cli/bin/checktool"), "-conf",
                              os.path.join(root, "commons/src/test/resources/config.xml"), "-er", fe, "-data", fd],
                             capture_output=True, text=True, timeout=120).stdout
    out = re.sub(r'xmlns:\w+="[^"]*"', "", out)
    res = [(m.group(1), m.group(2).rsplit(":", 1)[-1], m.group(4) or "") for m in re.finditer(
        r'<(?:ns\d:)?(\w+)[^>]*>\s*<(?:ns\d:)?ResultMajor>([^<]*)</[^>]*>(<[^>]*ResultMinor>([^<]*)</[^>]*>)?(?:<[^>]*ResultMessage[^>]*>([^<]*))?', out)]
    msgs = re.findall(r'<(?:ns\d:)?ResultMessage[^>]*>([^<]*)', out)
    return {"top": res[0][1] if res else "none", "msgs": msgs,
            "tree_ok": (res[0][1] if res else "none") in ("InsufficientInformation", "Success")
                         and not any(a == "FormatOK" and b == "invalid" for a, b, _ in res[1:]),
            "details": [(a, b) for a, b, _ in res[1:]], "raw": out}


class Tsa:
    def __init__(self, alg=ECDSA):
        self.alg = alg
        self.pk, self.sk = ALGS[alg].keygen()
        self.cert = der.self_signed_cert(self.sk, "Palimpsest TSA") if alg == ECDSA else None
        self.crl = der.empty_crl(self.sk, "Palimpsest TSA") if alg == ECDSA else None
        self.n = 0

    def token(self, hid, imprint, year):
        self.n += 1
        return der.make_token(self.alg, hid, imprint, year, lambda m: ALGS[self.alg].sign(self.sk, m),
                              self.cert, self.n, self.crl)


def first_chain(tsa, hid, datas, idx, year):
    levels = ers.build([ers.hh(hid, d) for d in datas], hid)
    return hid, [(ers.reduce(levels, idx), tsa.token(hid, ers.root(levels), year))]


def renew_timestamp(tsa, chain, year):
    hid, atss = chain
    imp = ers.hh(hid, atss[-1][1])
    return hid, atss + [([], tsa.token(hid, imp, year))]


def renew_hashtree(tsa, chains, data, nh, year, bad=False):
    prev = ers.hh(nh, der.sequence_der(chains))
    leaf = ers.hh(nh, ers.hh(nh, data), prev if not bad else ers.hh(nh, b"x"))
    return chains + [(nh, [([], tsa.token(nh, leaf, year))])]


def main(root):
    der.YEAR0 = 2008          # token dates must lie in the past: the tool rejects a last timestamp dated after today
    tsa = Tsa()
    d = [b"record-%d" % i for i in range(4)]
    ok = first_chain(tsa, "sha256", d, 2, 0)
    cases = []
    er = lambda chains: der.evidence_record_der(chains)
    cases.append(("valid tree of 4", er([ok]), d[2], True))
    cases.append(("data changed", er([ok]), b"forged", False))
    lists = [list(x) for x in ok[1][0][0]]
    lists[0][0] = bytes(32)
    cases.append(("tree entry replaced", er([("sha256", [(lists, ok[1][0][1])])]), d[2], False))
    ren = renew_timestamp(tsa, ok, 5)
    cases.append(("timestamp renewal", er([ren]), d[2], True))
    cases.append(("timestamp renewal, data changed", er([ren]), b"forged", False))
    bad = ("sha256", ok[1] + [([], tsa.token("sha256", ers.hh("sha256", b"other"), 5))])
    cases.append(("renewal hashes something else", er([bad]), d[2], False))
    ht = renew_hashtree(tsa, [ren], d[2], "sha512", 9)
    cases.append(("hash-tree renewal to sha512", er(ht), d[2], True))
    cases.append(("hash-tree renewal, link to earlier chains wrong", er(renew_hashtree(tsa, [ren], d[2], "sha512", 9, True)), d[2], False))
    cases.append(("hash-tree renewal, data changed", er(ht), b"forged", False))
    ht3 = renew_hashtree(tsa, ht, d[2], "sha3-512", 14)
    cases.append(("two hash-tree renewals", er(ht3), d[2], True))
    fails = 0
    for name, rec, data, want in cases:
        r = run_tool(root, rec, data)
        got = r["tree_ok"]
        fails += got != want
        print(f"{'ok  ' if got == want else 'DIFF'} {name:52s} tool tree verdict: {'consistent' if got else 'inconsistent'}  (top: {r['top']}; {'; '.join(m[:70] for m in r['msgs'][:2])})")
    # algorithm suitability: what the tool says about a weak hash and about a post-quantum token
    # Policy date: the tool's algorithm catalog says SHA-1 is valid until 2015-12-31. An algorithm is judged at
    # the time of the next timestamp, so a SHA-1 chain renewed into SHA-256 before that date is suitable and one
    # renewed after it is not. This is the rule palimpsest.legal applies per scheme.
    T = lambda y, m=6, dd=1: dt.datetime(y, m, dd)
    def suit(chains):
        r = run_tool(root, er(chains), d[2])
        return all(b == "valid" for a, b in r["details"] if a == "Suitability"), r
    pol = []
    c1 = first_chain(tsa, "sha1", d, 2, T(2005))
    pol.append(("sha1 only, never renewed", [c1], False))
    for when, want in ((T(2012), True), (T(2015, 12, 31), True), (T(2016, 1, 1), False), (T(2020), False)):
        pol.append((f"sha1 chain renewed into sha256 on {when:%Y-%m-%d}", renew_hashtree(tsa, [c1], d[2], "sha256", when), want))
    r1 = renew_timestamp(tsa, c1, T(2012))
    pol.append(("sha1 timestamp-renewed (still sha1) in 2012", [r1], False))
    for name, chains, want in pol:
        got, r = suit(chains)
        fails += got != want
        print(f"{'ok  ' if got == want else 'DIFF'} policy: {name:58s} suitability {'valid' if got else 'invalid'}")
    # Not checked: post-quantum tokens. The tool cannot read a token without a certificate, and no library here
    # builds an ML-DSA certificate, so ML-DSA tokens are not exported (palimpsest.der writes them without one).
    return fails


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
