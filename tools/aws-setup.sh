#!/bin/bash
# Prepares the AWS build box (tools/aws-launch.sh) and starts the Rattle bootstrap there, natively:
# the same packages and rustup as docker/Dockerfile, Bazelisk, and docker/bootstrap-stage3.sh with /work on the box.
# usage: tools/aws-setup.sh HOST     (log on the box: /work/bootstrap.log, ends with exit=N)
set -euo pipefail
host=$1
here=$(cd "$(dirname "$0")/.." && pwd)
ssh_=(ssh -i ~/.ssh/boom-bezier-aws -o StrictHostKeyChecking=accept-new -o ServerAliveInterval=30 "ubuntu@$host")
# the box needs a minute or two to boot; after ten the reason is shown
for _ in $(seq 60); do "${ssh_[@]}" true 2>/dev/null && break; sleep 5; done
"${ssh_[@]}" true
"${ssh_[@]}" 'sudo mkdir -p /work /scripts && sudo chown ubuntu: /work /scripts'
scp -i ~/.ssh/boom-bezier-aws "$here/docker/bootstrap-stage3.sh" "ubuntu@$host:/scripts/"
"${ssh_[@]}" bash -s <<'EOF'
set -euo pipefail
cloud-init status --wait >/dev/null || true
sudo DEBIAN_FRONTEND=noninteractive apt-get update -q
sudo DEBIAN_FRONTEND=noninteractive apt-get install -yq --no-install-recommends \
  build-essential ca-certificates curl git python3 xz-utils procps time
sudo curl -fsSL -o /usr/local/bin/bazel https://github.com/bazelbuild/bazelisk/releases/download/v1.25.0/bazelisk-linux-amd64
echo "fd8fdff418a1758887520fa42da7e6ae39aefc788cf5e7f7bb8db6934d279fc4  /usr/local/bin/bazel" | sha256sum -c -
sudo chmod +x /usr/local/bin/bazel
curl -sSf https://sh.rustup.rs | sh -s -- -y --default-toolchain none --profile minimal
chmod +x /scripts/bootstrap-stage3.sh
grep -o -w -m1 avx2 /proc/cpuinfo; nproc; free -g | sed -n 2p
nohup bash -c 'source ~/.cargo/env; /scripts/bootstrap-stage3.sh > /work/bootstrap.log 2>&1; echo exit=$? >> /work/bootstrap.log' >/dev/null 2>&1 &
echo started
EOF
