"""Scenario packs: the domain a scenario set stands for.

A pack fixes the numbers that come from the domain, not from cryptography: how long a record must stay
readable by its owner (retention), how long its content must stay secret (sensitivity), how many records
there are, and which ways an adversary has to copy ciphertext. Retention figures cite a legal source;
sensitivity figures are the author's assumptions and are marked as such in `assumed`.

Packs are versioned with the scenario schema (palimpsest.schema.SCENARIO_SCHEMA).
"""
from dataclasses import dataclass, field, asdict
from typing import Dict, Tuple


@dataclass(frozen=True)
class Pack:
    name: str
    description: str
    retention_years: int            # the owner must be able to decrypt / verify for this long
    sensitivity_years: int          # disclosure within this many years of creation counts as exposure
    records_per_year: int
    create_years: Tuple[int, ...]
    transit_capture: float          # share of records whose transfer at creation is recorded by the adversary
    backup_thefts: int              # number of archive copies the adversary obtains over the horizon
    sources: Dict[str, str] = field(default_factory=dict)
    assumed: Tuple[str, ...] = ()

    def to_dict(self):
        return asdict(self)


PACKS = {
    "medical-jp": Pack(
        "medical-jp",
        "Hospital medical records in Japan: records are sent to an external archive when created; the archive is copied for backup.",
        retention_years=5, sensitivity_years=100, records_per_year=10, create_years=tuple(range(15)),
        transit_capture=0.5, backup_thefts=2,
        sources={
            "retention_years": "Medical Practitioners Act art. 24(2): medical records kept for five years "
                               "(MHLW list of documents with a statutory retention period, https://www.mhlw.go.jp/shingi/2004/06/s0624-5e.html). "
                               "Hospital records under the Medical Care Act rules (ward diaries, surgery records, X-ray images): two years.",
        },
        assumed=("sensitivity_years: health information stays sensitive for the patient's life and beyond; 100 years is the author's choice",
                 "transit_capture and backup_thefts: the author's choice"),
    ),
    "ledger-jp": Pack(
        "ledger-jp",
        "Corporate books and transaction records in Japan (Electronic Books Preservation Act).",
        retention_years=7, sensitivity_years=10, records_per_year=10, create_years=tuple(range(15)),
        transit_capture=0.5, backup_thefts=2,
        sources={
            "retention_years": "Corporation Tax Act: books and documents kept seven years from the day after the filing deadline, "
                               "ten years for years with a carried-forward loss (NTA Tax Answer 5930, https://www.nta.go.jp/taxes/shiraberu/taxanswer/hojin/5930.htm).",
        },
        assumed=("sensitivity_years: commercial confidentiality of transactions, 10 years, the author's choice",
                 "transit_capture and backup_thefts: the author's choice"),
    ),
    "llm-ops": Pack(
        "llm-ops",
        "Local LLM operations: fine-tuned model weights and agent audit logs, moved between sites and backed up.",
        retention_years=7, sensitivity_years=8, records_per_year=10, create_years=tuple(range(15)),
        transit_capture=0.8, backup_thefts=3,
        sources={},
        assumed=("retention_years: no statutory period; seven years mirrors corporate record keeping, the author's choice",
                 "sensitivity_years: value of proprietary weights and of the prompts and records in audit logs, the author's choice",
                 "transit_capture: weights and logs cross networks more often than records do, the author's choice"),
    ),
}
