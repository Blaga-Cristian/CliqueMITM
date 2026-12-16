# Pivoter–MITM hybrid (Labs 9–12 exploratory implementation)

This is a new, independently implemented global clique-counting solver built on the existing compact support-set MITM code. The original source files and previous graph inputs are preserved. The sibling `Pivoter/` directory is the authors' supplied third-party implementation under GPLv3, used only as a separate process.

## Algorithm

Partition the residual graph into a support B and exterior S. Count all nonempty cliques intersecting B, then remove B and repeat. The final residual graph fitting in the support budget is counted directly by pivoting, avoiding an unneeded table.

Run the succinct clique-tree (SCT) branching scheme on S. Each leaf represents mandatory exterior vertices H (count h), optional exterior clique vertices P, and a support compatibility mask A = intersection of the neighborhoods of H in B. For each nonempty support clique T ⊆ A, the leaf contributes

    x^(h+|T|) (1+x)^|P ∩ E[T]|

where E[T] is the common exterior neighborhood of T. In the primal formulation an optional vertex v has a polynomial-valued mask array

    f_v[M] = [M=B] + x [M=B∩N(v)].

AND convolution combines these arrays. Their superset zeta transforms are simply 1+x for masks contained in N(v), and 1 otherwise. Thus the product equals (1+x)^c(T), and summing over support cliques gives the formula above without an inverse transform or polynomial multiplication.

The implementation precomputes compact support clique-polynomial rows F[M], common exterior neighborhoods E[M], and union exterior neighborhoods U[M]. All global coefficients and binomial coefficients use unsigned 128-bit integers (n ≤ 120). Support row coefficients use 32-bit integers (k ≤ 25), which safely accommodate counts of all subsets of a 25-vertex set.

### Modes

- `direct`: primal leaf kernel; branch over optional vertices and query F[mask]. Pivots adjacent to all remaining support vertices become binomial factors; pivots adjacent to none are excluded.
- `transform`: dual leaf kernel; traverse only nonempty support cliques and use a common-neighborhood popcount instead of explicitly multiplying transformed arrays. Free pivots are factored out.
- `adaptive`: choose the leaf kernel by comparing the number of uncertain optional subsets with the number of support cliques. The policy is heuristic, not a proven optimal decision rule.
- `pure`: exact bitset implementation of ordinary Pivoter's recurrence with degeneracy root decomposition; no support table.
- `pure-root`: same exact bitset recurrence without the degeneracy root decomposition, useful as a matched control for the hybrid's root choice.

All modes aggregate binomial contributions in a global histogram indexed by (base size, optional count). The transform inner loop uses popcount and one bucket increment. Mandatory support masks are carried through hold branches; vertices incompatible with every still-possible support vertex are removed. A zero support mask is pruned. The SCT includes the empty exterior clique, and the empty global clique is counted exactly once.

The repeated support selection heuristic is the previous `clique3` selector by default. `high`, `low`, and `peel` remain available.

## Build and repeat

Linux, GCC with `unsigned __int128`, Python 3, GNU Make:

```sh
cd CliqueMITM
python3 scripts/benchmark_pivot_mitm.py --build --profile repeat --cap 8 --reps 3
python3 scripts/test_pivot_mitm.py --full
./build/pivot_mitm data/graphs/MM39_shuffle29.edges --mode adaptive --budget 16 --order clique3 --seconds 60
python3 scripts/benchmark_pivot_mitm.py --profile hard --cap 20 --reps 1 --configs adaptive:25 adaptive:20 adaptive:16 pure:0 pure-root:0 block:25 official:0
python3 scripts/generate_optional_stress.py
python3 scripts/benchmark_pivot_mitm.py --graphs optional_stress_60.edges --order low --configs pure:0 pure-root:0 official:0 block:12 direct:12 transform:12 adaptive:12 --cap 8 --reps 3 --out pivot_mitm_optional_stress.csv
```

