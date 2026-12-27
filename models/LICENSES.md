# Where the models come from

The models are not under the licence of the code. Textures: [textures/LICENSES.md](textures/LICENSES.md).

A `.bpt` file holds bicubic Bézier patches: the first line is their number, then for each patch `3 3` and its 16 control points.

## The Utah Teapot: teapotrim.bpt, teacup.bpt, teaspoon.bpt

Martin Newell made the teaset at the University of Utah in 1975. The three files are byte for byte those of Ryan Holmes's page
<http://www.holmes3d.net/graphics/teapot/>.

| file | patches | sha256 |
|---|---|---|
| teapotrim.bpt | 32 (with a rim, without a bottom) | `c367c1b2d920228cb070127717b8e5bb9e3502ae64f5eeecb305713d42651f5b` |
| teacup.bpt | 26 (cup and saucer) | `047e73ffa0b8b4a93e29793004264f9129972f6f92c28beab193bbdbb74937d2` |
| teaspoon.bpt | 16 | `71a6ffd5f7613d51e1c487e6526b12330537901b3caeb0fae320b9608a4ba991` |

- **Teapot:** the University of Utah says on <https://graphics.cs.utah.edu/teapot/>: "The Utah Teapot model files are freely available for
  any use, including commercial use." It asks that the model be called "Utah Teapot", and a changed one "Modified Utah Teapot".
- **Teacup and teaspoon:** they belong to the same teaset and have been passed on freely for decades, but we found no licence text that
  names them. Holmes's page calls them "supposedly" from the set and states no terms either.

## Modified Utah Teapot: teapotrim-fixed.bpt, teapotrim-closed.bpt

Changed copies of teapotrim.bpt, used by the tests only. In the original the lid (radius 50) does not touch the rim (radius 52).

- **teapotrim-fixed.bpt:** the edges of lid and rim that face each other (patches 20 to 27) are both moved to radius 51.
- **teapotrim-closed.bpt:** the same, and four flat patches as a bottom, so that no ray can get inside: 36 patches.

## Made for this project

- **two.obj, t.rib:** small meshes written by hand, for the OBJ and RIB readers.
- **fruit/, globe/:** made from formulas by tools/gen/fruit.py and tools/gen/globe.py.

These are under the licence of the code.
