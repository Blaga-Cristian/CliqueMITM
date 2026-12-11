#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
run() {
    local cpu="$1" graph="$2" k="$3" order="$4"
    shift 4
    local prefix="adversarial_optional/${graph%.edges}_${order}_k${k}"
    echo "CPU $cpu: $graph k=$k order=$order modes $*"
    taskset -c "$cpu" python -u scripts/benchmark_pivot_mitm.py --cap 120 --reps 1 --order "$order" --graphs "$graph" --configs "$@" --out "$prefix.csv" > "results/$prefix.log" 2>&1
}
I=adv_optional_independent_b20_r4.edges
C=adv_optional_clique_b20_r3.edges
run 0 "$I" 4 low transform:4 adaptive:4 direct:4 pure-root:0 &
run 1 "$I" 8 low transform:8 adaptive:8 direct:8 &
run 2 "$I" 12 low transform:12 adaptive:12 direct:12 &
run 3 "$I" 16 low transform:16 adaptive:16 direct:16 &
run 4 "$I" 20 low transform:20 adaptive:20 direct:20 &
run 5 "$I" 24 low transform:24 adaptive:24 direct:24 &
run 6 "$C" 12 low transform:12 adaptive:12 direct:12 pure-root:0 &
run 7 "$C" 20 low transform:20 adaptive:20 direct:20 &
run 8 "$I" 20 clique3 transform:20 adaptive:20 direct:20 &
wait
echo "All workers done"
