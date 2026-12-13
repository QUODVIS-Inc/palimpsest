# Confidentiality track: results

Share of records whose plaintext the adversary recovers within the pack's sensitivity window, from ciphertext recorded in transit or copied from backups, when the KEM that wrapped the data key breaks. The break is simulated (the adversary receives the decapsulation key from the break year on); decapsulation, key derivation and AES-256-GCM decryption are real. Intervals are 95% (bootstrap over scenarios for the mean, Wilson for the share). Scenario priors and sensitivity periods are the author's choices; see `palimpsest/packs.py`.

## Pack `ledger-jp`: development set (60 scenarios, 150 records each)

Corporate books and transaction records in Japan (Electronic Books Preservation Act).

Retention 7 years; sensitivity 10 years; 50% of transfers recorded; 2 backup copies stolen.

* Source for `retention_years`: Corporation Tax Act: books and documents kept seven years from the day after the filing deadline, ten years for years with a carried-forward loss (NTA Tax Answer 5930, https://www.nta.go.jp/taxes/shiraberu/taxanswer/hojin/5930.htm).
* Assumed: sensitivity_years: commercial confidentiality of transactions, 10 years, the author's choice
* Assumed: transit_capture and backup_thefts: the author's choice

| scheme | exposed share | via transit | via backup | P(any exposure) | owner availability (min) | wrap bytes / record | KEM ops / record |
| --- | --- | --- | --- | --- | --- | --- | --- |
| c3_xwing_combiner | 0.03 [0.01, 0.06] | 0.02 | 0.01 | 0.12 [0.06, 0.22] | 1.00 | 1,180 | 1.00 |
| c6_xwing_spec | 0.03 [0.01, 0.06] | 0.02 | 0.01 | 0.12 [0.06, 0.22] | 1.00 | 1,180 | 1.00 |
| c5_mlkem_rewrap | 0.05 [0.02, 0.08] | 0.03 | 0.01 | 0.15 [0.08, 0.26] | 1.00 | 1,164 | 1.44 |
| c2_mlkem | 0.05 [0.02, 0.09] | 0.04 | 0.02 | 0.17 [0.09, 0.28] | 1.00 | 1,148 | 1.00 |
| c4_policy_migrate | 0.20 [0.14, 0.26] | 0.15 | 0.05 | 0.57 [0.44, 0.68] | 1.00 | 1,180 | 1.57 |
| c1_x25519_rewrap | 0.23 [0.17, 0.29] | 0.15 | 0.07 | 0.60 [0.47, 0.71] | 1.00 | 872 | 1.45 |
| c0_x25519 | 0.43 [0.34, 0.51] | 0.26 | 0.17 | 0.72 [0.59, 0.81] | 1.00 | 92 | 1.00 |

## Pack `llm-ops`: development set (60 scenarios, 150 records each)

Local LLM operations: fine-tuned model weights and agent audit logs, moved between sites and backed up.

Retention 7 years; sensitivity 8 years; 80% of transfers recorded; 3 backup copies stolen.

* Assumed: retention_years: no statutory period; seven years mirrors corporate record keeping, the author's choice
* Assumed: sensitivity_years: value of proprietary weights and of the prompts and records in audit logs, the author's choice
* Assumed: transit_capture: weights and logs cross networks more often than records do, the author's choice

| scheme | exposed share | via transit | via backup | P(any exposure) | owner availability (min) | wrap bytes / record | KEM ops / record |
| --- | --- | --- | --- | --- | --- | --- | --- |
| c3_xwing_combiner | 0.02 [0.00, 0.05] | 0.02 | 0.00 | 0.05 [0.02, 0.14] | 1.00 | 1,180 | 1.00 |
| c6_xwing_spec | 0.02 [0.00, 0.05] | 0.02 | 0.00 | 0.05 [0.02, 0.14] | 1.00 | 1,180 | 1.00 |
| c5_mlkem_rewrap | 0.03 [0.00, 0.07] | 0.03 | 0.01 | 0.07 [0.03, 0.16] | 1.00 | 1,156 | 1.23 |
| c2_mlkem | 0.04 [0.01, 0.09] | 0.04 | 0.01 | 0.08 [0.04, 0.18] | 1.00 | 1,148 | 1.00 |
| c4_policy_migrate | 0.15 [0.10, 0.21] | 0.13 | 0.02 | 0.47 [0.35, 0.59] | 1.00 | 1,180 | 1.54 |
| c1_x25519_rewrap | 0.21 [0.15, 0.27] | 0.18 | 0.02 | 0.53 [0.41, 0.65] | 1.00 | 890 | 1.48 |
| c0_x25519 | 0.39 [0.31, 0.47] | 0.33 | 0.05 | 0.73 [0.61, 0.83] | 1.00 | 92 | 1.00 |

## Pack `medical-jp`: development set (60 scenarios, 150 records each)

Hospital medical records in Japan: records are sent to an external archive when created; the archive is copied for backup.

Retention 5 years; sensitivity 100 years; 50% of transfers recorded; 2 backup copies stolen.

* Source for `retention_years`: Medical Practitioners Act art. 24(2): medical records kept for five years (MHLW list of documents with a statutory retention period, https://www.mhlw.go.jp/shingi/2004/06/s0624-5e.html). Hospital records under the Medical Care Act rules (ward diaries, surgery records, X-ray images): two years.
* Assumed: sensitivity_years: health information stays sensitive for the patient's life and beyond; 100 years is the author's choice
* Assumed: transit_capture and backup_thefts: the author's choice

| scheme | exposed share | via transit | via backup | P(any exposure) | owner availability (min) | wrap bytes / record | KEM ops / record |
| --- | --- | --- | --- | --- | --- | --- | --- |
| c3_xwing_combiner | 0.15 [0.07, 0.24] | 0.07 | 0.08 | 0.15 [0.08, 0.26] | 1.00 | 1,180 | 1.00 |
| c6_xwing_spec | 0.15 [0.07, 0.24] | 0.07 | 0.08 | 0.15 [0.08, 0.26] | 1.00 | 1,180 | 1.00 |
| c2_mlkem | 0.23 [0.13, 0.34] | 0.11 | 0.11 | 0.23 [0.14, 0.35] | 1.00 | 1,148 | 1.00 |
| c5_mlkem_rewrap | 0.23 [0.13, 0.34] | 0.11 | 0.11 | 0.23 [0.14, 0.35] | 1.00 | 1,155 | 1.18 |
| c4_policy_migrate | 0.40 [0.30, 0.49] | 0.23 | 0.17 | 0.70 [0.57, 0.80] | 1.00 | 1,180 | 1.58 |
| c1_x25519_rewrap | 0.44 [0.34, 0.54] | 0.25 | 0.19 | 0.67 [0.54, 0.77] | 1.00 | 854 | 1.44 |
| c0_x25519 | 0.68 [0.55, 0.78] | 0.35 | 0.33 | 0.70 [0.57, 0.80] | 1.00 | 92 | 1.00 |

## Pack `ledger-jp`: named scenarios (exposed share)

* `x25519-early`: breaks {'x25519': 8, 'ml-kem-768': None}, operator warned 3 years ahead, policy migration in year 4, re-wrap capacity 100/year, backups stolen in [5, 12]
* `x25519-late`: breaks {'x25519': 20, 'ml-kem-768': None}, operator warned 3 years ahead, policy migration in year 4, re-wrap capacity 100/year, backups stolen in [5, 12]
* `no-warning`: breaks {'x25519': 10, 'ml-kem-768': None}, operator warned -3 years ahead, policy migration in year 14, re-wrap capacity 100/year, backups stolen in [5, 12]
* `mlkem-surprise`: breaks {'x25519': 15, 'ml-kem-768': 12}, operator warned 0 years ahead, policy migration in year 4, re-wrap capacity 100/year, backups stolen in [5, 12]
* `mlkem-flaw-no-crqc`: breaks {'x25519': None, 'ml-kem-768': 12}, operator warned 0 years ahead, policy migration in year 4, re-wrap capacity 100/year, backups stolen in [5, 12]
* `both-break`: breaks {'x25519': 10, 'ml-kem-768': 25}, operator warned 3 years ahead, policy migration in year 4, re-wrap capacity 100/year, backups stolen in [5, 30]
* `slow-rewrap`: breaks {'x25519': 12, 'ml-kem-768': None}, operator warned 5 years ahead, policy migration in year 9, re-wrap capacity 5/year, backups stolen in [5, 11]

| scenario | c0_x25519 | c1_x25519_rewrap | c2_mlkem | c3_xwing_combiner | c4_policy_migrate | c5_mlkem_rewrap | c6_xwing_spec |
| --- | --- | --- | --- | --- | --- | --- | --- |
| both-break | 0.57 | 0.34 | 0.00 | 0.00 | 0.09 | 0.00 | 0.00 |
| mlkem-flaw-no-crqc | 0.00 | 0.00 | 0.72 | 0.00 | 0.00 | 0.44 | 0.00 |
| mlkem-surprise | 0.52 | 0.52 | 0.72 | 0.52 | 0.52 | 0.72 | 0.52 |
| no-warning | 0.85 | 0.80 | 0.00 | 0.00 | 0.82 | 0.00 | 0.00 |
| slow-rewrap | 0.68 | 0.27 | 0.00 | 0.00 | 0.40 | 0.00 | 0.00 |
| x25519-early | 0.92 | 0.17 | 0.00 | 0.00 | 0.13 | 0.00 | 0.00 |
| x25519-late | 0.19 | 0.19 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

## Pack `llm-ops`: named scenarios (exposed share)

* `x25519-early`: breaks {'x25519': 8, 'ml-kem-768': None}, operator warned 3 years ahead, policy migration in year 4, re-wrap capacity 100/year, backups stolen in [5, 12]
* `x25519-late`: breaks {'x25519': 20, 'ml-kem-768': None}, operator warned 3 years ahead, policy migration in year 4, re-wrap capacity 100/year, backups stolen in [5, 12]
* `no-warning`: breaks {'x25519': 10, 'ml-kem-768': None}, operator warned -3 years ahead, policy migration in year 14, re-wrap capacity 100/year, backups stolen in [5, 12]
* `mlkem-surprise`: breaks {'x25519': 15, 'ml-kem-768': 12}, operator warned 0 years ahead, policy migration in year 4, re-wrap capacity 100/year, backups stolen in [5, 12]
* `mlkem-flaw-no-crqc`: breaks {'x25519': None, 'ml-kem-768': 12}, operator warned 0 years ahead, policy migration in year 4, re-wrap capacity 100/year, backups stolen in [5, 12]
* `both-break`: breaks {'x25519': 10, 'ml-kem-768': 25}, operator warned 3 years ahead, policy migration in year 4, re-wrap capacity 100/year, backups stolen in [5, 30]
* `slow-rewrap`: breaks {'x25519': 12, 'ml-kem-768': None}, operator warned 5 years ahead, policy migration in year 9, re-wrap capacity 5/year, backups stolen in [5, 11]

| scenario | c0_x25519 | c1_x25519_rewrap | c2_mlkem | c3_xwing_combiner | c4_policy_migrate | c5_mlkem_rewrap | c6_xwing_spec |
| --- | --- | --- | --- | --- | --- | --- | --- |
| both-break | 0.63 | 0.24 | 0.00 | 0.00 | 0.05 | 0.00 | 0.00 |
| mlkem-flaw-no-crqc | 0.00 | 0.00 | 0.63 | 0.00 | 0.00 | 0.39 | 0.00 |
| mlkem-surprise | 0.43 | 0.43 | 0.63 | 0.43 | 0.43 | 0.59 | 0.43 |
| no-warning | 0.77 | 0.67 | 0.00 | 0.00 | 0.71 | 0.00 | 0.00 |
| slow-rewrap | 0.61 | 0.13 | 0.00 | 0.00 | 0.27 | 0.00 | 0.00 |
| x25519-early | 0.90 | 0.22 | 0.00 | 0.00 | 0.18 | 0.00 | 0.00 |
| x25519-late | 0.10 | 0.10 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

## Pack `medical-jp`: named scenarios (exposed share)

* `x25519-early`: breaks {'x25519': 8, 'ml-kem-768': None}, operator warned 3 years ahead, policy migration in year 4, re-wrap capacity 100/year, backups stolen in [5, 12]
* `x25519-late`: breaks {'x25519': 20, 'ml-kem-768': None}, operator warned 3 years ahead, policy migration in year 4, re-wrap capacity 100/year, backups stolen in [5, 12]
* `no-warning`: breaks {'x25519': 10, 'ml-kem-768': None}, operator warned -3 years ahead, policy migration in year 14, re-wrap capacity 100/year, backups stolen in [5, 12]
* `mlkem-surprise`: breaks {'x25519': 15, 'ml-kem-768': 12}, operator warned 0 years ahead, policy migration in year 4, re-wrap capacity 100/year, backups stolen in [5, 12]
* `mlkem-flaw-no-crqc`: breaks {'x25519': None, 'ml-kem-768': 12}, operator warned 0 years ahead, policy migration in year 4, re-wrap capacity 100/year, backups stolen in [5, 12]
* `both-break`: breaks {'x25519': 10, 'ml-kem-768': 25}, operator warned 3 years ahead, policy migration in year 4, re-wrap capacity 100/year, backups stolen in [5, 30]
* `slow-rewrap`: breaks {'x25519': 12, 'ml-kem-768': None}, operator warned 5 years ahead, policy migration in year 9, re-wrap capacity 5/year, backups stolen in [5, 11]

| scenario | c0_x25519 | c1_x25519_rewrap | c2_mlkem | c3_xwing_combiner | c4_policy_migrate | c5_mlkem_rewrap | c6_xwing_spec |
| --- | --- | --- | --- | --- | --- | --- | --- |
| both-break | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| mlkem-flaw-no-crqc | 0.00 | 0.00 | 0.92 | 0.00 | 0.00 | 0.64 | 0.00 |
| mlkem-surprise | 0.92 | 0.92 | 0.92 | 0.92 | 0.92 | 0.92 | 0.92 |
| no-warning | 0.92 | 0.87 | 0.00 | 0.00 | 0.89 | 0.00 | 0.00 |
| slow-rewrap | 0.88 | 0.47 | 0.00 | 0.00 | 0.60 | 0.00 | 0.00 |
| x25519-early | 0.92 | 0.17 | 0.00 | 0.00 | 0.13 | 0.00 | 0.00 |
| x25519-late | 0.92 | 0.92 | 0.00 | 0.00 | 0.13 | 0.00 | 0.00 |

## Reading the numbers

* Re-wrapping a data key under a new KEM protects copies taken afterwards. It does not help copies already recorded: those keep the old wrap. That is the harvest-now-decrypt-later gap that `c1` and `c4` show.
* A hybrid (`c3_xwing_combiner`) and ML-KEM alone (`c2_mlkem`) differ only in scenarios where ML-KEM breaks and X25519 does not (yet). How often that happens is set by the generator's priors, not measured.
* Owner availability is 1.00 for every reference scheme: no scheme here loses a key. The metric is there to catch submissions whose re-wrapping corrupts records.
* Wrap bytes count the KEM ciphertext plus the wrapped data key; the record ciphertext is the same for every scheme.
