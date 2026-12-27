# Scene files

A scene is a text file, `NAME.scene.edn`, in [EDN](https://github.com/edn-format/edn): maps `{:key value}`, vectors
`[1 2 3]`, keywords `:name`, strings, numbers, `true` and `false`. Commas are blanks and `;` starts a comment. Tags, sets,
characters and ratios are not read.

`--scene NAME` renders scenes/NAME.scene.edn, `--scene-file PATH` any other file. A mistake in it, or in a
model or picture it names, is reported as `file:line:column: what is wrong`, a misspelt key with the nearest one that exists.

```edn
{:camera {:from [0 2 9] :at [0 1 0] :vfov 30}
 :sky {:horizon [1 1 1] :zenith [0.5 0.7 1]}
 :render {:width 480 :height 270 :samples 64}
 :materials {:ground {:lambertian [0.5 0.5 0.5]}
             :red {:lambertian [0.8 0.2 0.1]}
             :glass {:dielectric 1.5}}
 :objects [{:sphere {:center [0 -1000 0] :radius 1000} :material :ground}
           {:sphere {:center [-1.5 1 0] :radius 1} :material :glass}
           {:shape :rounded-box :size [2 2 2] :radius 0.2 :at [1.5 1 0] :rotate [0 30 0] :material :red}]}
```

Lengths are in any unit, y is up, angles are in degrees. Colours are `[r g b]` as amounts of light, 0 to 1 for a
surface. Paths are relative to the file they stand in.

## The file

| key | value | default |
|---|---|---|
| `:camera` | see below | required, here or in an included file |
| `:objects` | a vector of objects | required, here or in an included file |
| `:sky` | see below | white to light blue |
| `:render` | see below | |
| `:materials`, `:textures`, `:bumps`, `:models` | maps from a name to a definition | |
| `:include` | a vector of files read first | |
| `:patches-only` | true: a sphere in the scene is an error | false |

What a file defines wins over the same name, camera, sky or `:render` in a file it includes. The objects of all of them are
in the scene.

## Camera

| key | value | default |
|---|---|---|
| `:from`, `:at` | where the camera stands and the point it looks at | required |
| `:vfov` | the angle of view from bottom to top, below 180 | required |
| `:up` | the direction that is up in the picture | `[0 1 0]` |
| `:aperture` | the diameter of the lens; what is out of focus blurs with it | 0, all is sharp |
| `:focus` | how far away things are sharp | the distance from `:from` to `:at` |

## Sky

The light of every ray that hits nothing, by its height t: 0 is straight down, 0.5 the horizon, 1 straight up.

| key | value | default |
|---|---|---|
| `:horizon`, `:zenith` | the colours at t = 0 and t = 1 | required without `:stops` |
| `:band` | `[lo hi]`: the colour changes only between these two t | `[0 1]` |
| `:stops` | 2 to 8 of `[t [r g b]]`, t rising, instead of the three above | |
| `:intensity` | a factor for all of it | 1 |

## Render

`:width` and `:height` (1 to 8192), `:samples` (1 or more per pixel), `:max-bounces` (0 to 1000000), `:levels` (2 to 8, one more than how often a
patch may be cut in four) and `:seed`: whole numbers that stand in for the options of the same names. An option on the command line wins.

## Objects

An object has a `:material` and exactly one of these:

| key | what it is |
|---|---|
| `:sphere` | `{:center [x y z] :radius r}`; none of the keys below may stand beside it |
| `:shape` | a shape from the table below |
| `:model` | the name of a model |
| `:patches` | a `.bpt` file, its points taken as they are |

These move everything but a sphere, in this order:

| key | value |
|---|---|
| `:deform` | a vector of `{:bend {:axis :x :angle 40}}`, `{:twist {:axis :y :angle 90}}`, `{:taper {:axis :y :factor 0.5}}` |
| `:scale` | one factor, or one per axis `[x y z]` |
| `:rotate` | `[x y z]`: about the x axis, then y, then z |
| `:at` | where its origin goes |

The `:axis` is `:x`, `:y` or `:z`. `:bend` and `:twist` spread the angle over the length of the object along the axis. `:taper` makes one end narrower and the other
wider: by half the `:factor` each, which lies between -2 and 2. Objects with the same `:model` and `:rotate` share its patches in memory. `:name`
is for the reader of the file only. `:epsilon` is accepted for old files and does nothing.

### Shapes

| `:shape` | keys | where it is |
|---|---|---|
| `:box` | `:size [x y z]`, **half** the lengths of its sides | about the origin |
| `:rounded-box` | `:size [x y z]`, the **whole** lengths, and `:radius` of its edges | about the origin |
| `:cube`, `:tetrahedron`, `:octahedron`, `:dodecahedron`, `:icosahedron` | - | corners at distance 1 from the origin |
| `:pyramid` | `:half` the side of its square base, `:height` | base at y = 0 |
| `:cylinder` | `:r`, `:h`, `:capped` (default false: an open tube) | from y = 0 up |
| `:cone` | `:r`, `:h` | base at y = 0 |
| `:barrel` | `:r`, `:h`, `:bulge` | from y = 0 up |
| `:column` | `:base-r`, `:shaft-r`, `:cap-r`, `:h` | from y = 0 up |
| `:torus` | `:R` of the ring, `:r` of the tube, at most `:R` | about the y axis |
| `:quad` | `:points`, 4 corners in order | as given |
| `:polygon` | `:points`, 3 or more corners in order, in one plane; it may have inward corners, but no sides that cross | as given |
| `:revolve` | `:profile` of `[radius y]`, turned about the y axis | as given |
| `:extrude` | `:profile` of `[x z]`, its last point equal to the first, and `:height` | from y = 0 up |
| `:loft` | `:sections`, 2 or more chains of `[x y z]` with as many points each: a smooth skin over them | as given |
| `:sweep` | `:profile` of `[x y]` moved along `:path` of `[x y z]`; `:scales`, one factor per path point, is optional | along the path |
| `:coons` | `:c0`, `:c1`, `:d0`, `:d1`: four curves of 4 points that meet at their ends, as the sides of one patch | as given |

The builders weld points closer than 1e-9: make a tiny shape larger than 1e-6 and shrink it with `:scale`.

A profile, section or path is a chain of cubic Bézier curves: points 1 to 4 are the first curve, 4 to 7 the second, and so on.
So it has 3k + 1 points. A section, or the profile of a sweep, with 3k points is closed: its last curve ends at the first point. In `:coons`,
`:d0` runs from the start of `:c0` to the start of `:c1`, and `:d1` from end to end.

Glass and `:dust` tell inside from outside by the direction in which a surface was made. The shapes without points are right. The `:profile` of
`:revolve` has to run upward on the outside, that of `:extrude` around from the x axis towards the z axis; for the shapes made of points, and for models,
it depends on the order of the points. A mirrored object (`:scale [-1 1 1]`) keeps its inside.

## Models

```edn
:models {:teapot {:bpt "../models/teapotrim.bpt" :transform :teapot}}
```

One of `:bpt`, `:obj` and `:rib` names the file. A model is moved so that the mean of its control points is the origin, and scaled so that the
furthest of them is at distance 1: `:scale` is its radius. `:transform` turns it first: `:teapot` stands a model with z up on its feet and
turns it by 45 degrees, `:teacup` turns it by 90, `:none` is the default.

| format | what is read |
|---|---|
| `.bpt` | optionally the number of patches, then for each a line `3 3` and 16 points |
| `.obj` | bicubic Bézier surfaces (`cstype bezier`, `deg 3 3`, `surf`), each as a whole: the range in `surf` and `trim` are not applied; no triangles |
| `.rib` | `Patch` and `PatchMesh` of type `bicubic`, with `Basis` (`bezier`, `b-spline`, `catmull-rom`), transforms and attribute blocks. `Skew`, `MotionBegin`, `ReadArchive`, `ObjectBegin` and other bases are errors; other shapes are left out |

## Materials

| key | value | more keys |
|---|---|---|
| `:lambertian` | the colour of a matte surface | |
| `:metal` | the colour of its mirror image | `:fuzz`, how blurred it is (default 0) |
| `:dielectric` | the index of refraction: 1.5 is glass, 1.33 water | `:fuzz`, how rough its surface is (default 0), and `:dust` |
| `:emissive` | the colour of a lamp | `:intensity`, a factor (default 1) |

All of them take a `:texture` and a `:bump` by name, but glass shows neither. `:dust` names a texture, whose light at a point is the chance that
light from outside meets a white grain there: the wax on a plum.

## Textures

The colour of the material times the texture; a checker takes turns between that colour and its own `:color`.

| key | value | more keys |
|---|---|---|
| `:image` | a JPEG file, wrapped around the object | `:tiles`, how often it repeats (default 1); or one of the three below |
| `:image-world` | a JPEG file laid on the ground, x and z | `:size` of one copy, required |
| `:checker` | the side of a cube | `:color`, `:world` |
| `:uv-checker` | squares along each side of a patch, or around a sphere | `:color` |
| `:marble` | how close its veins are | `:world` |
| `:grid` | a drawn test picture of n x n squares, wrapped around the object | `:tiles` |

An image is wrapped by longitude and latitude on a sphere. On anything else it is wrapped by the angle about the y axis and the height
from y = -1 to 1, before the object is scaled, turned and moved. In place of `:tiles` an `:image` takes

- `:size` s: laid on the ground, as `:image-world`;
- `:planar-axes {:u [1 0 0] :v [0 1 0] :size [2 1] :origin [0 0 0]}`: laid on the plane of `:u` and `:v`, each copy as large as
  `:size`, from `:origin` (default `[0 0 0]`);
- `:planar {:s [a b c d] :t [a b c d]}`: the same, each coordinate of the picture as ax + by + cz + d.

`:world` true (the default) fixes a pattern in the world, false to the object. JPEGs are read in colour and baseline
coding (not progressive), and as sRGB.

## Bumps

They tilt the surface as the light sees it and leave its outline as it is.

| key | value | more keys |
|---|---|---|
| `:noise` | how fine it is | |
| `:image` | a JPEG file wrapped around the object; bright is high | `:tiles` (default 1) |
| `:image-world` | a JPEG file laid on the ground | `:size` of one copy, required |

Each needs a `:strength`, usually 0.1 to 1. (With absurd numbers, a strength of 1e200 or noise of 1e30, a surface comes out black.)
