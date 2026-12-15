"""Published security estimates, as citations and named what-if scenarios only (1.0.0).

How hard is it to break ML-KEM-768 today? Nobody can answer that; what exists is a literature of *estimates*
under stated cost models, and those models disagree by a lot. A 2026 survey of the conventions in use finds that
the anchor-relative security of a single scheme ranges from -6 to +126 bits depending on which convention is
applied, and that the anchor itself moves by up to 96 bits between classical and quantum accounting. Turning any
one of those numbers into "ML-KEM-768 breaks in year N" would smuggle back the author's guess that versions
0.7.0 to 0.9.0 removed from this benchmark.

So this module does two things and refuses a third:

* It **records** published estimates with their cost model, source and year (`ESTIMATES`, `ESTIMATES.md`).
* It **orders** the algorithms by the thinnest published margin, which is a qualitative claim the literature does
  support, and which says which break families are worth running (`break_order`).
* It **never** converts an estimate into a break year, a probability, or a default. The stress sets keep running
  every break year; what the literature changes is which algorithms get a family, not when they fail. A test
  checks that no default scenario set imports this module.

    python -m palimpsest.estimates           # ESTIMATES.md
"""
from . import core
import argparse

ESTIMATES_VERSION = "1"

# Each record: what was estimated, the number, the cost model it is stated under, and where it comes from.
# Figures are copied from the cited work; Palimpsest does not re-derive them and takes no view on which is right.
ESTIMATES = [
    {"algorithm": "ML-KEM-768", "quantity": "NIST security category", "value": "3",
     "model": "comparable to a key search on AES-192",
     "source": "NIST FIPS 203 (August 2024), tables 2 and 3", "year": 2024,
     "url": "https://nvlpubs.nist.gov/nistpubs/fips/nist.fips.203.pdf"},
    {"algorithm": "ML-KEM-768", "quantity": "core-SVP hardness, classical", "value": "2^183",
     "model": "core-SVP: one sieve call at 2^(0.292 beta), BKZ block size beta = 626",
     "source": "Kyber specification, round 3 (2021), section 5.1.4, as reported in the literature", "year": 2021,
     "url": "https://www.pq-crystals.org/kyber/data/kyber-specification-round3-20210131.pdf"},
    {"algorithm": "ML-KEM-768", "quantity": "core-SVP hardness, quantum", "value": "2^166",
     "model": "core-SVP: one sieve call at 2^(0.265 beta), BKZ block size beta = 626",
     "source": "Kyber specification, round 3 (2021), section 5.1.4, as reported in the literature", "year": 2021,
     "url": "https://www.pq-crystals.org/kyber/data/kyber-specification-round3-20210131.pdf"},
    {"algorithm": "ML-KEM-768", "quantity": "refined classical gate count", "value": "2^215.1",
     "model": "gate count in the RAM model, beyond core-SVP",
     "source": "Kyber specification, round 3 (2021), as reported in the literature", "year": 2021,
     "url": "https://www.pq-crystals.org/kyber/data/kyber-specification-round3-20210131.pdf"},
    {"algorithm": "ML-KEM-768", "quantity": "improvement from a provable FFT dual attack", "value": "-47 bits",
     "model": "relative to the authors' own MATZOV-style baseline, not to the figures above",
     "source": "'Provable dual attack' (IACR ePrint 2026/2166)", "year": 2026,
     "url": "https://eprint.iacr.org/2026/2166"},
    {"algorithm": "(any lattice scheme)", "quantity": "spread between published conventions",
     "value": "-6 to +126 bits", "model": "anchor-relative security across documented conventions; the anchor "
                                          "itself moves by up to 96 bits between classical and quantum accounting",
     "source": "GAUGE: measuring cryptographic security under heterogeneous adversary cost models "
               "(arXiv 2609.17281)", "year": 2026, "url": "https://arxiv.org/abs/2609.17281"},
    {"algorithm": "X25519", "quantity": "classical security", "value": "about 128 bits",
     "model": "best known classical attack on the elliptic-curve discrete logarithm",
     "source": "RFC 7748 and the curve's design literature", "year": 2016,
     "url": "https://www.rfc-editor.org/rfc/rfc7748"},
    {"algorithm": "X25519", "quantity": "security against a cryptographically relevant quantum computer",
     "value": "none", "model": "Shor's algorithm solves the discrete logarithm in polynomial time",
     "source": "NIST IR 8547 (final, October 2026): quantum-vulnerable key establishment deprecated after 2030, "
               "disallowed after 2035", "year": 2026,
     "url": "https://csrc.nist.gov/pubs/ir/8547/final"},
    {"algorithm": "SHA-256", "quantity": "collision resistance", "value": "about 128 bits",
     "model": "birthday bound; no better attack is published on the full function",
     "source": "NIST SP 800-57 part 1 revision 5", "year": 2020,
     "url": "https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final"},
]

