# Leaderboard

Settings: {"attack": null, "capacity": 100, "k": 5, "leads": [-3, 0, 2, 10], "n": 150, "n_scenarios": 60, "seed": 1, "set": "heldout"}

Sorted by P(false accept), then mean false-reject rate in the 30-year window, then signing operations per record. A scheme that crashed, timed out or did not run every scenario is listed last and not ranked. Intervals are 95% (Wilson for the share, bootstrap over scenarios for the mean). A tie in P(false accept) is not a difference when the intervals overlap.

| rank | scheme | P(false accept) | frr, 30 y | frr before break | signing ops per record | evidence bytes | failed cells |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | ers_rfc4998 | 0.00 [0.00, 0.06] | 0.46 [0.34, 0.60] | 0.000 | 0.03 | 10,279 | 0 |
| 2 | s3t_resign_timed | 0.00 [0.00, 0.06] | 0.47 [0.35, 0.59] | 0.000 | 2.43 | 8,232 | 0 |
| 3 | lta_per_record | 0.00 [0.00, 0.06] | 0.56 [0.44, 0.68] | 0.000 | 2.42 | 8,223 | 0 |
| 4 | s0_strict | 0.00 [0.00, 0.06] | 1.00 [0.99, 1.00] | 0.000 | 1.00 | 79 | 0 |
| 5 | s3_naive_resign | 0.77 [0.65, 0.86] | 0.06 [0.03, 0.08] | 0.000 | 2.43 | 8,232 | 0 |
| 6 | s0_lenient | 1.00 [0.94, 1.00] | 0.00 [0.00, 0.00] | 0.000 | 1.00 | 79 | 0 |
