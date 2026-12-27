#!/usr/bin/env python3
"""models/fruit/{orange,calyx,plum,stem}.bpt: fruit as bicubic Bézier patches, y up, about 1 in radius.
A fruit is a cube blown up to a ball: every face is a grid of patches, and each patch takes the place and the slopes of a
formula at its four corners, so neighbours share their edges and their tangents. The pores of the orange are dents in the
surface itself. models/textures/{orange,plum,plum-wax}.jpg: the colours of the peel and the flesh, and the wax on the plum.
usage: .venv/bin/python tools/gen/fruit.py [FOLDER=models/fruit]"""
import sys
import numpy as np
from PIL import Image

STEP = 1e-4                                    # of the central differences
HERMITE = np.array([[1, 0, 0, 0], [1, 0, 1 / 3, 0], [0, 1, 0, -1 / 3], [0, 1, 0, 0]])   # (p0, p1, p0', p1') -> Bézier


def patches(surface, us, vs):
    """The patches between the grid lines us and vs of surface(u, v), an array function to points (..., 3)."""
    u, v = np.meshgrid(us, vs, indexing='ij')
    at = lambda i, j: surface(u + i * STEP, v + j * STEP)
    place = at(0, 0)
    du, dv = (at(1, 0) - at(-1, 0)) / (2 * STEP), (at(0, 1) - at(0, -1)) / (2 * STEP)
    twist = (at(1, 1) - at(1, -1) - at(-1, 1) + at(-1, -1)) / (4 * STEP * STEP)
    for i, h in enumerate(np.diff(us)):
        for j, k in enumerate(np.diff(vs)):
            corner = lambda a: a[i:i + 2, j:j + 2]
            known = np.concatenate([np.concatenate([corner(place), corner(dv) * k], axis=1),
                                    np.concatenate([corner(du) * h, corner(twist) * h * k], axis=1)])
            yield np.einsum('ab,bcx,dc->adx', HERMITE, known, HERMITE)


def ball(shape, cells):
    """The patches of shape(directions) on a cube of cells x cells patches a face, their outside up (du x dv)."""
    angles = np.linspace(-np.pi / 4, np.pi / 4, cells + 1)
    for axis in range(3):
        for sign in (1, -1):
            def face(u, v):
                d = np.empty(u.shape + (3,))
                d[..., axis], d[..., (axis + 1) % 3], d[..., (axis + 2) % 3] = sign, np.tan(u) * sign, np.tan(v)
                return shape(d / np.linalg.norm(d, axis=-1, keepdims=True))
            yield from patches(face, angles, angles)


def bell(x, width):
    return np.exp(-(x / width) ** 2)


def spread(count, seed):
    """count directions, evenly but not regularly spread: a sunflower, pushed about."""
    k = np.arange(count) + 0.5
    y, turn = 1 - 2 * k / count, k * np.pi * (3 - 5 ** 0.5)
    r = np.sqrt(1 - y * y)
    d = np.stack([r * np.cos(turn), y, r * np.sin(turn)], axis=1)
    d += np.random.default_rng(seed).normal(0, 0.28 * (4 * np.pi / count) ** 0.5, d.shape)
    return d / np.linalg.norm(d, axis=1, keepdims=True)


def waves(d, seed, count, scale):
    """A smooth random height, about 1 high, with bumps about 1 / scale wide."""
    rng = np.random.default_rng(seed)
    k = rng.normal(0, scale, (count, 3))
    return np.cos(d @ k.T + rng.uniform(0, 2 * np.pi, count)).sum(axis=-1) * (2 / count) ** 0.5


def glands(pores):
    """The pores of an orange: their middles, widths and depths."""
    rng, gap = np.random.default_rng(2), (4 * np.pi / pores) ** 0.5
    return spread(pores, 1), gap * rng.uniform(0.26, 0.40, pores), gap * rng.uniform(0.05, 0.13, pores)


