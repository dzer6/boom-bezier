# Path Tracing Bicubic Bézier Patches without Triangles: Proven Cells, a Numerical Search for the Rest

Andrew Panfilov, December 2026

*As a PDF: [bezier-path-tracing.pdf](../../bezier-path-tracing.pdf). This file is made from source/main.tex by source/build.sh.*

![Figure 1](illustrations/01-teatime.jpg)

**Figure 1:** A scene of 29 bodies, made of 11,938 different bicubic patches, and 11 spheres, path traced at $1600\,\times\,900$ pixels with 512 samples per pixel. No surface was turned into triangles: each ray is intersected with the patches themselves.

## Abstract

Curved models made of Bézier patches are usually cut into triangles before they are ray traced. We describe *boom-bezier*, a path tracer that intersects rays with bicubic patches directly and is built around one question: which crossing of the ray and the surface is the nearest? Every patch is divided in advance into nearly flat cells. Each cell carries a 44-byte *tile*: a parallelogram with two error bounds, with which two cross products and a determinant show that a ray has no crossing with the cell, or exactly one. This settles 84 to 90 % of the cells that rays reach in our five measured scenes. The others go to a slower search that projects the patch on two planes through the ray and halves the cell until the Krawczyk test isolates every crossing. The parts are known techniques; we report how they fit together, which details decided whether rays were lost (poles, folds, borders, starting points, the rounding of large coordinates), and what we measured and rejected. Against a separately written subdivision search, none of 33.7 million camera and bounce rays in 42 checks was missed, wrong or spurious, and 3 could not be decided. The program is written in Rattle, whose checker proved it free of undefined behaviour; its geometric results are tested, not formally proven.

## 1 Introduction

A bicubic Bézier patch describes a smooth piece of surface with sixteen points. Renderers commonly replace it by triangles, because a ray and a triangle meet in at most one point that a short formula gives. The price is a mesh whose fineness has to be chosen in advance, and whose facets show in outlines, reflections and refractions when the choice was too coarse. Intersecting the ray with the patch itself avoids the mesh, but asks for the roots of a polynomial system, and there may be several of them.

A path tracer makes this harder than a picture of first hits does. It follows light over many bounces, so most rays start *on* a surface, in any direction, often almost along it. One lost crossing in a glass teapot lets the light out of the glass; one false crossing beside the start of a ray turns a white wall grey. Our earlier engine, which started one Newton iteration in each chosen cell, made such errors (Section 11.2).

This paper describes the engine that replaced it, in the renderer *boom-bezier*. Its principle is to search *every* cell whose box a ray enters for *all* crossings, and to make that affordable by deciding most cells with a cheap test that errs only on the side of “undecided”.

**What is known and what is ours.** Almost every part has been published before; Section 2 names the sources of the search, and the later sections those of the other parts. We claim no new theory. What we contribute is

- a combination in which the parallelogram carries the bounds for an interval proof of its own, taken over a slightly larger cell so that a crossing on the border of the cell can be proven too (Section 6);

- the repairs that brought the number of lost rays in our tests to zero, each with the case that made it necessary (Sections 6.2–8);

- measurements of the whole and of the choices inside it, with the ideas that did not help (Section 11);

- an account of which features of the language Rattle the program uses, which it does not, and why (Section 10).

**Origin.** The core idea, to divide Bézier surfaces into small patches and to keep these in a spatial tree, is older than this program. The author began to work on casting rays at Bézier surfaces in 1999, as a high school student, and completed the original work in 2003, as a university student. It was written in C++ and used spheres as bounding volumes, to discard quickly the patches that a ray cannot meet. (Methods of this kind had been published before, see Section 2; the present renderer uses boxes, for a reason given in Table 8.)

In 2020, during the COVID-19 lockdown, the author ported the code to Clojure, as an extension of a well-known tutorial ray tracer \[33, 38\]. A port to Java followed in 2026, made with the AI tool Claude Code; it uses Project Babylon to compute on the GPU. When Rattle \[2\] was released, the Java version was ported to it, again with Claude Code, and served as reference. Extensive tests then exposed the lost and false crossings that this paper describes; repairing them, and making the program faster, led to the present engine. Section 10.2 says why Rattle was chosen.

## 2 Related Work

**Iteration and its starting points.** Ray tracing of parametric patches has been studied since at least Kajiya \[23\]. A large family of methods finds a starting point with a hierarchy of boxes and refines it with Newton’s method, for example Martin et al. \[29\] for trimmed NURBS and Geimer and Abert \[19\] for bicubic patches with SIMD instructions; other direct methods for free-form surfaces are described in \[1, 6, 41\]. Martin et al. \[29\] report a miss when an iteration leaves the parameter domain, a rule we had to change (Section 7). Barth and Stürzlinger \[5\] store in the leaves of a binary tree the parallelogram that approximates a part of the surface, and use its intersection with the ray as the starting point; parallelepipeds enclose the parts. Our tile is such a parallelogram, but it also decides *how many* crossings there are.

**Tests that isolate roots.** Toth \[44\] uses interval analysis to find a region from which Newton’s method is safe to start, and divides the domain where the test fails. The operator he uses is due to Krawczyk \[26\], and Moore \[30\] gives the existence test. Srijuntongsiri and Vavasis \[40\] analyse Newton-and-subdivision methods and point out that Toth’s test cannot detect a zero on the border of a sub-patch, which leads to excessive subdivision; they use a different criterion (Kantorovich’s). We keep the Krawczyk test and enlarge the cell in the tile.

**Bézier clipping.** Nishita et al. \[31\] write the ray as two planes and cut away parts of the domain that the convex hull shows to be empty, a method also applied to curves \[37\]. Efremov et al. \[17\] make it more robust, and Tejima et al. \[42\] make it free of cracks for subdivision surfaces. Binder and Keller \[7\] intersect such surfaces on a GPU by traversing the patches without a stack. Dammertz and Keller \[15\] refine a hierarchy of boxes until floating-point precision is reached. We borrow the two planes, but not the clipping.

**Trees, sampling and verified code.** The scene tree is a bounding volume hierarchy built with the surface area heuristic \[21, 28\] in bins \[49\], with four boxes per node as in multi-branching hierarchies \[16, 50\]. The sources for shapes, sampling and materials are cited where they are used (Sections 4 and 9). The Rattle repository contains a ray tracer that is verified from the physics down to floating point \[2\], for simpler shapes than ours; for our program only memory safety is proven (Section 10).

## 3 Overview

![Figure 2](illustrations/02-pipeline.png)

**Figure 2:** The way of a ray. Two trees find the cells it may meet (Section 5); the tile of a cell decides most of them, and a fallback search the rest (Section 6); Newton’s method refines each isolated crossing (Section 7); the nearest one is shaded, and the path goes on (Section 9).

![Figure 3](illustrations/03-patch.png)

**Figure 3:** (a) A bicubic patch with its $4\,\times\,4$ control points. The surface touches the corners and lies in the convex hull of the net. (b) The teapot \[14\] as the 32 patches the renderer reads.

**Patch and crossing.** A patch (Figure 3) is the surface

$$
\mathbf{S}(u,v)=\sum_{i=0}^{3}\sum_{j=0}^{3}B_i(u)\,B_j(v)\,\mathbf{P}_{ij},\qquad u,v\in[0,1],
\tag{1}
$$

with control points $\mathbf{P}_{ij}$ and the cubic Bernstein polynomials $B_i$. We use three classical properties \[18\]: a patch lies in the convex hull of its control points; any part of it is again a bicubic patch, whose points de Casteljau’s algorithm gives; and its derivatives $\mathbf{S}_u,\mathbf{S}_v$ are Bézier surfaces too, with differences of neighbouring control points as their net, so that they can be bounded in the same way. A ray $\mathbf{o}+t\,\mathbf{d}$ crosses the patch where

$$
\mathbf{S}(u,v)=\mathbf{o}+t\,\mathbf{d},\qquad t_{\min}<t .
\tag{2}
$$

**Objects.** A scene consists of spheres and of bodies, which are lists of patches. A body has a centre and one scale. Rays are carried into the space of the model without normalising $\mathbf{d}$, so $t$ means the same everywhere.

**Stages.** Section 4 makes the patches. Figure 2 shows the way of a ray and also the plan of the sections after that. Section 5 answers *where* a crossing may be, Section 6 *how many* there are in a cell, and Section 7 *exactly where* each is. Section 8 collects what floating-point rounding requires of these stages. Section 9 treats the path between the crossings, and Section 10 the program as such. The constants of the engine are collected in Appendix A. We leave out the edges of the program: the formats of scene and model files, the JPEG decoder and the PNG writer, the command line, a quick preview with one ray per pixel, and the output of depth, normals and counts.

## 4 How Shapes Become Patches

![Figure 4](illustrations/04-shapes.png)

**Figure 4:** Shapes made of patches; circles are control points. (a) A profile turned about an axis gives four patches for each of its curves. (b) A profile moved along a path; copies of the profile’s net (blue) stand at the control points of the path. (c) A rounded box: 6 flat faces, 12 edges, 8 corners. (d) To bend a box, its control points are moved to their true places. The surface then stays short of the true arcs (dashed). (e) How far a quarter circle made of one cubic lies outside the true one, relative to its radius.

