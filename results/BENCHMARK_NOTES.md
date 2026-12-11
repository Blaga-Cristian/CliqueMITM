# Pilot findings

All figures below use native-wrapper process-wall medians (3 runs for short inputs and the selected 20-vertex adaptive configurations; other hard cases are single screening trials). Timeouts use the stated cutoff, not a measured completion time. All completed histograms on a given graph agree.

## Large instances

| Graph | Adaptive k=16 | Adaptive k=20 | Adaptive k=25 | Exact bitset Pivoter | Old block k=25 | Official Pivoter |
|---|---:|---:|---:|---:|---:|---:|
| Moon–Moser 69 | 14.086 s | 3.477 s | 4.008 s | >20 s | >20 s | >20 s |
| Random 85, 93.28% dense | 8.747 s | 6.299 s | 11.310 s | 7.890 s | >20 s | >20 s |
| Moon–Moser 75 | not tested | >20 s | 9.174 s | not tested | not tested | not tested |

Adaptive peak RSS: about 6.4–6.5 MiB (k=16), 82 MiB (k=20), 2882 MiB (k=25). The dense 85 result agrees with the prior independent coefficient-by-coefficient histogram (84,940,562,690,386 cliques, omega=33). Moon–Moser histograms are independently validated against (1+3x)^(n/3). With the 20-second cap the two 69-vertex baseline timeouts imply a lower-bound speedup greater than 5.75 times relative to the 3-run hybrid median, not a precise speedup. Dense 85 bitset-Pivoter comparison is exploratory (single baseline run).

## Short instances

Whole-process wall time, ms (medians, three repetitions).

| Graph | Official Pivoter | Exact bitset Pivoter | Block k=16 | Adaptive best among k=8/12/16 |
|---|---:|---:|---:|---:|
| Moon–Moser 39 | 265.898 | 24.195 | 6.438 | 2.859 (k=12) |
| ER40, dense | 105.513 | 2.593 | 5.026 | 2.662 (k=8) |
| Hamming6-4 | 95.823 | 2.012 | 6.748 | 2.340 (k=12) |
| Random 80, 70% dense | 237.174 | 10.035 | 18.182 | 14.685 (k=12) |

## Targeted optional-vertex test

The 60-vertex constructed graph is two complete blocks (12 and 48 vertices), with seeded cross edges p=.65. Degree separation ensures the low-degree selector picks the intended 12-vertex support.

- Direct: 23.266 ms wall, 20.7153 ms internal; 2,539,267 recursive leaf-kernel states.
- Transformed: 2.132 ms wall, 0.2838 ms internal; 4,095 support-clique visits.
- Adaptive: 2.314 ms wall, 0.4496 ms internal; selects transformed.
- Exact bitset Pivoter: 2.690 ms wall, 0.2051 ms internal.
- Exact bitset root-only control: 1.963 ms wall, 0.1681 ms internal.
- Old block MITM k=12: timeout after 8 s.
- Official Pivoter: 128.792 ms wall, 5.357 ms internal.

All completed counts match the independent binomial reference. Transform is 73× faster in internal solver time than direct on this stress case, but does not outperform bitset Pivoter internally on this graph.

## Interpretation

The transform is valuable when optional subsets are much more numerous than compatible support cliques. Many other leaves favor direct recursion, because the compatibility mask shrinks and optional vertices become universal. On Moon–Moser 69 the adaptive solver uses no transformed visits; most of the benefit is pivot compression allied to the support DP. Dense random 85 k=20 has 7,519,189 SCT nodes plus 322,452,195 direct-kernel states and 768,892 transformed support visits; exact bitset Pivoter has 491,818,222 SCT nodes. State counts of the kernels measure different units and should not be equated with runtime.

The experiments are exploratory and synthetic. Support budgets were selected retrospectively. They support further investigation of graph-specific selectors and better leaf-cost models, but do not establish universal superiority, novelty, or readiness for journal submission.
