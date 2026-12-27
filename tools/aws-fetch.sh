#!/bin/bash
# Copies the expensive results off the AWS build box BEFORE it is terminated:
#   toolchain/rattle            the bootstrapped compiler (build/rattle, ~2 h to make)
#   toolchain/library.tar.gz    the Bazel-built std crates it links against (bazel-bin/library, dereferenced)
#   toolchain/boom-bezier       the renderer, as tools/aws-build.sh built it last (pass it -O3)
# and checks each copy's sha256 against the box. usage: tools/aws-fetch.sh HOST
set -euo pipefail
host=$1
here=$(cd "$(dirname "$0")/.." && pwd)
key=~/.ssh/boom-bezier-aws
dst="$here/toolchain"
mkdir -p "$dst"
ssh -i $key "ubuntu@$host" 'cd /work/rattle/rattle && tar -czhf /work/library.tar.gz -C bazel-bin library \
  && cp build/rattle /work/rattle.bin && sha256sum /work/rattle.bin /work/library.tar.gz /work/boom/boom-bezier' > "$dst/remote.sha256"
scp -q -i $key "ubuntu@$host:/work/rattle.bin" "$dst/rattle"
scp -q -i $key "ubuntu@$host:/work/library.tar.gz" "$dst/library.tar.gz"
scp -q -i $key "ubuntu@$host:/work/boom/boom-bezier" "$dst/boom-bezier"
ok=1
while read -r sum path; do
  f="$dst/$(basename "$path")"; [ "$(basename "$path")" = rattle.bin ] && f="$dst/rattle"
  got=$(shasum -a 256 "$f" | cut -d' ' -f1)
  if [ "$got" = "$sum" ]; then echo "OK   $f"; else echo "BAD  $f ($got != $sum)"; ok=0; fi
done < "$dst/remote.sha256"
ls -la "$dst"
[ $ok = 1 ]
