# Engine choices: one implementation per feature

The renderer has one way to do each thing and no switches between ways. Each was chosen by measuring the alternatives:

- **Accuracy decides.** A variant stays in the running only if it is as accurate as the best one, within the noise between seeds.
- **Then speed and memory.** A difference inside the noise is a tie, and a tie goes to the simpler code.

This file keeps what was measured, also for what was not taken, so that nobody has to try it again. "Before" is the version before
the change of that section, so the numbers of different sections do not multiply exactly. Speed is CPU time (user + system, all
threads) or executed instructions, since other programs were running. The scenes are those of scenes/; look1 is
tests/scenes/features/look1.scene.edn.

| section | what it settles |
|---|---|
| Exact hits | how a ray finds the nearest crossing |
| Four at a time; One tree, four wide | the search trees |
| Turned copies share one model | memory for many copies |
| Flat cells as tiles | the cheap proof that decides most cells |
| Near hits, tiny scenes and stretched patches | rounding at every scale |
| Elementary functions | sine, arc tangent and powers |
| Random numbers | less grain for the same work |
| Light and colour; Skin of fruit | what light does |
| Proof | memory safety |

## Exact hits

Every crossing in every leaf that the boxes let through is found, and the nearest one wins:

1. The scene's tree and one tree per patch, split until each cell is nearly flat (`TAU` 1e-3), give the cells whose box the ray enters.
2. The flat tile of a cell proves for most rays that there is no crossing, or exactly one ("Flat cells as tiles"). The rest are searched:
   the ray is written as two planes and the patch is projected on them, which leaves two equations in u and v (Nishita
   et al. 1990). The control points show where there is no crossing; the Krawczyk test proves that there is exactly one (Toth 1985); a
   cell where neither holds is cut in two (bezier/roots.rt).
3. Newton refines each crossing to 1e-9 and the rounding of the coordinates (bezier/newton.rt).

**Ground truth.** tests/truth/truth.rs finds the crossings in another way and shares no code with the tracer: it halves every patch
down to boxes of 1e-7 and then polishes. A hit is *missed*, *wrong* (farther than the nearest crossing) or *spurious* (no crossing there). Its
self-test of 77,904 rays, to patches and spheres, has none wrong; with an error planted 44,003 are. A plausible guess is no truth: an earlier table
took the nearest hit of all variants for it, and those nearest hits turned out to lie up to 0.01 beside any surface.

**What this replaced.** The engine this one began as starts one Newton iteration per chosen leaf. Over 28 checks:

| engine | missed / wrong / spurious | CPU ch12 | everything | look1 |
|---|---|---|---|---|
| one Newton per chosen leaf | 70 / 122 / 167 | 1.00 | 1.00 | 1.00 |
| both engines side by side, the exact one deciding | 0 / 0 / 0 | 1.44 | 1.46 | 1.52 |
| **the exact search alone (kept)** | **0 / 0 / 0** | **1.20-1.22** | **0.91-1.01** | **0.76-0.87** |

Three things went wrong before: Newton reached another crossing than the nearest one, only some of the leaves were searched, and on a seam between two patches
rounding put the crossing outside both. The sections below then made the exact search 1.7 (everything) to 3 times (ch12) as fast.

Tried on the way and not kept:

| idea | result |
|---|---|
| accept crossings a little outside the patch | mends the seams only: 2 / 122 / 167 |
| Newton from the middle and the corners of every leaf | up to 9 times the CPU, and still wrong hits |
| spheres in place of boxes around the patches | drops surfaces when a ray starts inside the sphere: glass and contact shadows are wrong |
| no check of a crossing against the surface | 143,729 wrong pixels in a white furnace |
| trees of one depth everywhere | as accurate, 1.04 to 1.27 times the CPU |
| flatness 2e-3 or 5e-4 | 6.5 % faster but less precise; 2 % slower |
| rounding the scene's boxes to f32 | within 1 % of the time |
| `f64::min` with a signed-zero test in the box test | 3 to 13 % slower, the same pictures |

**White furnace.** A grey solid under a white sky must have the same grey (188) in every pixel and sample. Darker means a ray hit something that is
not there, brighter means a hole. The check needs no reference picture (tests/scenes/furnace).

Sources:

