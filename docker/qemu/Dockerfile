# arm64 image with qemu-user: runs the x86-64 Rattle binaries under QEMU instead of Rosetta, to tell a compiler
# bug from an emulator bug (docs/rosetta.md). docker build --platform linux/arm64 -t boom-qemu docker/qemu
FROM debian:bookworm-20261218-slim
RUN apt-get update && apt-get install -y --no-install-recommends qemu-user && rm -rf /var/lib/apt/lists/*
