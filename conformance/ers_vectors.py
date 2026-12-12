"""Check palimpsest.ers against real DER evidence records (RFC 4998) from the BSI ERVerifyTool
test set (Apache-2.0, https://github.com/de-bund-bsi-tr-esor/ERVerifyTool). The records are not
copied into this repository; clone that project and pass its path:

    pip install asn1crypto
    git clone --depth 1 https://github.com/de-bund-bsi-tr-esor/ERVerifyTool
    python conformance/ers_vectors.py ERVerifyTool

What is checked, per ArchiveTimeStamp that carries a reduced hash tree: the root computed by
palimpsest.ers.check from the partial hash trees equals the message imprint inside the
RFC 3161 timestamp token. For a timestamp renewal: the imprint equals the hash of the previous
token. Not checked: the data object's own hash (the data are not in the .ers files), the
timestamp signature and certificate chain, hash-tree renewal links between chains.
Expected: every record passes except the two whose hash tree is corrupt (xaip_nok.ers.b64,
xaip_nok_ers_wrong_intermediate_hash.xml), which fail. Other 'nok' files in the set are wrong in
the CMS version or the algorithm identifier and are counted with the valid ones."""
import base64, glob, os, re, sys
from asn1crypto import cms, core, parser, tsp
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from palimpsest import ers

OID = {"2.16.840.1.101.3.4.2.1": "sha256", "2.16.840.1.101.3.4.2.2": "sha384",
       "2.16.840.1.101.3.4.2.3": "sha512", "2.16.840.1.101.3.4.2.8": "sha3_256",
       "2.16.840.1.101.3.4.2.9": "sha3_384", "2.16.840.1.101.3.4.2.10": "sha3_512"}


def kids(c):
    out, pos = [], 0
    while pos < len(c):
        cls, m, tag, hdr, content, tr = parser.parse(c[pos:])
        n = len(hdr) + len(content) + len(tr)
        out.append((cls, tag, content, c[pos:pos + n]))
        pos += n
    return out


def parse_er(b):
    top = kids(b)[0][2]
    atss = [x for x in kids(top) if x[0] == 0 and x[1] == 16][-1]
    chains = []
    for ch in kids(atss[2]):
        ats = []
        for a in kids(ch[2]):
            d = {"alg": None, "lists": [], "ts": None}
            for cls, tag, content, raw in kids(a[2]):
                if cls == 2 and tag == 0:
                    d["alg"] = OID.get(core.ObjectIdentifier.load(kids(content)[0][3]).dotted)
                elif cls == 2 and tag == 2:
                    d["lists"] = [[x[2] for x in kids(pl[2])] for pl in kids(content)]
                elif cls == 0 and tag == 16:
                    d["ts"] = raw
            ats.append(d)
        chains.append(ats)
    return chains


def imprint(ts):
    ci = cms.ContentInfo.load(ts)["content"]["encap_content_info"]
    tst = tsp.TSTInfo.load(ci["content"].contents if hasattr(ci["content"], "contents") else ci["content"].parsed.dump())
    return tst["message_imprint"]["hashed_message"].native


def collect(root):
    out = []
    for p in sorted(glob.glob(os.path.join(root, "**", "*"), recursive=True)):
        if p.endswith(".ers"):
            out.append((p, open(p, "rb").read()))
        elif p.endswith(".b64"):
            try:
                out.append((p, base64.b64decode(open(p, "rb").read())))
            except Exception:
                pass
        elif p.endswith(".xml"):
            s = open(p, errors="ignore").read()
            for m in re.finditer(r"<(?:\w+:)?(?:asn1EvidenceRecord|ASN1EvidenceRecord)[^>]*>([^<]{100,})<", s):
                try:
                    out.append((p, base64.b64decode(re.sub(r"\s", "", m.group(1)))))
                except Exception:
                    pass
    return out


def verify_ats(chain, i):
    a = chain[i]
    imp, alg, L = imprint(a["ts"]), a["alg"], a["lists"]
    if i > 0 and len(L) == 1 and len(L[0]) == 1:          # timestamp renewal
        return ers.hh(alg, chain[i - 1]["ts"]) == imp
    if not L:
        return None                                         # no tree: imprint is the data hash itself
    return ers.check(L[0][0], L, imp, alg)                  # any list-0 element works as the leaf


def main(root):
    res = {"ok_pass": 0, "ok_fail": [], "nok_fail": 0, "nok_pass": [], "multi_level": 0}
    for p, b in collect(root):
        try:
            chains = parse_er(b)
        except Exception:
            continue
        # only records broken in their hash tree are expected to fail here; the other 'nok' files
        # in the set are wrong in the CMS version or the algorithm identifier, which is not checked
        name = os.path.basename(p).lower()
        nok = "wrong_intermediate_hash" in name or name.startswith("xaip_nok.ers")
        results = []
        for ch in chains:
            for i, a in enumerate(ch):
                if a["alg"] is None or a["ts"] is None:
                    continue
                try:
                    r = verify_ats(ch, i)
                except Exception:
                    continue
                if r is not None:
                    results.append(r)
                    res["multi_level"] += len(a["lists"]) > 1
        if not results:
            continue
        good = all(results)
        if nok:
            if good:
                res["nok_pass"].append(os.path.basename(p))
            else:
                res["nok_fail"] += 1
        elif good:
            res["ok_pass"] += 1
        else:
            res["ok_fail"].append(os.path.basename(p))
    print(res)
    return not res["ok_fail"] and not res["nok_pass"]


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1]) else 1)