All benchmarking runs are single-process sequential trials with a common external wall-time cutoff. The native measurement wrapper obtains process wall time and peak resident memory through Linux wait4. It captures the actual solver process, not the Python driver's RSS. The original Pivoter Makefile uses its own default flags; our C++ solvers use GCC -O3 -march=native. The exact bitset-only baseline shares the hybrid's pivot selection and integer arithmetic to distinguish algorithmic effects from differences in implementations.

Scripts verify all completed histograms on a graph coefficient-by-coefficient, use closed-form Moon–Moser counts, check a stored independent 85-vertex histogram and verify the constructed optional stress case against an independently computed reference. The small test suite exhausts every simple graph on 0–5 vertices and also checks seeded random graphs up to 16 vertices, using an exhaustive clique histogram reference. Timeouts have no certified output. Official Pivoter uses floating-point counts, so its outputs should not be treated as exact for arbitrary large coefficients (all compared instances here have total clique count below 2^53).

## Files

- `src/pivot_mitm.cpp`: new hybrid solver and exact bitset Pivoter controls.
- `scripts/test_pivot_mitm.py`: exhaustive and random validation.
- `scripts/benchmark_pivot_mitm.py`: build, run, validate, and record complete raw benchmarks.
- `scripts/measure_process.c`: native wall/peak-RSS measurement.
- `scripts/generate_optional_stress.py`: reproducible synthetic stress graph and exact reference.
- `data/graphs/`: original inputs, plus the synthetic stress instance.
- `results/`: raw per-trial measurements and prior coefficient reference.

The initial short and screen pilot CSVs used a Python-based measurement wrapper, which can inherit the driver's RSS as a measurement floor. Use the subsequent native-wrapper trials for reporting memory.

This exploratory work does not establish research novelty or general performance superiority. The hybrid needs exponential support memory, and the transformed kernel can still perform exponential work per SCT leaf.

### Additional reproduction commands

```sh
python3 scripts/benchmark_pivot_mitm.py --graphs moon_69_shuffle_11.edges rand_85_093_9301.edges --configs adaptive:20 --cap 20 --reps 3 --out pivot_mitm_hard_repeat.csv
python3 scripts/benchmark_pivot_mitm.py --graphs moon_75_shuffle_11.edges --configs adaptive:25 adaptive:20 --cap 20 --reps 1 --out pivot_mitm_moon75.csv
```

The native short repeat file also includes the `pure-root` control. To reproduce it exactly, use
`--configs pure:0 pure-root:0 official:0 block:16 direct:16 transform:16 adaptive:16 adaptive:8 adaptive:12`.
The original repo contents have not been pushed or modified; merge the new source, scripts, documentation, and results into the existing repository as appropriate.

## Extended 600-second study
See `paper/paper.tex`, `COURSE_SUBMISSION.md`, `results/journal600_summary.csv` (90 measured trials), and `results/journal600_audit.txt`. The current harness builds the four-word solver as well as the original narrow solver; it automatically selects the wide implementation for graphs above 120 vertices. Each trial has a 600-second external limit. Full results: 87 completions, 3 actual timeouts (both C125.9 modes and pure Moon–Moser 81). The 15 original DIMACS files and all input hashes were checked by `scripts/verify_inputs.py`. The Enron files used in experiments are induced samples; the 36,692-vertex original network is supplied only for provenance, not reported as counted.

```sh
python3 scripts/verify_inputs.py
python3 paper/generate_tables.py
```

All new journal screening trials used separate pinned process lanes, sometimes concurrent; absolute wall times and speedups are exploratory. Use controlled exclusive runs for publication-quality measurements. No remote push has been performed. The source of the official Pivoter comparison is in the separately licensed sibling directory.

### Ordering and pivot study (revised manuscript)

See Section 9 of `paper/paper.pdf`, `ORDERING_STUDY.md`, `review/Code_Changes.md` and the unified review diff. The additional factorial plan performs 56 sequential, pinned executions across three benchmark instances with the same 600-second wall deadline. The complete ordering audit covers 274 records, including the 10 completed pilot runs; 270 complete and four time out. Benchmarked solver source is unchanged relative to the preceding ordering release.
