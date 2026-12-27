#!/bin/bash
# Proves the renderer memory-safe on the AWS box: the build that also checks every proof (Bazel, rattle/README.md
# "Getting started"), then runs the #[test] functions in src/. The proof covers src/ and the executable; it needs no
# proof text, since the code is safe Rust. It does not say that nothing panics (docs/engine-choices.md, "Proof").
# The box needs /work/rattle/rattle/build/rattle: tools/aws-setup.sh makes it, or clone rattle at 3237c1496 and copy
# toolchain/rattle there. The first run also proves the standard library (about 3 minutes on 32 cores).
# usage: tools/aws-prove.sh HOST   -> /work/boom-proved on HOST, the proved -O3 executable
set -euo pipefail
host=$1
here=$(cd "$(dirname "$0")/.." && pwd)
key=~/.ssh/boom-bezier-aws
ssh -i $key "ubuntu@$host" 'rm -rf /work/rattle/rattle/boom && mkdir -p /work/rattle/rattle/boom'
scp -q -i $key -r "$here/src" "ubuntu@$host:/work/rattle/rattle/boom/"
ssh -i $key "ubuntu@$host" bash -s <<'EOF'
set -euo pipefail
[ ! -f ~/.cargo/env ] || . ~/.cargo/env
cd /work/rattle/rattle
cat > boom/BUILD.bazel <<'B'
load("//bazel:rules.bzl", "rattle_binary", "rattle_test")
rattle_binary(name = "boom", const_eval = True, o3 = True, deps = ["//library/std"])
rattle_test(name = "boom_test", size = "small", crate = ":boom")
B
bazel test --curses=no --show_progress_rate_limit=60 --test_output=all //boom:boom //boom:boom_test
install -m 755 bazel-bin/boom/boom /work/boom-proved
echo "proved: /work/boom-proved $(sha256sum < /work/boom-proved | cut -c1-16)"
EOF