def orange(pores):
    centres, width, depth = glands(pores)

    def shape(d):
        flat = d.reshape(-1, 3)
        dents = np.concatenate([(depth * np.exp(-(2 - 2 * part @ centres.T) / width ** 2)).sum(axis=1)
                                for part in np.array_split(flat, max(1, len(flat) // 2000))]).reshape(d.shape[:-1])
        x, y, z = np.moveaxis(d, -1, 0)
        away = np.hypot(x, z) + 2 * (y < 0)                       # from the stem
        turn = np.arctan2(z, x)
        folds = 0.012 * np.cos(7 * turn + 0.6 * np.sin(2 * turn)) * bell(away - 0.2, 0.11)
        r = 1 + 0.012 * waves(d, 3, 40, 2.2) - 0.075 * bell(away, 0.2) + folds - dents * (1 - bell(away, 0.12))
        return d * r[..., None] * [1, 0.93, 1]
    return shape


def plum(d):
    x, y, z = np.moveaxis(d, -1, 0)
    away = np.hypot(x, z) + 2 * (y < 0)
    # the groove runs down one side, from the stem to the tip
    groove = 0.055 * bell(z, 0.10) * (x > 0) * np.clip(x, 0, 1) ** 0.5
    r = 1 + 0.008 * waves(d, 5, 30, 1.6) - 0.20 * bell(away, 0.24) - groove + 0.03 * bell(np.hypot(x, z) + 2 * (y > 0), 0.25)
    return d * r[..., None] * [0.97, 1.13, 0.92]


def octaves(d, seed, scale, count=5):
    """Cloudy noise from about -1 to 1, its largest clouds about 1 / scale wide."""
    return sum(waves(d, seed + k, 40, scale * 2 ** k) * 0.6 ** k for k in range(count)) / 1.8


def smooth(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, part):
    return a + (np.array(b) - a) * part[..., None]


def directions(width, shape, patches):
    """The direction d of the point shape(d) at each pixel of a map for the renderer's (u, v) of a body: the angle about y across,
    the height up, after it has moved the model to radius 1 about the mean of its control points."""
    points = np.concatenate(patches).reshape(-1, 3)
    middle = points.mean(axis=0)
    radius = np.linalg.norm(points - middle, axis=1).max()
    height, turn = 1 - 2 * (np.arange(width // 2)[:, None] + 0.5) / (width // 2), 2 * np.pi * (np.arange(width) + 0.5) / width - np.pi
    y = np.broadcast_to(height, (width // 2, width))
    for _ in range(12):
        r = np.sqrt(1 - y * y)
        d = np.stack([r * np.cos(turn), y, -r * np.sin(turn)], axis=-1)
        y = np.clip(y + height - (shape(d)[..., 1] - middle[1]) / radius, -0.9999, 0.9999)
    return d


def from_stem(d):
    return np.hypot(d[..., 0], d[..., 2]) + 2 * (d[..., 1] < 0)


def dots(d, centres, sizes):
    """1 in the middle of the round dots, 0 outside; d as from `directions`."""
    out = np.zeros(d.shape[:-1])
    for centre, size in zip(centres, sizes):
        rows = np.abs(d[..., 1] - centre[1]).min(axis=1) < 2 * size
        out[rows] = np.maximum(out[rows], np.exp(-((2 - 2 * d[rows] @ centre) / size ** 2) ** 2))
    return out


def plum_maps(width, patches):
    """The colour of the flesh under the skin, and the wax on it (its light = the chance to meet a grain of it)."""
    d, rng = directions(width, plum, patches), np.random.default_rng(8)
    # blue-black, wine red where the sun did not reach, browner at the stem, freckled
    red = smooth(-0.1, 1.1, octaves(d, 20, 1.3) + 0.5 * (0.3 - d[..., 2]))
    flesh = mix(np.array([0.045, 0.011, 0.055]), [0.21, 0.02, 0.045], red)
    flesh = mix(flesh, [0.16, 0.06, 0.02], 0.7 * bell(from_stem(d), 0.22))
    flesh *= (1 + 0.35 * octaves(d, 40, 14, 4))[..., None]
    freckles = dots(d, spread(1500, 3), rng.uniform(0.004, 0.0095, 1500))
    flesh = mix(flesh, [0.36, 0.20, 0.13], 0.55 * freckles)
    # the wax: thick in the groove and at the stem, cloudy, rubbed off where the fruit was touched, with fine scratches
    cover = 0.12 + 0.07 * octaves(d, 60, 2.2) + 0.035 * octaves(d, 70, 20, 4)
    cover += 0.10 * bell(d[..., 2], 0.09) * (d[..., 0] > 0) + 0.08 * bell(from_stem(d), 0.3)
    edge = d + 0.10 * np.stack([octaves(d, s, 6) for s in (80, 90, 100)], axis=-1)
    for centre, size in zip(spread(9, 4), rng.uniform(0.18, 0.42, 9)):
        cover *= 1 - 0.85 * smooth(1.15, 0.7, np.linalg.norm(edge - centre, axis=-1) / size)
    for _ in range(14):
        across, middle = (v / np.linalg.norm(v) for v in rng.normal(0, 1, (2, 3)))
        cover *= 1 - 0.6 * bell(d @ across + 0.01 * waves(d, 7, 9, 3), 0.004) * smooth(0.5, 0.2, np.linalg.norm(d - middle, axis=-1))
    cover *= 1 - 0.5 * freckles
    return flesh, np.clip(cover, 0.004, 0.45)[..., None] * [0.58, 0.70, 1.0]


def orange_map(width, pores, patches):
    """The colour of the peel: yellower and redder parts, glands that show through, green at the stem, a few scars."""
    d = directions(width, lambda d: d * [1, 0.93, 1], patches)     # (without the dents: near enough)
    centres, size, _ = glands(pores)
    peel = mix(np.array([0.94, 0.27, 0.01]), [1.0, 0.41, 0.025], smooth(-0.9, 0.9, octaves(d, 120, 1.5)))
    peel *= (1 + 0.10 * octaves(d, 130, 11, 4))[..., None]
    peel = mix(peel, [0.88, 0.22, 0.006], 0.38 * dots(d, centres, 0.8 * size) * (1 + 0.4 * octaves(d, 150, 5, 2)).clip(0, 1.5))
    peel = mix(peel, [0.55, 0.42, 0.04], 0.55 * bell(from_stem(d), 0.17) * smooth(-0.8, 0.6, octaves(d, 160, 5)))
    scars = smooth(1.15, 1.6, octaves(d, 170, 7)) * smooth(-0.2, 0.8, octaves(d, 180, 40, 2))
    return mix(peel, [0.62, 0.32, 0.08], 0.5 * scars)


def picture(name, light):
    """The JPEG of a map of light, in sRGB."""
    light = np.clip(light, 0, 1)
    srgb = np.where(light <= 0.0031308, 12.92 * light, 1.055 * light ** (1 / 2.4) - 0.055)
    Image.fromarray((255 * srgb + 0.5).astype(np.uint8)).save(name, quality=93, subsampling=0)
    print(name, light.shape)


def tube(path, radius, lobes=0.0):
    """The surface around the curve path(v), v from 0 to 1, of radius(v), closed where the radius is 0."""
    def surface(u, v):
        across = np.stack([np.cos(u), 0 * u, -np.sin(u)], axis=-1)
        return path(v) + across * (radius(v) * (1 + lobes * np.cos(5 * u)))[..., None]
    return surface


def write(name, patches):
    patches = list(patches)
    with open(name, 'w') as f:
        f.write(f'{len(patches)}\n')
        for patch in patches:
            f.write('3 3\n' + ''.join('%.5f %.5f %.5f\n' % tuple(p) for p in patch.reshape(16, 3)))
    print(name, len(patches), 'patches')


if __name__ == '__main__':
    folder = sys.argv[1] if len(sys.argv) > 1 else 'models/fruit'
    pores, cells = (int(a) for a in (sys.argv[2:4] or (2600, 28)))
    oranges, plums = list(ball(orange(pores), cells)), list(ball(plum, 10))
    write(f'{folder}/orange.bpt', oranges)
    picture(f'{folder}/../textures/orange.jpg', orange_map(2048, pores, oranges))
    write(f'{folder}/plum.bpt', plums)
    for name, light in zip(['plum', 'plum-wax'], plum_maps(2048, plums)):
        picture(f'{folder}/../textures/{name}.jpg', light)
    around = np.linspace(0, 2 * np.pi, 5)
    bend = lambda v: np.stack([0.35 * v ** 2, 1.6 * v, 0.1 * v ** 2], axis=-1)
    write(f'{folder}/stem.bpt', patches(tube(bend, lambda v: 0.075 - 0.02 * v + 0.05 * bell(1 - v, 0.18)), around, np.linspace(0, 1, 6)))
    # the green button of an orange: a low disc of five lobes
    dome = lambda v: np.stack([0 * v, 0.28 * np.sin(v * np.pi / 2), 0 * v], axis=-1)
    write(f'{folder}/calyx.bpt', patches(tube(dome, lambda v: np.cos(v * np.pi / 2), 0.22), np.linspace(0, 2 * np.pi, 21), np.linspace(0, 1, 5)))