Everything but a sphere is turned into bicubic patches when the scene is built. The search in the next sections then knows only one kind of surface, and takes the patches for the truth. So any error of the conversion shows in the picture. We measured it (Table 1): the renderer made the patches, and up to $81\,\times\,81$ points of each were compared with a formula.

**Exact shapes.** A quadrilateral is a bicubic patch whose control points are spread evenly. Boxes, the five Platonic solids, pyramids and flat polygons consist of such patches. Each face of a box is one patch. A face of the other solids, or a polygon, is cut into quadrilaterals around its centre; a polygon with inward corners is first cut into triangles. A curved profile that is pulled up gives one patch for each of its curves. A Coons patch \[13\] fills four curves that meet at their ends. A loft is a smooth skin that runs exactly through given curves, and between them as Catmull and Rom’s splines do \[11\]. Models read from files consist of patches already. They are changed only by exact steps: from B-spline or Catmull–Rom to Bézier control points, a turn, a move, and a scale that brings the farthest control point to a distance of 1.

**Circles.** No polynomial curve is an arc of a circle. The usual cubic for a quarter circle \[20\] has its inner control points at a distance of $\frac43(\sqrt2-1)$ radii from the ends, along the tangents. It lies up to 0.027 % of the radius outside the circle (Figure 4e), and its normal is off by up to $0.07^\circ$. All surfaces of revolution inherit this error, and a torus has it twice. Spheres stay spheres (Section 8.3). The eight corners of a rounded box are the weak spot: each is a Coons patch with one side drawn together into a point, lies up to 4.9 % of the radius inside the true corner, and its normal is off by up to $10^\circ$.

**Moved control points.** A profile that is swept along a path is placed at each control point of the path, in frames that turn as little as possible \[52\]. An object is bent, twisted or tapered \[4\] by moving its control points. Both are quick, but the surface between the points does not follow exactly. A bent patch misses its arc by about a third of the arc’s height, 7.3 % of the length for a box bent by $90^\circ$. The remedy is smaller patches: with the long sides cut into 2, 4 and 8 patches the error falls to 1.9, 0.47 and 0.12 %.

**Table 1:** Largest measured distance between the patches of a shape and the surface they stand for. “Exact” means within rounding, below $10^{-14}$. The pipe has a radius of 0.2 and runs straight or along a quarter of a circle of radius 1. Bent and twisted by $90^\circ$, tapered by 0.5: along the $x$ axis, relative to the longest side; the box has sides $1:0.2:0.3$.

| shape | patches | error |
| --- | --- | --- |
| box | 6 | exact |
| Platonic solids | 12 to 60 | exact |
| polygon, extrusion, Coons patch | 1 or more | exact |
| cylinder | 4 | 0.027 % of radius |
| torus, radii 1 and 0.4 | 16 | 0.047 % of ring radius |
| rounded box, edges | 12 | 0.027 % of radius |
| rounded box, corners | 8 | 4.9 % of radius |
| pipe, straight | 4 | 0.027 % of radius |
| pipe, quarter circle | 4 | 12 % of radius |
| box, bent / twisted | 6 | 7.3 % / 1.5 % |
| box, tapered | 6 | exact |
| teapot, bent / twisted | 32 | 3.0 % / 1.9 % |
| teapot, tapered | 32 | 0.46 % |

An object is first deformed, then scaled, turned and moved; these last three are exact.

## 5 Which Cells May the Ray Meet?

### 5.1 One adaptive quadtree per patch

![Figure 5](illustrations/05-quadtree.png)

**Figure 5:** Adaptive quadtrees. (a) The teapot with a tolerance of 0.02 in units of the model, so that the cells can be seen: large cells on the body, small ones where the surface bends. The real tolerance is 38 times finer: $10^{-3}/1.9$, as the teapot appears at a scale of 1.9. (b) One patch at the real tolerance, in its parameter domain; darker cells are deeper. (c) Number of flat cells by depth.

When the scene is loaded, every patch is divided into quarters, again and again, until each cell is nearly flat (Figure 5). A cell is flat when no control point of its sub-patch lies farther than $\tau_m$ from the bilinear patch through its four corners. The tolerance is $10^{-3}$ in world units at the size at which the largest copy of the model appears; for this purpose sizes (radii) below 0.4 or above 2 count as 0.4 or 2, because without these limits tiny copies got cells too coarse to be fast, and huge ones far more cells than they could use. The depth is limited to 6 by default. Since the bounds of a tile say how far its cell is from flat (Section 6.1), flatness is by design a matter of speed only: a coarse cell is more often undecided.

Each cell has a box around its control points. The boxes of four sibling cells are stored together and tested together. All quadtrees of a scene lie in two arrays, one of cells and one of groups of four boxes.

### 5.2 One scene tree with four boxes per node

![Figure 6](illustrations/06-tree4.png)

**Figure 6:** The scene tree, here built for a slice through one teapot. (a) The root has four boxes; numbers give the order in which the ray enters them. (b) One level down. (c) The slab tests of a node run in the four lanes of one SIMD register; the boxes that are hit go on a stack, the nearest on top.

Above the quadtrees stands one tree for the whole scene (Figure 6). A node holds up to four boxes, and each box holds another node or one item. An item is a sphere or a part of a patch *two quadtree levels down*, so a patch gives up to 16 items. Smaller items fit the surface better but cost memory; Section 11 shows the measurements behind the number two. The tree is built from the top with the surface area heuristic in 16 bins along the longest axis of the centroids; a node takes four children by dividing, three times, the part whose box has the largest surface.

The slab test \[25\] handles the four boxes of a node at once. Each lane rounds exactly like a single test, so the pictures do not depend on it. The ray visits near boxes first, and a box that it enters behind the nearest crossing found so far is dropped.

### 5.3 Copies share one model

![Figure 7](illustrations/07-copies.png)

**Figure 7:** Objects that differ only in place and scale share patches, quadtrees and tiles. A different turn needs a set of its own.

Objects with the same model, read from a file, and the same rotation share the patches and all that was computed for them (Figure 7); a copy adds only its centre, its scale and its items in the scene tree. A turned model gets patches of its own, since its axis-aligned boxes differ, and so does one that is deformed or scaled by different factors along the axes. Built-in shapes always have patches of their own.

## 6 How Many Crossings Are in a Cell?

### 6.1 The tile: a parallelogram that proves its answer

![Figure 8](illustrations/08-tile.png)

**Figure 8:** Tiles. (a) A large cell of the teapot, its parallelogram, and the same parallelogram moved by the bound $\varepsilon$ to both sides. (b) Three rays in the coordinates $(s,t)$ of the tile. Solid boxes show the bound $\varepsilon$, dotted ones $\beta$. The square’s box misses the cell: no crossing. The circle’s dotted box lies inside the grown cell: exactly one. The triangle fails both tests; its dotted box is so large that only two of its sides are in view. (c) Verdicts, measured on five scenes ($240\,\times\,135$ pixels, 4 samples).

Most cells that a ray reaches are easy: the surface there is almost a parallelogram, and the ray passes clearly through it or clearly beside it. A tile makes this precise. Let $(s,t)\in[-\frac12,\frac12]^2$ be coordinates in the cell. The tile stores the surface point $\mathbf{C}$ in the middle, two slopes $\mathbf{A}$ and $\mathbf{B}$ there, and two bounds (Figure 8a):

$$
\bigl|\mathbf{S}(s,t)-(\mathbf{C}+s\mathbf{A}+t\mathbf{B})\bigr| \quad \le \varepsilon\quad \text{in the cell},\tag{3}
$$

