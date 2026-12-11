#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
run() {
    local cpu="$1" graph="$2" k="$3" order="$4"
    shift 4
    local prefix="long120/${graph%.edges}_k${k}"
    echo "CPU $cpu: $graph k=$k, modes $*"
    taskset -c "$cpu" python -u scripts/benchmark_pivot_mitm.py --cap 120 --reps 1 --order "$order" --graphs "$graph" --configs "$@" --out "$prefix.csv" > "results/$prefix.log" 2>&1
}
run 0 moon_69_shuffle_11.edges 20 clique3 transform:20 direct:20 adaptive:20 &
run 1 moon_75_shuffle_11.edges 25 clique3 direct:25 adaptive:25 transform:25 &
run 2 rand_85_093_9301.edges 20 clique3 transform:20 adaptive:20 direct:20 &
run 3 rand_85_093_9301.edges 25 clique3 adaptive:25 direct:25 transform:25 &
run 4 rand_80_70.edges 20 clique3 direct:20 transform:20 adaptive:20 &
run 5 ER100_p88_s88100.edges 20 clique3 adaptive:20 transform:20 direct:20 &
run 6 ER120_p80_s80120.edges 20 clique3 transform:20 direct:20 adaptive:20 &
wait
echo "All workers done"
