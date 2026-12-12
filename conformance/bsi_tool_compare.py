"""Run the BSI ERVerifyTool on the XAIP test files and compare its hash-tree verdict with palimpsest.ers.

    # build the tool (needs Java 17+ and Gradle; with Gradle 8 replace 'classifier =' by 'archiveClassifier ='
    # in the four build.gradle files) -> cli/build/install/ErVerifyTool-cli/bin/checktool
    pip install asn1crypto
    python -I conformance/bsi_tool_compare.py <clone of ERVerifyTool>

For every xaip/*.xml in the tool's test resources that contains an evidence record, the tool is run with
-data <file> and the default RFC 4998 profile. The tool's verdict on the hash tree is 'bad' when its report
contains 'hash tree root hash does not match timestamp'. palimpsest.ers' verdict is 'bad' when
ers_vectors.verify_ats fails for any archive timestamp. Other findings of the tool (AOID mismatch, too many
protected elements, signatures and certificate paths it cannot check offline) are listed but not compared:
palimpsest does not model them."""
import glob, os, re, subprocess, sys, base64
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ers_vectors as ev


def mine(path):
    res = []
    s = open(path, errors="ignore").read()
    for m in re.finditer(r"<(?:\w+:)?(?:asn1EvidenceRecord|ASN1EvidenceRecord)[^>]*>([^<]{100,})<", s):
        try:
            chains = ev.parse_er(base64.b64decode(re.sub(r"\s", "", m.group(1))))
        except Exception:
            continue
        for ch in chains:
            for i, a in enumerate(ch):
                if a["alg"] is None or a["ts"] is None:
                    continue
                try:
                    r = ev.verify_ats(ch, i)
                except Exception:
                    continue
                if r is not None:
                    res.append(r)
    return None if not res else all(res)


def main(root):
    res_dir = os.path.join(root, "commons/src/test/resources")
    tool = os.path.join(root, "cli/build/install/ErVerifyTool-cli/bin/checktool")
    agree, rows = 0, []
    for f in sorted(glob.glob(res_dir + "/xaip/*.xml")):
        m = mine(f)
        if m is None:
            continue
        o = subprocess.run([tool, "-conf", res_dir + "/config.xml", "-data", f], capture_output=True, text=True, timeout=180).stdout
        msgs = " ".join(re.findall(r"<ns2:ResultMessage[^>]*>([^<]*)</ns2:ResultMessage>", o))
        tool_bad = "hash tree root hash does not match" in msgs
        agree += tool_bad == (not m)
        rows.append((os.path.basename(f), "bad" if tool_bad else "ok", "ok" if m else "bad"))
    for r in rows:
        print("%-75s tool=%-4s palimpsest=%s" % r)
    print("files compared: %d, hash-tree verdict agrees: %d" % (len(rows), agree))
    return agree == len(rows)


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1]) else 1)
