#!/bin/bash
# Runs the ground-truth checker on every case of tests/truth/cases.txt, primary rays and one diffuse bounce per
# pixel (TRUTH_BOUNCE). usage: [T=truth binary] [OUT=dir] tests/truth/run.sh [NAME...]  -> OUT/NAME{,-bounce}/summary.txt
here=$(cd "$(dirname "$0")/../.." && pwd); cd "$here"
T=${T:-/tmp/boom-gate/truth-bin/truth}; O=${OUT:-/tmp/boom-gate/truth}; mkdir -p "$O"
names=${*:-$(cut -d'|' -f1 tests/truth/cases.txt)}
for n in $names; do a=$(grep "^$n|" tests/truth/cases.txt | cut -d'|' -f2-)
  for m in primary bounce; do
    if [ $m = bounce ]; then export TRUTH_BOUNCE=1; d=$O/$n-bounce; else unset TRUTH_BOUNCE; d=$O/$n; fi
    # shellcheck disable=SC2086
    TRUTH_DIAG=1 "$T" "$d" $a > "$d.log" 2>&1 || { echo "FAIL $n $m"; continue; }
    printf '%-10s %-7s %s | %s\n' "$n" "$m" "$(grep '^hit-ok' "$d/summary.txt")" "$(grep '^spurious port' "$d/summary.txt" | cut -d: -f2)"
  done
done
