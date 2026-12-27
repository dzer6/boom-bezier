#!/bin/bash
# Builds boom-bezier with the real Rattle compiler on the AWS box (tools/aws-setup.sh), as rattle/README.md
# "Building without proofs" does: Bazel builds the std crates, then `rattle build --unproved` compiles src/main.rt.
# usage: tools/aws-build.sh HOST [EXTRA rattle build FLAGS...]   -> /work/boom/boom-bezier on HOST
set -euo pipefail
host=$1; shift
here=$(cd "$(dirname "$0")/.." && pwd)
key=~/.ssh/boom-bezier-aws
ssh -i $key "ubuntu@$host" 'rm -rf /work/boom && mkdir -p /work/boom'
scp -q -i $key -r "$here/src" "$here/models" "ubuntu@$host:/work/boom/"
ssh -i $key "ubuntu@$host" bash -s -- "$@" <<'EOF'
set -euo pipefail
cd /work/rattle/rattle
crates="core os access heap global alloc std"
bazel build --output_groups=code $(for c in $crates; do echo //library/$c; done) 2>&1 | tail -3
start=$(date +%s)
build/rattle build --unproved "$@" --crate-name boom_bezier --output /work/boom/boom-bezier \
    --library-crates ${crates// /,} \
    $(for c in $crates; do echo $c=bazel-bin/library/$c/$c.rti; done) \
    boom_bezier=/work/boom/src/main.rt,core,std
echo "rattle build: $(( $(date +%s) - start )) s"
ls -la /work/boom/boom-bezier
EOF
