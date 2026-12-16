# Support selection, vertex ordering and pivot policy: 600-second ablation

## Experimental design

Five support selectors, four pivot policies, and four vertex layouts were evaluated one factor at a time around the fixed baseline (clique3, degree pivot, input order). The 13 core graphs each use the same support budget across configurations; the two larger extension graphs have selected configurations only. All runs are single-threaded, pinned to a logical CPU, with an external 600 s whole-process wall limit. Multiple independent trials run concurrently. CPU times (user+system) are used for comparisons; wall times, RSS, raw histograms and exact work counters are also retained. CPU time does not remove shared-cache/bandwidth, frequency or host effects. TO is a censored timeout, not a 600-second completion.

A single screening run is not evidence of statistical significance; later selected repeats are reported separately, and per-graph minima are retrospectively selected. All completed histograms were checked against the prior, independently verified results; support signatures are constant across layout/pivot changes at fixed graph and selector.

**Screening:** 149 trials across 15 graphs, 145 completed, 4 timeouts. **Repetitions:** 125 additional trials.

## Policy definitions

- clique3: construct exterior greedily by minimizing newly formed cliques of sizes 1–4 (ties degree then original ID).
- high, low: choose support by decreasing or increasing residual degree. peel: min-residual-degree peeling until the budget remains.
- coloring selector: deterministic greedy DSATUR independent color classes, largest first, subset-sum packing of whole classes into the budget, splitting at most one class.
- degree: conventional maximum residual degree (maximize number of neighbors, minimize number of hold branches).
- support-tie: same primary criterion, ties prefer full compatibility with current support mask, then larger compatibility.
- optional-cost: let H = # nonneighbor hold children, q = count of partial optional pivots on the current path, A = feasible support mask. Minimize (H+1) times 2 if q < |A| and pivot compatibility is partial, otherwise H+1. Ties prefer larger residual degree, full compatibility, then larger coverage.
- hold-cost: minimize 2H + # universally compatible hold children + [pivot is partial]; ties as above. Heuristic: partial holds shrink the support mask and may be cheaper.
- degeneracy and reverse-degeneracy: relabel the input by min-degree peeling or its reverse; coloring layout groups DSATUR classes. Original IDs break selector ties and preserve support-bit ordering, so support blocks do not change under layout. Layout changes pivot ties, hold branch ordering and direct optional-vertex order.

## Support selectors

Whole-process CPU time in seconds (all completed screening configurations).

| Graph | k | clique3 | high | low | peel | coloring |
| --- | --- | --- | --- | --- | --- | --- |
| brock200_4 | 16 | 8.278 | 8.240 | 10.207 | 8.523 | 9.916 |
| hamming8-4 | 16 | 14.557 | 13.491 | 13.066 | 11.117 | 14.209 |
| ER100 (.88) | 20 | 33.930 | 38.359 | 16.730 | 77.753 | 29.908 |
| ER85 (.93) | 20 | 9.563 | 53.961 | 14.248 | 83.941 | 36.340 |
| ER120 (.80) | 20 | 6.556 | 19.758 | 14.370 | 8.637 | 6.449 |
| Moon–Moser 69 | 20 | 11.713 | TO | TO | TO | 7.332 |
| brock200_3 | 16 | 1.999 | 1.715 | 2.203 | 1.910 | 1.782 |
| keller4 | 16 | 0.878 | 0.745 | 2.366 | 1.000 | 1.680 |
| hamming6-2 | 12 | 0.129 | 0.113 | 0.119 | 0.984 | 0.113 |
| johnson16-2-4 | 12 | 0.984 | 0.531 | 0.527 | 0.836 | 0.503 |
| MANN_a9 | 12 | 0.027 | 0.011 | 0.134 | 0.020 | 0.010 |
| Enron induced 256 | 12 | 0.119 | 0.056 | 0.021 | 0.052 | 0.069 |
| Optional-chain 100 | 12 | 0.027 | 0.007 | 0.004 | 0.004 | 0.003 |
| Moon–Moser 81 | 24 | 117.272 | — | — | TO | 117.234 |

Matched core comparisons against the baseline (completed pairs only; timeout counts separate):

