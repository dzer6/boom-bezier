#!/bin/bash
# The ground-truth numbers of the paper (tests/truth): every case of tests/truth/cases.txt, primary and one-bounce rays, on 2 threads;
# then every ray of small path-traced renders of seven scenes. usage: accuracy.sh OUTDIR
set -uo pipefail
here=$(cd "$(dirname "$0")/../../../.." && pwd); cd "$here"; out=$1; mkdir -p "$out/runs"
OUT="$out/bin" tests/truth/build.sh; T="$out/bin/truth"
"$T" --selftest | tail -4; TRUTH_BREAK=1 "$T" --selftest | tail -4
while IFS='|' read -r n a; do for m in primary bounce; do
  [ $m = bounce ] && export TRUTH_BOUNCE=1 || unset TRUTH_BOUNCE
  "$T" "$out/runs/$n-$m" $a --threads 2 > "$out/runs/$n-$m.log" 2>&1 </dev/null
  echo "$n $m $(grep '^hit-ok' "$out/runs/$n-$m/summary.txt")"
done; done < tests/truth/cases.txt
unset TRUTH_BOUNCE
for s in teatime ch12 catalogue gallery everything showcase example; do
  echo "$s $(PROVE_QUIET=1 TRUTH_PROVE=1 "$T" --scene $s --render-mode pathtrace --width 320 --height 180 --samples 4 --threads 2 --output "$out/p.png" 2>&1 </dev/null | grep '^prove')"
done
