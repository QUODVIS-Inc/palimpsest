# How committed results are compared (PAL-50)

2026-12-16. Implemented in `scripts/check_results.py`, tested in `tests/test_directive60_determinism.py`, run in CI on the
Python 3.12 jobs.

## Two different problems

| | Floating-point deviation | Unstable sort of tied inputs |
| --- | --- | --- |
| What differs between machines | the last bits of a correct computation | **which object is given which deadline** |
| Size seen | around 1e-15 relative | up to 0.017 points in stored summaries |
| Right response | a tight tolerance | make the computation deterministic. No tolerance |

The second is what broke CI in Directive 5.3. It reproduces on a single machine: running
`scripts/pal31_calibrated.py` with `NPY_DISABLE_CPU_FEATURES="X86_V4 AVX512_ICL AVX512_SPR"` changes 570 float fields, all in
scenarios B and C (the two that rank file sizes), and none in A, D or E. `scripts/pal31_calibrated_v2.py` produces a
byte-identical file with and without that setting.

## Which file is which

| File | Status | How it is checked |
| --- | --- | --- |
| `results/pal31_calibrated.json` | Historical. Kept unmodified | Frozen: SHA-256 of the file and of its inputs. Not recomputed |
| `results/pal31_calibrated_v2.json` | **Use this one** for the paper and for new work | Recomputed, unit-specific tolerances |

## Fields and tolerances

Applies to `pal31_calibrated_v2`, `pal39` to `pal45` and `pal49`. The first matching row decides. Paths are JSON paths.

| Unit | Fields | Tolerance | A 1-point error is |
| --- | --- | --- | --- |
| Configuration | `lambda`, `tau_over_W`, `a_factor`, `b_factor`, `created_over_last_years`; `grid[].phi` and `same_phi_same_lambda_different_sizes[].phi` in pal45; inputs of pal42 `skip_counterexample` | exact | - |
| Percentage points | any path containing `points` or `_minus_` (`gain_points`, `smallest_minus_lef.*`, `lef_started_earlier_minus_lef.*`, `lef_double_throughput_minus_lef.*`, `costaware_minus_smallest.*`, `regret_points_*`, `reorder_gain_points.*`, ...), `gain_min`, `gain_max` | 1e-8 absolute | 1e8 times the tolerance |
| Fraction in [0, 1] | any path containing `utility` or `share`, `u1_*`, `u1.*`, `u_base`, computed `phi` | 1e-10 absolute | 0.01, or 1e8 times the tolerance |
| Seconds, seconds per byte, terabytes, float object counts, multipliers | everything else that is a float (`full_pass_s`, `window_s`, `a_s`, `b_s_per_byte`, `terabytes`, `objects`, `bandwidth_multiplier`, ...) | 1e-9 relative | - |
| Counts, seeds, labels, flags | every integer, string and boolean (`projects`, `files`, `archives_per_cell`, `seed`, `structure`, `best_policy.*`, ...) | exact, including type | - |

Older artifacts (PAL-15 to PAL-38, `pal31_controls`) keep the rule they always had: 1e-9 relative, 1e-12 absolute. None of
them had a widened tolerance.

Input files, scripts and outputs are additionally pinned by SHA-256 in `results/PROVENANCE.json`, so a changed input
manifest or a changed script fails the check even if the numbers happen to agree.

## Previously

Until this change, every float in scenario B and C cells of `pal31_calibrated.json` was compared with 0.1 absolute. In
those cells that covered `mean_utility.*` and `byte_weighted.mean_utility.*` (fractions: 0.1 is 10 points),
`size_dependent_cost_share` (fraction), and all `*_minus_*` summaries (points). That rule no longer exists.

## What this check does not do

It detects that committed numbers no longer follow from committed code and data. It says nothing about whether the model
is right, and someone who regenerates a result and runs `--write` re-blesses it; that shows up in the diff and is for
review to catch.
