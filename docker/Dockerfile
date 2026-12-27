# x86-64 Linux toolchain for Rattle (runs under Rosetta on Apple silicon).
FROM --platform=linux/amd64 ubuntu:noble-20261214
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential ca-certificates curl git python3 xz-utils procps time \
    && rm -rf /var/lib/apt/lists/*
ENV RUSTUP_HOME=/opt/rustup CARGO_HOME=/opt/cargo PATH=/opt/cargo/bin:$PATH
RUN curl -sSf https://sh.rustup.rs | sh -s -- -y --default-toolchain none --profile minimal
WORKDIR /work
