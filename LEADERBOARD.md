# Leaderboard

Settings: {"attack": null, "capacity": 100, "k": 5, "leads": [-3, 0, 2, 10], "n": 150, "n_scenarios": 60, "seed": 1, "set": "dev"}

Sorted by P(false accept), then mean false-reject rate in the 30-year window, then signing operations per record. A scheme that crashed, timed out or did not run every scenario is listed last and not ranked. Intervals are 95% (Wilson for the share, bootstrap over scenarios for the mean). A tie in P(false accept) is not a difference when the intervals overlap.

| rank | scheme | P(false accept) | frr, 30 y | frr before break | signing ops per record | evidence bytes | failed cells |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | ers_rfc4998 | 0.00 [0.00, 0.06] | 0.37 [0.25, 0.50] | 0.000 | 0.03 | 8,224 | 0 |
| 2 | s3t_resign_timed | 0.00 [0.00, 0.06] | 0.38 [0.26, 0.51] | 0.000 | 2.36 | 7,524 | 0 |
| 3 | lta_per_record | 0.00 [0.00, 0.06] | 0.41 [0.30, 0.54] | 0.000 | 2.36 | 7,516 | 0 |
| 4 | s0_strict | 0.00 [0.00, 0.06] | 0.99 [0.97, 1.00] | 0.000 | 1.00 | 79 | 0 |
| 5 | s3_naive_resign | 0.65 [0.52, 0.76] | 0.05 [0.03, 0.08] | 0.000 | 2.36 | 7,524 | 0 |
| 6 | s0_lenient | 1.00 [0.94, 1.00] | 0.00 [0.00, 0.00] | 0.000 | 1.00 | 79 | 0 |
