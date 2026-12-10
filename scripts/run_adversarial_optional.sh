#!/bin/bash
# Sequential reproducibility script. All runs have a 120s whole-process limit.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build results/adversarial_optional
python3 scripts/generate_adversarial_optional.py
python3 scripts/analyze_adversarial_path.py
g++ -std=c++20 -O3 -march=native src/pivot_mitm.cpp -o build/pivot_mitm
gcc -O2 scripts/measure_process.c -o build/measure_process
run() {
    local graph="$1" k="$2" order="$3"
    shift 3
    python3 scripts/benchmark_pivot_mitm.py --cap 120 --reps 1 --order "$order" --graphs "$graph" --configs "$@" --out "adversarial_optional/reproduction_${graph%.edges}_${order}_k${k}.csv"
}
i=adv_optional_independent_b20_r4.edges
c=adv_optional_clique_b20_r3.edges
d=adv_optional_distinct_pairs_b20_r4.edges
for k in 4 8 12 16 20 24; do run "$i" "$k" low transform:"$k" adaptive:"$k" direct:"$k"; done
for k in 4 8 12 16 20; do run "$c" "$k" low transform:"$k" adaptive:"$k" direct:"$k"; done
for k in 8 12 20; do run "$d" "$k" low transform:"$k" adaptive:"$k" direct:"$k"; done
run "$i" 20 clique3 transform:20 adaptive:20 direct:20
for graph in "$i" "$c" "$d"; do run "$graph" 0 low pure-root:0; done
