# Texture sources

All files are public domain or CC0. Each licence was checked on the source page.

## earth.jpg
- Source page: https://commons.wikimedia.org/wiki/File:Blue_Marble_2002.png (NASA Blue Marble, via Wikimedia Commons; NASA Visible Earth origin: https://visibleearth.nasa.gov/images/57752/blue-marble-land-surface-shallow-water-and-shaded-topography)
- Direct download URL: https://thumb.wikimedia.org/wikipedia/commons/thumb/2/23/Blue_Marble_2002.png/3840px-Blue_Marble_2002.png (3840x1920 Wikimedia render, resized locally to 2048x1024)
- Licence: quote from the page: "This file is in the public domain in the United States because it was solely created by NASA"; metadata LicenseShortName "Public domain".
- Original size: 43,200 x 21,600 px (Commons original); downloaded render 3840 x 1920.
- Final size: 2048 x 1024 (JPEG, sips -s format jpeg -z 1024 2048).

## wood.jpg
- Source page: https://polyhaven.com/a/dark_wood
- Direct download URL: https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/dark_wood/dark_wood_diff_1k.jpg (Diffuse, 1K JPG)
- Licence: quote from the page: "CC0" (label "License"); site policy: "Our assets are all licensed as CC0" (https://polyhaven.com/license).
- Original size: 1024 x 1024 px.
- Final size: 1024 x 1024 px (unchanged).

## tiles.jpg
- Source page: https://polyhaven.com/a/brown_floor_tiles
- Direct download URL: https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/brown_floor_tiles/brown_floor_tiles_diff_1k.jpg (Diffuse, 1K JPG)
- Licence: quote from the page: "CC0" (label "License"); site policy as above.
- Original size: 1024 x 1024 px.
- Final size: 1024 x 1024 px (unchanged).

## globe.jpg
- Drawn by tools/gen/globe.py: earth.jpg above, with borders, rivers, countries and cities from Natural Earth
  (https://github.com/nvkelso/natural-earth-vector, geojson/, 2026-12-25).
- Licence: quote from https://www.naturalearthdata.com/about/terms-of-use/: "All versions of Natural Earth raster + vector map
  data found on this website are in the public domain."
- Final size: 4096 x 2048. Its rows are sines of latitudes, not latitudes: the (u, v) the renderer gives a body.

## orange.jpg, plum.jpg, plum-wax.jpg
- Drawn by tools/gen/fruit.py from formulas alone; no source to license.
- Final size: 2048 x 1024, for the (u, v) the renderer gives a body. plum-wax is a :dust picture: its light is the chance that a
  ray meets a grain of wax.
