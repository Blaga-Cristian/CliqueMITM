#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
i=adv_optional_independent_b20_r4.edges
c=adv_optional_clique_b20_r3.edges
d=adv_optional_distinct_pairs_b20_r4.edges
run() {
  local graph="$1" k="$2" reps="$3"
  shift 3
  taskset -c 0 python -u scripts/benchmark_pivot_mitm.py --cap 120 --reps "$reps" --order low --graphs "$graph" --configs "$@" --out "adversarial_optional/recheck_${graph%.edges}_k${k}.csv"
}
# Recheck transform and hybrid isolated for all support budgets. Recheck
# direct on cheap cases; do not unnecessarily repeat the 120s timeouts.
for k in 4 8 12; do
    run "$i" "$k" 3 transform:"$k" adaptive:"$k"
done
for k in 16 20 24; do run "$i" "$k" 1 transform:"$k" adaptive:"$k"; done
for k in 4 8 12 16 20; do run "$c" "$k" 3 transform:"$k" adaptive:"$k"; done
for k in 8 12 20; do run "$d" "$k" 3 transform:"$k" adaptive:"$k"; done
for g in "$i" "$c" "$d"; do run "$g" 0 3 pure-root:0; done
