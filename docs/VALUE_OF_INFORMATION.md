# Value of information and value of selection (PAL-38)

Exploratory, synthetic. Code: `scripts/pal38.py` (policy classes of PAL-31) and `scripts/pal32.py` (ratio-rule
information sets). Numbers: `results/pal38.json`, `results/pal32.json`.

Every number here is a **policy-class-specific improvement**: it compares the best of one stated set of policies with
the best of another. None is the value of information in the decision-theoretic sense of an optimum over all policies.

## Protocol

The best fixed policy is chosen on 400 development archives drawn with seed 3801, then evaluated on the 400 PAL-31
archives (seed 31). It is never chosen on the evaluation archives. The matched selector picks one of the nine orders per
archive from that archive's 40 training break times. Rows called clairvoyant choose on the evaluation breaks and are
upper references only.

## Results, byte model (points of at-risk continuity, mean over 400 archives)

| Quantity | Comparison | Mean | 95% bootstrap interval | p95 | Max |
| -- | -- | --: | -- | --: | --: |
| V_size, fixed policies | cost-aware − best size-free order (LEF) | 13.63 | [11.81, 15.54] | 61.20 | 77.85 |
| V_size, with per-archive selection | selector over 9 orders − selector over the 6 size-free orders | 6.81 | [5.90, 7.79] | 32.99 | 46.35 |
| V_retention, size known | ratio rule with expiry and size − size only (OBS-3 − OBS-1, PAL-32) | −1.59 | see `results/pal32.json` | | |
| V_distribution, size and expiry known | OBS-4 − OBS-3 (PAL-32) | +2.03 | see `results/pal32.json` | | |
| the same against size only | OBS-4 − OBS-1 (PAL-32) | +0.43 | see `results/pal32.json` | | |
| **V_selection** | per-archive selector − **always cost-aware** | **0.009** | [0.005, 0.012] | 0.08 | 0.25 |
| clairvoyant selection within the class | best order per archive on test − selector | 0.003 | [0.002, 0.005] | 0.02 | 0.25 |

Best fixed policy selected on development data: cost-aware (83.03%). Per-archive selector: 83.03%. Clairvoyant choice
among the nine: 83.04%.

## Record and batch models

Latest-expiration-first is the best fixed policy on development data, is size-free, and is what the selector picks.
V_size and V_selection are zero to within 0.0001 points.

## Reading

- Within this policy class, what matters is **having a size-aware rule at all**. Choosing among rules per archive, which
  is what the planner in PAL-31 did, adds about one hundredth of a point over always using the cost-aware rule.
- The two V_size rows differ because a selector over size-free orders already recovers part of the gap. Quoting 13.6 as
  "the value of size" without naming the comparison policy would overstate it.
- V_retention is negative once size is known because of how the ratio rule uses expiry, not because knowing expiry can
  hurt an optimal decision maker.
- The distribution of break times looks worth 2 points against a poor use of expiry and 0.4 points against size alone.
  The second is the relevant comparison for deciding whether to build a predictor.
