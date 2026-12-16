# The best order depends on what is counted (PAL-43)

Exploratory. `scripts/pal43.py`, `results/pal43.json`, `figures/d53/fig4_objectives.svg`. 41,000 observed files in 1,500
projects, host profile, G1 processing, retention not binding.

Percent protected before the break, lambda = 2:

| Order | U1 files | U2 bytes | U3 projects with every file protected | keeps projects contiguous |
| --- | --: | --: | --: | --- |
| latest-expiration-first (size-free) | 50.6 | 50.0 | 11.8 | no |
| random | 48.9 | 50.0 | 11.6 | no |
| smallest-first | **97.0** | 48.5 | 98.6 | no |
| largest-first | 3.0 | **51.5** | 0.3 | no |
| projects by total time, shortest first | 95.9 | 48.5 | **99.9** | yes |
| projects by file count, fewest first | 78.0 | 49.1 | 99.6 | yes |

- **Each of U1, U2, U3 has a different best order**, at lambda = 1, 2 and 4. No order of the six is best on all three.
- The mismatch is very asymmetric. Choosing the bytes-optimal order (largest-first) and being scored on files loses 94
  points at lambda = 2, and 99.5 on complete projects. Choosing smallest-first and being scored on bytes loses 3.1.
- On bytes, all six orders are within 3.1 points of each other. When the cost is nearly proportional to bytes, the
  bytes protected by time t are nearly t, whatever the order.
- Among the pairs of orders that differ by more than a point on two objectives, 20 of 31 comparisons reverse (8 of 19 at
  lambda = 1, 21 of 33 at lambda = 4).
- All six orders are Pareto-efficient over (U1, U2, U3), including random. Pareto efficiency alone excludes nothing here.
- **U4**, the probability that the whole archive is finished before the break, is identical for every order (49.9% at
  lambda = 1, 0% at 2 and 4). If U4 is the objective, order is irrelevant and only throughput and start time remain.
- **U5**, files with i.i.d. random importance weights (50 draws, lognormal): smallest-first stayed best in every draw.
  This is because the weights were independent of size. It says nothing about archives where importance and size are
  related, and no claim is made about real importance.
- Feasibility: if the evidence units *are* the projects (G2), the four orders that split projects are not available, or
  their object-level scores above do not apply.

No weighted sum of the objectives is formed and no single winner is named.
