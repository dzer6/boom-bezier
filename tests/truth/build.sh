#!/bin/bash
# Builds the ground-truth checker with rustc: the sources of src/ made plain Rust as tools/rust-native.sh does, with truth.rs added to
# main.rs and prove.rs to render/trace.rs.
#   truth OUTDIR ARGS...              checks the rays of one picture against the ground truth (tests/truth/truth.rs)
#   TRUTH_PROVE=1 truth ARGS...       renders with ARGS and checks every ray it traces (tests/truth/prove.rs)
# usage: [OUT=DIR] [SRC=DIR] tests/truth/build.sh   -> ${OUT:-/tmp/boom-gate/truth-bin}/truth
set -euo pipefail
here=$(cd "$(dirname "$0")/../.." && pwd); src=${SRC:-$here/src}
out=${OUT:-/tmp/boom-gate/truth-bin}; mkdir -p "$out"; out=$(cd "$out" && pwd)
# (only what this script made is replaced)
[ ! -e "$out/src" ] || [ -f "$out/src/shapes/bpt.rs" ] || { echo "$out/src is not from this script: choose another OUT" >&2; exit 1; }
rm -rf "$out/src" "$out/truth"; mkdir "$out/src"
cp -R "$src/." "$out/src/"
find "$out/src" -name '*.rt' | while read -r f; do
  mv "$f" "${f%.rt}.rs"; f=${f%.rt}.rs
  sed -i.bak -e 's/^#!\[dialect(Rust)\]/#![feature(portable_simd)]/' -e 's/std::lang::rust::native::thread/std::thread/' \
      -e 's/all.push(h.join());/all.push(h.join().unwrap());/' \
      -e 's/#\[derive(Drop)\]//; s/, Drop)\]/)]/; s/(Drop, /(/' "$f"
done
sed -i.bak -e "s/^fn main() /#[allow(dead_code)] fn port_main() /" "$out/src/main.rs"
sed -i.bak -e 's/^    pub fn hit(&mut self, ray: &Ray/    pub fn hit_port(\&mut self, ray: \&Ray/' "$out/src/render/trace.rs"
grep -q 'fn port_main() ' "$out/src/main.rs" && grep -q '^    pub fn hit_port(' "$out/src/render/trace.rs" || { echo "a name the checker needs is gone" >&2; exit 1; }
cat "$here/tests/truth/truth.rs" >> "$out/src/main.rs"
cat "$here/tests/truth/prove.rs" >> "$out/src/render/trace.rs"
find "$out/src" -name '*.bak' -exec rm {} +
RUSTC_BOOTSTRAP=1 rustc --edition 2021 -C opt-level=3 -C target-cpu=native -A warnings "$out/src/main.rs" -o "$out/truth" 2>&1 | { grep -E '^error' -A8 || true; } | head -80
[ -x "$out/truth" ] && echo "built $out/truth"
