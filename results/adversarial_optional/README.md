# Adversarial optional-pivot chain experiments

The solvers are unchanged. The instances are planted to stress the current direct leaf kernel, not representative benchmarks or universal lower bounds for every direct algorithm.

* `adv_optional_independent_b20_r4.edges`: 100 vertices; 20 independent support vertices, 80 exterior-clique vertices in 20 disjoint groups of four. Each support vertex is nonadjacent to exactly its own group.
* `adv_optional_clique_b20_r3.edges`: 80 vertices; 20 mutually adjacent support vertices, 60 exterior-clique vertices in 20 disjoint groups of three. Each support vertex is nonadjacent to its own group.
* `adv_optional_distinct_pairs_b20_r4.edges`: 100 vertices; 20 independent support vertices and 80 exterior-clique vertices. Each exterior vertex misses a unique pair of support vertices: pairs at cyclic distances 1, 2, 3 and 4. Thus no identical full support-neighborhood masks exist, and each support vertex has 72 exterior neighbors.

All cases use the low-degree support selector except a deliberate clique3 control. The graph stays fixed across the support-budget sweep. The first-block support selection and neighbor-branch SCT path are replayed in Python; first_paths.csv records the resulting path lengths, partial pivots and universal pivots. These are first-path measurements by independent replay, not per-run maximum measurements from instrumentation.

Histograms are checked independently using the explicit decomposition into chosen support subsets and freely selectable exterior neighbors. See the *_expected.json files and generator.

For the repeated-mask cases when the first block exactly contains k planted support vertices, the main direct leaf has 2*((r+1)^k-r^k)-1 states, for k>=2, because cross masks for each group are identical and groups contiguous in vertex order. This is exact for the current ungrouped direct kernel, not a lower bound against all algorithms. The main transformed leaf visits k nonempty support cliques (independent support), or 2^k-1 (clique support). Other blocks/leaves can add work.

Timing: 120s whole-process wall timeout (native measure_process). GCC 14.2 -std=c++20 -O3 -march=native on Intel Xeon Platinum 8370C. Screening runs on distinct pinned logical CPUs concurrently, one run per configuration. Rechecks are sequential on one pinned CPU. Wall times include support selection, all blocks, DP, SCT, final histogram, and process setup. Use DFS and operation counters to separate kernel work from preprocessing. No algorithm was modified.

To regenerate and rerun everything sequentially, use scripts/run_adversarial_optional.sh (can take > 15 min). To verify saved completed results, use scripts/verify_adversarial_optional.py. The independent graph generator is deterministic.
