#!/usr/bin/env python3
"""A desk globe of radius 1 about the origin: models/globe/{ball,brass,ink,collar,wood}.bpt and models/textures/globe.jpg.
In the ball's own space the axis is y. ball, brass and ink are to be tilted by 23.5 degrees about z; collar and wood stand upright.
The map is drawn for the renderer's (u, v) of a body: longitude across, the sine of the latitude up.
Its lines come from Natural Earth (public domain): put ne_50m_admin_0_boundary_lines_land, ne_50m_rivers_lake_centerlines,
ne_110m_admin_0_countries and ne_110m_populated_places_simple (.geojson, github.com/nvkelso/natural-earth-vector) into DATA.
usage: .venv/bin/python tools/gen/globe.py DATA [FOLDER=models] [FONTS=/System/Library/Fonts/Supplemental]"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fruit import ball, patches, write

TILT = np.radians(23.44)
WIDTH, FINE = 4096, 2                          # of the map, and how much larger it is drawn

# ---------------------------------------------------------------- the stand


def turned(*sections):
    """Surfaces of revolution about y: each section is a smooth line through (radius, height) points."""
    around = np.linspace(0, 2 * np.pi, 9)
    for section in sections:
        points = np.array(section, float)
        slopes = np.gradient(points, axis=0) if len(points) > 2 else np.repeat(np.diff(points, axis=0), 2, axis=0)

        def surface(turn, v):
            k = np.clip(np.floor(v).astype(int), 0, len(points) - 2)
            t = (v - k)[..., None]
            line = (points[k] * (1 + 2 * t) * (1 - t) ** 2 + slopes[k] * t * (1 - t) ** 2
                    + points[k + 1] * t * t * (3 - 2 * t) + slopes[k + 1] * t * t * (t - 1))
            r, y = line[..., 0], line[..., 1]
            return np.stack([r * np.cos(turn), y, -r * np.sin(turn)], axis=-1)
        yield from patches(surface, around, np.arange(len(points)))


def arm(inner, outer, half, start, end):
    """The meridian: a flat bar bent around the ball, from latitude start to end on the side of x."""
    angles = np.linspace(start, end, 13)
    at = lambda r, a, z: np.stack([r * np.cos(a), r * np.sin(a), z + 0 * r], axis=-1)
    side = lambda z: lambda r, a: at(r, a, z + 0 * r)
    yield from patches(side(half), [inner, outer], angles)
    yield from patches(side(-half), [inner, outer], angles)
    yield from patches(lambda z, a: at(inner + 0 * z, a, z), [-half, half], angles)
    yield from patches(lambda z, a: at(outer + 0 * z, a, z), [-half, half], angles)
    for a in (start, end):
        yield from patches(lambda r, z: at(r, a + 0 * r, z), [inner, outer], [-half, half])


def marks(inner, half):
    """The degrees on both faces of the meridian: a line every 5, longer every 10, longest every 30."""
    for degree in range(-80, 81, 5):
        length = 0.07 if degree % 30 == 0 else 0.045 if degree % 10 == 0 else 0.025
        a, wide = np.radians(degree), 0.0035
        for z in (half + 0.0015, -half - 0.0015):
            yield from patches(lambda r, w: np.stack([r * np.cos(a) - w * np.sin(a), r * np.sin(a) + w * np.cos(a), z + 0 * r], axis=-1),
                               [inner, inner + length], [-wide, wide])


def hours(low, high, y):
    """The 24 lines of the time dial."""
    for hour in range(24):
        a, wide = hour * np.pi / 12, 0.0035 if hour % 6 else 0.007
        yield from patches(lambda r, w: np.stack([r * np.cos(a) - w * np.sin(a), y + 0 * r, r * np.sin(a) + w * np.cos(a)], axis=-1),
                           [low if hour % 6 else low - 0.04, high], [-wide, wide])


def stand(folder):
    write(f'{folder}/ball.bpt', ball(lambda d: d, 6))
    knob = [[0.0, 1.30], [0.022, 1.29], [0.034, 1.262], [0.022, 1.234], [0.016, 1.22], [0.04, 1.205], [0.045, 1.19], [0.04, 1.17]]
    brass = [*arm(1.06, 1.16, 0.028, -np.pi / 2 - 0.05, np.pi / 2 + 0.05),
             *turned(knob, [[0.022, 1.17], [0.022, 0.99]],                              # finial and axis, north
                     [[0.21, 1.004], [0.215, 1.010], [0.21, 1.016]], [[0.21, 1.016], [0.02, 1.022]], [[0.21, 1.004], [0.20, 0.97]],   # dial
                     [[0.022, -0.99], [0.022, -1.17]],                                  # axis, south
                     [[0.04, -1.16], [0.045, -1.18], [0.035, -1.205], [0.0, -1.215]])]
    write(f'{folder}/brass.bpt', brass)
    write(f'{folder}/ink.bpt', [*marks(1.06, 0.028), *hours(0.155, 0.205, 1.0195)])
    # upright, under the lowest point of the meridian
    write(f'{folder}/collar.bpt', turned([[0.0, -1.13], [0.05, -1.135], [0.075, -1.16], [0.07, -1.19], [0.05, -1.21]],
                                         [[0.05, -1.21], [0.085, -1.225], [0.09, -1.24], [0.085, -1.255]]))
    write(f'{folder}/wood.bpt', turned(
        [[0.075, -1.25], [0.07, -1.29], [0.10, -1.34], [0.115, -1.375], [0.09, -1.41], [0.085, -1.43], [0.16, -1.465], [0.34, -1.495], [0.47, -1.515]],
        [[0.47, -1.515], [0.50, -1.525], [0.505, -1.54], [0.49, -1.555]],
        [[0.49, -1.555], [0.56, -1.565], [0.585, -1.59], [0.58, -1.62]], [[0.58, -1.62], [0.0, -1.62]]))


# ---------------------------------------------------------------- the map

class Map:
    def __init__(self, earth):
        self.w, self.h = WIDTH * FINE, WIDTH // 2 * FINE
        photo = Image.open(earth).convert('RGB')
        # the rows of the photo are latitudes, those of the map their sines
        rows = np.degrees(np.arcsin(1 - 2 * (np.arange(self.h // FINE) + 0.5) / (self.h // FINE)))
        a = np.asarray(photo.resize((self.w // FINE, photo.height), Image.LANCZOS)).astype(float)
        a = a[np.clip(((90 - rows) / 180 * photo.height).astype(int), 0, photo.height - 1)]
        sea = np.clip(1 - np.abs(a - [10, 10, 50]).sum(axis=2, keepdims=True) / 70, 0, 1) ** 0.6
        land = 0.8 * 255 * (a / 255) ** 0.6 + 0.2 * np.array([236, 222, 184])
        self.image = Image.fromarray(np.uint8(sea * [92, 146, 178] + (1 - sea) * land)).resize((self.w, self.h), Image.BICUBIC)
        self.pen = ImageDraw.Draw(self.image, 'RGBA')
        self.taken = []                        # the boxes of the words so far

    def xy(self, lon, lat):
        return (lon + 180) / 360 * self.w, (1 - np.sin(np.radians(lat))) / 2 * self.h

    def line(self, points, colour, width, dash=None):
        """A line through (lon, lat) points; dash = points drawn, points left out."""
        points = [tuple(p[:2]) for p in points]
        step = sum(dash) if dash else len(points)
        for k in range(0, len(points), step):
            part = points[k:k + dash[0] + 1] if dash else points
            run = [part[0]]
            for a, b in zip(part, part[1:]):
                if abs(a[0] - b[0]) > 180:
                    self.stroke(run, colour, width); run = []
                run.append(b)
            self.stroke(run, colour, width)

    def stroke(self, run, colour, width):
        if len(run) > 1:
            self.pen.line([self.xy(*p) for p in run], fill=colour, width=round(width * FINE), joint='curve')

    def dot(self, lon, lat, size, colour):
        """A round dot on the ball: size in degrees."""
        x, y = self.xy(lon, lat)
        c = max(np.cos(np.radians(lat)), 0.05)
        rx, ry = size / 360 * self.w / c, np.radians(size) * c * self.h / 2
        self.pen.ellipse([x - rx, y - ry, x + rx, y + ry], fill=colour)

    def text(self, lon, lat, words, font, degrees, colour):
        """Words `degrees` high about a place, stretched so that they look right on the ball; none on top of others."""
        size = 96
        f = ImageFont.truetype(font, size)
        x0, y0, x1, y1 = f.getbbox(words)
        ink = Image.new('L', (x1 - x0 + 4, y1 - y0 + 4)); ImageDraw.Draw(ink).text((2 - x0, 2 - y0), words, font=f, fill=255)
        c = np.cos(np.radians(lat))
        each = degrees / size
        w, h = ink.width * each / 360 * self.w / c, np.radians(ink.height * each) * c * self.h / 2
        ink = ink.resize((max(1, round(w)), max(1, round(h))), Image.LANCZOS)
        x, y = self.xy(lon, lat)
        box = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
        if any(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3] for b in self.taken):
            return
        self.taken.append(box)
        self.image.paste(Image.new('RGB', ink.size, colour), (round(x - w / 2), round(y - h / 2)), ink)


def lines(data, name):
    for feature in json.load(open(f'{data}/{name}.geojson'))['features']:
        g = feature['geometry']
        for part in ([g['coordinates']] if g['type'] == 'LineString' else g['coordinates']):
            yield feature['properties'], part


def sun(day):
    """Where the sun stands at mean noon: (minutes the sundial is fast, declination in degrees)."""
    b = 2 * np.pi * (day - 81) / 365
    return 9.87 * np.sin(2 * b) - 7.53 * np.cos(b) - 1.5 * np.sin(b), np.degrees(np.arcsin(np.sin(TILT) * np.sin(b)))


def draw(data, textures, fonts):
    m = Map(f'{textures}/earth.jpg')
    ink, gold, red = (40, 34, 30), (214, 168, 66), (176, 44, 36)
    for props, part in lines(data, 'ne_50m_rivers_lake_centerlines'):
        if props['scalerank'] <= 4:
            m.line(part, (70, 120, 160, 255), 1.2)
    for _, part in lines(data, 'ne_50m_admin_0_boundary_lines_land'):
        m.line(part, (150, 40, 50, 230), 2.0)
    # the grid, every 15 degrees; the meridians end at 80 but for every sixth
    fine = np.arange(-180, 180.5, 0.5)
    for lon in range(-180, 180, 15):
        m.line([(lon, lat) for lat in np.arange(-90 if lon % 90 == 0 else -80, (90 if lon % 90 == 0 else 80) + 1)], (*ink, 150), 1.6)
    for lat in range(-75, 90, 15):
        m.line([(lon, lat) for lon in fine], (*ink, 150), 1.6)
    m.line([(0, lat) for lat in range(-90, 91)], (*ink, 230), 3)
    m.line([(lon, 0) for lon in fine], (*red, 255), 5)
    for lat in (-66.56, -23.44, 23.44, 66.56):
        m.line([(lon, lat) for lon in fine], (*red, 235), 2.6, (4, 3))
    # the ecliptic, and the analemma in the empty Pacific with a dot at the start of every month
    m.line([(lon, np.degrees(np.arcsin(np.sin(TILT) * np.sin(np.radians(lon))))) for lon in fine], (*gold, 255), 3.4, (6, 3))
    at = lambda day: (-118 + sun(day)[0] / 2, sun(day)[1])
    m.line([at(day) for day in range(0, 367, 2)], (*ink, 255), 3.4)
    starts = [1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335]
    for day, name in zip(starts, 'JFMAMJJASOND'):
        lon, lat = at(day)
        m.dot(lon, lat, 0.55, (*red, 255))
        m.text(lon + (1.9 if sun(day)[0] > 0 else -1.9), lat, name, f'{fonts}/Georgia.ttf', 1.8, ink)
    plain, italic, bold = (f'{fonts}/Georgia{style}.ttf' for style in ('', ' Italic', ' Bold'))
    white = (236, 243, 246)
    for lon, lat, words, size in [(-150, 32, 'NORTH PACIFIC', 4.6), (-150, 25.8, 'OCEAN', 4.6), (-140, -36, 'SOUTH PACIFIC', 4.6), (-140, -42, 'OCEAN', 4.6),
                                  (-42, 34, 'NORTH ATLANTIC', 4.2), (-42, 28, 'OCEAN', 4.2), (-14, -28, 'SOUTH ATLANTIC', 4.0), (-14, -34, 'OCEAN', 4.0),
                                  (80, -30, 'INDIAN OCEAN', 4.6), (30, -59, 'SOUTHERN OCEAN', 4.0), (-90, 25, 'Gulf of Mexico', 1.8),
                                  (-75, 15.5, 'Caribbean Sea', 1.9), (165, 39, 'PACIFIC', 4.0), (-5, 81, 'ARCTIC OCEAN', 3.0)]:
        m.text(lon, lat, words, italic, size, white)
    for lat, words in [(1.6, 'EQUATOR'), (25, 'Tropic of Cancer'), (-22, 'Tropic of Capricorn'), (68, 'Arctic Circle'), (-65, 'Antarctic Circle')]:
        for lon in (-165, -28, 65):
            m.text(lon, lat, words, italic, 1.6, red)
    for feature in sorted(json.load(open(f'{data}/ne_110m_admin_0_countries.geojson'))['features'], key=lambda f: (f['properties']['LABELRANK'], -f['properties']['POP_EST'])):
        p = feature['properties']
        if p['LABELRANK'] <= 3 and p['NAME'] != 'Antarctica':
            big = {1: 3.0, 2: 2.6}.get(p['LABELRANK'], 1.7)
            m.text(p['LABEL_X'], p['LABEL_Y'], p['NAME'].upper(), bold, big * (0.75 if len(p['NAME']) > 12 else 1), ink)
    for feature in json.load(open(f'{data}/ne_110m_populated_places_simple.geojson'))['features']:
        p, (lon, lat) = feature['properties'], feature['geometry']['coordinates']
        if p['worldcity'] or p['megacity']:
            m.dot(lon, lat, 0.45, (*red, 255))
            m.text(lon + 0.35 * len(p['name']) + 1, lat - 0.9, p['name'], plain, 1.2, ink)
    m.image.resize((WIDTH, WIDTH // 2), Image.LANCZOS).save(f'{textures}/globe.jpg', quality=88)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    data, folder, fonts = (sys.argv[1:] + ['models', '/System/Library/Fonts/Supplemental'][len(sys.argv) - 2:])[:3]
    os.makedirs(f'{folder}/globe', exist_ok=True)
    stand(f'{folder}/globe')
    draw(data, f'{folder}/textures', fonts)