| Policy | Trials | Complete pairs | >1.1x faster | >1.1x slower | Geomean speedup | Median speedup | TO |
| --- | --- | --- | --- | --- | --- | --- | --- |
| high | 13 | 12 | 7 | 3 | 1.101x | 1.153x | 1 |
| low | 13 | 12 | 5 | 6 | 1.082x | 0.994x | 1 |
| peel | 13 | 12 | 5 | 5 | 0.850x | 1.009x | 1 |
| coloring | 13 | 13 | 8 | 3 | 1.278x | 1.134x | 0 |

## Pivot policies

Whole-process CPU time in seconds (all completed screening configurations).

| Graph | k | degree | support-tie | optional-cost | hold-cost |
| --- | --- | --- | --- | --- | --- |
| brock200_4 | 16 | 8.278 | 9.095 | 9.596 | 10.541 |
| hamming8-4 | 16 | 14.557 | 15.201 | 17.117 | 16.614 |
| ER100 (.88) | 20 | 33.930 | 25.663 | 19.336 | 23.556 |
| ER85 (.93) | 20 | 9.563 | 7.860 | 7.353 | 8.998 |
| ER120 (.80) | 20 | 6.556 | 17.197 | 6.073 | 8.115 |
| Moon–Moser 69 | 20 | 11.713 | 6.987 | 7.519 | 7.588 |
| brock200_3 | 16 | 1.999 | 2.051 | 2.621 | 2.822 |
| keller4 | 16 | 0.878 | 0.896 | 1.233 | 2.385 |
| hamming6-2 | 12 | 0.129 | 0.119 | 0.163 | 0.127 |
| johnson16-2-4 | 12 | 0.984 | 0.544 | 0.605 | 1.281 |
| MANN_a9 | 12 | 0.027 | 0.018 | 0.008 | 0.009 |
| Enron induced 256 | 12 | 0.119 | 0.102 | 0.129 | 0.118 |
| Optional-chain 100 | 12 | 0.027 | 0.021 | 0.026 | 0.044 |
| brock200_1 | 16 | 210.168 | 381.133 | — | 403.693 |

Matched core comparisons against the baseline (completed pairs only; timeout counts separate):

| Policy | Trials | Complete pairs | >1.1x faster | >1.1x slower | Geomean speedup | Median speedup | TO |
| --- | --- | --- | --- | --- | --- | --- | --- |
| support-tie | 13 | 13 | 7 | 1 | 1.106x | 1.164x | 0 |
| optional-cost | 13 | 13 | 5 | 5 | 1.149x | 1.042x | 0 |
| hold-cost | 13 | 13 | 3 | 7 | 0.943x | 0.876x | 0 |

## Vertex layouts

Whole-process CPU time in seconds (all completed screening configurations).

| Graph | k | input | degeneracy | reverse-degeneracy | coloring |
| --- | --- | --- | --- | --- | --- |
| brock200_4 | 16 | 8.278 | 7.701 | 8.324 | 8.231 |
| hamming8-4 | 16 | 14.557 | 13.324 | 13.057 | 13.621 |
| ER100 (.88) | 20 | 33.930 | 26.410 | 38.435 | 31.797 |
| ER85 (.93) | 20 | 9.563 | 8.930 | 11.476 | 8.657 |
| ER120 (.80) | 20 | 6.556 | 6.268 | 7.683 | 7.014 |
| Moon–Moser 69 | 20 | 11.713 | 6.954 | 11.806 | 10.256 |
| brock200_3 | 16 | 1.999 | 1.918 | 2.320 | 2.215 |
| keller4 | 16 | 0.878 | 0.846 | 1.047 | 2.055 |
| hamming6-2 | 12 | 0.129 | 0.147 | 0.114 | 0.142 |
| johnson16-2-4 | 12 | 0.984 | 1.054 | 0.563 | 0.559 |
| MANN_a9 | 12 | 0.027 | 0.009 | 0.010 | 0.010 |
| Enron induced 256 | 12 | 0.119 | 0.191 | 0.219 | 0.105 |
| Optional-chain 100 | 12 | 0.027 | 0.022 | 0.027 | 0.048 |

Matched core comparisons against the baseline (completed pairs only; timeout counts separate):

