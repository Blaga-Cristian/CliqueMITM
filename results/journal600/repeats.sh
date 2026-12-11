#!/bin/bash
set -u
cd "$(dirname "$0")/../.."
run(){
  local cpu="$1" tag="$2";shift 2
  taskset -c "$cpu" python -u scripts/benchmark_journal.py --cap 600 --out journal600/"$tag".csv "$@" > "results/journal600/$tag.log" 2>&1
}
run 6 repeat_keller --graphs dimacs_keller4.edges --reps 3 --configs pure:0 adaptive:16 &
run 7 repeat_brock4 --graphs dimacs_brock200_4.edges --reps 3 --configs adaptive:16 pure:0 &
run 8 repeat_hamming8 --graphs dimacs_hamming8-4.edges --reps 3 --configs pure:0 adaptive:16 &
run 5 budget_keller --graphs dimacs_keller4.edges --reps 1 --configs adaptive:8 adaptive:12 adaptive:20 &
wait
echo "Repeated reference comparisons complete"
