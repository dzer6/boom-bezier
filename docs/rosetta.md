# Rosetta 2 and -O3 builds

Rattle builds for x86-64 Linux. On Apple silicon those programs run under Rosetta 2, which translates some correct code wrongly: the same
file (same sha256) gives the right result under `qemu-x86_64` and a wrong one under Rosetta. Neither Rattle nor rustc is at fault.

It was seen three times, always in -O3 builds:

| code | Rosetta | qemu |
|---|---|---|
| a clamp in a loop that packed bounding spheres (since removed) | every sphere twice as large as its parent's | right |
| `Perlin::noise` with `for` loops, nested or one over the 8 corners | up to 2,689 of 64,983 values of tests/units/textures wrong | right |
| `Perlin::noise` with `while` loops, inlined into the bump gradient | 2,689 values wrong | right |

The x86 instruction behind it was not found: the disassembly of the first case is correct, and printing a value inside the loop
makes the fault go away.

So:

- `Perlin::noise` keeps its `while` loops and `#[inline(never)]`.
- When a check fails on an -O3 build, run it again with `tests/saved.py --docker qemu` (docker/qemu). If it passes there, the emulator is at fault.
- Render pictures that matter with the native build (tools/rust-native.sh) or on an x86-64 machine.