| Policy | Trials | Complete pairs | >1.1x faster | >1.1x slower | Geomean speedup | Median speedup | TO |
| --- | --- | --- | --- | --- | --- | --- | --- |
| degeneracy | 13 | 13 | 4 | 2 | 1.147x | 1.071x | 0 |
| reverse-degeneracy | 13 | 13 | 4 | 6 | 1.029x | 0.992x | 0 |
| coloring | 13 | 13 | 5 | 4 | 1.022x | 1.067x | 0 |

## Selected per-graph winners (screening only)

CPU speedup = baseline CPU time divided by measured CPU time of the best observed configuration in that factor. Ratios near one should not be overinterpreted. A timed-out baseline provides no exact CPU-time speedup.

| Graph | Baseline CPU(s) | Best support | Best pivot | Best layout |
| --- | --- | --- | --- | --- |
| brock200_4 | 8.278 | high (1.00x) | degree (1.00x) | degeneracy (1.08x) |
| hamming8-4 | 14.557 | peel (1.31x) | degree (1.00x) | reverse-degeneracy (1.11x) |
| ER100 (.88) | 33.930 | low (2.03x) | optional-cost (1.75x) | degeneracy (1.28x) |
| ER85 (.93) | 9.563 | clique3 (1.00x) | optional-cost (1.30x) | coloring (1.10x) |
| ER120 (.80) | 6.556 | coloring (1.02x) | optional-cost (1.08x) | degeneracy (1.05x) |
| Moon–Moser 69 | 11.713 | coloring (1.60x) | support-tie (1.68x) | degeneracy (1.68x) |
| brock200_3 | 1.999 | high (1.17x) | degree (1.00x) | degeneracy (1.04x) |
| keller4 | 0.878 | high (1.18x) | degree (1.00x) | degeneracy (1.04x) |
| hamming6-2 | 0.129 | coloring (1.14x) | support-tie (1.08x) | reverse-degeneracy (1.13x) |
| johnson16-2-4 | 0.984 | coloring (1.96x) | support-tie (1.81x) | coloring (1.76x) |
| MANN_a9 | 0.027 | coloring (2.77x) | optional-cost (3.21x) | degeneracy (3.10x) |
| Enron induced 256 | 0.119 | low (5.63x) | support-tie (1.16x) | coloring (1.13x) |
| Optional-chain 100 | 0.027 | coloring (9.28x) | support-tie (1.28x) | degeneracy (1.22x) |
| Moon–Moser 81 | 117.272 | coloring (1.00x) | degree (1.00x) | input (1.00x) |
| brock200_1 | 210.168 | clique3 (1.00x) | degree (1.00x) | input (1.00x) |

## Additional filtered-lookahead pivot hypothesis

The experimental binary estimates, for every potential hold vertex w, z(w) = |C ∩ N(w) ∩ any[A ∩ N_B(w)]| before excluding earlier siblings. A hold is weighted 1, plus 1 if z ≥ |C|/4, plus 2 if z ≥ |C|/2, plus 4 if z ≥ 3|C|/4. The score is twice the summed weights of nonneighbor holds plus one for a partial optional pivot. For |C| < 8, singleton compatibility, or all-universal candidates, it falls back to degree. The experimental binary additionally skips support-aware scoring whenever all candidate vertices are universally compatible, the active support is a singleton, or only one candidate remains. Those fast paths preserve the policy decisions. Both degree and filtered-lookahead use this same experimental binary; these pairs do not enter the main-policy aggregates.

The additional lookahead pilot was stopped after 10 of 24 planned runs to avoid extending the completed main campaign. Canceled/unstarted runs are not timeouts and are not represented in the CSV. Only compare fully matched repetitions within this binary; incomplete group medians are descriptive, not matched speedups. The macro build has different timing behavior even for degree pivoting, so do not compare its raw timings with the primary executable.

## Targeted repeat experiments

Each comparison uses fresh paired sequential runs on the same assigned CPU, with two, three, or five repetitions as specified in the deposited lane plans. Primary and pilot graph lanes can still overlap; the factorial phase instead runs all 56 executions sequentially on one pinned logical CPU. Neither design guarantees an exclusive physical host. Ratios use medians of completed runs only; timeout counts are shown.

