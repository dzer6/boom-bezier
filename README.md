# boom-bezier

A path tracer that draws curved surfaces (bicubic Bézier patches) directly, without turning them into triangles. It is written in
[Rattle](https://github.com/anthropics/rattle), a Rust-like language whose compiler can prove a program free of undefined behaviour, and
the same sources also build with plain Rust.

![tea at dusk](docs/teatime.jpg)

- **How it works, with pictures:** [the article](docs/article/article.md) ([PDF](bezier-path-tracing.pdf)).
- **How to write a scene:** [docs/scene-files.md](docs/scene-files.md).
- **Why it is built this way, with the measurements:** [docs/engine-choices.md](docs/engine-choices.md).

## Quick start

This needs only `rustc` (made with 1.100; the sources use `std::simd`, so another version may refuse them) on a Mac or on Linux:

```
tools/rust-native.sh host                            # -> /tmp/boom-native/host/boom-rustc, in about 20 s
/tmp/boom-native/host/boom-rustc --scene everything --render-mode pathtrace \
  --width 1600 --height 900 --samples 64 --output everything.png
```

![everything scene](docs/everything.jpg)

`--scene NAME` renders scenes/NAME.scene.edn, `--scene-file PATH` any other file, and `--help` lists every option.
The scenes: teatime, everything, showcase, gallery, catalogue, ch12, example, bpt (a model viewer).

## What is special about it

There is one engine, with no switches. Boxes and trees find the cells of the patches that a ray may meet. A flat tile with error bounds
proves for 84 to 90 % of these cells that there is no crossing or exactly one; a careful search handles the rest. Newton's method
refines every crossing, and it counts only if it lies on the surface. Each part was chosen by measurement, accuracy first, then speed.

Four independent checks stand behind it: every ray against a separate, exact calculation; light, glass and lamps against formulas; the
elementary functions against exact values; and every picture and message against approved ones, bit for bit. One limit is known: a
ray that touches a surface within rounding can be lost.

## Building with Rattle

Rattle is a research preview: not maintained, not audited, and without a compiler to download. It runs on x86-64 Linux; on Apple silicon
use Docker with Rosetta.

1. `docker build -t boom-rattle:latest docker/`
2. Put the compiler into `toolchain/` (git-ignored): `rattle` (commit 3237c149) and `library.tar.gz` (its standard library). To
   make them takes about two hours on a large AWS machine:
   - once per account: a key pair `boom-bezier` with its private key in ~/.ssh/boom-bezier-aws, and a security group
     `boom-bezier-ssh` that lets your address in on port 22;
   - copy tools/aws.env.example to tools/aws.env (git-ignored) and fill it in;
   - then tools/aws-launch.sh, aws-setup.sh, aws-build.sh and aws-fetch.sh. **This costs money.** Terminate the machine afterwards;
     it also stops itself after 12 hours.
3. Build and run:

```
tools/rattle-local.sh out/boom-bezier -O3
docker run --rm --platform linux/amd64 -v $PWD:/b -w /b boom-rattle:latest \
  ./out/boom-bezier --scene everything --render-mode pathtrace --width 1600 --height 900 --samples 64 --output out/everything.png
```

## Checks

Once: `python3 -m venv .venv && .venv/bin/pip install pillow numpy mpmath && . .venv/bin/activate`. BINARY is a build for this machine
(Quick start). All output goes to /tmp/boom-gate, never into the repository.

| script | what it checks | also needs |
|---|---|---|
| tests/saved.py BINARY | pictures, depth and normal files, texts and exit codes of about 290 cases (tests/cases.txt and every scene file) are the approved ones in tests/saved/, bit for bit; about 10 s | |
| tests/accuracy.sh | the nearest hits against exact ground truth (tests/truth/), for camera rays and bounced ones: distance, place on the patch and normal | |
| tests/behaviour.py BINARY | light, colours, glass, lamps, tiny and huge scenes: each against a formula, libjpeg or a scene that must look the same | `cjpeg`, `djpeg` |
| tests/source.sh | rules for the sources: no elementary functions of the machine, no vector maths by component, folders that use each other one way only | |
| tests/units.sh | the `#[test]`s in src/, and the programs in tests/units/: elementary functions and numbers against exact values, the shape builders, textures, EDN, and JPEG with 4427 damaged files | Rattle, Docker |
| tools/aws-prove.sh HOST | Rattle's proof that the program has no undefined behaviour (20 s; docs/engine-choices.md, "Proof") | AWS |
| tools/bench.sh ARGS BIN... | CPU time of several Rattle builds on the same picture | Docker |

To check a Rattle build on a Mac: `tests/saved.py --docker rosetta out/boom-bezier`. Rosetta 2 can compute wrong results that the same file
gets right under qemu (docs/rosetta.md): if a case fails, build docker/qemu/ as `boom-qemu` and try `--docker qemu`.

After a change that is meant to change pictures: run tests/saved.py, look at the panels it writes (saved, today, difference), then run it
with `--approve`. tests/accuracy.sh and tests/behaviour.py say whether they are right; saved pictures only say that something changed. To prove
every ray of the saved pictures as well:

```
tests/truth/build.sh && TRUTH_PROVE=1 tests/saved.py --pictures /tmp/boom-gate/truth-bin/truth
```

## Speed

The scene *everything*, 1600x900, 128 samples, 10 threads, on an Apple M5 (25 December 2026, mean of two alternating runs, other programs
running, so CPU time and not wall time):

| build | CPU time | peak memory |
|---|---|---|
| the unpublished Java program it began as (a less exact engine) | 480 s | 1132 MB |
| Rattle -O3 under Rosetta | 705 s | 376 MB |
| the same sources with rustc, native | 365 s | 125 MB |

The pictures of the Rattle and the rustc build are identical. The flat tiles, added later, took another 20 to 40 % off the CPU time; correct walls,
true colours and rays aimed at lamps changed it by -9 to about +30 %, depending on the scene (docs/engine-choices.md).

## Layout

| path | contents |
|---|---|
| src/main.rt | build, prepare, render, benchmark |
| src/io/ | what crosses the edge of the program: error, paths, text, numbers (as text and back), edn, jpeg, png |
| src/math/ | knows of no patch or scene: libm (sin_cos, atan2, ...: the same bits on every machine), vec3 (`V3`), ray, aabb, sphere, placement, rng (the evenly spread numbers of a path) |
| src/bezier/ | one ray against one patch: patch, tile (a flat cell in short), roots (every crossing isolated), newton (each refined and checked), counters |
| src/shapes/ | everything that makes a list of patches: solids, lathe, freeform, pose; model files bpt, obj, rib, groups |
| src/shading/ | what light does at a point: perlin, srgb (bytes and light), image, texture, bump, spec (TARGET=SPEC parsers), material, lamps (rays aimed at them), sky |
| src/scene/ | from words to a scene: world (`Scene`), camera, file with val, geometry and looks (`.scene.edn`), overrides |
| src/render/ | from a scene to an image: packed (patch trees), bvh, trace, parallel, and the modes pathtrace and surface |
| src/app/ | the command line: config, usage, and the reports aov and raystats |
| scenes/, models/ | every scene is a file; the teaset, fruit, a globe and the texture images |
| tests/, tools/, docker/ | the checks; build, timing and AWS scripts, and gen/, which writes the ch12 scene, the fruit and the globe; the Docker images |
| docs/ | the article and its source, scene-files, engine-choices, STYLE (rules for the code), rosetta (an emulator bug) |

The programs in tests/units/ reach the sources by symbolic links: on Windows, clone with `git -c core.symlinks=true`.

## Origin

The idea dates from 1999. The renderer was first an extension of [clojure2d-examples](https://github.com/dzer6/clojure2d-examples)'
"Ray Tracing in One Weekend" in Clojure, then a Java program, and now this one, with a new engine.

## Licence

- **Code:** Apache License 2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE). src/math/libm.rt follows LLVM's libc and has its own terms:
  [src/math/LICENSE-LLVM.txt](src/math/LICENSE-LLVM.txt).
- **Models and textures:** [models/LICENSES.md](models/LICENSES.md) and [models/textures/LICENSES.md](models/textures/LICENSES.md).
- **The article** (docs/article/ and bezier-path-tracing.pdf, text and figures): © 2026 Andrew Panfilov, all rights reserved. The programs
  that draw its figures are code.