$$
\bigl|\delta_s(\mathbf{S}_s-\mathbf{A})+\delta_t(\mathbf{S}_t'-\mathbf{B})\bigr| \quad \le \beta \quad \text{in the grown cell}.\tag{4}
$$

In (4) the slopes $\mathbf{S}_s$ and $\mathbf{S}_t'$ may be taken at two different points, and $|\delta_s|,|\delta_t|\le0.7$. The *grown cell* $[-0.7,0.7]^2$ reaches a fifth of the cell’s width beyond it on each side. Both bounds come from control points: (3) from the distance between the net of the cell and the net of the parallelogram, (4) from the nets of the derivatives. They hold for every ray, so they are computed once. The eleven numbers are stored in single precision, and the bounds include the rounding.

For a ray, let

$$
\begin{aligned}
D&=\mathbf{A}\cdot(\mathbf{d}\times\mathbf{B}),\\
s'&=(\mathbf{o}-\mathbf{C})\cdot(\mathbf{d}\times\mathbf{B}),\quad t'=(\mathbf{o}-\mathbf{C})\cdot(\mathbf{A}\times\mathbf{d}).
\end{aligned}
\tag{5}
$$

The ray meets the plane of the parallelogram at $(s'/D,\;t'/D)$. We never divide by $D$ before the verdict, since it may be zero.

**No crossing.** If the ray meets the surface at $(s,t)$, it meets a copy of the parallelogram that is moved by at most $\varepsilon$ at the same $(s,t)$. The move changes $s'$ by at most $\varepsilon\,|\mathbf{d}\times\mathbf{B}|$. So there is no crossing in the cell if

$$
|s'|>\tfrac12|D|+\varepsilon\,|\mathbf{d}\times\mathbf{B}|\ \ \text{or}\ \ |t'|>\tfrac12|D|+\varepsilon\,|\mathbf{A}\times\mathbf{d}| .
\tag{6}
$$

**Exactly one.** Here we use the Krawczyk test, explained in Section 6.2.2, with the inverse of the parallelogram’s own Jacobian. It reduces to

$$
|s'|<0.7\,|D|-\beta\,|\mathbf{d}\times\mathbf{B}|\ \ \text{and}\ \ |t'|<0.7\,|D|-\beta\,|\mathbf{A}\times\mathbf{d}| .
\tag{7}
$$

Then the grown cell holds exactly one crossing, and $(s'/D,t'/D)$ is where Newton’s method starts. If neither test holds, the cell is *undecided*.

The grown cell matters for crossings near the border of a cell. Tested on the cell alone, such a crossing can never be proven, because the uncertainty reaches over the border whatever the accuracy; this is the weakness of Toth’s test named in Section 2. With the grown cell, two neighbours may both report the crossing. That is harmless, since only the nearest crossing counts and both refine to the same one. Growing the cell saves 3 to 4 % of the instructions that the renderer needed before it had tiles.

Both tests are strict, so a cell without slopes ($0<0$) or with values that are not finite is undecided instead of wrongly empty. In our five scenes 10 to 16 % of the cells are undecided (Figure 8c), most of them grazed by the ray.

### 6.2 The fallback search

An undecided cell is searched on the patch itself. The search returns a short list of estimates, one for each crossing. It uses three tools: two planes, the Krawczyk test, and halving.

#### 6.2.1 The ray as two planes

![Figure 9](illustrations/09-planes.png)

**Figure 9:** (a) The ray is the line where two planes meet. (b),(c) The patch as the two planes see it: the distances $(g_1,g_2)$ of its points from them. The ray is the origin. In (b) all control values of $g_1$ are positive, which proves that the ray misses; in (c) the test cannot tell.

Following Nishita et al. \[31\], we write the ray as the intersection of two planes through it, with unit normals $\mathbf{n}_1=\mathbf{d}\times\mathbf{e}$ (normalised) and $\mathbf{n}_2=\mathbf{d}\times\mathbf{n}_1/|\mathbf{d}|$, where $\mathbf{e}$ is the axis least aligned with the ray. The signed distances of a surface point from the planes,

$$
\mathbf{g}(u,v)=\begin{pmatrix}(\mathbf{S}(u,v)-\mathbf{o})\cdot\mathbf{n}_1\\(\mathbf{S}(u,v)-\mathbf{o})\cdot\mathbf{n}_2\end{pmatrix},
\tag{8}
$$

are bicubic Bernstein functions, whose control values are the projected control points. The three unknowns $u,v,t$ have become two, and a crossing is a zero of $\mathbf{g}$. If all 16 control values of $g_1$ or of $g_2$ have the same sign, there is none (Figure 9).

#### 6.2.2 The Krawczyk test

![Figure 10](illustrations/10-krawczyk.png)

**Figure 10:** The Krawczyk test on three cells of the teapot’s body. The rectangle $K$ contains every zero that lies in the cell $X$. Inside $X$ it proves exactly one, outside none.

One step of Newton’s method maps the middle $\mathbf{c}$ of a cell $X$ to $\mathbf{c}-Y\mathbf{g}(\mathbf{c})$, with $Y=J(\mathbf{c})^{-1}$ the inverse of the Jacobian of $\mathbf{g}$. The Krawczyk operator \[26, 30, 44\] does so for the whole cell:

$$
K(X)=\mathbf{c}-Y\mathbf{g}(\mathbf{c})+\bigl(I-Y\,J(X)\bigr)(X-\mathbf{c}),
\tag{9}
$$

where $J(X)$ is an interval matrix with all Jacobians in $X$. We take it from the smallest and largest control values of the derivatives. $K(X)$ is a rectangle with the Newton point in its middle, the larger the more the slopes vary (Figure 10). Every zero in $X$ also lies in $K(X)$, so if the two are disjoint, there is none. If $K(X)$ lies inside $X$, there is exactly one. The tile test (7) is the same statement with $\beta$ in place of the interval matrix.

#### 6.2.3 Halving, and where not to

![Figure 11](illustrations/11-pole.png)

**Figure 11:** (a) A narrow patch whose side $u=0$ is one point, and a line that passes it at a distance of $10^{-5}$. (b) Always halving the longer side takes 3,853 sub-cells, (c) our rule 215, for the same crossing (orange: the sub-cell that holds it; blue: proven empty by the Krawczyk test; grey: by the signs; logarithmic $u$ axis).

A cell that neither test settles is cut into halves, which are searched in turn. Three rules came from lost rays:

*Across the side that matters.* At a pole, one side of the patch is drawn together into a point, as at the top of a sphere made of patches. Beside it $\mathbf{g}$ hardly changes along one parameter, and cuts across that parameter tell nothing. We halve the longer side of a sub-cell, unless $\mathbf{g}$ changes more than 64 times as much across the other side (Figure 11). Values from 16 to 256 work about equally well. For rays through a pole this cut the time from about 450 to about 40 microseconds, compared with cutting into quarters.

*Largest first.* The sub-cells are searched level by level. When we went depth first, a pole that the ray just missed used up all the permitted cuts, and a crossing elsewhere in the same cell was never looked at.

*An end.* A ray that touches the surface along a curve could be cut forever. We stop at sub-cells whose longer side is below $10^{-7}$, or after 12,288 sub-cells in one cell; what is then still undecided becomes an estimate, and Newton’s method decides.

## 7 Where Exactly Is the Crossing?

![Figure 12](illustrations/12-newton.png)

**Figure 12:** Two rays that a plain Newton iteration loses. (a) The whole first step leads farther from the ray, a quarter of it nearer. (b) The whole step leads far outside the patch. A step along the border it crosses reaches the crossing’s neighbourhood at once.

Each estimate is refined on the original patch, not on the cell, by Newton’s method for the three unknowns of (2). An estimate from a grown cell may lie outside the patch; it is moved into the patch first, and the rule for acceptance below decides. The first $t$ is that of the ray’s point nearest to $\mathbf{S}(u,v)$. With the gap $\mathbf{r}=\mathbf{S}(u,v)-\mathbf{o}-t\,\mathbf{d}$, a step solves

$$
\bigl[\,\mathbf{S}_u\ \ \mathbf{S}_v\ \ {-\mathbf{d}}\,\bigr]\,(\Delta u,\Delta v,\Delta t)^{\mathsf T}=\mathbf{r}
\tag{10}
$$

and subtracts the solution. For this the patch is written once as a polynomial in powers of $u$ and $v$, whose value and slopes Horner’s rule gives, for four coefficients at a time; this saved 5 to 11 % of the instructions. The method converges quickly from most estimates. Two additions handle the others (Figure 12).

**Shorter steps.** A step is accepted only if it makes the gap smaller. Where a surface folds back over itself, a whole step can lead too far. Then we try a quarter and a sixteenth of it.

**A step along the border.** After every step $(u,v)$ is moved back into the patch. If the ray almost touches the surface at a point of its border, the step can lead far outside, and the point it is moved back to lies beside the ray. If no part of the step helps, we put the point on the border that was crossed and solve again for the one parameter along the border and $t$. To report a miss instead would lose real crossings.

**Acceptance.** The iteration ends when the gap is below $10^{-12}$, when nothing makes it smaller, or after 32 steps. The crossing counts only if each component of the gap is below $10^{-9}$, plus $10^{-14}$ times the size of the coordinates, and the gap is also below $10^{-5}$ times the diagonal of the patch. The second condition matters only for tiny patches. So a wrong estimate costs time but gives no false hit.

On *teatime*, the scene of Figure 1, a path of 2.6 rays on average reaches 6.1 flat cells and starts 3.9 refinements with 5.9 steps in total; on *ch12*, 2.5 rays reach 3.1 cells and start 1.7 refinements with 3.5 steps.

## 8 Living with Rounding

The arguments of the last three sections hold for real numbers. The program computes in double precision and does not round intervals outward. Instead, each test has a margin (what we know about the margins is said in Section 12). This section describes the three places where that needed care.

### 8.1 Seams and margins

![Figure 13](illustrations/13-seam.png)

**Figure 13:** The seam between two patches of the teapot. (b) 1,500 rays aimed at the common border: how far beyond the border of each patch a Newton iteration ends that may leave the patch, in units of $2^{-53}$. In the shaded quarter both patches would report a miss.

A ray through the common border of two patches meets both at a parameter of exactly 0 or 1. Rounding moves the result by a few units in the last place, and in 6 % of the cases of Figure 13 it lands outside *both* patches. If both then report a miss, the ray slips through the surface. The iteration of Section 7 closes the seam, since it never leaves the patch: both patches find a crossing on the border.

The search before it must not drop such a ray either. Every box is widened by a millionth of its diagonal and a small constant, the boxes of the scene tree also by $10^{-9}$ of their coordinates. The sign test on the control values allows for an error of

$$
10^{-13}(1+\text{distance})+10^{-15}\cdot\text{coordinates},
\tag{11}
$$

where the first term grows with the distance of the patch from the ray’s origin. The second was missing at first: of 24,000 rays aimed at a common border at coordinates of $10^{6}$ and $10^{9}$, 865 slipped through without it and none with it. The Krawczyk test calls a cell empty only if $K$ misses it by more than $10^{-6}$ of its width plus the error (11) carried through $Y$. The second part matters where the patch is thin, or far away for its size: there the rounding can exceed a millionth of the width of a small sub-cell.

### 8.2 Where a new ray starts to look

![Figure 14](illustrations/14-start.png)

**Figure 14:** (a) Without a lower limit on $t$, crossings of a ray with the patch it leaves fall into two groups, false ones that are due to rounding, and real ones. Lengths are relative to the scale of the copy or to the coordinates (about 0.6 million bounces on 11 scenes). Black: our limits. (b) A scene of size $10^{-4}$ with a fixed limit: everything nearer than the limit is skipped, so the glass ball is wrong and shadows near the objects are missing. (c) The same with the relative limit.

A ray that leaves a surface must not hit it again because of rounding. The usual remedy is a small $t_{\min}$, and its choice depends on the scene, as Dammertz and Keller \[15\] note; Wächter and Binder \[48\] describe an offset of the origin instead. We used $t_{\min}=0.001$ at first. It spoiled small scenes (Figure 14b), and even in ordinary ones it cut holes into things near a camera that looks at a far point, because $t$ counts lengths of $\mathbf{d}$.

Measured without any limit, false and real crossings are separated by a gap of several orders of magnitude, if distances are compared with the right lengths (Figure 14a). The limit is placed in that gap:

$$
t_{\min}=\frac{10^{-8}\,\sigma+10^{-10}\sqrt{|\mathbf{o}|^2+|\mathbf{m}|^2+|\mathbf{p}|^2}}{|\mathbf{d}|},
\tag{12}
$$

where $\sigma$ is the scale of the copy (0 for a sphere; 1, with $\mathbf{m}=0$, for an object whose patches are stored in world coordinates), $\mathbf{m}$ its centre, $\mathbf{p}$ the point the ray leaves, and $\mathbf{o}$ the origin of the ray that arrived there. Camera rays have no limit. The same scene at sizes from $10^{-6}$ to $10^{9}$ then differs from its picture at size 1 by at most 0.1 of 255 (root mean square), against 28 at size $10^{-6}$ with the fixed limit; another random seed gives 2.3.

A ray that leaves *almost along* the surface stays within Newton’s $10^{-12}$ of it for longer than this limit. Crossings nearer than $1000\,t_{\min}$ are therefore refined until the gap stops shrinking.

### 8.3 Leaving a sphere

![Figure 15](illustrations/15-sphere.png)

**Figure 15:** (a) A ray that starts on a sphere leaves it at twice the way to the point nearest to the centre. (b) The largest $t$ at which the quadratic formula sees the starting point itself as a hit, by radius, in our experiment.

Spheres are intersected with the usual quadratic formula, which subtracts the square of the radius from the square of a distance. For the large spheres that serve as ground this error is large enough to turn the starting point into a hit (Figure 15b). But if a ray is known to start on the sphere with centre $\mathbf{m}$, no quadratic is needed. The other crossing is at

$$
t=2\,\frac{(\mathbf{m}-\mathbf{o})\cdot\mathbf{d}}{\mathbf{d}\cdot\mathbf{d}}
\tag{13}
$$

if this is positive, and otherwise there is none. No tolerance is involved.

## 9 From Crossings to Light

The renderer solves the rendering equation \[24\] by following paths from the camera. At each crossing the material absorbs the ray or sends one ray on. A path ends in the sky, on a glowing object, by absorption, or after a set number of bounces (50 unless the user says otherwise).

### 9.1 Camera and sky

A camera ray starts at a random point of a round lens and passes through a random point of the pixel, which lies in the plane that is in focus. Things nearer or farther are blurred, as with a real lens \[12\]; a lens of size zero makes everything sharp. A ray that hits nothing sees the sky. Its colour depends only on the height of the direction and runs linearly between two to eight given colours.

### 9.2 Random numbers that share the work

![Figure 16](illustrations/16-numbers.png)

**Figure 16:** (a) Independent pairs leave gaps (grey) and clusters (orange) in a grid of 64 cells. (b) The renderer’s pairs fill every cell exactly once, and do so for every division into 64 equal boxes of the form $2^{-k}\,\times\,2^{k-6}$. (c) Root-mean-square error of the mean of a smooth function (200 runs). (d) Faint paths: the chance to go on, and the light the path then carries.

A path uses random numbers in pairs: for the place in the pixel, the lens, the direction of each bounce. All samples of a pixel take the same pair from an Owen-scrambled \[32\] Sobol sequence \[39\], so they divide the square evenly among themselves (Figure 16). We follow the hash-based method of Burley \[10\], which builds on the hash of Laine and Karras \[27\], with the constants of Vegdahl \[47\]. Each pixel and each pair has its own scramble and its own order of the samples. Each bounce begins at a fixed pair, whatever the earlier bounces used, so that like is compared with like. Nothing is stored; every number is computed from the seed, the pixel, the sample and the pair.

### 9.3 Ending faint paths

A path that carries little light costs as much as a bright one. When the largest colour channel $\ell$ of the light it carries falls below $1/16$, the path goes on with probability $16\,\ell$ and then carries $1/16$ (Figure 16d). This is Russian roulette \[3\]: the mean is unchanged.

### 9.4 Aiming at lamps

![Figure 17](illustrations/17-lamps.png)

**Figure 17:** (a) From a matte point, a direction is drawn from the cosine lobe or towards a lamp, which is a ball or a box. (b),(c) The same detail with 16 samples per pixel, without and with aiming.

A small lamp is rarely hit by a random direction, and the few hits show as bright grain. Therefore a part $\alpha$ of the rays that leave a matte point is aimed at the lamps (Figure 17). Every direction $\omega$, however it was chosen, is weighted by its density under both strategies together,

$$
w(\omega)=\frac{p_{\mathrm m}(\omega)}{(1-\alpha)\,p_{\mathrm m}(\omega)+\alpha\,p_{\mathrm a}(\omega)},
\tag{14}
$$

which is multiple importance sampling \[46\]. No separate shadow ray is traced. The weight of the last direction is left out when a coin decides about a faint path (Section 9.3). For a ray aimed at a small lamp it is tiny, but the lamp is all the brighter; counting it would end nearly all of those rays, and the aiming would be in vain. The part is $\alpha=\min\bigl(\frac12,\,L/(L+\pi\bar s)\bigr)$, with $L$ an estimate of the light that the lamps send to the point and $\bar s$ the mean light of the sky, so a scene under a bright sky wastes few rays.

A target is a ball, sampled uniformly over its cone of directions, or the box around a glowing object along the object’s axes, sampled uniformly over its surface. If the object fills its box badly, rays are wasted. A line meets a box in two points, where it enters and where it leaves; $p_{\mathrm a}$ counts both. Of several targets one is chosen by chance, with odds in proportion to the light that it is estimated to send to the point; $p_{\mathrm a}$ is the sum of the densities of all targets, each weighted by its odds. The 16 strongest lamps are targets, others are hit by chance. A ray inside glass is not aimed, because the glass would bend it away from its target on the way out.

### 9.5 Matte, metal and glass

![Figure 18](illustrations/18-glass.png)

**Figure 18:** Rough and dusty glass. (a) Each ray meets a randomly tilted face with normal $\mathbf{m}$. (b) How the tilts are distributed: half of the faces tilt less than the angle whose tangent is the parameter *fuzz* (dots). (c) Dust scatters a part $q$ of the light before it reaches the glass. Below: four glass balls; the dust follows a checker pattern with $q=0.1$ and $1$ (256 samples).

A matte surface follows Lambert’s cosine law. Metal mirrors; for a blur, a random point of a small ball is added to the mirrored direction, and a ray that this turns into the metal is absorbed \[38\]. Clear glass mirrors or refracts by chance, with the odds given by Fresnel’s equations. Two additions were made for the skin of fruit (Figure 18):

*Rough glass* mirrors and refracts at the normal of a randomly tilted tiny face. The tilts follow the distribution of Trowbridge and Reitz \[45\], known as GGX from Walter et al. \[51\]. Our model is simpler than theirs: faces do not shadow or mask one another, and a ray that a face would send to the wrong side of the surface is mirrored back. No light is lost, but the reflection is not exactly theirs.

*Dust* is a texture that gives the probability $q$ that light from outside meets a white grain. Then it leaves as from a matte surface, also towards the lamps; otherwise it meets the glass. The bloom on the plums of Figure 1 is made this way.

### 9.6 Patterns and bumps

![Figure 19](illustrations/19-texture.png)

**Figure 19:** One teapot, six looks. (a),(b) A bump tilts the normals; the outline stays as smooth as it was. (c) The height is a function of space; only its slope is used. (d) A checker of cubes, cut by the surface. (e) A checker in the parameters of each patch. (f) Marble. (g) A picture, wound round by angle and height. The table wears a photograph laid flat, in tiles.

A texture gives the colour at a crossing (Figure 19). *Solid* patterns are functions of the point in space \[34, 35\], so the object looks carved from them: a checker of cubes, and marble, a sine wave along one axis that is shifted by turbulence, the absolute value of a sum of seven octaves of Perlin’s gradient noise. The point is taken in the world or in the object’s own space, where it is not yet scaled, turned and moved; in the second case the pattern goes along with the object. Another checker follows the parameters $(u,v)$ of each patch. *Pictures* are wound round the object, by longitude and latitude on a sphere and by angle and height on anything else, laid flat in tiles, or projected on a given plane. The colour is blended from the four nearest pixels.

A *bump* \[9\] makes a surface look rough without moving it. A height $h$, which is turbulence or the brightness of a picture, tilts the normal against its slope along the surface,

$$
\mathbf{n}'\ \sim\ \mathbf{n}-k\,\bigl(\nabla h-(\nabla h\cdot\mathbf{n})\,\mathbf{n}\bigr),
\tag{15}
$$

where $k$ is the strength and $\nabla h$ comes from differences over $\pm10^{-3}$. Only the light on the surface changes, not its outline. A ray that the tilted normal would send into the surface is mirrored back out. Glass shows neither textures nor bumps.

In Figure 1 the hammer marks of the copper pot and the grain of the sugar are bumps. The pores of the oranges are not: they are dents in the 4,704 patches of each orange, and only the colour comes from a picture.

### 9.7 Colour

![Figure 20](illustrations/20-colour.png)

**Figure 20:** Three corrections; solid lines show what the renderer does now, dashed ones what it did before. (a) The byte for a given light. (b) The light a matte surface scatters by direction. (c) The mirrored part at glass of index 1.5.

The computation is in linear light. Pictures are decoded from sRGB \[22\] before their pixels are blended, and the final picture is encoded in sRGB. The tutorial that the renderer began with uses shortcuts that show when compared with formulas (Figure 20): a square root in place of sRGB (up to 10 of 255 off), and Schlick’s approximation \[36\] (7.0 % instead of 8.9 % for index 1.5 at $60^\circ$). An early version of the program also scattered matte light by the cube of the cosine.

## 10 The Program, in Rattle

The renderer has 10,000 lines in 55 source files and uses no library but the one that comes with the language.

**Table 2:** Features of Rattle that the renderer uses. Counts are from the sources; “not measured” is said where we have no number.

| feature | where | why, and what it does |
| --- | --- | --- |
| *Rules of the language* |  |  |
| Rust dialect | all files | Overflow and bad indices need no proof, and the ordinary Rust compiler can build the sources after a few text replacements. Without the dialect line the build stops with 199 errors. |
| ownership and lending | everywhere; `Arc` for textures used by several materials | All threads read one scene without copies or locks. Not measured. |
| explicit `Drop` | 16 types, most in file readers, that own text or lists | A value of a Rattle type may not simply be forgotten unless its type says so. Without the mark, a checked build of one module failed with 11 errors. |
| *Ways to express things* |  |  |
| enums and pattern matching | 24 enums: materials, textures, lamp targets, tree nodes, scene values | Each case holds only what it needs, and the compiler reports a forgotten case. Not measured. |
| `Result`, `Option` and `?` | file readers, command line | A bad file ends in a message. A panic would end the program at once; it cannot be caught. |
| generics, closures, iterators | thread pool, nearest crossing, search, scene set-up | The same code keeps the nearest crossing within a patch and in the whole scene. Some inner loops use plain `for`, since `map` on arrays is not inlined. |
| operators for own types | vectors of 3 numbers and of $3\,\times\,4$ numbers | Code reads like the formulas in this article, and is not slower: 49 to 57 ms against 55 to 63 ms for arrays and loops in one small test (emulated). |
| *The machine* |  |  |
| native threads, atomics | thread pool (Figure 21) | One shared counter hands out the work. Speed-up not measured. |
| portable SIMD | four boxes at once (Section 5.2); points of a patch (Section 7) | 4 numbers of 64 bits fill an AVX2 register. For the gain see Section 7 and Section 11.3. |
| fused multiply-add | own elementary functions | It makes the products inside our sine and cosine exact (Section 10.5). |
| wrapping arithmetic | random numbers, hashes, JPEG reader | Overflow is wanted here; ordinary addition would stop the program. |
| *Library and tools* |  |  |
| files, maps, clock | edges of the program | The readers for scenes, models and JPEG and the PNG writer are our own. |
| built-in tests | 21 tests in 9 files | They sit beside the code that they test. |
| highest optimisation level | every build that is timed | 5.9 instead of 12.1 seconds for *ch12* (early version, 32 threads). |
| inlining marks | 8 functions | A “never inline” mark on the main path cost up to 9 %. Two are kept: one avoids a fault of an emulator, one keeps a rarely used part of the sine out of the way. |
| automatic safety proof | whole program | See Section 10.6. |

**Table 3:** Features of Rattle that the renderer does not use. “Not needed” means that nothing in the program called for it; we did not measure it.

| feature | why not |
| --- | --- |
| *Proof* |  |
| contracts and proofs by hand | Memory safety needs none of them here, and the ordinary Rust compiler, with which we also build, does not know them. For a use they could have, see Section 12. |
| proof that nothing panics | Tried. The automatic proof leaves goals open in 100 of about 630 functions, 30 of them in the JPEG reader; each would need a proof by hand. |
| values that must be used up | Not needed. All our types can be copied or dropped. |
| unsafe code, assembly, foreign functions | Unsafe code needs proofs of its own, and no theorem covers an executable that calls foreign code. Safe code was enough. |
| *Ways to express things* |  |
| trait objects (`dyn`) | The kinds of material, texture and shape are a closed list, which an enum expresses. Not measured. |
| macros of our own | Not needed. |
| shared mutable state: `Cell`, `Mutex`, channels, statics | Not needed. Threads share only what they read and one counter. |
| `async` and pinning | Not needed. The program computes and waits for nothing. |
| *Speed* |  |
| SIMD with 8 numbers of 32 bits | Not tried. |
| optimising all parts of the program as one | Not tried. Rattle’s reference says it can make a program faster. |
| SIMD in the fallback search; inlining by a recorded profile or by “always inline” marks | Measured and not kept (Table 8). |

### 10.1 What Rattle is

Rattle \[2\] is a language close to Rust. Every value has one owner, who can lend it to many readers or to one writer, and there are the same enums, generics, traits and closures. What Rattle adds is proof. Code can carry contracts, written for a proof assistant called AnTT, and a normal build of a program checks a proof that the program has no undefined behaviour, such as an access outside an array, down to the bytes of the executable. Executables run on Linux on x86-64 processors with AVX2. We used commit 3237c149.

The language has two forms. In plain Rattle, every addition that might overflow, every index and every floating-point operation that might give “not a number” needs a proof. In its *Rust dialect* the first two stop the program instead when they go wrong, and “not a number” is an ordinary value. The renderer is written in the dialect.

### 10.2 Why Rattle

The choice of language was itself an experiment. Rattle’s authors expect that AI models will write most code and will help with its proofs, and see formal verification as a way to keep such code correct \[2\]. The author believes that languages designed for software development with AI are the next major milestone in the evolution of programming, and of computer science as a whole. The aim was to explore this idea in a project that is small but real and technically not trivial, instead of a synthetic benchmark or a proof of concept: how effective is such a language in practice, and does it have tangible advantages over languages made before the AI era? Behind this stands a wider question: does designing a language around AI-assisted development change the engineering process itself, from writing code and reasoning about it to debugging, correctness, maintenance and optimisation?

One project cannot answer these questions, and we did not build the renderer a second time in another language to compare. What we can report is which features were useful and which were not needed (the next two subsections), and what the automatic proof did and did not give us (Section 10.6).

### 10.3 Features we use

```rust
let next = AtomicUsize::new(0);
thread::scope(|scope| {
  let handles: Vec<_> = (0..threads).map(|_|
    scope.spawn(move || {
      let mut worker = worker();
      let mut done = Vec::new();
      loop {
        let job = next.fetch_add(1, Relaxed);
        if job >= jobs { return done; }
        done.push((job, run(&mut worker, job)));
      }
    })).collect();
  for h in handles { all.push(h.join()); }
});
```

**Figure 21:** The thread pool, shortened. Each thread owns its `worker` and its list `done`; only the counter `next` is shared. The last line differs from Rust: `join` returns the value itself, because a panic in a thread ends the whole program. The results are then sorted by job number.

Table 2 lists what the program uses, and Figure 21 shows several of the features together.

### 10.4 Features we do not use

Table 3 lists what it does not use. Some parts of Rust are missing from Rattle altogether, among them procedural macros, build scripts, unions and processor-specific intrinsics. The renderer does without them.

### 10.5 The same bits everywhere

![Figure 22](illustrations/22-turn.png)

**Figure 22:** Sine and cosine. The angle $x$ is the nearest multiple of $\pi/128$, whose values are tabulated, plus a rest $r$ that is small enough for a short series.

Additions, multiplications, divisions and square roots in IEEE arithmetic give the same result on every conforming machine; the sine of the system library does not have to. The renderer therefore contains its own sine, cosine and arc tangent, written after LLVM’s libc \[43\] (Figure 22), and builds other functions on them. Of 4,000 results each for sine, cosine and arc tangent, all were the double nearest to the exact value. (We left out LLVM’s second pass in 128-bit arithmetic, which made no difference in 54,000 results.) The order of operations is fixed, and the compiler does not fuse a multiplication and an addition into one step unless told to.

As the random numbers are computed too (Section 9.2), a picture is reproducible bit for bit. The Rattle program on x86-64 and the same sources compiled by the ordinary Rust compiler for an ARM processor give identical images, and so do different numbers of threads. This is what made most tests possible: any change to a picture is a change to the program.

### 10.6 What is proved, and what is not

Rattle proved in about 20 seconds that the source and the executable of the renderer have no undefined behaviour, whatever the input and the order of the threads. The proof needed no text from us. As a check of the checker, we planted an unchecked access past the end of an array; the proof failed at that line. The proved executable is as fast as the unproved one, needs the same memory and gives the same image.

The statement has limits:

- It does not say that the pictures are right. That rests on the tests of Section 11.2.

- It does not say that the program ends well: a proved program may still panic, run out of memory or run forever.

- It rests on what Rattle trusts, such as the translation from source to its intermediate form and the model of the processor. Rattle is a research preview, states known holes and has had no security audit.

- It holds for the version it was run on, which is the one described here. Everyday builds are made without proofs and guarantee nothing, so the proof has to be repeated after every change.

## 11 Evaluation

### 11.1 Setup

**Table 4:** The scenes. Patches are counted once, however many bodies share them.

| scene | bodies | spheres | patches | items |
| --- | --- | --- | --- | --- |
| *teatime* (Figure 1) | 29 | 11 | 11,938 | 126,195 |
| *ch12*, random cups and balls | 124 | 65 | 58 | 51,937 |
| *catalogue*, many materials | 14 | 11 | 148 | 5,803 |
| *gallery*, seven teapots | 9 | 3 | 106 | 4,259 |
| *everything* (Figure 23) | 18 | 3 | 345 | 4,791 |

![Figure 23](illustrations/23-everything.jpg)

**Figure 23:** The scene *everything* puts many kinds of shapes, textures and materials into one picture.

Table 4 lists the scenes. Some experiments also use *example*, a small scene with a box, a cylinder and a glowing bar on a large ball. Accuracy was measured on the current version, built as plain Rust on an Apple M5. For cost we report several experiments, each made when a part was changed. In each, *before* means the version just before that change, so **ratios from different experiments must not be multiplied**. “Xeon” is a server with an Intel Xeon Platinum 8488C that runs the Rattle build, fully optimised. “Per sample” means that time or instructions were taken from two runs with different numbers of samples, so that loading the scene cancels.

### 11.2 Are the crossings right?

**Ground truth.** A second program answers the same question in another way. It halves every patch down to boxes of $10^{-7}$, nearest box first, and then polishes the result. It shares neither trees nor tiles, search, or Newton iteration with the renderer; it does take the scene, the camera rays and the starts of bounces from it. A hit is *missed*, *wrong* (not the nearest) or *spurious* (there is no crossing). Two hits count as equal if they differ by less than $10^{-4}$ in world units plus $10^{-6}\,t$. A ray is *ambiguous* if it passes within about $10^{-7}$ of the surface without a clean crossing.

The checker is itself checked on planes, a parabolic sheet and spheres, whose crossings are known from formulas: 0 of 77,904 rays were wrong. With an error planted in it, 44,003 were.

**Table 5:** Hits against ground truth, current version.

|  | 42 checks | 7 whole pictures |
| --- | --- | --- |
| rays | 33.7 million | 3,666,897 |
| rays, with a hit | 12,510,620 | 2,421,292 |
| missed, wrong or spurious | 0 | 0 |
| ambiguous | 3 | 12 |

Table 5 gives the result. The 42 checks are 21 cases, each with camera rays and with rays that have bounced once. They include the scenes of Table 4 except *teatime*, single solids, damaged model files, and scenes with large coordinates or a distant camera. The whole pictures are all rays of small path-traced renders ($320\,\times\,180$, 4 samples) of all five scenes, *example* and one more.

**The engine before.** The engine with one Newton iteration per chosen cell failed in three ways: it converged to a crossing that was not the nearest, it searched only some of the cells, and it lost rays on the seam between two patches. It had 70 missed, 122 wrong and 167 spurious hits in 28 such checks. Accepting crossings slightly outside a patch repaired only the seams (2, 122, 167). Starting from the middle and the corners of every cell took up to nine times the CPU time and still gave wrong hits. Searching for all crossings gave no error of any kind in these checks.

**Hard rays.** Random scenes contain few difficult rays, so we made them on purpose. Table 6 shows what the rules of Sections 6.2 and 7 do for lines through two near points of a patch, for lines beside a pole, and for rays almost along the surface at a border. What is still lost touches the surface at an angle whose sine is below $10^{-9}$, where the rounding of the ray itself decides whether it hits.

**Table 6:** Lost rays in sets of difficult rays. Rays within $10^{-7}$ of the tangent plane are left out. The two halves of the table use different sets.

| version of the search | random ( $\approx$ 400,000) | pole (56,000) |
| --- | --- | --- |
| quarters | 57 | 267 |
| halves, always the longer side | 7 | 706 |
| halves, factor 64, more cuts | 1 | 0 |

|  | random, new | border (353,000) |
| --- | --- | --- |
| depth first, no border step | 35 | 526 |
| largest first, border step (now) | 0 | 0 |

**White furnace.** A grey solid under a uniform white sky must have the same grey in every pixel and sample, 188 of 255 in our scenes. A darker pixel means that a ray hit something that is not there, a brighter one a hole. The test needs no reference picture. Before the crossings were checked against the surface, one such test had 143,729 wrong pixels.

**Light.** Materials and lamps are compared with formulas. Lamps of several shapes send the light they should to within 0.15 %. With and without aiming, the mean light of three scenes at 4,096 samples agrees to within 0.02 %.

**Pictures and messages.** What no formula covers, such as textures, model readers and error messages, is compared with saved results: 292 runs of the program, 73 of them pictures, must repeat bit for bit. This finds changes, not old mistakes. Until December 2026 every case was compared with the Java reference instead, and the first saved results passed that comparison except for intended corrections and new cases.

### 11.3 What does it cost?

**Table 7:** The current version, as plain Rust on an Apple M5, one thread, $320\,\times\,180$ pixels. Memory is the peak of a run with 5 samples and includes textures.

| scene | instructions per path | instructions to load | peak memory |
| --- | --- | --- | --- |
| *teatime* | 23,500 | $6.3\cdot10^{9}$ | 150 MB |
| *ch12* | 12,100 | $0.9\cdot10^{9}$ | 29 MB |
| *catalogue* | 13,700 | $2.6\cdot10^{9}$ | 48 MB |
| *gallery* | 8,500 | $0.5\cdot10^{9}$ | 13 MB |
| *everything* | 15,000 | $2.3\cdot10^{9}$ | 60 MB |

![Figure 24](illustrations/24-costs.png)

**Figure 24:** What changes in three places did; each panel has its own *before*. (a) Shapes of the trees: CPU time relative to the binary tree, and peak memory on *ch12* with 8 threads (Xeon); in the row *compact quadtrees* items lie three levels down. (b) Tiles in front of the fallback search, together with two changes to Newton’s method, relative to the search alone (Xeon). (c) Noise with 64 samples, independent numbers (open circles) against scrambled Sobol pairs with early ends of faint paths (filled).

Table 7 shows the present cost in instructions, which, unlike time, other programs on the same machine hardly disturb. Figure 24 shows the effect of changes in three places.

*Trees* (Figure 24a). Testing four boxes at a time made *ch12* 1.44 times and *everything* 1.20 times as fast, but doubled the memory as long as the tree was binary. Four children per node and compact quadtrees took back the memory and more time. Items that lie two quadtree levels down are about as fast as items three levels down (0.742 and 0.738) at a third of the memory, 16 against 50 MB.

*Tiles* (Figure 24b). Three changes were measured together: the tiles, the patch written in powers of $u$ and $v$ (Section 7), and the end of Newton’s method at a gap of $10^{-12}$. The last one alone saved 5 to 10 % of the instructions in four scenes. Together they reduced CPU time per sample to 0.60 (*teatime*) to 0.80 (*everything*) of what it was. For *teatime* this is from 0.234 to 0.141 seconds per sample at $320\,\times\,180$. Loading took longer, 0.66 instead of 0.54 seconds, and peak memory rose from 189 to 196 MB.

*Numbers* (Figure 24c). Scrambled pairs and early ends reduce the noise in all five scenes measured (here *example* stands in for *teatime*). The work for equal noise, that is noise squared times instructions, fell to between 0.32 and 0.69.

*Robustness* was paid for in small steps. The relative start and the wider margins changed CPU time per sample by $-1$ to $+1$ %, halving and shorter steps by $+2$ to $+5$ %, and largest-first order, the border step and the sphere rule by $+1$ to $+2$ % (Xeon).

*Aiming and correct light* changed CPU time by $-9$ to $+16$ %. They lowered the noise of *teatime* at 32 samples from 13.8 to 11.4 of 255 and that of *example* from 3.2 to 1.6; that of *catalogue* rose from 5.2 to 6.3, because its wood is now as dark as in the photograph. Leaving the weight of the last direction out of the coin lowered the noise of *teatime* further, from 11.4 to 10.4, for 8 % more CPU time.

**Against the Java reference.** Before the tiles were added, *everything* at $1600\,\times\,900$ and 128 samples took 480 seconds of CPU time and 1132 MB in Java, whose engine is less exact, and 365 seconds and 125 MB in this renderer, built as plain Rust (both on an Apple M5, 10 threads, other programs running). The Rattle build, emulated on the same machine, took 705 seconds and 376 MB.

### 11.4 What did not help

**Table 8:** Ideas that were measured and not kept. Factors are CPU time or instructions relative to the version that was kept; in the rows on dividing cells, on the tolerance and on SIMD, relative to the version before tiles; in the rows on light, to scrambled pairs without early ends.

| idea | measured | why not |
| --- | --- | --- |
| *Trees* |  |  |
| spheres around patches instead of boxes | wrong pictures | drops surfaces if a ray starts inside |
| spheres tested as a list before the tree | 1.03 (16 spheres), 4.47 (4096) | slower, more code |
| boxes in single precision, rounded outward | 1.05 to 1.10 | saves 4 to 11 MB |
| best split over all three axes | 1.00 to 1.05 | no better trees, slower to build |
| nearest quarter of a patch first | 0.99 to 1.00 | no gain |
| *Cells* |  |  |
| tiles with 9 terms (biquadratic) | 1.20 to 1.35 at their best | slopes vary more, so fewer proofs |
| tiles with 6 terms | 1.02 to 1.08 at their best | same; on *teatime* over twice the memory |
| undecided cells divided into new tiles | 0.91 to 1.06, against 0.55 to 0.76 | making a tile is expensive |
| starting point of second order for Newton | 0.99 to 1.00 | no gain |
| tolerance $2\cdot10^{-3}$ or $5\cdot10^{-4}$, not $10^{-3}$ | $+0.02$ to $0.03$; $-0.01$ to $-0.02$ | slower; half as much set-up again |
| SIMD in the search, before tiles | 0.84 to 0.90; Rattle build: no gain | tiles made the search rare |
| *Light* (work for equal noise) |  |  |
| more samples for noisy pixels | 0.99 to 1.01 | noisy pixels are also expensive; adds a bias |
| one sequence over neighbouring pixels | 1.00 | no gain |
| ending faint paths already from 1/8 of the light | 0.933, against 0.877 at 1/16 | noisier |
| an extra random number to choose the strategy | noisier | samples no longer evenly spread |
| *Compiler* |  |  |
| inlining by a recorded profile | 0.970 and 0.975 | silently out of date when a function is renamed |
| marks “always inline” on the same functions | 0.985 and 0.990 | small gain |

Table 8 lists ideas that looked promising and were measured. The most instructive one is the quadratic tile. A curved tile fits a larger cell, so there are fewer cells and fewer tests; but the proof of exactly one crossing depends on how much the slopes vary over the cell, not on how well the tile fits. On *teatime*, undecided cells per path rose from 0.50 to between 0.98 and 2.70, and the renderer became slower. For this proof, small flat cells are the better choice.

We did not try to improve the scene tree after it is built \[8\]. Walking it takes about a quarter of the time on *ch12*.

## 12 Limitations

**The margins are not proved.** We say that a tile “proves” its answer, and in real arithmetic it does. That the margins of Section 8 cover the rounding is supported by tests only. Contracts (Table 3) would be the way to prove it; we have not tried.

**Shapes.** Bent, twisted and swept objects and the corners of rounded boxes are only as exact as Table 1 says, and the program gives no warning.

**Limits of the tests.** The checker is a program by the same author, takes some of its input from the renderer, and has a tolerance that would hide small errors in position (Section 11.2). The scenes are few, small by today’s standards, and mostly our own; the measured gains need not carry over to others.

**No comparison with triangles.** We have not compared speed or memory with a triangle ray tracer on the same scenes, nor with other published patch intersectors. We expect a production triangle kernel to be faster per ray, but we have no measurement.

**Memory.** The method replaces the mesh by another preparation. A teapot at a scale of 1.9 is divided into 29,132 flat cells, each with a tile and a box, and their size depends on the object, not on the view.

**Scope.** Patches are bicubic and polynomial. Rational patches, trimming curves and subdivision surfaces are not supported, nor are moving objects. The renderer runs on the CPU only.

## 13 Conclusion

Direct ray tracing of Bézier patches need not choose between a fast iteration that sometimes finds the wrong crossing and a careful search that is slow. A parallelogram with two precomputed bounds decides 84 to 90 % of the cells in our scenes with a few products, and says so when it cannot; a careful search behind it then has to deal only with the rest. Most of the remaining effort went into rare rays: at poles, at folds, on borders, and at the start. Each kind needed its own remedy. A checker that shares no search code with the renderer was the tool that made them visible.

Formal bounds on the rounding, rational patches and a fair comparison with triangles are the next steps we consider worthwhile.

## Use of AI Tools

Claude Code, an AI tool by Anthropic, was used for the ports to Java and to Rattle, for testing and optimising the renderer, and in writing this article. Rattle is made by the same company.

## A Constants

**Table 9:** The numbers built into the engine.

| quantity | value |
| --- | --- |
| flatness $\tau_m$, at sizes from 0.4 to 2 | $10^{-3}$ |
| largest depth of a quadtree (default) | 6 |
| quadtree levels from patch to item | 2 |
| bins of the tree builder | 16 |
| growth of a cell in the tile, each side | 0.2 |
| margin of the sign test, eq. (11) | $10^{-13},\ 10^{-15}$ |
| margin of the Krawczyk test | $10^{-6}$ + rounding |
| factor for halving the shorter side | 64 |
| longer side below which halving stops | $10^{-7}$ |
| sub-cells per cell, at most | 12,288 |
| parts of a Newton step | $1,\ \frac14,\ \frac1{16}$ |
| Newton steps, at most | 32 |
| gap at which Newton stops | $10^{-12}$ |
| gap accepted | $10^{-9}+10^{-14}\cdot$coord. |
| start of a ray, eq. (12) | $10^{-8},\ 10^{-10}$ |
| refined to the end if nearer than | $1000\,t_{\min}$ |
| faint path | $1/16$ |
| rays aimed at lamps, at most | $1/2$ |
| lamps that are targets, at most | 16 |

## References

1. Oliver Abert, Markus Geimer, and Stefan Müller. Direct and fast ray tracing of NURBS surfaces. In *IEEE Symposium on Interactive Ray Tracing*, pages 161–168, 2006. [doi:10.1109/RT.2006.280227](https://doi.org/10.1109/RT.2006.280227).
2. Anthropic. Rattle: a Rust-like, dependently typed language. Research preview, commit 3237c149, <https://github.com/anthropics/rattle>, 2026.
3. James Arvo and David Kirk. Particle transport and image synthesis. In *Proceedings of SIGGRAPH ’90*, pages 63–66, 1990. [doi:10.1145/97879.97886](https://doi.org/10.1145/97879.97886).
4. Alan H. Barr. Global and local deformations of solid primitives. In *Proceedings of SIGGRAPH ’84*, pages 21–30, 1984. [doi:10.1145/800031.808573](https://doi.org/10.1145/800031.808573).
5. Wilhelm Barth and Wolfgang Stürzlinger. Efficient ray tracing for Bézier and B-spline surfaces. *Computers & Graphics*, 17 (4): 423–430, 1993. [doi:10.1016/0097-8493(93)90031-4](https://doi.org/10.1016/0097-8493(93)90031-4).
6. Carsten Benthin, Ingo Wald, and Philipp Slusallek. Interactive ray tracing of free-form surfaces. In *Proceedings of AFRIGRAPH 2004*, pages 99–106, 2004. [doi:10.1145/1029949.1029968](https://doi.org/10.1145/1029949.1029968).
7. Nikolaus Binder and Alexander Keller. Massively parallel stackless ray tracing of Catmull–Clark subdivision surfaces. Preprint, 2018.
8. Jiřı́ Bittner, Michal Hapala, and Vlastimil Havran. Fast insertion-based optimization of bounding volume hierarchies. *Computer Graphics Forum*, 32 (1): 85–100, 2013. [doi:10.1111/cgf.12000](https://doi.org/10.1111/cgf.12000).
9. James F. Blinn. Simulation of wrinkled surfaces. In *Proceedings of SIGGRAPH ’78*, pages 286–292, 1978. [doi:10.1145/800248.507101](https://doi.org/10.1145/800248.507101).
10. Brent Burley. Practical hash-based Owen scrambling. *Journal of Computer Graphics Techniques*, 9 (4): 1–20, 2020.
11. Edwin Catmull and Raphael Rom. A class of local interpolating splines. In *Computer Aided Geometric Design*, pages 317–326. Academic Press, 1974. [doi:10.1016/B978-0-12-079050-0.50020-5](https://doi.org/10.1016/B978-0-12-079050-0.50020-5).
12. Robert L. Cook, Thomas Porter, and Loren Carpenter. Distributed ray tracing. In *Proceedings of SIGGRAPH ’84*, pages 137–145, 1984. [doi:10.1145/800031.808590](https://doi.org/10.1145/800031.808590).
13. Steven A. Coons. Surfaces for computer-aided design of space forms. Technical Report MAC-TR-41, Massachusetts Institute of Technology, Project MAC, 1967.
14. Frank Crow. The origins of the teapot. *IEEE Computer Graphics and Applications*, 7 (1): 8–19, 1987. [doi:10.1109/MCG.1987.277023](https://doi.org/10.1109/MCG.1987.277023).
15. Holger Dammertz and Alexander Keller. Improving ray tracing precision by object space intersection computation. In *IEEE Symposium on Interactive Ray Tracing*, pages 25–31, 2006. [doi:10.1109/RT.2006.280211](https://doi.org/10.1109/RT.2006.280211).
16. Holger Dammertz, Johannes Hanika, and Alexander Keller. Shallow bounding volume hierarchies for fast SIMD ray tracing of incoherent rays. *Computer Graphics Forum*, 27 (4): 1225–1233, 2008. [doi:10.1111/j.1467-8659.2008.01261.x](https://doi.org/10.1111/j.1467-8659.2008.01261.x).
17. Alexander Efremov, Vlastimil Havran, and Hans-Peter Seidel. Robust and numerically stable Bézier clipping method for ray tracing NURBS surfaces. In *Proceedings of the 21st Spring Conference on Computer Graphics*, pages 127–135, 2005. [doi:10.1145/1090122.1090144](https://doi.org/10.1145/1090122.1090144).
18. Gerald Farin. *Curves and Surfaces for CAGD: A Practical Guide*. Morgan Kaufmann, 5th edition, 2002.
19. Markus Geimer and Oliver Abert. Interactive ray tracing of trimmed bicubic Bézier surfaces without triangulation. In *WSCG 2005 Conference Proceedings*, pages 71–78, 2005.
20. Michael Goldapp. Approximation of circular arcs by cubic polynomials. *Computer Aided Geometric Design*, 8 (3): 227–238, 1991. [doi:10.1016/0167-8396(91)90007-X](https://doi.org/10.1016/0167-8396(91)90007-X).
21. Jeffrey Goldsmith and John Salmon. Automatic creation of object hierarchies for ray tracing. *IEEE Computer Graphics and Applications*, 7 (5): 14–20, 1987. [doi:10.1109/MCG.1987.276983](https://doi.org/10.1109/MCG.1987.276983).
22. IEC. IEC 61966-2-1: Multimedia systems and equipment – colour measurement and management – part 2-1: Default RGB colour space – sRGB, 1999.
23. James T. Kajiya. Ray tracing parametric patches. In *Proceedings of SIGGRAPH ’82*, pages 245–254, 1982. [doi:10.1145/800064.801287](https://doi.org/10.1145/800064.801287).
24. James T. Kajiya. The rendering equation. In *Proceedings of SIGGRAPH ’86*, pages 143–150, 1986. [doi:10.1145/15922.15902](https://doi.org/10.1145/15922.15902).
25. Timothy L. Kay and James T. Kajiya. Ray tracing complex scenes. In *Proceedings of SIGGRAPH ’86*, pages 269–278, 1986. [doi:10.1145/15922.15916](https://doi.org/10.1145/15922.15916).
26. Rudolf Krawczyk. Newton-Algorithmen zur Bestimmung von Nullstellen mit Fehlerschranken. *Computing*, 4 (3): 187–201, 1969. [doi:10.1007/BF02234767](https://doi.org/10.1007/BF02234767).
27. Samuli Laine and Tero Karras. Stratified sampling for stochastic transparency. *Computer Graphics Forum*, 30 (4): 1197–1204, 2011. [doi:10.1111/j.1467-8659.2011.01978.x](https://doi.org/10.1111/j.1467-8659.2011.01978.x).
28. J. David MacDonald and Kellogg S. Booth. Heuristics for ray tracing using space subdivision. *The Visual Computer*, 6 (3): 153–166, 1990. [doi:10.1007/BF01911006](https://doi.org/10.1007/BF01911006).
29. William Martin, Elaine Cohen, Russell Fish, and Peter Shirley. Practical ray tracing of trimmed NURBS surfaces. *Journal of Graphics Tools*, 5 (1): 27–52, 2000. [doi:10.1080/10867651.2000.10487519](https://doi.org/10.1080/10867651.2000.10487519).
30. Ramon E. Moore. A test for existence of solutions to nonlinear systems. *SIAM Journal on Numerical Analysis*, 14 (4): 611–615, 1977. [doi:10.1137/0714040](https://doi.org/10.1137/0714040).
31. Tomoyuki Nishita, Thomas W. Sederberg, and Masanori Kakimoto. Ray tracing trimmed rational surface patches. In *Proceedings of SIGGRAPH ’90*, pages 337–345, 1990. [doi:10.1145/97879.97916](https://doi.org/10.1145/97879.97916).
32. Art B. Owen. Randomly permuted $(t,m,s)$-nets and $(t,s)$-sequences. In *Monte Carlo and Quasi-Monte Carlo Methods in Scientific Computing*, volume 106 of *Lecture Notes in Statistics*, pages 299–317. Springer, 1995. [doi:10.1007/978-1-4612-2552-2_19](https://doi.org/10.1007/978-1-4612-2552-2_19).
33. Andrew Panfilov. A polygon-free ray tracer. In <https://github.com/dzer6/clojure2d-examples>, 2026.
34. Darwyn R. Peachey. Solid texturing of complex surfaces. In *Proceedings of SIGGRAPH ’85*, pages 279–286, 1985. [doi:10.1145/325334.325246](https://doi.org/10.1145/325334.325246).
35. Ken Perlin. An image synthesizer. In *Proceedings of SIGGRAPH ’85*, pages 287–296, 1985. [doi:10.1145/325334.325247](https://doi.org/10.1145/325334.325247).
36. Christophe Schlick. An inexpensive BRDF model for physically-based rendering. *Computer Graphics Forum*, 13 (3): 233–246, 1994. [doi:10.1111/1467-8659.1330233](https://doi.org/10.1111/1467-8659.1330233).
37. Thomas W. Sederberg and Tomoyuki Nishita. Curve intersection using Bézier clipping. *Computer-Aided Design*, 22 (9): 538–549, 1990. [doi:10.1016/0010-4485(90)90039-F](https://doi.org/10.1016/0010-4485(90)90039-F).
38. Peter Shirley, Trevor David Black, and Steve Hollasch. Ray tracing in one weekend. Version 4.0.2, <https://raytracing.github.io/books/RayTracingInOneWeekend.html>, 2025.
39. Ilya M. Sobol’. On the distribution of points in a cube and the approximate evaluation of integrals. *USSR Computational Mathematics and Mathematical Physics*, 7 (4): 86–112, 1967. [doi:10.1016/0041-5553(67)90144-9](https://doi.org/10.1016/0041-5553(67)90144-9).
40. Gun Srijuntongsiri and Stephen A. Vavasis. A condition number analysis of a line-surface intersection algorithm. *SIAM Journal on Scientific Computing*, 30 (2): 1064–1081, 2008. [doi:10.1137/060668043](https://doi.org/10.1137/060668043).
41. Michael A. J. Sweeney and Richard H. Bartels. Ray tracing free-form B-spline surfaces. *IEEE Computer Graphics and Applications*, 6 (2): 41–49, 1986. [doi:10.1109/MCG.1986.276691](https://doi.org/10.1109/MCG.1986.276691).
42. Takahito Tejima, Masahiro Fujita, and Toru Matsuoka. Direct ray tracing of full-featured subdivision surfaces with Bézier clipping. *Journal of Computer Graphics Techniques*, 4 (1): 69–83, 2015.
43. The LLVM Project. The LLVM C library. Commit fa241cf9d1d7, <https://libc.llvm.org>, 2026.
44. Daniel L. Toth. On ray tracing parametric surfaces. In *Proceedings of SIGGRAPH ’85*, pages 171–179, 1985. [doi:10.1145/325334.325233](https://doi.org/10.1145/325334.325233).
45. T. S. Trowbridge and K. P. Reitz. Average irregularity representation of a rough surface for ray reflection. *Journal of the Optical Society of America*, 65 (5): 531, 1975. [doi:10.1364/JOSA.65.000531](https://doi.org/10.1364/JOSA.65.000531).
46. Eric Veach and Leonidas J. Guibas. Optimally combining sampling techniques for Monte Carlo rendering. In *Proceedings of SIGGRAPH ’95*, pages 419–428, 1995. [doi:10.1145/218380.218498](https://doi.org/10.1145/218380.218498).
47. Nathan Vegdahl. Building a better LK hash. Blog post, <https://psychopath.io/post/2021_01_30_building_a_better_lk_hash>, 2021.
48. Carsten Wächter and Nikolaus Binder. A fast and robust method for avoiding self-intersection. In *Ray Tracing Gems*, pages 77–85. Apress, 2019. [doi:10.1007/978-1-4842-4427-2_6](https://doi.org/10.1007/978-1-4842-4427-2_6).
49. Ingo Wald. On fast construction of SAH-based bounding volume hierarchies. In *IEEE Symposium on Interactive Ray Tracing*, pages 33–40, 2007. [doi:10.1109/RT.2007.4342588](https://doi.org/10.1109/RT.2007.4342588).
50. Ingo Wald, Carsten Benthin, and Solomon Boulos. Getting rid of packets: Efficient SIMD single-ray traversal using multi-branching BVHs. In *IEEE Symposium on Interactive Ray Tracing*, pages 49–57, 2008. [doi:10.1109/RT.2008.4634620](https://doi.org/10.1109/RT.2008.4634620).
51. Bruce Walter, Stephen R. Marschner, Hongsong Li, and Kenneth E. Torrance. Microfacet models for refraction through rough surfaces. In *Rendering Techniques 2007: Eurographics Symposium on Rendering*, pages 195–206, 2007. [doi:10.2312/EGWR/EGSR07/195-206](https://doi.org/10.2312/EGWR/EGSR07/195-206).
52. Wenping Wang, Bert Jüttler, Dayue Zheng, and Yang Liu. Computation of rotation minimizing frames. *ACM Transactions on Graphics*, 27 (1): 2:1–2:18, 2008. [doi:10.1145/1330511.1330513](https://doi.org/10.1145/1330511.1330513).
