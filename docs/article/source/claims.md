# Where each claim comes from

EC = docs/engine-choices.md (section in quotes). "Measured" = run for this article on the published version, built as plain Rust on an Apple M5 with at most 2 threads. Ratios of different EC sections have different baselines and are not multiplied.

## Abstract, introduction, overview

| claim | source |
|---|---|
| teatime: 29 bodies, 11 spheres, 11,938 patches; the other scenes of Table 4 | measured: `--ray-stats` of each scene; bodies checked against patches per body |
| picture 1: 1600x900, 512 samples | the project's own picture of the scene |
| tile = 44 bytes, 11 numbers in f32 | bezier/tile.rt; EC "Flat cells as tiles" |
| 84 to 90 % of cells decided, 10 to 16 % undecided | measured: variants.sh `stats`, 240x135, 4 samples: undecided 10.5, 10.8, 10.0, 15.5 (gallery, 41,946 of 271,258; drawn as 15), 13.3 % |
| 33.7 million rays, 0 missed / wrong / spurious, 3 ambiguous | measured: accuracy.sh; 23,450,800 camera rays, and one bounced ray for each of the 10.24 million that hit (a pixel without one is counted as "empty") |
| earlier engine: three kinds of error | EC "Exact hits" |
| began as extension of a Clojure tutorial version; Java between | README of the cited repository; the unpublished history |

## Shapes (Section 4)

"Measured" here = figures/shapes.py: the renderer (variant `patches`) prints the patches it made, and formulas judge up to 81 x 81 points of each. The measure
can fail: the cylinder against a radius of 1.001 gives 1.0e-3, a B-spline net moved by 1e-3 gives 1.2e-3.

| claim | source |
|---|---|
| which patches each shape is made of; order of deformation, scale, turn, move; models centred and scaled to 1 | shapes/solids.rt, lathe.rt, freeform.rt, pose.rt; scene/geometry.rt |
| exact shapes | measured, largest deviation: box, dodecahedron, icosahedron, pyramid, 10-cornered star 7e-16; extrusion 9e-16; Coons patch against Coons's formula 1.8e-15; loft through its sections 0. (Tetrahedron, octahedron and cube share the code of the other two; not run) |
| B-spline to Bezier exact | measured: RIB mesh against the B-spline formula 4.4e-16. Catmull-Rom uses the same step with another matrix; read, not measured |
| quarter circle: 0 to 2.73e-4 of the radius outside, normal off by 0.072 degrees | measured on the cylinder; Figure 4e computed from the four control points |
| torus 4.66e-4 of R (1 and 0.4) | measured |
| rounded box: edges 2.73e-4, corners 4.92e-2 of the radius inside, normal off by 9.7 degrees | measured, sides 2, 1.4, 1, radius 0.25 |
| pipe of radius 0.2: straight 2.73e-4, on a quarter circle of radius 1 0.122 of its radius | measured |
| bend, twist, taper of box and teapot | measured, nearest true point; box 7.28, 1.49 % and exact, teapot 3.03, 1.90, 0.458 % of the longest side |
| 7.3, 1.9, 0.47, 0.12 % for 1, 2, 4, 8 patches; a third of the arc's height | measured (7.28, 1.87, 0.472, 0.118); a cubic whose inner points lie on a shallow arc reaches 2/3 of its height |

## Cells (Section 5)

| claim | source |
|---|---|
| tolerance 1e-3, sizes 0.4 to 2, depth 6, items two levels down, 16 bins, 4 boxes, opening the largest box | render/packed.rt, render/bvh.rt, bezier/; EC "One tree, four wide", "Turned copies" |
| teapot 29,132 cells (1400 / 26,980 / 752 at depth 4 / 5 / 6), 1243 cells on one patch, drawing 38 times coarser | geometry.py, which reproduces the program's counts (35,476 leaves, 47,282 parts of the check scene) |
| drawing of Figure 5a: tolerance 0.02 in model units, the real one 1e-3/1.9 = 5.26e-4, 38 times finer | figures/geometry.py, fig_structure.py |
| same bits for one box and four | EC "Four at a time"; `#[test]` in math/aabb.rt |
| copies of models from files share; built-in shapes and deformed or unevenly scaled objects have patches of their own | scene/geometry.rt `is_copy`; scene/file.rt |

## Tile and search (Section 6)

