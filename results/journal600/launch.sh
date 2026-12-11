#!/bin/bash
set -u
cd "$(dirname "$0")/../.."
run(){
  local cpu="$1" tag="$2";shift 2
  taskset -c "$cpu" python -u scripts/benchmark_journal.py --cap 600 --reps 1 --out journal600/"$tag".csv "$@" > "results/journal600/$tag.log" 2>&1
}
# Begin potentially long comparisons immediately in separate lanes
run 0 brock1_pure --graphs dimacs_brock200_1.edges --configs pure:0 &
run 1 brock1_adaptive --graphs dimacs_brock200_1.edges --configs adaptive:16 &
run 2 hamming8_pure --graphs dimacs_hamming8-4.edges --configs pure:0 &
run 3 hamming8_adaptive --graphs dimacs_hamming8-4.edges --configs adaptive:16 &
run 4 moon81_pure --graphs moon_81_shuffle_62026.edges --configs pure:0 &
run 5 moon81_adaptive --graphs moon_81_shuffle_62026.edges --configs adaptive:24 &
# Remaining lanes batch less dense or smaller official benchmarks.
run 6 small_dimacs --graphs dimacs_hamming6-4.edges dimacs_johnson8-2-4.edges dimacs_johnson8-4-4.edges dimacs_johnson16-2-4.edges dimacs_MANN_a9.edges dimacs_hamming6-2.edges --configs pure:0 direct:12 transform:12 adaptive:12 &
run 7 brock234 --graphs dimacs_brock200_2.edges dimacs_brock200_3.edges dimacs_brock200_4.edges --configs pure:0 adaptive:16 &
run 8 c_fat_keller --graphs dimacs_c-fat200-1.edges dimacs_c-fat200-2.edges dimacs_c-fat200-5.edges dimacs_keller4.edges --configs pure:0 adaptive:16 &
wait
echo "600s suite completed"
