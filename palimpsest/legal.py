"""Scenarios whose verifier policy comes from published dates instead of a single offset.

Calendar: archive year 0 = 2026. The dates are those in force or announced as of 2026-12; see RESULTS_LEGAL.md
for the sources. A policy date D means: the verifier no longer accepts the classical signature from calendar year D.
The year of the real break (the adversary's capability) is a free input, not a forecast.
"""
from .algs import ECDSA
from .model import Scenario

YEAR0 = 2026

# (profile id, first calendar year in which the verifier rejects ECDSA, source in words)
PROFILES = [
    ("nist-deprecate-2031", 2031, "NIST IR 8547 final (2026-10-27): quantum-vulnerable signatures deprecated after 2030; EU roadmap: high-risk use cases migrated by end of 2030"),
    ("bsi-2032",            2032, "BSI TR-02102-1 2026-01: classical public-key methods not to be used alone after end of 2031"),
    ("nist-disallow-2036",  2036, "NIST IR 8547 final: disallowed after 2035; EU roadmap: medium-risk use cases migrated by end of 2035"),
    ("uk-jp-2035",         2035, "UK NCSC timelines (2025-03): migration of all systems, services and products by 2035; Japan NCO interim report (2025-11-20): migrate government systems by about 2035, earlier for long-lived sensitive information"),
    ("exact",               None, "control: the verifier deprecates in the year of the true break (margin 0)"),
]
# Which published milestone maps to which profile. Rule used: "by end of X" -> the verifier rejects from X+1; "by X" or "around X" -> from X.
# (jurisdiction, milestone as published, profile id)
JURISDICTIONS = [
    ("US NIST", "IR 8547 final: quantum-vulnerable signatures deprecated after 2030", "nist-deprecate-2031"),
    ("US NIST", "IR 8547 final: disallowed after 2035", "nist-disallow-2036"),
    ("EU", "coordinated roadmap: high-risk use cases by end of 2030", "nist-deprecate-2031"),
    ("EU", "coordinated roadmap: medium-risk use cases by end of 2035", "nist-disallow-2036"),
    ("Germany BSI", "TR-02102-1: classical public-key methods not alone after end of 2031", "bsi-2032"),
    ("Australia ASD", "ISM and planning guidance: cease traditional asymmetric cryptography (incl. ECDSA) by end of 2030", "nist-deprecate-2031"),
    ("Canada Cyber Centre", "ITSM.40.001: high-priority systems migrated by end of 2031", "bsi-2032"),
    ("Canada Cyber Centre", "ITSM.40.001: remaining systems migrated by end of 2035", "nist-disallow-2036"),
    ("UK NCSC", "highest-priority migration activities by 2031", "nist-deprecate-2031"),
    ("UK NCSC", "complete migration of all systems, services and products by 2035", "uk-jp-2035"),
    ("Japan NCO", "government systems to PQC by about 2035 (interim report, roadmap due in fiscal 2026)", "uk-jp-2035"),
]
# Looked at but not mapped to a verifier date: France ANSSI (no purchase of products without PQC after 2030, certification
# obligations from 2027, hybrid recommended beyond 2030: these concern products, not when a verifier rejects a signature);
# Japan MHLW medical information system guideline 6.0 (no post-quantum date found in the text consulted).
NOT_MAPPED = ["France ANSSI", "Japan MHLW guideline 6.0"]
BREAK_CALENDAR_YEARS = list(range(2031, 2051, 2))      # author's grid, not a forecast


def legal_scenarios(leads=(0, 2, 10), follow_policy=True, capacity=100):
    out = []
    for pid, dyear, _ in PROFILES:
        for b in BREAK_CALENDAR_YEARS:
            for lead in leads:
                out.append(Scenario(
                    f"{pid}|break{b}|lead{lead:+d}", {ECDSA: b - YEAR0}, advisory_lead=lead, capacity_per_year=capacity,
                    policy_dep=None if dyear is None else ((ECDSA, dyear - YEAR0),),
                    follow_policy=follow_policy and dyear is not None))
    return out