| claim | source |
|---|---|
| equations 3 to 7, factor 1.4, strict tests | bezier/tile.rt; geometry.py: 3000 random rays against all roots, 0 wrong |
| growing the cell saves 3 to 4 % of the instructions before tiles | EC "Flat cells as tiles" (+0.03 / +0.04) |
| equations 8 and 9, factor 64 (change of g across the sub-cell), end when the longer side is below 1e-7, 12,288, level by level | bezier/roots.rt |
| 16 to 256 work about equally | EC "Near hits" (0 to 3 lost) |
| about 450 to about 40 microseconds at a pole | EC "Near hits", table of halves and quarters |
| 3,853 against 215 sub-cells | measured: fig_hit.py `pole` |

## Newton (Section 7)

| claim | source |
|---|---|
| steps 1, 1/4, 1/16; border step; 32 steps; 1e-12; 1e-9 + 1e-14 coordinates; 1e-5 of the diagonal; first t = the ray's point nearest to S(u,v); an estimate outside the patch is moved into it | bezier/newton.rt |
| the two rays of Figure 12 | find_newton.py, newton-cases.json |
| teatime 2.6 rays, 6.1 cells, 3.9 refinements, 5.9 steps; ch12 2.5, 3.1, 1.7, 3.5 | measured, `stats` variant (2.65, 6.07, 3.89, 5.94; 2.45, 3.09, 1.71, 3.48) |
| powers of u and v, four at a time, 5 to 11 % fewer instructions | bezier/patch.rt `Powers`; EC "Flat cells as tiles", its row against the one above: 0.500/0.564 to 0.713/0.748 (one experiment, one baseline) |

## Rounding (Section 8)

| claim | source |
|---|---|
| 6 % of 1500 rays outside both patches | measured: fig_hit.py `seam`, 86 of 1500 |
| margins 1e-13, 1e-15, 1e-6; 865 of 24,000 rays, then none | bezier/roots.rt; EC "Near hits" |
| boxes widened: 1e-6 of the diagonal + 1e-12; in the scene tree also 1e-9 of the coordinates | math/aabb.rt `widened`; render/bvh.rt `rounded` |
| where the rounding part of the Krawczyk margin matters | derived from the margin in bezier/roots.rt: the part 1e-6 is of the width, the other is the error of g divided by the change of g over the sub-cell, which is small for thin or distant patches and small sub-cells |
| the scale in t_min: 0 for a sphere, 1 and centre 0 for patches in world coordinates | render/trace.rt `Start::leaving`; scene/file.rt |
| t_min formula; false and real hits in two groups; 0.6 million bounces, 11 scenes | render/trace.rt; EC "Near hits" |
| 0.1 against 28 of 255, another seed 2.3 | EC "Near hits" (rms table) |
| refined to the end below 1000 limits | EC "Near hits"; bezier/newton.rt |
| sphere formula; false hits from 1.7e-12 to 1.8e-7 | math of `Sphere::hit_from_it`; measured: fig_light.py `sphere` |

## Light (Section 9)

| claim | source |
|---|---|
| Owen-scrambled Sobol pairs, one per pair of dimensions; fixed pair per bounce | math/rng.rt |
| Figure 16: every 64-box division filled; error curves | measured: fig_light.py `numbers` (its own copy of the generator) |
| 1/16, chance 16 l, without the weight of the last direction | render/trace.rt `FAINT`; EC "Small lamps" |
| one target chosen in proportion to its estimated light; density = weighted sum over all | shading/lamps.rt `Aim` |
| aim formula, at most 1/2, 16 lamps, ball or box, not inside glass | shading/lamps.rt, render/trace.rt |
| tilt distribution GGX, fuzz = tangent of the median tilt; no masking; wrong side mirrored | shading/material.rt; the median follows from the distribution |
| sRGB against root up to 10 (9.5) of 255; 7.0 against 8.9 % | computed: fig_light.py `colour`; EC "Light and colour" |
| cube of the cosine | EC "Light and colour" |
| camera: random point of the lens and of the pixel, plane in focus; sky by height, 2 to 8 colours; 50 bounces | scene/camera.rt, math/rng.rt, shading/sky.rt, app/config.rt |
| metal blur, absorbed when turned inward | shading/material.rt `scatter_metal`; the same in the tutorial |
| the 16 strongest lamps | shading/lamps.rt |
| texture kinds, spaces, blending of four pixels; seven octaves, absolute value of the sum; marble | shading/texture.rt, perlin.rt, image.rt |
| bump formula, step 1e-3, turned back out, glass shows neither | shading/bump.rt, material.rt |
| Figure 1: bumps are `:hammered` (copper pot) and `:sugar`; the peel is geometry, 4704 patches | scenes/teatime.scene.edn; tools/gen/fruit.py ("the pores of the orange are dents in the surface itself"); first line of models/fruit/orange.bpt |
| Figure 19 | rendered by renders.py; (c) is a drawing |

