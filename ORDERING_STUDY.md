# CliqueMITM — support ordering, coloring and pivot selection study

This artifact extends the earlier ACM research project and integrates the ablation into the revised ACM manuscript. It preserves the original and new Git history in a portable bundle. No remote push has been made.

## Added experiments
- Support selectors: high/low residual degree, minimum-degree peeling, clique3 exterior construction, and DSATUR color-class packing (whole classes with subset-sum packing; split at most one class).
- Matched pivot policies: degree, support-tie, optional-cost, hold-cost.
- Layouts: original input, degeneracy peeling order, reverse degeneracy, DSATUR class grouping. Original input IDs are retained for support tie-breaking and support-bit ordering, ensuring layout comparisons do not change blocks.
- Separate experimental binary: filtered-lookahead estimates the size of each hold child's support-filtered candidate set. It also fast-paths cases where the support-aware scores reduce exactly to conventional degree. Baseline and variants in this phase are built with the same macro.
- Support-structure diagnostic: counts support cliques, internal/exterior/cross edges, universal exterior vertices and distinct masks for every block without running the exterior SCT.

The core ablation varies one component at a time around clique3/degree/input. Extended large graphs use selected configurations. Each trial is single-threaded, with a 600-second whole-process wall timeout and pinned CPU. Independent trials sometimes run concurrently. CPU times, wall times, RSS, exact work counters, raw histograms, provenance hashes and support signatures are retained. Completed histograms match prior independently verified results and all selected support signatures match the structural diagnostic. Timeouts are censored observations.

## Build and reproduction (Linux)
From the CliqueMITM directory (GCC/g++ C++20, Python 3, matplotlib, Linux taskset):
    python3 scripts/benchmark_ordering.py --build --cap 600 --plan full
    python3 scripts/test_ordering.py
    python3 scripts/test_lookahead.py
    python3 scripts/support_structure.py --build
    python3 scripts/repeat_ordering.py --plan results/ordering600/repeat_plan.json --cap 600 --output ordering600/repeats.csv
    python3 scripts/repeat_ordering.py --plan results/ordering600/lookahead_plan.json --cap 600 --output ordering600/lookahead.csv
    python3 scripts/analyze_ordering.py

The replay overwrites output files: preserve the supplied CSVs first. CPU IDs must be in the machine's allowed CPU set; adjust the lane-plan CPU IDs or pass --cpus to the main runner. The earlier reference Pivoter executable is not required for this ablation; previously validated histograms and exact source graph inputs are included. For the original paper's separate Pivoter executable comparisons, use the bundled Pivoter directory.

For an individual graph:
    ./build/pivot_mitm_ordering data/graphs/ER100_p88_s88100.edges --budget 20 --mode adaptive --order low --pivot optional-cost --layout input --seconds 600
For n>120 use pivot_mitm_ordering_wide. Experimental binary suffixes are _lookahead and _lookahead_wide.

## Results
The ordering600 directory contains the full raw screen/repeat/experimental logs and CSVs, block diagnostics, validation/audit text, generated summary report and heatmap. The revised ACM-format manuscript integrates the ordering and pivot study as Section 9, including 56 new sequential factorial runs. LaTeX source and regenerated tables are in paper/.

## Git history
    git clone CliqueMITM_Ordering_Repository.bundle CliqueMITM-git
    git -C CliqueMITM-git log --oneline --graph --all
Review before merging into the original remote repository.

The optional filtered-lookahead pilot was stopped after 10 of 24 planned runs; only completed records are included, and canceled/unstarted trials are not timeouts. Its timings must be compared only against matched repetitions from the same experimental executable. All 149 main screening and 59 primary repeat trials completed or reached the 600-second cap.

## Revised manuscript and factorial follow-up
All 56 factorial trials complete and match the earlier histograms. They vary support, pivot and layout jointly, on one assigned logical CPU, with the same 600-second wall deadline. The audit covers 274 records, 270 completions and 4 timeouts. The optional pilot is reported separately.

    python3 scripts/repeat_ordering.py --plan results/ordering600/factorial_plan.json --cap 600 --output ordering600/factorial.csv
    python3 scripts/analyze_ordering.py
    python3 paper/generate_ordering_tables.py
    cd paper && latexmk -pdf paper.tex

The ACM template is retained. A standard full TeX Live installation is recommended; the PDF was built with Tectonic and the ACM template with fonts available locally. Review changes in review/Code_Changes.md and review/Ordering_Engine_Changes.diff.
