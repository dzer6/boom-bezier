# Style: how the code is written

Two things pull at each other here: the code should read like the maths it does, and every tidy-up must keep the last bit of the result,
since the tests compare bits.

## 1. The language

The sources are Rattle's Rust dialect (`#![dialect(Rust)]`), so good code here is good Rust. The model is Rattle's own
[ray tracer](https://github.com/anthropics/rattle/blob/3237c149/rattle/examples/ray_tracer/plain/src/vector.rt). Measured on commit 3237c149:

- Operators on a `Copy` struct are as fast as arrays and loops, or faster. `[T; N]::map`, `std::array::from_fn` and `flat_map` over
  arrays are not inlined: fine while the scene is built, not per ray.
- `a * b + c` is never fused behind your back; `mul_add` always is.
- `gen`, `ghost`, `requires` and `ensures` are reserved words. There is no `static mut`, `union`, `asm!`, `core::arch` or procedural macro.
- A type that owns heap data keeps `derive(..., Drop)`: a checked build fails without it.
- A call takes the first method that fits, the library's own first, without a warning. Be careful with names that std has too.
- Leave out `#[inline(never)]` on the hot path: it cost up to 9 % on ch12. (`Perlin::noise` has it for another reason: rosetta.md.)

## 2. Rules

**R1. One vector type, `V3`** (math/vec3.rt), for points, directions, normals and colours, with operators instead of x, y, z written out.
tests/source-maths.py finds the latter and lists the few allowed places.

```rust
Ray::new(origin, horizontal * s + vertical * t + lower_left - origin)
```

**R2. Records are structs**, never a `Vec<f64>` with offsets: `Ray`, `Hit`, `Camera`, `Aabb`.

**R3. Codes are enums, and a variant holds what only it needs:** `MatKind::Metal { fuzz }`, not a `kind` beside a `param` that means
something else for every kind. No value has a secret meaning (-1, NaN): that is what `Option` is for.

**R4. Compute, don't mutate.** Prefer an expression to a `let mut` that is patched later:

```rust
let tilted = n - strength * (g - g.dot(n) * n);
if tilted.length() != 0.0 { tilted.unit() } else { n }
```

**R5. Names say what a thing is:** `origin`, `normal`, `tint`, not `o`, `n2`, `tp`. Short names are fine for maths within a few lines:
`u`, `v`, `t`.

**R6. Tables over repeated code.** The shapes of a scene file with their keys are one table (`SHAPES`), and the errors list it.

**R7. Iterators to collect, parse and report; `for` loops in numeric kernels**, in the order that is computed. That is also the form that
is easiest to prove things about.

**R8. Comments say what and why.** They do not repeat the code or tell its history.

**R9. One implementation per feature** and no option to choose another. An alternative is measured, written down in engine-choices.md
and removed.

**R10. A form the tools rely on:** tools/rust-native.sh turns the sources into plain Rust with a few text replacements, among them exactly
`all.push(h.join());` in render/parallel.rt.

## 3. What changes the bits

Each of these looks harmless and was seen or measured:

1. **Grouping.** `a + (b + c)` is not `a + b + c`: 87,825 of 300,000 random cases differ. Keep the parentheses. `a.dot(b.cross(c))` groups
   otherwise than a determinant written out.
2. **Times the inverse, or divided.** `t * (1.0 / len)` is not `t / len`. So `V3::unit()` (times the inverse) and `V3::direction()`
   (divided) are two functions.
3. **Algebra.** `(p + n) - p` is not `n`.
4. **Signed zeros.** `-(x - y)` and `y - x` differ when x == y. Adding 0 turns -0 into +0.
5. **`libm::min` and `max`** keep a NaN; those of `f64` drop it.
6. **`f64::sin`, `powf` and the like** have other last bits on other machines. Use math/libm.rt. In it the order of the operations is its accuracy:
   change it only with tests/units/libm, which compares with exact values.
7. **The order of random numbers.** Every draw keeps its place in the stream; never move one into or out of a `&&` or `||`.

Safe: `a * b == b * a` and `a + b == b + a`, and `x - y == x + (-y)`.

After a change of pure arithmetic compare bits, not only pictures: a regrouped ray direction changed no pixel of any test. The outputs of
tests/units.sh can be compared with `diff`. If an -O3 build fails under Rosetta, run it with
`tests/saved.py --docker qemu` before you blame the code (rosetta.md).

## 4. Folders

Each folder has one principle and uses only those above it; tests/source-layers.py fails on anything else.

| folder | principle | uses |
|---|---|---|
| io | what crosses the edge of the program: files and their formats, numbers as text, errors in words | - |
| math | numbers, vectors, rays, boxes, random numbers; nothing knows of a patch or a scene | - |
| bezier | one ray against one patch: the surface, where the ray may cross it, the refined crossing | math |
| shapes | everything that makes a list of patches | io math bezier |
| shading | what light does at a point | io math |
| scene | from words to a scene | io math bezier shapes shading |
| render | from a scene to an image | io math bezier shading scene |
| app | the command line and its reports | io math bezier shading scene render |

The main types: `Patch` (bezier/patch.rt) is 4 x 4 points. A `Scene` (scene/world.rt) holds models, each a list of patches with bounds,
and objects that place them. `Packed` (render/packed.rt) adds the trees, `Bvh` (render/bvh.rt) is walked per ray, and a `Hit`
(render/trace.rt) goes to `Material::scatter` (shading/material.rt), which answers `Emitted`, `Absorbed` or `Scattered`.
