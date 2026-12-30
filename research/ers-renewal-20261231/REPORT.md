# Palimpsest: ERS renewal granularity evaluation
**2026-12-31 | QUODVIS, Inc. — research artifact**

Base project revision: `100d5d7bba289dfd97b69d2a331d0fb8a607f5f9`. This additive study does not modify existing benchmark results, security APIs or the protocol. The iPRES manuscript is not included.

## Scope
The comparison executes the RFC 4998 Bouncy Castle 1.83 ERS API with SHA-256 to SHA-512 hash renewal, and a distinct nonstandard custom Merkle/RFC 3161 control. Both use the same type of local test-only RSA timestamp service. This is not security certification, a trusted production time service, a PQ signature migration, or the exact prior Python format. Standard evidence membership is determined at initial recording; prospective regrouping is modeled separately. Closure means serialized evidence successfully parsed and validated in memory, not durable storage. Neither underlying corpus is an operating ERS archive.

## Corpus and verification
| Corpus | Regular file instances | Uncompressed bytes | Archive SHA-256 |
| --- | ---: | ---: | --- |
| govdocs-641 | 983 | 252,923,489 | `10ccf51a3ee4f0cc40e311d40e1b19d0136cd86342d6d37b595c9bd3e1ce19e7` |
| govdocs-638 | 987 | 278,516,077 | `a9c56558367fdbd4385e8211df1b679b955d9f8b6c18de5c3ee5658f1fa090c7` |
| cpython-3.12.10 | 4,571 | 101,245,587 | `15d9c623abfd2165fe816ea1fb385d6ed8cf3c664661ab357f1782e3036a6dac` |

Total: 6,541 file instances, 632,685,153 bytes. 40 complete conditions, 68,088 object-condition executions, 34,044 with standard ERS. Each trial verifies all groups again after measurement. Negative checks reject a changed file and a wrong timestamp imprint; custom altered data is also rejected. Group-level evidence is counted for all members only after group closure. One run per condition; no claim of statistical significance.

GovDocs1 subsets 641/638 were the two smallest compressed ZIP files in the official S3 listing (transfer-budget selection; not representative sampling). CPython is the official 3.12.10 source release. Only file bytes were read; **GovDocs1 may contain unsafe files**, do not execute or render them. No raw corpus members are provided.

## Actual trace results
Coverage is a replay of a hypothetical cutoff distribution over measured, fully verified closures. Reference W for GovDocs1 is the median of two ERS archive-wide elapsed times; for CPython it is the median of the two BC 64-group traces. The original whole-archive CPython run did not finish within the resource budget; see DESIGN_DEVIATION.md. Compare coverage only within each corpus. Mid D ~ U(0.6W,1.2W); early and late distributions and all metrics are in the CSV. Times exclude initial evidence construction and post-trial verification. Each row compares the same corpus and groups but encodings/validation work differ.

BC elapsed time was lower in 20 of 20 matched conditions; this is descriptive only.

| Corpus | Group size | Order | BC s | Custom s | BC count | BC bytes | Custom count | Custom bytes |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| cpython-3.12.10 | 8 | FIFO | 5.54 | 6.25 | 77.07% | 72.00% | 68.92% | 61.21% |
| cpython-3.12.10 | 8 | shortest | 4.84 | 7.62 | 93.27% | 69.65% | 73.61% | 31.44% |
| cpython-3.12.10 | 64 | FIFO | 3.15 | 5.76 | 98.53% | 98.56% | 75.73% | 69.91% |
| cpython-3.12.10 | 64 | shortest | 5.58 | 8.36 | 83.50% | 62.18% | 54.18% | 28.87% |
| govdocs-638 | 1 | FIFO | 12.83 | 15.46 | 65.24% | 64.32% | 48.06% | 45.85% |
| govdocs-638 | 1 | shortest | 11.86 | 16.05 | 97.24% | 55.77% | 93.34% | 32.63% |
| govdocs-638 | 8 | FIFO | 9.49 | 11.66 | 86.33% | 85.82% | 68.48% | 66.72% |
| govdocs-638 | 8 | shortest | 10.03 | 10.45 | 94.29% | 77.51% | 93.99% | 75.98% |
| govdocs-638 | 64 | FIFO | 7.42 | 10.73 | 93.94% | 93.59% | 72.14% | 70.15% |
| govdocs-638 | 64 | shortest | 8.30 | 19.29 | 94.39% | 87.95% | 53.58% | 36.42% |
| govdocs-638 | 987 | FIFO | 9.14 | 11.90 | 30.67% | 30.67% | 0.00% | 0.00% |
| govdocs-638 | 987 | shortest | 8.85 | 9.59 | 35.99% | 35.99% | 22.44% | 22.44% |
| govdocs-641 | 1 | FIFO | 12.43 | 15.41 | 67.53% | 66.07% | 54.95% | 53.94% |
| govdocs-641 | 1 | shortest | 12.01 | 14.82 | 97.05% | 54.55% | 97.59% | 54.47% |
| govdocs-641 | 8 | FIFO | 9.97 | 10.75 | 83.34% | 82.03% | 78.84% | 77.42% |
| govdocs-641 | 8 | shortest | 7.25 | 11.41 | 99.29% | 96.24% | 92.72% | 68.19% |
| govdocs-641 | 64 | FIFO | 8.10 | 12.61 | 91.61% | 91.17% | 65.54% | 64.60% |
| govdocs-641 | 64 | shortest | 6.40 | 12.72 | 99.18% | 98.19% | 75.61% | 64.30% |
| govdocs-641 | 983 | FIFO | 9.39 | 11.43 | 34.66% | 34.66% | 0.00% | 0.00% |
| govdocs-641 | 983 | shortest | 9.54 | 10.24 | 32.00% | 32.00% | 19.76% | 19.76% |

