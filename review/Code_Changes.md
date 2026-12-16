# Pivoter-MITM: ordering and pivot implementation changes

## Scope and review instructions

Baseline commit `a3bd8e5` is the code associated with the previous ACM manuscript. The ordering campaign created separate narrow and wide variants, `src/pivot_mitm_ordering.cpp` and `src/pivot_mitm_ordering_wide.cpp`; the original `pivot_mitm.cpp` and `pivot_mitm_wide.cpp` remain unchanged. The new paper and factorial experiment use the same primary binaries as the prior screen. No new algorithm or score was silently introduced in the latest factorial experiment.

The accompanying `Ordering_Engine_Changes.diff` is the actual unified review comparison between each old solver and its new counterpart (not a patch intended to overwrite the original). The portable Git bundle contains the actual new-file commits; use `git diff a3bd8e5..HEAD -- src scripts` to see additions to the repository. The large diff includes separate diagnostic and pilot code.

## 1. Support-aware pivot hook (the main change)
Before, the exterior SCT selected maximum degree:
```cpp
int v = choosePivot(candidates);
```
After, it passes both the current feasible support mask and the optional path:
```cpp
int v = chooseSupportPivot(candidates, a, p);
```
The state, safe candidate filter, pivot child, and mandatory hold-child recursion are unchanged. The pure SCT routine still calls `choosePivot`.

In `chooseSupportPivot`, the policy is selected at runtime. The original degree policy returns immediately to the old routine; otherwise the primary implementation calculates:
```cpp
const u128 universal = common[a] & c;
bool penalize = true;
if(pivotPolicy == 2) {
    int q=popcount(path & any[a] & ~common[a]);
    penalize = q < __builtin_popcount(a);
}
// In the candidate loop:
u128 neighbors = c & graph.adj[v];
int deg = popcount(neighbors);
int hold = n-1-deg;
int isUniversal = (crossNeighbors[v]&a)==a;
```
For the three scored policies (omitting the separate macro-gated pilot):
```cpp
if (pivotPolicy == 1) cost=hold;
else if (pivotPolicy == 2)
    cost=(hold+1)*(penalize && !isUniversal ? 2 : 1);
else {
    int fullHold=popcount(universal & ~(neighbors | (u128(1) << v)));
    cost=2*hold+fullHold+!isUniversal;
}
```
The full code additionally uses deterministic degree, universal-compatibility and coverage tie-breaks. The narrow engine uses `u128`; the wide implementation uses its multiword `Mask`. The filtered-lookahead experiment is compiled only with `ENABLE_FILTERED_LOOKAHEAD`; it is not part of the primary timing tables.

## 2. Coloring-based support selection

`colorClasses` greedily assigns color classes using maximum saturation, initial degree and original-ID ties. Each class is independent. `colorSupport` packs class sizes into the support budget using subset sum; fill any remaining space using part of one unused class. The support selector dispatch is simply:
```cpp
if(order=="coloring") return colorSupport(graph,remaining,budget);
```
In contrast, `clique3` continues to greedily construct the exterior with a count of newly created cliques of size up to four.

## 3. Layout without changing which vertices belong to the support

The new `Graph::originalId` maps each relabeled index to its input vertex ID. `relabelGraph` builds a permutation in degeneracy, reverse degeneracy, or coloring order and reconstructs adjacency masks. Selection ties use original IDs and fixed support-bit ordering, so layout changes alone cannot change support blocks. It can change pivot ties, hold order, and optional order. The `supportSignature` counter is recorded and cross-checked across layouts and pivots, and by `src/describe_support.cpp`.

## 4. Correctness and repeatability

The direct and transformed leaf kernels, support table recurrence and coefficient arithmetic are unchanged. The new narrow/wide policy implementations passed 2,704 exact checks, with another 96 checks for the separately compiled pilot. All completed histograms across the screen, repeat phases, factorial study and pilot match reference vectors. The benchmark runner records wall/CPU time, exact work counters, peak RSS, hashes and 600-second censoring. The latest experiment adds a fixed plan and data rather than modifying the primary solver.

## 5. Build and reproduce
```bash
python3 scripts/benchmark_ordering.py --build --plan full --cap 600
python3 scripts/test_ordering.py
python3 scripts/test_lookahead.py
python3 scripts/repeat_ordering.py --plan results/ordering600/factorial_plan.json --output ordering600/factorial.csv --cap 600
python3 scripts/analyze_ordering.py
python3 paper/generate_ordering_tables.py
```
These commands can overwrite existing results; preserve them first. Adjust the factorial plan's CPU ID to an available logical CPU, retaining one CPU for all lanes to preserve sequential execution. The benchmark build compiles both main and experimental executables.

Single-run example:
```bash
./build/pivot_mitm_ordering data/graphs/ER120_p80_s80120.edges --mode adaptive --budget 20 --order clique3 --pivot optional-cost --layout degeneracy --seconds 600
```
For graphs above 120 vertices use `pivot_mitm_ordering_wide`. See the runner for the separate external wall deadline used in measurements.
