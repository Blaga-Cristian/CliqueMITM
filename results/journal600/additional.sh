#!/bin/bash
set -u
cd "$(dirname "$0")/../.."
run(){
  local cpu="$1" tag="$2";shift 2
  taskset -c "$cpu" python -u scripts/benchmark_journal.py --cap 600 --reps 1 --out journal600/"$tag".csv "$@" > "results/journal600/$tag.log" 2>&1
}
run 0 C125_pure --graphs benchmark_C125.9.edges --configs pure:0 &
run 1 C125_adaptive --graphs benchmark_C125.9.edges --configs adaptive:20 &
run 2 official_hamming8 --graphs dimacs_hamming8-4.edges --configs official:0 &
run 3 official --graphs dimacs_hamming6-4.edges dimacs_johnson8-2-4.edges dimacs_johnson8-4-4.edges dimacs_johnson16-2-4.edges dimacs_MANN_a9.edges dimacs_hamming6-2.edges dimacs_brock200_2.edges dimacs_brock200_3.edges dimacs_brock200_4.edges dimacs_keller4.edges --configs official:0 &
run 4 enron --graphs enron_top_degree_120.edges enron_top_degree_256.edges enron_hub_ego_200.edges --configs pure:0 adaptive:12 direct:12 transform:12 &
wait
