#!/bin/bash
# Accuracy gate: the renderer's nearest hits against exact ground truth (tests/truth: recursive de Casteljau
# subdivision to 1e-7 boxes + Newton polish, independent of the tracer), primary rays and one diffuse bounce per
# pixel, on every case of tests/truth/cases.txt. Red when any case has a missed, wrong (farther than the true
# nearest crossing by more than 1e-6 t + 1e-4 world units) or spurious (no crossing there) hit. "ambiguous" pixels
# (truth's own tangent cases) are reported; red when they are more than 1 in 1000 of a case's hits, since then truth has
# not judged the renderer (it did not for coordinates above 1e4 while its own tolerances were fixed ones).
# usage: [SRC=dir of *.rt] [OUT=dir] tests/accuracy.sh [CASE...]   (default OUT /tmp/boom-gate/accuracy)
set -uo pipefail
here=$(cd "$(dirname "$0")/.." && pwd); cd "$here"
out=${OUT:-/tmp/boom-gate/accuracy}; mkdir -p "$out"
SRC=${SRC:-$here/src} OUT=$out/bin tests/truth/build.sh || { echo "accuracy: truth build FAILED"; exit 2; }
"$out/bin/truth" --selftest > "$out/selftest.log" 2>&1 || { echo "accuracy: truth self-test FAILED"; tail -3 "$out/selftest.log"; exit 2; }
T=$out/bin/truth OUT=$out/runs tests/truth/run.sh "$@" | tee "$out/table.txt"
bad=$(awk '{for(i=1;i<NF;i++) if(($i=="miss"||$i=="wrong"||$i=="spurious") && $(i+1)!=0) n++} /^FAIL/{n++} END{print n+0}' "$out/table.txt")
unclear=$(awk '{ok=am=0; for(i=1;i<NF;i++) {if($i=="hit-ok") ok=$(i+1); if($i=="ambiguous") am=$(i+1)} if(am*1000>ok+am) n++} END{print n+0}' "$out/table.txt")
rows=$(grep -c "hit-ok" "$out/table.txt")
want=$(( 2 * $( [ $# -gt 0 ] && echo $# || grep -c . tests/truth/cases.txt) ))
if [ "$bad" -eq 0 ] && [ "$unclear" -eq 0 ] && [ "$rows" -eq "$want" ]; then echo "accuracy: PASS ($rows checks, 0 miss/wrong/spurious)"; exit 0; fi
echo "accuracy: FAIL ($bad bad counts, $unclear checks with too many ambiguous rays, $rows of $want checks ran)"; exit 1
