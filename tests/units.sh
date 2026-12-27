#!/bin/bash
# Runs the #[test] functions in src/ (rustc, on this machine), then builds the test programs tests/units/*/main.rt with Rattle and runs
# them (amd64 container). numbers and libm compare with exact values (their gen.py); the output of the others must be
# expected.txt, or have the sha256 in expected.sha256. After a wanted change look at `diff` of the outputs before and after it, then store
# the new one. Outputs go to OUT (default /tmp/boom-gate/tests).
# usage: tests/units.sh [OUT]
here=$(cd "$(dirname "$0")/.." && pwd)
[ -f "$here/toolchain/rattle" ] || { echo "the programs in tests/units need the Rattle compiler in toolchain/ (README, \"Building with Rattle\")" >&2; exit 1; }
o=${1:-/tmp/boom-gate/tests}; mkdir -p "$o/data"; cd "$here" || exit 1
rm -rf "$o"/*.txt "$o/data/jc"
OUT=$o/native tools/rust-native.sh host > "$o/build-native.log" 2>&1
RUSTC_BOOTSTRAP=1 rustc --edition 2021 --test -A warnings "$o/native/src/main.rs" -o "$o/native/tests" && "$o/native/tests" > "$o/beside.txt" 2>&1
e=$?; grep -q '^running [1-9]' "$o/beside.txt" || echo "FAIL: no tests ran" >> "$o/beside.txt"; echo "exit $e" >> "$o/beside.txt"
for t in edn freeform numbers libm jpeg textures; do
  ROOT=tests/units/$t/main.rt tools/rattle-local.sh out/test-$t -O3 > "$o/build-$t.log" 2>&1 || { echo "BUILD FAIL $t (see $o/build-$t.log)"; exit 1; }
done
.venv/bin/python tests/units/libm/gen.py "$o/data/libm.bin" && .venv/bin/python tests/units/numbers/gen.py "$o/data/numbers.txt" || exit 1
# damaged JPEGs: what is still read of them, or the message
.venv/bin/python tests/units/jpeg/corpus.py . "$o/data/jc" || exit 1

# run NAME COMMAND: its output, which must be the stored one if there is one, and its exit code
run() {
  docker run --rm --platform linux/amd64 -v "$here:/b" -v "$o/data:/r" -w /b boom-rattle:latest sh -c "$2" > "$o/$1.txt" 2>&1; e=$?
  if [ -f "tests/units/$1/expected.txt" ]; then
    diff "tests/units/$1/expected.txt" "$o/$1.txt" > "$o/$1.diff" || echo "FAIL: not the expected output ($o/$1.diff)" >> "$o/$1.txt"
  elif [ -f "tests/units/$1/expected.sha256" ]; then
    [ "$(shasum -a 256 < "$o/$1.txt" | cut -c1-64)" = "$(cat "tests/units/$1/expected.sha256")" ] || echo "FAIL: not the expected output" >> "$o/$1.txt"
  fi
  echo "exit $e" >> "$o/$1.txt"
}
scenes=$(for f in scenes/everything.scene.edn tests/scenes/features/*.scene.edn tests/scenes/errors/e0*.scene.edn; do printf '%s=%s ' "$(basename "$f")" "$f"; done)
run edn "./out/test-edn $scenes"
run freeform ./out/test-freeform
run numbers "./out/test-numbers /r/numbers.txt"
run libm "./out/test-libm /r/libm.bin"
run jpeg 'cd models/textures && /b/out/test-jpeg earth.jpg tiles.jpg wood.jpg; cd /r/jc; /b/out/test-jpeg *.jpg; /b/out/test-jpeg tables/*.jpg'
run textures ./out/test-textures
bad=$(grep -l FAIL "$o"/*.txt; grep -L "^exit 0$" "$o"/*.txt)
[ -z "$bad" ] && echo "tests OK ($o)" || { echo "FAILED: $bad"; exit 1; }
