#!/bin/bash
# CPU time (user + sys, all threads) of amd64 Linux binaries on one argument list, ROUNDS rounds, binaries
# interleaved, in the boom-rattle container. CPU time, unlike wall time, is little moved by other load on a shared
# machine (but check uptime). Prints one line per run and the image sha256 of each binary.
# usage: [ROUNDS=3] tools/bench.sh "ARGS" BIN...     e.g. tools/bench.sh "--scene-file scenes/gallery.scene.edn --width 800 --height 450" out/a out/b
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd); G=${GATE_DIR:-/tmp/boom-gate}/cpu-bench; mkdir -p "$G"; rm -f "$G"/img-*.png
args=$1; shift
for r in $(seq 1 "${ROUNDS:-3}"); do i=0; for b in "$@"; do i=$((i+1))
  d=$(cd "$(dirname "$b")" && pwd); n=$(basename "$b")
  t=$(docker run --rm --platform linux/amd64 -v "$here:/b" -v "$d:/bin2" -v "$G:/g" -w /b boom-rattle:latest bash -c \
      "TIMEFORMAT='%U %S'; { time /bin2/$n $args --output /g/img-$i.png > /g/out-$i.txt; } 2>&1") || { echo "$b failed: $t $(tail -1 "$G/out-$i.txt")" >&2; exit 1; }
  echo "round $r $b cpu=$(echo "$t" | awk '{printf "%.2f", $1 + $2}') s (user sys: $t)"
done; done
for i in $(seq 1 $#); do echo "image $i $(shasum -a 256 < "$G/img-$i.png" | cut -c1-16)"; done
