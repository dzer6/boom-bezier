#!/bin/bash
# Builds a Rattle compiler inside the container, as /work/rattle/rattle/build/rattle.
# Same steps as rattle/bootstrap.sh (commit pinned below), but it stops after stage 3:
# stage 3 is the dev build of the whole compiler; stages 4-5 only rebuild it at O3 and
# compare the two bytes for bytes, which we do not need to compile a program.
set -euo pipefail
COMMIT=3237c1496bb7566637d2bacf51c67d8c984d4e56

if [ ! -d /work/rattle/.git ]; then
  git clone https://github.com/anthropics/rattle /work/rattle
fi
cd /work/rattle
git -c advice.detachedHead=false checkout -q "$COMMIT"
(cd antt && rustup show active-toolchain >/dev/null 2>&1 || rustup toolchain install; rustup target add x86_64-unknown-linux-musl)

cd rattle
source bootstrap/steps.sh
mkdir -p build/stage{1..3}
export ANTT_CACHE_DIR=$PWD/build/stage1/antt-cache

stamp() { echo "[$(date -u +%H:%M:%S)] $*"; }
done_mark() { [ -e "build/.done-$1" ]; }
mark() { touch "build/.done-$1"; stamp "stage $1 done"; }

done_mark 0 || { stamp "Stage 0"; build_antt; generate_sources; bootstrap/mounts/generate.sh; mark 0; }
done_mark 1 || { stamp "Stage 1"; compile_with_antt build/stage1/bootstrap; mark 1; }
done_mark 2 || { stamp "Stage 2"; compile_with_prover build/stage1/bootstrap build/stage2; build_image
                 link build/stage1/bootstrap build/stage2 rattle --image $image; mark 2; }
done_mark 3 || { stamp "Stage 3"; optimize build/stage2/rattle build/stage3
                 link build/stage2/rattle build/stage3 rattle --image $image; mark 3; }
install build/stage3/rattle build/rattle
sha256sum build/rattle
stamp "compiler ready: build/rattle"
