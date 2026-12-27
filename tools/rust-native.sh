#!/bin/bash
# Builds the renderer as plain Rust: with this machine's rustc, or with rustc in a Linux container of the given platform.
# The only rewrites are the four spots where Rattle's Rust dialect differs from Rust:
#   1. drop `#![dialect(Rust)]`
#   2. std::lang::rust::native::thread -> std::thread
#   3. ScopedJoinHandle::join() returns T in Rattle, Result<T> in Rust -> add .unwrap()
#   4. #[derive(..., Drop)] (Rattle's explicit drop glue) -> removed; Rust drops implicitly
# usage: [OUT=DIR] tools/rust-native.sh host|linux/arm64|linux/amd64   -> ${OUT:-/tmp/boom-native/<arch>}/boom-rustc
#   host: this machine's rustc (brew install rust, or rustup), no container
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
plat=${1:-host}; arch=${plat#linux/}
out=${OUT:-/tmp/boom-native/$arch}; mkdir -p "$out"; out=$(cd "$out" && pwd)
# (only what this script made is replaced)
[ ! -e "$out/src" ] || [ -f "$out/src/shapes/bpt.rs" ] || { echo "$out/src is not from this script: choose another OUT" >&2; exit 1; }
rm -rf "$out/src" "$out/boom-rustc"; mkdir "$out/src"
cp -R "$here/src/." "$out/src/"
find "$out/src" -name '*.rt' | while read -r f; do
  mv "$f" "${f%.rt}.rs"; f=${f%.rt}.rs
  sed -i.bak -e 's/^#!\[dialect(Rust)\]/#![feature(portable_simd)]/' -e 's/std::lang::rust::native::thread/std::thread/' \
      -e 's/all.push(h.join());/all.push(h.join().unwrap());/' \
      -e 's/#\[derive(Drop)\]//; s/, Drop)\]/)]/; s/(Drop, /(/' "$f"
done
find "$out/src" -name '*.bak' -delete
[ "$(grep -rl 'join().unwrap()' "$out/src" | wc -l)" -eq 1 ] || { echo "join rewrite missed" >&2; exit 1; }
! grep -rq 'std::lang\|dialect(' "$out/src" || { echo "dialect left over" >&2; exit 1; }
# std::simd is unstable in Rust: the sed above puts its feature line where the dialect line was
export RUSTC_BOOTSTRAP=1
cpu=native; [ "$arch" = amd64 ] && cpu=x86-64-v3   # AVX2, as Rattle requires
if [ "$plat" = host ]; then
  rustc --edition 2021 -C opt-level=3 -C target-cpu=native "$out/src/main.rs" -o "$out/boom-rustc" 2>&1 | { grep -E '^error' -A6 || true; } | head -60
  file "$out/boom-rustc"; exit 0
fi
docker run --rm --platform "$plat" -e RUSTC_BOOTSTRAP -v "$out:/o" rust:1.100.1 bash -c \
  "rustc --edition 2021 -C opt-level=3 -C target-cpu=$cpu /o/src/main.rs -o /o/boom-rustc 2>&1 | grep -E '^error' -A6 | head -60; uname -m; file /o/boom-rustc 2>/dev/null || ls -la /o/boom-rustc"