- Toth, *On ray tracing parametric surfaces*, SIGGRAPH 1985.
- Nishita, Sederberg, Kakimoto, *Ray tracing trimmed rational surface patches*, SIGGRAPH 1990.
- Martin et al., [*Practical ray tracing of trimmed NURBS surfaces*](https://www2.cs.utah.edu/gdc/publications/papers/raynurbs.pdf), 2000.
- Efremov, Havran, Seidel, [*Robust and numerically stable Bézier clipping*](https://dcgi.fel.cvut.cz/~havran/ARTICLES/efremov05sccgNURBS.pdf), 2005.
- Geimer, Abert, [*Interactive ray tracing of trimmed bicubic Bézier surfaces without triangulation*](https://naos-be.zcu.cz/server/api/core/bitstreams/6d945689-99d1-491c-a27a-52dd4d107257/content), 2005.
- Srijuntongsiri, Vavasis, [*A condition number analysis of a line-surface intersection algorithm*](https://doi.org/10.1137/060668043), 2008.
- Dammertz, Keller, [*Improving ray tracing precision by object space intersection computation*](https://www.uni-ulm.de/fileadmin/website_uni_ulm/iui.inst.100/institut/Papers/PrecisionRayTracing.pdf), 2006.

## Four at a time (kept)

`AabbX4::entry` (math/aabb.rt, AVX2 through `std::simd`) tests four boxes at once. Each lane
rounds like a single number, so the images are the same bits; the `#[test]` beside it compares four with one, on rays
along and in the faces too. Against one box at a time it made ch12 1.44 and everything 1.20 times as
fast, but it doubled the memory: every node of a binary tree held a record of four boxes, two of them always missing.
"One tree, four wide" below repairs that.

Tried on top and not kept (total CPU): `--profile` with the calls among hot functions 0.970 / 0.975 (a file of
hashed names that goes stale silently with every rename); `#[inline(always)]` on what that profile inlines 0.985 / 0.990.

## One tree, four wide (kept)

The scene's tree has four boxes in every node and one item behind each box; the spheres are items like the parts of
patches; a patch's quadtree is two arrays (its parts, and the boxes of each four quarters).

Measured on a Xeon 8488C (AWS m7i, Rattle -O3, 14 rounds in random order on pinned cores). CPU: per sample, from runs
with 2 and 34 samples, so that the set-up cancels, as a ratio to the binary tree with four boxes per record. Memory: peak resident MB, 8 threads. Every
variant gives the same images.

| variant (each on top of the one before, unless said) | CPU ch12 | everything | catalogue | gallery | MB ch12 | everything | catalogue | gallery |
|---|---|---|---|---|---|---|---|---|
| one box at a time | 1.442 | 1.200 | 1.294 | 1.214 | 36 | 65 | 94 | 19 |
| binary tree, spheres in a SIMD list | 1.000 | 1.000 | 1.000 | 1.000 | 71 | 135 | 147 | 74 |
| spheres in the binary tree | 0.950 | 0.992 | 1.006 | 1.051 | 71 | 135 | 147 | 74 |
| four boxes per node | 0.831 | 0.940 | 0.920 | 0.927 | 50 | 134 | 145 | 72 |
| compact quadtrees, one item per box | 0.738 | 0.880 | 0.846 | 0.867 | 50 | 65 | 93 | 19 |
| **items 2 quadtree levels down, not 3 (kept)** | **0.742** | **0.878** | **0.841** | **0.863** | **16** | **62** | **90** | **16** |
| items 1 level down | 0.753 | 0.896 | 0.867 | 0.887 | 12 | 63 | 90 | 15 |
| items are whole patches | 0.794 | 0.915 | 0.898 | 0.915 | 12 | 62 | 89 | 14 |

The rest of the memory of everything and catalogue is their texture images. Set-up on ch12: 134 ms before, 67 ms now.

Tried and not kept:

| idea | CPU | memory | why not |
|---|---|---|---|
| spheres in a SIMD list before the walk | 1.03 with 16 spheres, 1.05 with 65, 1.16 with 256, 1.78 with 1024, 4.47 with 4096 | same | slower, and more code |
| boxes in f32, rounded outward | 1.05-1.10 (total CPU) | -4 to -11 MB (items at level 3) | time decides; at level 2 little is left to save |
| items 4 levels down | 1.06-1.66 (total CPU) | 184 MB on ch12 | worse in both |
| the best split of three axes, not of the longest | 1.00, 1.05 on gallery (items at level 1) | same | no better trees, slower build |
| nearest quarter first inside a patch | 0.99-1.00 (total CPU) | same | no gain |
| the nearest child without the stack | 0.99 | same | 1 % for a second loop |
| the local ray's reciprocals from the world ray's | 1.00 | same | no gain |

Not tried: reinsertion after the build (Bittner et al. 2013). The walk through the scene's tree is about a quarter of
ch12's time, and a better split choice gave nothing.

## Turned copies share one model (kept)

Objects with the same `:model` and the same `:rotate` share its patches and their quadtrees; before, every turned object had
its own. Flatness (TAU) is judged at the size of the model's largest copy in the scene, as it always was for shapes; before,
a copy that was only moved and scaled was judged at radius 1.

Measured natively on a busy M-series Mac (path tracing, 320x180): instructions per sample, from runs with 1 and 5 samples,
as a ratio to before, and peak MB at 5 samples. Ratios within 1 % are noise.

| variant | teatime | ch12 | catalogue | gallery | everything |
|---|---|---|---|---|---|
| before | 1.000, 221 MB | 1.000, 28 | 1.000, 111 | 1.000, 36 | 1.000, 82 |
| **shared, flat at the size in the scene (kept)** | **0.999, 204** | **0.998, 31** | **1.006, 102** | **0.989, 13** | **0.998, 80** |
| shared, flat to 2.1e-3 at radius 1 | 1.006, 195 | 1.020, 26 | 1.033, 94 | 1.014, 9 | 1.015, 61 |
| shared, flat to 1e-3 at radius 1 | 0.995, 293 | 1.003, 29 | 1.008, 101 | 1.007, 13 | |

The same runs of the old version with other trees: items 0, 1 or 3 levels down 1.018 / 1.046 / 1.007 on teatime and 1.063 / 1.015 /
0.990 on ch12; TAU 3e-4 / 3e-3 / 1e-2 0.972 / 1.046 / 1.089 and 0.978 / 1.038 / 1.106, with 336 / 193 / 181 MB on teatime.

The size TAU is judged at is kept between 0.4 and 2. Without the limits a tiny copy got cells so coarse that it rendered slower,
and a huge one far more cells than it could use. Teapots at one scale, instructions per sample as a ratio to before:

| scale of the largest copy | 0.01 | 0.1 | 0.3 | 1 | 100 |
|---|---|---|---|---|---|
| no limits | 1.26 | | | 0.54 | 45 MB (before: 7) |
| **0.4 to 2 (kept)** | **0.58** | **0.59** | **0.58** | **0.54** | **0.50, 12 MB** |

The size is the radius of the copy, so patches that hold their size themselves (`:shape`, `:deform`, three scales) count too: a
teapot with three scales of 0.01 took 1.9 times the instructions of one with `:scale 0.01`, and at 100 it took 49 MB instead of 11.

The scenes above keep their speed and memory: on the Xeon below, 1.016 (teatime), 1.010 (everything) and 1.000 (the other three)
of the CPU per sample without these fixes, at the same peak MB.

## Flat cells as tiles (kept)

Every flat cell the ray reached was searched on the patch itself: 16 control points projected on two planes, both nets cut
to the cell, the hull and Krawczyk tests. Now the scene stores a `Tile` for each flat cell (bezier/tile.rt): the
parallelogram of its middle point and slopes, how far the surface lies from it, and how far the slopes differ. Both bounds
hold for every ray, so two cross products and one determinant decide most cells: no crossing, or exactly one and about
where. The rest, mostly grazed cells, go to the old search. The leaves are those of Barth and Stuerzlinger (1993), the
proof is Toth's (1985); bounding the slopes over a slightly larger cell also proves crossings on its border, which
Srijuntongsiri and Vavasis (2006) name as the weak spot of Toth's test.

Per path before (240x135, 4 samples), teatime / ch12: 5.45 / 2.80 cells searched, of which 1.67 / 1.06 hold no crossing,
3.07 / 1.24 were proven at the first test and 0.71 / 0.51 were split; 13.7 / 8.0 evaluations of the surface, a quarter of them
a last Newton step that gained nothing; 42 % / 48 % of the crossings found are the ray's own start.

Instructions per sample (native, 320x180, one thread, from runs of 1 and 5 samples), as a ratio to before:

| variant | teatime | ch12 | catalogue | gallery | verdict |
|---|---|---|---|---|---|
| Newton stops at a gap of 1e-12 | 0.900 | 0.914 | 0.929 | 0.952 | kept |
| the old search in SIMD | 0.842 | 0.842 | 0.852 | 0.902 | not needed any more: the rest is rare, and under Rattle it is a tie |
| tile, undecided cells split into tiles made on the spot | 0.907 | 0.969 | 0.958 | 1.064 | removed: making a tile is dear |
| tile first, the old search for the rest, Newton stops early | 0.547 | 0.595 | 0.639 | 0.758 | kept |
| + tiles in f32 | 0.564 | 0.583 | 0.628 | 0.748 | kept: 44 bytes less per cell |
| **+ the surface as powers of u and v (all together: kept)** | **0.500** | **0.527** | **0.581** | **0.713** | |
| the slopes bounded over the cell itself (not 1.4 times as wide) | +0.03 | +0.04 | +0.04 | +0.03 | removed |
| the tile in the middle of the surface's box | 0 | 0 | 0 | 0 | removed |
| skip the crossing at the ray's own start | -0.02 | -0.02 | -0.01 | -0.01 | not taken: 3-6 % of the CPU for a state in the tracer |
| tau 2e-3, 5e-4 | +0.03, -0.02 | +0.02, -0.01 | +0.02, -0.01 | +0.02, -0.01 | 1e-3 stays (2e-3 saves 1/4 of the set-up, 5e-4 adds half) |

Rattle -O3 under Rosetta (320x180, one thread, 2 and 18 samples, 4 rounds in random order, runs agree within 4 %; peak MB
with 8 threads):

| scene | CPU per sample | set-up, s | peak MB |
|---|---|---|---|
| teatime | 0.599 | 0.53 -> 0.66 | +21 |
| ch12 | 0.636 | 0.10 -> 0.12 | 0 |
| catalogue | 0.687 | 0.29 -> 0.37 | +15 |
| gallery | 0.754 | 0.11 -> 0.18 | +9 |
| everything | 0.747 | 0.21 -> 0.30 | +4 |

A crossing proven just outside a patch slipped through the old bound of 1e-6 on Newton's gap (32 spurious hits in 34 checks), so
the estimate is now clamped to the patch and the bound is 1e-9, plus 1e-14 of the coordinates' size: with 1e-9 alone a ring of
radius 1e7 lost 13,016 of its 21,782 hits to rounding. The tests of a tile are strict, so that a cell without slopes (0 / 0)
goes to the old search instead of being proven nowhere.

The old search threw away crossings on the border of thin patches: its margin was a part (1e-6) of the square it was at, and
after 20 splits that is less than the rounding. The margin now holds the rounding too (roots.rt). Rays aimed at random patches,
half of the points on a border, 240,000 in all; the aimed crossing is lost for:

| | almost along the surface (60,000) | other (180,000) |
|---|---|---|
| margin 1e-6 of the square | 1871 | 3129 |
| **+ the rounding (kept)** | **66** | **43** |
| + Newton's bound 1e-6 inside the patch, 1e-9 on its border | 57 | 33 |
| only Newton's bound 1e-6 everywhere | 1836, and spurious hits | 3019 |

CPU per sample is 0.997 to 1.004 of what it was, at the same memory. More Newton steps (16, 32) find no more. Most of what is
left lies at a pole or is a grazing touch.

On a real x86-64 server (Xeon Platinum 8488C, Rattle -O3, one thread per run, 9 rounds in random order; ratio to before with
its 95 % interval; peak MB with one thread):

| scene | CPU s per sample | ratio | set-up s | peak MB |
|---|---|---|---|---|
| teatime | 0.234 -> 0.141 | 0.603 (0.603-0.609) | 0.54 -> 0.66 | 189 -> 196 |
| ch12 | 0.141 -> 0.088 | 0.624 (0.617-0.631) | 0.08 -> 0.10 | 19 -> 20 |
| catalogue | 0.173 -> 0.121 | 0.699 (0.695-0.725) | 0.32 -> 0.38 | 90 -> 91 |
| gallery | 0.073 -> 0.056 | 0.767 (0.757-0.767) | 0.03 -> 0.06 | 9 -> 11 |
| everything | 0.141 -> 0.113 | 0.801 (0.801-0.809) | 0.21 -> 0.31 | 65 -> 71 |

Tried on top and not kept: quadratic tiles over larger cells. Instructions per sample as a ratio to the flat tiles, and peak MB
(native, one thread, 5 samples), teatime / ch12 / catalogue / gallery:

| tile | CPU | peak MB |
|---|---|---|
| **flat, 44 bytes (kept)** | **1.00 / 1.00 / 1.00 / 1.00** | **221 / 28 / 97 / 13** |
| 9 terms (biquadratic), 124 bytes, error 1e-3 | 1.83 / 2.29 / 1.93 / 1.60 | 172 / 13 / 91 / 6 |
| the same, best error for speed (3e-5) | 1.32 / 1.35 / 1.28 / 1.20 | 277 / 27 / 92 / 9 |
| 6 terms, best error for speed (1e-5) | 1.02 / 1.08 / 1.07 / 1.04 | 487 / 33 / 105 / 28 |
| flat, and a second-order start for Newton | 1.00 / 0.99 / 0.99 / 1.00 | 230 / 31 / 104 / 16 |

A quadratic cell is larger, so its surface turns more, "exactly one crossing" is proven less often, and the old search runs more:
on teatime 0.98 to 2.70 undecided cells per path, against 0.50 at that time. (A line can cross a biquadratic patch 8 times.)

## Near hits, tiny scenes and stretched patches (kept)

**Where a ray starts to look.** A ray that leaves a surface must not hit it again by rounding. It used to skip everything nearer
than t = 0.001, whatever the scene. That lost the shadows and the glass of a scene a thousandth as large, and cut holes in things
near a camera that looks at a far point, since t counts lengths of the ray's direction. The gate against ground truth used the
same limit, so it saw nothing. With no limit at all, the distance of the next hit on the same patch (about 0.6 million bounces on
11 scenes, sizes 1e-3 to 1e8, cameras up to 1e10 away):

| | false hits end at | real ones start at |
|---|---|---|
| on a copy, in its scale | 1e-9 | 1e-6 |
| on a sphere or from far away, in the coordinates | 1e-12 | 1e-5 |

So the limit is 1e-8 x scale + 1e-10 x coordinates, over the length of the direction; a camera ray has none. The same scene at
other sizes, rms against size 1 (another seed: 2.3):

| size | 1e-6 | 1e-4 | 1e-3 | 1e-2 | 1e3 to 1e9 |
|---|---|---|---|---|---|
| t = 0.001 | 28 | 32 | 5.5 | 1.5 | up to 0.14 |
| **relative (kept)** | **0.1** | **0.02** | **0.02** | **0.00** | **0.00** |

A crossing up to 1000 limits from the start is refined until its gap stops shrinking: a ray that leaves a surface almost along it
stays within Newton's usual 1e-12 of it for longer than the limit (1 false hit of 0.35 million rays before, 0 of 20 million now,
at no measurable cost; refining every crossing so far cost 4 to 11 % more instructions).

tests/behaviour.py renders one scene at six sizes, with near and far look-at points and focuses, and from far away.

**Coordinates in the search's rounding.** `roots::project` counted the distance of the patch from the ray's origin, but not that both
are rounded to their own coordinates. Of 24,000 rays aimed at a border two patches share, 865 slipped through at coordinates
of 1e6 and 1e9; with 1e-15 x coordinates added, none.

**Splits per leaf.** Grazing rays lost of 28,000, on patches stretched a thousandfold, and crossings to refine per ray:

| splits at most | 32 | 256 (before) | 4096 (kept) | 256, and none in a square smaller than the rounding |
|---|---|---|---|---|
| skewed 1 : 1000 | 30, 11 | 15, 32 | **2**, 148 | 11, 3 |
| 1e5 times as long as wide | 7, 10 | 3, 30 | **2**, 151 | 4, 3 |
| seen from 1e8 away | 0, 32 | 0, 145 | **0**, 297 | 25, 4 |

All of this together, CPU per sample on a Xeon 8488C against the version before (9 runs each, equal peak memory): teatime 0.992,
ch12 1.013, catalogue 0.991, gallery 1.000, everything 1.010.

**Halves instead of quarters, and shorter Newton steps.** Two things still lost crossings. Beside a pole (a side drawn together into
a point) g hardly changes along one parameter, and quarters spent all 4096 splits there, so that a crossing next to it was never
looked at. And where a surface turns back on itself Newton's first step led too far and was given up. Now a sub-cell is halved,
across its longer side unless g changes 64 times more along the other, down to a side of 1e-7 and 12,288 times at most (the
work of 4096 quarterings); and `refine` tries 1/4 and 1/16 of a step that brings it no nearer, 32 steps at most. Rays through two near points of
a patch, whose first crossing is lost (random: about 400,000 rays on six kinds of patch, without those within 1e-7 of the
tangent plane; fan: 56,000 lines beside a pole), and the time of a ray through a pole:

| | random | fan | ray through a pole |
|---|---|---|---|
| quarters (before) | 57 | 267 | about 450 us |
| halves, always across the longer side, 4096 at most | 7 | 706 | about 300 us |
| the same, 12,288 at most | | 210 | about 700 us |
| **halves, 64 times, 12,288 at most (kept)** | **1** | **0** | **about 40 us** |

The 64 is the middle of a wide range: 16 to 256 lose 0 to 3. Of 227,000 lines across a sheet folded over
itself 1 is lost; with 8 steps at most 54, with whole steps only over 1,000. Whole scenes take
0 to 0.9 % more instructions, since the test for a crossing already knows how fast g changes (measuring that again cost 2 to 4 %);
0 to 15 of 32,400 pixels differ. `verify`, which repeated Newton for a crossing not yet within 1e-5 of the
patch's diagonal, is now one more condition on convergence: it only ever matters on patches smaller than 1e-4, where a line may
miss by less than Newton's 1e-9.

CPU per sample on a Xeon 8488C against the version before (9 runs each), more than the instructions say: teatime 1.046, ch12 1.025,
catalogue 1.017, gallery 1.020, everything 1.019; peak memory equal to within 1 MB (196, 20, 91, 11, 70 MB).

**Level by level, along the border, and off a sphere.** Three causes of the last errors:

- The halving went depth first, so that a pole which the line just misses took all the splits, and the rest of the cell was given up.
  Now the largest sub-cells come first.
- A ray that almost touches the surface in a point of its border: Newton's step leaves the patch, and moving it back to the border
  leaves it beside the line. Now it solves again along the border (`step_along_border`).
- One of 20.8 million rays hit the sphere it left, 1.5e-7 away. Its start was right to 2e-15; the quadratic subtracts two squares of
  the radius (1e6 for the ground), which rounds by 1e-10. A ray that starts on a sphere meets it again at twice the way to the
  point nearest to the centre, or not at all (`Sphere::hit_from_it`): no tolerance.

Lost rays (random: 12 kinds of patch, 3 seeds not used to choose anything; border: almost along the surface through corners and
other points of the border; both without rays within 1e-7 of the tangent plane):

| | random | border |
|---|---|---|
| before | 35 | 526 of 353,000 |
| **after (kept)** | **0** | **0 of 353,000** |

Splits at most: with 2048 the random set loses no more than with 12,288, but a line through the point of a needle (a pole with
sides 1 degree apart) needs 4096 to 8192. So 12,288 stays. Whole scenes take 1.1 to 2.1 % more instructions than depth first; a new
list for every level, instead of two in turn, would cost 2 to 3 % more. What is still lost touches the surface with a sine
below 1e-9: there the rounding of the ray decides whether it hits.

CPU per sample on a Xeon 8488C against the version before (9 runs each): teatime 1.015, ch12 1.012, catalogue 1.009, gallery 1.020,
everything 1.010; peak memory equal (197, 20, 91, 11, 70 MB).

Of 23.7 million rays of seven scenes none is wrong. (One was, before and after: a ray that leaves a teapot at a sine of 4e-7, and
the checker was at fault. Its Newton stopped at a gap of 5e-15, 2e-8 behind the start; now it goes on while a step halves the gap.)

## Elementary functions (kept: after LLVM's libc)

src/math/libm.rt was a port of OpenJDK's functions. It is now sin_cos and atan2 after LLVM's libc
(Apache-2.0 WITH LLVM-exception); tan, acos and whole powers are made of them. 1443 -> 311 lines.

Error against exact values (mpmath): share of results that are not the nearest f64 (4000 inputs each), and time per call
(native, M-series Mac, best of 40).

| function | before | after | before ns | after ns |
|---|---|---|---|---|
| sin and cos of one angle | 8.9 % / 8.4 % | 0 / 0 | 13.1 | 5.7 |
| atan2 | 17 % | 0 | 14.0 | 8.6 |
| tan | 4.1 % | 31 % (at most 1.7 units) | 9.1 | 5.5 |
| acos | 7.8 % | 7.5 % (at most 1.1 units) | 6.7 | 7.7 |
| x^5, x^18 | 10 % | 51 %, 89 % (at most 11 units, 1e-15) | 20, 19 | 1, 1 |

Not taken: a 256-entry sine table (0.6 ns less, 191 more pairs of numbers); LLVM's 128-bit second pass (no result in 54000
differed from the nearest f64 without it); its reduction of angles above 2^40, where one unit of x is already 1/25000 of a turn
or more (x % 2 pi there).

Whole renders (480x270, 16 samples, one thread; before -> after): instructions in 1e9 ch12 49.1 -> 49.0, gallery 28.24 ->
28.24, catalogue 55.1 -> 54.7, everything 47.7 -> 47.7; peak memory the same within the noise of two equal runs (3 MB).
Pictures at 640x360x48: no pixel differs in ch12, gallery and everything, 0.18 % in catalogue (rms 0.025; another seed: 7.1).

## Random numbers (kept: Owen-scrambled Sobol pairs, faint paths end early)

A path takes its random numbers in pairs, and the same pair of all samples of a pixel is an Owen-scrambled Sobol sequence
(math/rng.rt, `PathNumbers`; Burley, JCGT 2020). A path that carries less than 1/16 of the light ends by a coin
(render/trace.rt, `FAINT`; what counts as its light: "Small lamps" below). Before, all numbers but the place in the pixel were independent, and points of the ball and the
disk were drawn until one lay inside.

Noise = rms distance on the screen (0 to 255) from the mean of 4096 samples of the old renderer. Work = noise^2 x
instructions, relative to the old renderer: what the same noise costs. 240 pixels wide, 64 samples, 2 seeds (native). CPU and
memory: Rattle -O3 on a Xeon 8488C (AWS m7i), 480 pixels wide, 32 samples, 8 threads, 3 alternating runs that agree within 1 %.

| scene | noise before | after | work for equal noise | CPU | MB before | after |
|---|---|---|---|---|---|---|
| ch12 | 2.97 | 2.23 | 0.50 | 0.880 | 19 | 20 |
| gallery | 5.12 | 3.19 | 0.32 | 0.828 | 19 | 19 |
| catalogue | 4.29 | 3.39 | 0.56 | 0.888 | 93 | 93 |
| everything | 3.53 | 3.09 | 0.69 | 0.909 | 66 | 66 |
| example | 2.89 | 2.19 | 0.62 | 1.125 | 7 | 7 |

No bias: the mean light of 1024 new samples equals the reference's within 0.01 % on all five scenes, and that of 40 blocks of
each picture within 0.14 of 255.

Tried and not kept (work for equal noise, mean of ch12, gallery, catalogue and everything):

| idea | work | why not |
|---|---|---|
| Sobol pairs alone (64 samples) | 0.59 of the old renderer | the base of the rows below (32 samples) |
| faint = 1/16 (kept) | 0.877 | |
| faint = 1/8, 1/12, 1/32 | 0.933, 0.882, 0.881 | not better |
| end by the light itself, from bounce 1 or 3 on (1.0) | above 1.0 | the noise grows more than the work falls |
| more samples for noisy pixels, after a first 1/4 or 1/2 | 0.99-1.01 | noisy pixels are also the expensive ones; and it adds a bias |
| rays aimed at the lamps, 15 %, 30 %, 50 % (everything, example) | 1.12, 1.48, 2.31 | the sky is the main light. Taken up later in another form: next section |
| one sequence over neighbouring pixels (blue noise) | 1.00 | no gain in noise |

## Light and colour (kept: sRGB, smooth photos, the cosine, Fresnel, rays aimed at lamps)

What the old pictures got wrong, and what is there now (shading/srgb.rt, image.rt, material.rt, lamps.rt):

| | before | now | how much it was |
|---|---|---|---|
| photo textures | bytes taken for light | sRGB decoded | the mean of wood.jpg, 93 42 24, came out as 153 103 77; now as 93 43 24 |
| the picture | square root of the light | sRGB | up to 10 of 255 |
| a photo seen close | squares of one pixel each | smooth (bilinear), mixed as light | |
| matte | light by the cube of the cosine | the cosine (Lambert) | a floor under a sky black at eye level: 0.90 of the light, truth 0.833 |
| glass | Schlick's formula | Fresnel's | index 1.5 at 60 degrees: 7.0 %, truth 8.9 % |
| lamps | hit by chance | up to half of the rays that leave matte are aimed | the grain of teatime's cup and saucer: 0.55 to 0.6 of what it was |

tests/behaviour.py checks each against a formula. A ball lamp, a flat one, a turned one and three at once send the light they
should within 0.15 %, and with and without aiming the mean light of teatime, everything and example at 4096 samples is the
same within 0.02 %.

Aiming: the part of the rays is lamps / (lamps + sky), by a guess of the light each sends to the point, at most 1/2; every ray is
weighed by its density under both ways together (Veach and Guibas 1995). A target is a ball, or the box along the axes of
its object. Tried and not kept: the ball around a flat window (as good as no aim), a number of its own for the choice (the
samples no longer share the square evenly), aiming from inside glass or clear skin (the light comes through the surface: more
grain on globe and fruit), at most 0.35 or 0.7 (the same within 2 %).

Noise = rms on the screen (sRGB, 0 to 255) of 32 samples against 1536 of the same renderer, 200 pixels wide, 2 seeds. CPU and
memory: Rattle -O3, one thread, on a Xeon 8488C (AWS m7i), 320x180, median of 9 runs in random order (95 % within 2 %).

| scene | noise before | now, no aim | now | CPU per sample | MB before | now |
|---|---|---|---|---|---|---|
| teatime | 13.78 | 12.82 | 11.43 | 1.164 | 197 | 102 |
| ch12 | 3.39 | 3.52 | 3.52 | 1.111 | 20 | 20 |
| catalogue | 5.18 | 6.30 | 6.30 | 0.912 | 91 | 37 |
| gallery | 5.49 | 5.61 | 5.61 | 1.060 | 11 | 11 |
| everything | 4.64 | 4.20 | 4.13 | 0.952 | 70 | 38 |
| example | 3.19 | 3.26 | 1.61 | | | |

Catalogue has more grain because its wood is as dark as the photo now, beside a white sky: with the photo's true colours alone it
rises from 5.44 to 6.70 (120 pixels wide), with the cosine or Fresnel alone it stays (5.38, 5.49). The cosine sends more rays
sideways, to other objects: that is the time on ch12, which has neither photos nor lamps. The memory went down
because texels are bytes, not f32.

### Small lamps

The coin that ends faint paths looks at the light a path carries *without* the weight of its last direction. A ray aimed at a small lamp has a
tiny weight, since a direction by chance would hardly ever have been that one; but the lamp is all the brighter for its size, or it would not matter. The coin
used to count that weight and ended most rays aimed at lamps of less than about 0.1 steradian (a ball seen 20 degrees wide).
The mean was right either way, the aiming in vain. The weight does count from the next bounce on.

The second fault it hid: for a ball lamp whose radius is less than about 1e-5 of its distance, rounding put some aimed directions just outside the cone
of the lamp. Their density was 0, their weight up to 2 instead of about 1e-12, and the pixel white. The cone is now 1e-15 wider (in the cosine).

A floor that should have the light 0.2 from a ball of radius 1 at the distance D (64x64 pixels, 64 samples): the mean, and the pixels that are off by
more than 0.05:

| D | 1e2 | 1e3 to 1e5 | 1e6 | 1e7 |
|---|---|---|---|---|
| before | 0.056, all | 0.000, all | 0.001, all | 0.124, all |
| the coin without the weight | 0.199, 0 | 0.202, 0 | 0.202, 4 | 0.298, 506 of 4096 |
| **and the wider cone (kept)** | **0.199, 0** | **0.202, 0** | **0.202, 0** | **0.199, 0** |

Noise (32 samples, seeds 1 and 2, against 4096 samples; 200x112), and CPU and memory (native, one thread, 16 samples, median of 7 alternating runs on a
busy M-series Mac: user time within some 5 %, instructions steadier):

| scene | noise before | now | user time | instructions | peak MB before | now |
|---|---|---|---|---|---|---|
| teatime | 11.40, 11.50 | 10.34, 10.40 | 1.06 | 1.045 | 149 | 149 |
| example | 1.59, 1.61 | 1.57, 1.58 | 1.00 | 1.023 | 10 | 12 |
| everything | 4.14, 4.07 | 4.12, 4.05 | 1.03 | 0.997 | 59 | 59 |
| ch12 (no lamps) | 3.50, 3.50 | the same | 1.02 | 0.998 | 29 | 29 |

On a Xeon 8488C the whole run (Rattle -O3, one thread, 480x270, 16 samples, medians of 7) takes 1.08 of the CPU time on teatime, 1.01 on everything
and 1.01 on ch12, with equal memory (122, 40, 22 MB).

So teatime costs 0.86 of the instructions, or 0.89 of the CPU time on the Xeon, for the same noise. The mean light at 4096 samples is the same within 0.04 %.

## Skin of fruit (kept: rough glass, dust on glass)

The plums of teatime looked like plastic: one colour under a skin as clear as a window. Glass now takes `:fuzz` (a normal of
tiny faces, GGX) and `:dust`, a texture whose light is the chance that light from outside meets a white grain and leaves as
from matte, towards the lamps too. The wax on a plum lies on its skin, so painting it on the flesh would have left the mirror above it.
The colours of peel and flesh and the wax are pictures drawn by tools/gen/fruit.py for the shapes of the fruit: a dark spot of
the peel is a dent of the surface.

tests/behaviour.py: dust of the light 0.21 on glass over black gives 0.21 + 0.79 Fresnel; rough glass, dusty or not, is
white in a white furnace. Cost on teatime: CPU per sample +3 to 4 %, 102 -> 121 MB (three more pictures); other scenes +-0 (Xeon 8488C,
9 runs).

## Saved results

tests/saved.py compares pictures and texts with approved ones. Until December 2026 the tests rendered every case with the Java program this one
began as, too, and compared bit by bit or proved each ray that differed. The first saved results are those that passed that comparison: 66
of the 73 pictures are the very ones, teatime differs by the skin of its fruit, which Java cannot draw, and six cases are new. So the
textures, model readers and messages, which no formula checks, are still tied to an independent program.

## Proof

tools/aws-prove.sh: Rattle proves the whole program (source and executable) free of undefined behaviour in about 20 s,
without any proof text of ours (last run: 27 December 2026, on the sources with the tree id 172236beacc6 of `git rev-parse HEAD:src`). A planted `get_unchecked` past the end fails the proof at that line. The proved -O3
executable gives the saved results (tests/saved.py, all 292) and costs the same: 1.000 of the CPU time on ch12, 1.001 on teatime and
0.997 on everything, 22, 122 and 40 MB either way (Xeon 8488C, one thread, medians of 7 runs). With `#![never_panics]` the automatic tactic leaves goals open
in 100 of about 630 functions (30 of them in io/jpeg.rt; the rest mostly indices, integer overflow and printing); each
needs a proof by hand, so that claim is not made.
