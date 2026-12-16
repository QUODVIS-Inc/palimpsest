# Candidate main figures

Drawn by `python scripts/figures60.py` into `docs/figures/paper/` from committed result files. No new experiment is run.

| | Figure 1 | Figure 2 | Figure 3 | Figure 4 |
| --- | --- | --- | --- | --- |
| File | `fig1_commitment_structures.svg` | `fig2_ordering_benefit.svg` | `fig3_interventions.svg` | `fig4_objectives.svg` |
| Message | The same work yields different usable evidence depending on the commitment unit | The ordering gain depends on structure, cost profile and load | Which single action gains most depends on the cost profile and load | The best order depends on what is counted |
| Data source | Constructed example; counts computed in the script | `results/pal49.json`: `per_object_and_batch`, `fixed_units`; whole-archive line from `results/pal42.json`: `cells` with `structure = G4` | `results/pal49.json`: `interventions` | `results/pal43.json`: `cells` with `lambda = 2`, field `utility` |
| Axes and units | Processing time, abstract units | x: full-pass time / window (dimensionless, log scale). y: percentage points of files | Same as Figure 2 | Percent of files, bytes or projects |
| Baseline | None | Mean over 2,000 size-independent orders (projects: 2,000 orders of the units). Whole-archive: zero for every order | No action, on the same 2,000 orders | None; absolute shares |
| n | 6 objects, constructed | 41,000 files, 1,445 projects, one sample; 2,000 orders | 41,000 files, one sample; 2,000 orders | 41,000 files, 1,445 projects, one sample; 1 order per row |
| Synthetic assumptions | All of it | Cost model, break times, serial processing, no retention limit; second profile's costs assumed | Same, plus feasibility of each action | Cost model, break times, serial processing, no retention limit |
| Measurement conditions | None | Low per-file cost profile calibrated on one shared VM | Same | Same, low per-file cost profile only |
| Ties | None | Whole-archive commitment is an exact tie for all orders | Lines coincide where two actions have the same modelled effect | None among column maxima at the printed precision |
| Interval | None | 2.5% to 97.5% over orders. Not a confidence interval; excludes sampling of files | Same | None |
| Measured or extrapolated | Neither | Semi-synthetic at the observed sample size; no extrapolation in archive size | Same | Same |

No figure uses internal experiment numbers, `G1`-`G4` labels or symbols such as lambda without words. None shows the physical
extrapolation to larger archives; that material stays in a table or the supplement and is labelled extrapolated.

## Review of the seven earlier figures (`docs/figures/d53/`)

They are kept unmodified as the record of the earlier phase. They were rendered and read on 2026-12-16.

| Earlier figure | Status for the paper |
| --- | --- |
| `fig1_commitment` | Superseded by Figure 1. Uses internal G1-G4 labels and shows one order only, so it cannot show invariance |
| `fig2_lambda_phi` | Supplement candidate. Baseline is one size-independent order (seed 53); relabel symbols and state that before use |
| `fig3_interventions` | Superseded by Figure 3, which averages over 2,000 orders. Baseline here is one order |
| `fig4_objectives` | Superseded by Figure 4. Labels one row "latest-expiration-first" although retention does not bind, which makes it a size-independent order |
| `fig5_evidence_units` | **Must not be used.** The per-project series is measured against a single random draw of project order (25.0% usable at twice the window) where the mean over 2,000 draws is 47.7%. It overstates that gain by about 23 points at that load |
| `fig6_sensitivity` | Supplement candidate, conditional on the seed-53 baseline order. State that before use |
| `fig7_applicability` | Supplement candidate at most. Rows above 41,000 files are extrapolated and the baseline is one order |