# What the literature does support: an ordering, and therefore which break families are worth running at all.
BREAK_FAMILIES = [
    {"family": "quantum computer", "algorithms": ["X25519", "ECDSA P-256"],
     "why": "A cryptographically relevant quantum computer removes their security entirely, not partly. This is "
            "the only family for which an expert survey of timing exists (Global Risk Institute), and even that "
            "is used in Palimpsest as a secondary number, never as a default.",
     "run_in": "every track"},
    {"family": "cryptanalytic flaw in a lattice scheme", "algorithms": ["ML-KEM-768", "ML-DSA-65"],
     "why": "Published estimates for ML-KEM-768 are stated under cost models that disagree by more than a "
            "hundred bits, and improvements against the dual attack continue to be published. No survey of "
            "timing exists, so this family is never weighted by probability: it is run at every break year, and "
            "it is the reason a hybrid is worth testing against a post-quantum-only scheme.",
     "run_in": "every track"},
    {"family": "collisions in the hash function", "algorithms": ["SHA-256"],
     "why": "No attack on the full function is published; the family is run because an evidence record that "
            "depends on a hash fails differently from one that depends on a signature, and that difference is "
            "worth measuring whatever the odds.",
     "run_in": "integrity track"},
]


def break_order():
    """The algorithms whose published margin is thinnest first. An ordering, not a schedule: it says which
    families are worth running, and the grids then run every year for each of them."""
    return ["X25519", "ECDSA P-256", "ML-KEM-768", "ML-DSA-65", "SHA-256"]


def for_algorithm(name):
    return [e for e in ESTIMATES if e["algorithm"] == name]


def write_md(path="ESTIMATES.md"):
    L = ["# Published security estimates, and what Palimpsest does with them", "",
         f"Estimates table version {ESTIMATES_VERSION}. Generated by `python -m palimpsest.estimates`.", "",
         "Palimpsest does not estimate how hard any algorithm is to break, and does not take a view on whose "
         "estimate is right. It records what others have published, with the cost model each figure is stated "
         "under, because the figures are not comparable without it.", "",
         "> **These numbers are never turned into a break year, a probability or a default.** Versions 0.7.0 to "
         "0.9.0 removed the maintainer's break-year priors from the benchmark; converting a bits-of-security "
         "estimate into 'breaks in year N' would put one straight back, with a citation for cover. What the "
         "literature decides here is *which break families are worth running*, not *when* anything fails: every "
         "break year on the grid is run for every family. A test enforces that no default scenario set imports "
         "this module.", "",
         "## What has been published", "",
         "| algorithm | quantity | figure | cost model it is stated under | source |",
         "| --- | --- | --- | --- | --- |"]
    for e in ESTIMATES:
        L.append(f"| {e['algorithm']} | {e['quantity']} | {e['value']} | {e['model']} | "
                 f"[{e['source']}]({e['url']}) ({e['year']}) |")
    L += ["", "The last row is the reason for the rule above: a single scalar 'bits of security' is not a "
          "property of a scheme but of a scheme *and a convention*, and the conventions in use differ by more "
          "than the margins being argued about.", "",
          "## What Palimpsest does with it: the break families", "",
          "| family | algorithms | why it is run | where |", "| --- | --- | --- | --- |"]
    for f in BREAK_FAMILIES:
        L.append(f"| {f['family']} | {', '.join(f['algorithms'])} | {f['why']} | {f['run_in']} |")
    L += ["", "## What is deliberately absent", "",
          "* No mapping from bits of security to a year, a probability, or a risk score.",
          "* No leaderboard for attacks, and no attack submissions. Palimpsest evaluates defences; an attack "
          "track would mean hosting and scoring attempts to break deployed cryptography, which is not what this "
          "benchmark is for.",
          "* No claim about implementations' resistance to side-channel or fault-injection attacks: see "
          "`IMPLEMENTATIONS.md` for what the implementation checks do and do not cover.", ""]
    L.append(core.provenance_block("python -m palimpsest.estimates", ['palimpsest.estimates', 'palimpsest.core'],
              {}))
    open(path, "w").write("\n".join(L))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--md", default="ESTIMATES.md")
    a = ap.parse_args(argv)
    write_md(a.md)
    print(f"{len(ESTIMATES)} estimates, {len(BREAK_FAMILIES)} break families -> {a.md}")


if __name__ == "__main__":
    main()
