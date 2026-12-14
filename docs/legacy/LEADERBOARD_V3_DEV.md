# Leaderboard

Settings: {"attack": null, "capacity": 100, "k": 5, "leads": [-3, 0, 2, 10], "n": 150, "n_scenarios": 60, "seed": 1, "set": "dev3"}

Sorted by P(false accept), then mean false-reject rate in the 30-year window, then signing operations per record. A scheme that crashed, timed out or did not run every scenario is listed last and not ranked. Intervals are 95% (Wilson for the share, bootstrap over scenarios for the mean). A tie in P(false accept) is not a difference when the intervals overlap.

| rank | scheme | P(false accept) | frr, 30 y | frr before break | signing ops per record | evidence bytes | failed cells |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | ers_rfc4998 | 0.25 [0.16, 0.37] | 0.44 [0.32, 0.56] | 0.117 | 0.03 | 9,395 | 0 |
| 2 | s3t_resign_timed | 0.25 [0.16, 0.37] | 0.57 [0.46, 0.68] | 0.160 | 2.38 | 6,573 | 0 |
| 3 | lta_per_record | 0.25 [0.16, 0.37] | 0.74 [0.63, 0.83] | 0.170 | 2.34 | 6,510 | 0 |
| 4 | s0_strict | 0.28 [0.19, 0.41] | 0.96 [0.95, 0.98] | 0.217 | 1.00 | 79 | 0 |
| 5 | s3_naive_resign | 0.75 [0.63, 0.84] | 0.17 [0.11, 0.24] | 0.140 | 2.38 | 6,573 | 0 |
| 6 | s0_lenient | 1.00 [0.94, 1.00] | 0.00 [0.00, 0.00] | 0.000 | 1.00 | 79 | 0 |