## Model: strong baselines and limits
Affine model trained only on govdocs-641: coefficients (ms closing, ms/object, ms/MB): `[2.978540355810979, 0.12457603577305001, 29.929378086011315]`. Training median absolute relative error 21.70%; holdout errors are in summary.json. This model is not identical to measured timings. The model policy comparison covers 1,782 rows, including fixed-group FIFO, reverse, SPT, ratio, value, planned static batch sweeps, mean/best of 16 randomized orders, variable-batch beam width 16, fractional zero-overhead optimistic bound and 18 small exact subset DP audits. Fractional bound relaxes indivisibility and ignores closing overhead; not a feasible strategy.

| Corpus | Objective | Window | Best fixed membership | Best planned static | Best planned variable | Fractional upper bound |
|---|---|---|---:|---:|---:|---:|
| govdocs-641 | count | early | 82.56% | 95.24% | 96.20% | 96.52% |
| govdocs-641 | count | mid | 97.04% | 99.06% | 99.48% | 99.54% |
| govdocs-641 | count | late | 99.57% | 99.85% | 99.97% | 99.98% |
| govdocs-641 | bytes | early | 48.98% | 48.98% | 48.98% | 50.77% |
| govdocs-641 | bytes | mid | 85.79% | 86.23% | 86.39% | 87.35% |
| govdocs-641 | bytes | late | 98.92% | 99.17% | 99.20% | 99.30% |
| govdocs-638 | count | early | 83.40% | 95.09% | 95.97% | 96.26% |
| govdocs-638 | count | mid | 97.16% | 99.02% | 99.40% | 99.46% |
| govdocs-638 | count | late | 99.54% | 99.86% | 99.96% | 99.97% |
| govdocs-638 | bytes | early | 48.97% | 48.97% | 48.97% | 50.70% |
| govdocs-638 | bytes | mid | 85.83% | 86.20% | 86.33% | 87.29% |
| govdocs-638 | bytes | late | 98.93% | 99.16% | 99.19% | 99.30% |
| cpython-3.12.10 | count | early | 66.39% | 87.91% | 89.08% | 90.56% |
| cpython-3.12.10 | count | mid | 92.55% | 98.43% | 99.14% | 99.34% |
| cpython-3.12.10 | count | late | 99.37% | 99.84% | 99.99% | 99.99% |
| cpython-3.12.10 | bytes | early | 51.23% | 54.84% | 55.15% | 57.66% |
| cpython-3.12.10 | bytes | mid | 86.42% | 90.81% | 91.00% | 91.94% |
| cpython-3.12.10 | bytes | late | 98.87% | 99.75% | 99.76% | 99.84% |

Worst small exact-vs-beam gap: 3.81 percentage points. Worst held-out regret from training-selected static policy: 11.71 points. Variable batching is not consistently or dramatically better; the key comparison is closure semantics, not a proposed scheduling optimizer. The deadline windows are deliberately controlled assumptions.

## Reproduction
The root files are browsable source; extract `reproducibility.zip` for the same files with full observed results and manifests. Use `python -m pip install -r requirements.txt`, then `bash run.sh` on a Java 21 JDK host. Network downloads are hash-checked and raw corpora remain in local ignored folders. The original execution used Java 21 JRE and Eclipse ECJ compiler 3.40.0. Timing cannot be bitwise reproduced; the model rows can be reproduced using the included original CSV traces, by running `python check_complete.py && python analysis.py && python -m unittest test_analysis`.

Sources: [RFC 4998](https://www.rfc-editor.org/rfc/rfc4998), [RFC 3161](https://www.rfc-editor.org/rfc/rfc3161), [Bouncy Castle](https://www.bouncycastle.org/download/bouncy-castle-java/), [GovDocs1](https://digitalcorpora.org/corpora/file-corpora/files/), [Garfinkel et al., 2009](https://doi.org/10.1016/j.diin.2009.06.016), [Python 3.12.10](https://www.python.org/downloads/release/python-31210/), [ELSA](https://arxiv.org/abs/1810.11888).

Limitations: no production archive integration, no production or distributed TSA, no revocation/PKIX policy validation, no durable persistence or crash injection in this run; old study separately used a custom Python fixture. One host and one physical run per condition, selection bias, differing encodings, hypothetical cutoff and value weights.