| Phase | Graph | Support | Pivot | Layout | Complete | TO | CPU median [min,max] (s) | Wall median (s) | SCT nodes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| repeat | ER85 (.93) | clique3 | degree | input | 3 | 0 | 9.526 [9.495, 9.918] | 10.674 | 7519189 |
| repeat | hamming8-4 | peel | degree | input | 3 | 0 | 11.369 [11.263, 11.451] | 12.528 | 96853873 |
| repeat | ER85 (.93) | clique3 | optional-cost | input | 3 | 0 | 7.242 [7.072, 7.288] | 8.114 | 10329250 |
| repeat | ER100 (.88) | low | optional-cost | input | 2 | 0 | 14.418 [11.200, 17.636] | 15.390 | 107549183 |
| repeat | hamming8-4 | clique3 | degree | input | 3 | 0 | 14.581 [14.575, 14.609] | 16.315 | 125278545 |
| repeat | ER100 (.88) | clique3 | degree | input | 2 | 0 | 24.990 [19.763, 30.217] | 26.700 | 20670657 |
| repeat | Optional-chain 100 | clique3 | degree | input | 5 | 0 | 0.027 [0.024, 0.028] | 0.028 | 2334 |
| repeat | Optional-chain 100 | low | degree | input | 5 | 0 | 0.004 [0.004, 0.005] | 0.004 | 378 |
| repeat | Optional-chain 100 | coloring | degree | input | 5 | 0 | 0.005 [0.004, 0.006] | 0.005 | 866 |
| repeat | johnson16-2-4 | clique3 | degree | input | 3 | 0 | 0.461 [0.284, 0.486] | 0.518 | 7693809 |
| repeat | johnson16-2-4 | low | degree | input | 3 | 0 | 0.467 [0.318, 0.541] | 0.506 | 10606371 |
| repeat | johnson16-2-4 | coloring | degree | input | 3 | 0 | 0.274 [0.242, 0.391] | 0.275 | 7428917 |
| repeat | ER100 (.88) | clique3 | optional-cost | input | 2 | 0 | 14.694 [11.812, 17.576] | 15.021 | 29940124 |
| repeat | Enron induced 256 | coloring | degree | input | 5 | 0 | 0.030 [0.029, 0.034] | 0.030 | 169453 |
| repeat | Enron induced 256 | low | degree | input | 5 | 0 | 0.022 [0.021, 0.022] | 0.022 | 100921 |
| repeat | Enron induced 256 | clique3 | degree | input | 5 | 0 | 0.119 [0.115, 0.156] | 0.119 | 115481 |
| repeat | ER100 (.88) | low | degree | input | 2 | 0 | 12.938 [10.264, 15.612] | 12.966 | 78673470 |
| lookahead | brock200_4 | clique3 | degree | input | 3 | 0 | 15.233 [11.738, 21.078] | 15.241 | 57963019 |
| lookahead | brock200_4 | clique3 | support-tie | input | 2 | 0 | 21.908 [19.679, 24.137] | 23.601 | 57219085 |
| lookahead | brock200_4 | clique3 | filtered-lookahead | input | 2 | 0 | 22.484 [16.779, 28.190] | 22.958 | 56260598 |
| lookahead | ER100 (.88) | clique3 | degree | input | 1 | 0 | 79.278 [79.278, 79.278] | 86.424 | 20670657 |
| lookahead | ER100 (.88) | clique3 | optional-cost | input | 1 | 0 | 31.756 [31.756, 31.756] | 31.821 | 29940124 |
| lookahead | ER100 (.88) | clique3 | filtered-lookahead | input | 1 | 0 | 38.662 [38.662, 38.662] | 38.747 | 19851585 |
| factorial | ER120 (.80) | coloring | optional-cost | degeneracy | 2 | 0 | 3.317 [3.159, 3.474] | 3.321 | 25578546 |
| factorial | ER120 (.80) | clique3 | degree | input | 2 | 0 | 3.845 [3.806, 3.883] | 3.851 | 13440409 |
| factorial | ER120 (.80) | clique3 | optional-cost | degeneracy | 2 | 0 | 3.194 [3.188, 3.200] | 3.199 | 15357287 |
| factorial | ER120 (.80) | coloring | degree | degeneracy | 2 | 0 | 3.475 [3.455, 3.496] | 3.480 | 19792197 |
| factorial | ER120 (.80) | clique3 | degree | degeneracy | 2 | 0 | 3.514 [3.498, 3.529] | 3.517 | 12284659 |
| factorial | ER120 (.80) | clique3 | optional-cost | input | 2 | 0 | 3.646 [3.582, 3.709] | 3.652 | 16886364 |
| factorial | ER120 (.80) | coloring | degree | input | 2 | 0 | 3.725 [3.667, 3.783] | 3.733 | 21592573 |
| factorial | ER120 (.80) | coloring | optional-cost | input | 2 | 0 | 3.669 [3.598, 3.740] | 3.675 | 29745670 |
| factorial | brock200_3 | coloring | optional-cost | degeneracy | 2 | 0 | 1.384 [1.380, 1.388] | 1.387 | 15806090 |
| factorial | brock200_3 | clique3 | degree | input | 2 | 0 | 1.418 [1.406, 1.431] | 1.422 | 14016808 |
| factorial | brock200_3 | clique3 | optional-cost | degeneracy | 2 | 0 | 1.482 [1.473, 1.490] | 1.484 | 14322271 |
| factorial | brock200_3 | coloring | degree | degeneracy | 2 | 0 | 1.255 [1.215, 1.296] | 1.259 | 14721218 |
| factorial | brock200_3 | clique3 | degree | degeneracy | 2 | 0 | 1.369 [1.359, 1.379] | 1.370 | 13191029 |
| factorial | brock200_3 | clique3 | optional-cost | input | 2 | 0 | 1.705 [1.617, 1.794] | 1.722 | 15566572 |
| factorial | brock200_3 | coloring | degree | input | 2 | 0 | 1.631 [1.460, 1.803] | 1.633 | 15698170 |
| factorial | brock200_3 | coloring | optional-cost | input | 2 | 0 | 1.795 [1.592, 1.997] | 1.802 | 17198369 |
| factorial | johnson16-2-4 | coloring | optional-cost | degeneracy | 3 | 0 | 0.310 [0.306, 0.315] | 0.311 | 7201272 |
| factorial | johnson16-2-4 | clique3 | degree | input | 3 | 0 | 0.276 [0.269, 0.286] | 0.277 | 7693809 |
| factorial | johnson16-2-4 | clique3 | optional-cost | degeneracy | 3 | 0 | 0.334 [0.330, 0.360] | 0.339 | 7446727 |
| factorial | johnson16-2-4 | coloring | degree | degeneracy | 3 | 0 | 0.268 [0.253, 0.274] | 0.272 | 7280253 |
| factorial | johnson16-2-4 | clique3 | degree | degeneracy | 3 | 0 | 0.285 [0.282, 0.289] | 0.285 | 7512123 |
| factorial | johnson16-2-4 | clique3 | optional-cost | input | 3 | 0 | 0.337 [0.336, 0.344] | 0.343 | 7558529 |
| factorial | johnson16-2-4 | coloring | degree | input | 3 | 0 | 0.243 [0.241, 0.245] | 0.243 | 7428917 |
| factorial | johnson16-2-4 | coloring | optional-cost | input | 3 | 0 | 0.312 [0.296, 0.312] | 0.312 | 7389177 |

