#!/bin/bash
# Builds boom-bezier with the real Rattle compiler from toolchain/ (copied off the AWS box by tools/aws-fetch.sh),
# locally in an amd64 container (Rosetta). No Bazel: the std crates are the prebuilt ones in toolchain/lib.
# usage: [ROOT=src/main.rt] tools/rattle-local.sh [OUT=out/boom-bezier] [EXTRA rattle build FLAGS, e.g. -O3]
# ROOT: crate root relative to the repo (a test program, e.g. tests/units/jpeg/main.rt; its `mod x;` finds x.rt beside it)
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
out=${1:-out/boom-bezier}; shift || true
[ -f "$here/toolchain/rattle" ] || { echo "no Rattle compiler in toolchain/ (README, \"Building with Rattle\"); tools/rust-native.sh builds with plain Rust" >&2; exit 1; }
[ -d "$here/toolchain/lib/library" ] || { mkdir -p "$here/toolchain/lib"; tar -xzf "$here/toolchain/library.tar.gz" -C "$here/toolchain/lib"; }
mkdir -p "$here/$(dirname "$out")"
root=${ROOT:-src/main.rt}
# toolchain/ may be a symlink (a git worktree sharing the main checkout's): mount its real folder
docker run --rm --platform linux/amd64 -v "$here:/b" -v "$(cd "$here/toolchain" && pwd -P):/b/toolchain:ro" -w /b boom-rattle:latest bash -c '
set -euo pipefail
out=$1; root=$2; shift 2
crates="core os access heap global alloc std"
start=$(date +%s)
/b/toolchain/rattle build --unproved "$@" --crate-name boom_bezier --output "/b/$out" \
    --library-crates ${crates// /,} \
    $(for c in $crates; do echo $c=/b/toolchain/lib/library/$c/$c.rti; done) \
    boom_bezier=/b/$root,core,std
echo "rattle build: $(( $(date +%s) - start )) s -> $out"
' _ "$out" "$root" "$@"
