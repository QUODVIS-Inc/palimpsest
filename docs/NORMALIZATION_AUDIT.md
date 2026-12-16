# PAL-33: normalised and physical experiments

There are two experiments and their numbers must not be mixed.

* **Experiment N** (normalised full pass) is PAL-31. Every archive's full pass is forced to 4 years under every resource
  model. It isolates the effect of the processing order. **The 13.94-point decision loss is a loss under normalised
  total processing time**, averaged over lambda in {0.5, 1, 2, 4}.
* **Experiment P** (physical resources) is `scripts/pal33.py` → `results/pal33.json`. Object count, bytes, per-object
  overhead and throughputs are inputs and the full pass is whatever follows:

      t_j = overhead + size_j / read_throughput + size_j / hash_throughput

  Nothing is renormalised.

## Design

Base point (chosen, not measured): 1e8 objects, 100 TB, lognormal sizes with sigma 1.5, 10 ms per object, read 200 MB/s,
hash 500 MB/s, serial, renewal window 10 days (break uniform on 5–15 days). Seven factors are moved one at a time, 100
replicates each, with common random numbers. 4,000 simulated objects each stand for `objects / 4000` real ones.
Retention ends are 0.5–20 years, so every object is at risk inside these windows.

Loss = continuity of smallest-first minus continuity of latest-expiration-first (which carries no size information).

## Results

| factor | value | full pass (days) | size-dependent share of cost | loss (points) |
| --- | ---: | ---: | ---: | ---: |
| total bytes | 1 TB | 11.7 | 1% | 0.22 |
| | 10 TB | 12.4 | 7% | 2.23 |
| | **100 TB** | 19.7 | 41% | **20.28** |
| | 300 TB | 35.9 | 68% | 32.46 |
| | 1 PB | 92.6 | 88% | 34.71 |
| objects (bytes fixed) | 1e6 | 8.2 | 99% | 6.00 |
| | 1e7 | 9.3 | 88% | 8.96 |
| | **1e8** | 19.7 | 41% | **20.28** |
| | 3e8 | 42.8 | 19% | 4.88 |
| | 1e9 | 123.8 | 7% | 0.53 |
| size dispersion (sigma) | 0 | 19.7 | 41% | 0.00 |
| | 0.5 | 19.7 | 41% | 7.55 |
| | 1.0 | 19.7 | 41% | 14.49 |
| | **1.5** | 19.7 | 41% | **20.28** |
| | 2.5 | 19.7 | 41% | 27.16 |
| overhead per object | 0 | 8.1 | 100% | 5.68 |
| | 1 ms | 9.3 | 88% | 8.96 |
| | **10 ms** | 19.7 | 41% | **20.28** |
| | 50 ms | 66.0 | 12% | 1.96 |
| | 200 ms | 239.6 | 3% | 0.14 |
| read throughput | 20 MB/s | 71.8 | 84% | 35.32 |
| | 100 MB/s | 25.5 | 55% | 27.03 |
| | **200 MB/s** | 19.7 | 41% | **20.28** |
| | 1 GB/s | 15.1 | 23% | 10.07 |
| | 5 GB/s | 14.1 | 18% | 7.27 |
| hash throughput | 50 MB/s | 40.5 | 71% | 33.61 |
| | 200 MB/s | 23.2 | 50% | 24.83 |
| | **500 MB/s** | 19.7 | 41% | **20.28** |
| | 2 GB/s | 17.9 | 35% | 17.17 |
| | 5 GB/s | 17.6 | 34% | 16.46 |
| renewal window | 2 days | 19.7 | 41% | 6.45 |
| | 5 days | 19.7 | 41% | 14.48 |
| | **10 days** | 19.7 | 41% | **20.28** |
| | 20 days | 19.7 | 41% | 7.64 |
| | 40 days | 19.7 | 41% | 0.00 |
| | 120 days | 19.7 | 41% | 0.00 |

## Answer

The effect does appear without normalisation. It needs three things at once:

1. **The window is comparable to or shorter than the full pass.** With a window of twice the full pass the loss is 0 for
   every order.
2. **A substantial share of the cost scales with size.** Where per-object overhead dominates (200 ms per object, or a
   billion small objects) the loss is under 1 point.
3. **Sizes are dispersed.** With equal sizes the loss is 0.

Changing total bytes, throughput or overhead moves (1) and (2) together, which is why normalising the full pass hid part
of the picture: in Experiment N a slower archive is not more likely to fail.

These are properties of the cost equation at chosen points. Where real archives sit on these axes is PAL-25's question.