## Structural diagnostics

The support structure was recomputed independently of the exterior SCT in a diagnostic executable. First-block counts below include the empty clique. A low support clique count alone does not ensure fast evaluation: the number of universally compatible exterior vertices and cross-mask distribution also matter. The recorded support signatures match the exact benchmark records.

| Graph | Selector | Support cliques | Support density | Universal exterior | Distinct cross masks |
| --- | --- | --- | --- | --- | --- |
| ER100 (.88) | clique3 | 63552 | 0.926 | 12/80 | 48 |
| ER100 (.88) | high | 149760 | 0.958 | 16/80 | 51 |
| ER100 (.88) | low | 4332 | 0.784 | 1/80 | 77 |
| ER100 (.88) | peel | 1048576 | 1.000 | 10/80 | 64 |
| ER100 (.88) | coloring | 3275 | 0.805 | 12/80 | 57 |
| ER85 (.93) | clique3 | 39600 | 0.911 | 33/65 | 25 |
| ER85 (.93) | high | 589824 | 0.989 | 23/65 | 33 |
| ER85 (.93) | low | 8236 | 0.842 | 8/65 | 46 |
| ER85 (.93) | peel | 1048576 | 1.000 | 21/65 | 36 |
| ER85 (.93) | coloring | 12276 | 0.879 | 21/65 | 29 |
| Moon–Moser 69 | clique3 | 12288 | 0.900 | 48/49 | 2 |
| Moon–Moser 69 | high | 331776 | 0.979 | 21/49 | 17 |
| Moon–Moser 69 | low | 331776 | 0.979 | 21/49 | 17 |
| Moon–Moser 69 | peel | 1048576 | 1.000 | 9/49 | 21 |
| Moon–Moser 69 | coloring | 12288 | 0.900 | 48/49 | 2 |
| Moon–Moser 81 | clique3 | 65536 | 0.913 | 57/57 | 1 |
| Moon–Moser 81 | high | 2239488 | 0.975 | 30/57 | 18 |
| Moon–Moser 81 | low | 2239488 | 0.975 | 30/57 | 18 |
| Moon–Moser 81 | peel | 16777216 | 1.000 | 9/57 | 25 |
| Moon–Moser 81 | coloring | 65536 | 0.913 | 57/57 | 1 |