## The program, in Rattle (Section 10)

R = the Rattle repository at 3237c1496bb7. "Used" and "not used" were decided by searching src/.

| claim | source |
|---|---|
| 10,000 lines, 55 files (10,005) | `wc -l` over src/ |
| what Rattle is; contracts in AnTT; proof down to the bytes; unproved builds guarantee nothing; Linux, x86-64 with AVX2; research preview; no audit | R README.md, R rattle/docs/GUIDE.md, THREAT_MODEL.md, THREAT_MODEL_DETAILS.md (GUIDE.md and REFERENCE.md below are Rattle's, too) |
| two forms; what needs a proof in plain Rattle | GUIDE.md "Starting without proofs", "Operators need proofs" |
| 199 errors without the dialect line | measured: the line deleted from a copy, `rattle build --unproved` |
| plain Rust builds the sources after text replacements | tools/rust-native.sh; docs/STYLE.md R10 |
| `Drop` on 16 types; 11 errors without | search for `derive(.*Drop`; the 11 errors: a proving build without them (17 types then), noted in the unpublished history. An unproved build accepts the sources without it |
| 24 enums; a forgotten case is an error | search; measured: a small program with one case removed is refused ("this `match` doesn't cover"), the whole one builds |
| panics cannot be caught; `join` returns the value | GUIDE.md "Panics abort", "Threads"; measured: a panic in a thread ends a small program with exit code 132 |
| `map` on arrays not inlined; never-inline mark up to 9 % on ch12; the emulator's fault | docs/STYLE.md section 1; docs/rosetta.md |
| two never-inline marks kept | shading/perlin.rt (emulator), math/libm.rt `within_a_turn` (rare path) |
| one piece of code for the nearest crossing in a patch and in the scene; no macros of our own | math/ray.rt `Nearest`, used in render/trace.rt; search for `macro_rules` |
| operators 48.6-56.6 ms against 54.5-62.8 ms | measured on an earlier, unpublished version (emulated) |
| threads: same picture | measured: 1 and 3 threads, same file; seed 2 differs (control) |
| SIMD 1.44 and 1.20 | EC "Four at a time" |
| no fusion on its own | docs/STYLE.md; a test with a control on an earlier, unpublished version |
| wrapping arithmetic in 6 files; 21 tests in 9 files; inlining marks on 8 functions; fused multiply-add only in math/libm.rt | search |
| 5.9 against 12.1 s | an earlier, unpublished version (1000x500, 64 samples, 32 threads). Repeated on today's version, emulated: about 2 times |
| contracts do nothing without proofs; memory safety needs none | tools/aws-prove.sh |
| plain Rust does not know contracts | they are Rattle syntax (GUIDE.md) |
| goals open in 100 of about 630 functions, 30 in the JPEG reader | EC "Proof" |
| unsafe code needs proofs; foreign code has no theorem | GUIDE.md "Other features", "What is missing" |
| enum instead of `dyn` | docs/STYLE.md R3; not measured |
| "not needed", "not tried" | no use in src/ and no record of a trial; said as such |
| SIMD in the search 0.84 to 0.90, a tie under Rattle | EC "Flat cells as tiles" |
| profile 0.970 / 0.975, always inline 0.985 / 0.990 | EC "Four at a time" |
| optimising all parts as one | rattle/docs/REFERENCE.md, `whole_program` |
| missing parts of Rust | GUIDE.md "What is missing" |
| sine, cosine, arc tangent: 4000 inputs, all nearest; 54,000 without the second pass | EC "Elementary functions" |
| Rattle and plain Rust give the same images | measured: ch12, 160x90, 10 samples, Rattle at both levels and rustc: same file |
| proof in about 20 s | EC "Proof" |
| planted access fails, proved executable as fast (ch12 1.000, teatime 1.001, everything 0.997 of the CPU time; 22, 122 and 40 MB as before), same image (all 292 saved results) | measured 27 Dec 2026, Xeon 8488C, one thread, medians of 7 alternating runs; EC "Proof" |
| proved version: the one described | tools/aws-prove.sh on 27 Dec 2026, on the sources with the tree id 172236beacc6 (`git rev-parse HEAD:src`) |
| the author's history (1999, 2003, C++, spheres, lockdown) and reasons for choosing Rattle | the author. Checked: the Clojure version dates from May 2020 and the Java version from October 2026 (their histories); Project Babylon (README of the Java version) |
| why Rattle was made | Rattle README: "when LLMs write most code"; models "assist with mechanizing the proofs" |

## Evaluation (Section 11)

| claim | source |
|---|---|
| Table 5 and the text around it | measured: accuracy.sh (42 checks: 21 lines of tests/truth/cases.txt, which has no teatime, two kinds of rays; 7 pictures: the five scenes, example, showcase) |
| tolerances of "equal" and "ambiguous" | tests/truth/truth.rs |
| checker 0 of 77,904; 44,003 with a planted error | measured: its self-test |
| 70 / 122 / 167; 2 / 122 / 167; nine times the CPU; 143,729 pixels; grey 188 | EC "Exact hits" |
| Table 6; sine below 1e-9 | EC "Near hits, tiny scenes and stretched patches" |
| lamps within 0.15 %, with and without aiming within 0.02 % | EC "Light and colour" |
| 292 cases, 73 pictures, bit for bit | tests/saved.py, cases counted by running its list; the comparison with Java: EC "Saved results" |
| Table 7 | measured: cost.sh, twice; per path 23,545 / 12,101 / 13,655 / 8,524 / 14,983 |
| Figure 24a; 1.44 times; 0.742 and 0.738; 16 against 50 MB | EC "One tree, four wide" |
| end at 1e-12 alone saves 5 to 10 % (0.900 to 0.952; teatime, ch12, catalogue, gallery); Figure 24b is tiles, this end and powers of u and v together | EC "Flat cells as tiles", first table |
| Figure 24b; 0.234 to 0.141 s; 0.54 to 0.66 s; 189 to 196 MB | EC "Flat cells as tiles", Xeon table |
| Figure 24c; 0.32 to 0.69; measured on example, not on teatime | EC "Random numbers"; scenes/example.scene.edn |
| robustness -1 to +1, +2 to +5, +1 to +2 % | EC "Near hits" (0.991-1.013; 1.017-1.046; 1.009-1.020) |
| aiming -9 to +16 %; 13.8 to 11.4; 3.2 to 1.6; 5.2 to 6.3; then 11.4 to 10.4, CPU time on the Xeon 1.08 | EC "Light and colour", "Small lamps" |
| Java 480 s, 1132 MB; 365 s, 125 MB; emulated 705 s, 376 MB | README "Speed" (two runs) |
| Table 8, trees, cells, light | EC, the "not kept" tables of the same names |
| 0.50 against 0.98 to 2.70 undecided cells | EC "Flat cells as tiles" (today's version measures 0.64) |
| tree walk a quarter of the time on ch12 | EC "One tree, four wide" |

Opinions, marked as such in the text: a triangle kernel is expected to be faster; which next steps are worthwhile.

## References

All records with a DOI were compared with Crossref (title, authors, pages, year). Exceptions: Walter et al. with the record behind the DOI at doi.org; the pages of Geimer and Abert
are those printed in the paper.

- **Read in the parts we cite:** Toth; Barth and Stürzlinger; Srijuntongsiri and Vavasis; Martin et al.; Efremov et al.; Geimer and Abert; Dammertz and Keller 2006;
  Tejima et al.; Binder and Keller; Burley; Laine and Karras; Walter et al.; Wald 2007; Vegdahl; Shirley et al.; the Rattle repository; the README of the Clojure repository.
- **Abstract only:** Nishita et al.; Veach and Guibas; Perlin; Peachey; Blinn; Barr; Cook et al.; Wang et al.; Coons.
- **Record only:** Goldapp; Catmull and Rom; Kajiya 1982 and 1986; Krawczyk; Moore; Owen; Sobol'; Arvo and Kirk; Goldsmith and Salmon; MacDonald and Booth; Wald et al. 2008; Dammertz et al. 2008;
  Abert et al.; Benthin et al.; Trowbridge and Reitz; Schlick; Crow; Wächter and Binder; Kay and Kajiya; Sederberg and Nishita; Sweeney and Bartels; Bittner et al.; Farin.
- **Catalogue page only:** IEC 61966-2-1. **Source file seen:** LLVM libc.