## Interpretation and follow-up recommendations

- The repeated ER100 trials favor both low-degree support selection (24.990 s versus 12.938 s; 1.93x) and optional-cost pivoting with clique3 (14.694 s; 1.70x). Combining the two was slower (14.418 s) than low-degree support selection alone: improvements do not necessarily compose. The same optional-cost policy lowered ER85 CPU median from 9.526 to 7.242 s (1.32x).
- ER100 screening illustrates why the smallest SCT is the wrong optimization target: optional-cost increases SCT nodes from 20,670,657 to 29,940,124, but reduces direct states from 1,053,511,108 to 555,673,397 and transform visits from 130,642,760 to 17,253,211. The changed pivot affects the cost of the leaf kernel, not just branching.
- Coloring is particularly promising where large independent classes align with support structure. Moon–Moser 81: clique3 and coloring have identical SCT counts, and each first support block has 65,536 cliques including empty; the first peeled block has 16,777,216. The former both finish in about 130 s wall and the latter times out. Coloring selection takes 0.141 ms versus 3.685 ms for clique3 on that instance, but total solve times are effectively tied.
- Coloring is not a universal improvement. ER85 coloring is roughly 3.80x slower than clique3 in screening despite fewer first-block support cliques; clique3 preserves more universally compatible exterior vertices. Conversely, repeated coloring trials yield about 1.68x, 4.01x and 5.77x median speedup on Johnson16-2-4, Enron induced 256 and the optional-chain adversarial graph respectively (the last two are small absolute runtimes).
- On the tested Hamming8-4 instance, peeling reduces the repeated CPU median from 14.581 to 11.369 s (1.28x). All three high/low/peel permutations tested on Moon–Moser 69 time out, whereas clique3 and coloring complete.
- Keep conventional degree pivoting as a safe fallback: on Brock200_1, support-tie and hold-cost are about 1.81x and 1.92x slower than degree respectively (single screening). The median core speedups for support-tie, optional-cost and hold-cost are 1.164x, 1.042x and 0.876x. Degeneracy layouts are moderately beneficial in screening, but not consistently; the separate factorial phase tests their interaction with coloring and optional-cost.
- Next research direction: estimate the total cost of the leaf kernels using the feasible support mask, partially compatible optional pivots, and empirical direct/transform state counts. Use this model to adapt support blocks and pivoting; tune on training graphs and evaluate on disjoint test instances. The present experiments are hypothesis-generating, not final journal-grade confidence intervals.

## Reproducibility

Build: python scripts/benchmark_ordering.py --build --cap 600 --plan full. The complete original graph files and reference histograms are included in the repository artifact. Run python scripts/test_ordering.py and python scripts/test_lookahead.py for seeded brute-force/multiword checks; run python scripts/support_structure.py --build to regenerate block diagnostics, and python scripts/analyze_ordering.py to regenerate the tables. The CSV includes all histograms and provenance hashes. Timing comparisons are exploratory, not proof of universal speedup or statistical significance.
