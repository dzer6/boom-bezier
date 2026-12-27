"""The renderer's own geometry, line for line in numpy (src/bezier/{patch,tile,roots,newton}.rt, src/render/packed.rt), so that
the figures show what the program computes. `python geometry.py` checks it against the program's cell counts (see main)."""
import os
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
TAU, GROW = 1e-3, 0.2


def load(name):
    """The patches of models/NAME.bpt: (n, 4, 4, 3)."""
    words = open(f'{REPO}/models/{name}.bpt').read().split()
    n, at, out = int(words[0]), 1, []
    for _ in range(n):
        out.append(np.array(words[at + 2:at + 50], float).reshape(4, 4, 3)); at += 50
    return np.array(out)


def turn(p, axis, angle):
    a, c, s = np.asarray(axis, float), np.cos(angle), np.sin(angle)
    a = a / np.linalg.norm(a)
    return p * c + np.cross(a, p) * s + a * (p @ a)[..., None] * (1 - c)


def normalised(patches):
    """Centred, with radius 1 (shapes/pose.rt)."""
    q = patches - patches.reshape(-1, 3).mean(0)
    return q / np.linalg.norm(q, axis=-1).max()


def teapot():
    return normalised(turn(turn(load('teapotrim'), (-1, 0, 0), np.pi / 2), (0, 1, 0), np.pi / 4))


def teacup():
    return normalised(turn(load('teacup'), (0, 1, 0), np.pi / 2))


def bern(t):
    t = np.asarray(t, float); s = 1 - t
    return np.stack([s**3, 3 * s * s * t, 3 * s * t * t, t**3], -1)


def dbern(t):
    t = np.asarray(t, float); s = 1 - t
    return np.stack([-3 * s * s, 3 * s * (s - 2 * t), 3 * t * (2 * s - t), 3 * t * t], -1)


def at(P, u, v):
    """S, Su, Sv."""
    f = lambda a, b: np.einsum('...i,...j,ijk->...k', a, b, P)
    return f(bern(u), bern(v)), f(dbern(u), bern(v)), f(bern(u), dbern(v))


def blossom(a, b):
    """The matrix that restricts a cubic to [a, b]."""
    def b3(r, s, t):
        out = np.zeros(4)
        for m in range(8):
            w, k = 1.0, 0
            for bit, x in enumerate((r, s, t)):
                one = m >> bit & 1
                w *= x if one else 1 - x; k += one
            out[k] += w
        return out
    return np.array([b3(a, a, a), b3(a, a, b), b3(a, b, b), b3(b, b, b)])


def restrict(P, u0, v0, wu, wv=None):
    wv = wu if wv is None else wv
    return np.einsum('ai,bj,ij...->ab...', blossom(u0, u0 + wu), blossom(v0, v0 + wv), P)


def flatness(P):
    t = np.arange(4) / 3
    a = np.stack([1 - t, t], -1)
    corners = P[np.ix_([0, 3], [0, 3])]
    return np.linalg.norm(P - np.einsum('ia,jb,abk->ijk', a, a, corners), axis=-1).max()


def flat_limit(patches, scale):
    """render/packed.rt: flatness_limit; the size counts as one between 0.4 and 2."""
    size = np.linalg.norm(patches - patches.reshape(-1, 3).mean(0), axis=-1).max() * scale
    return TAU / scale * size / np.clip(size, 0.4, 2.0)


def quadtree(P, flat, levels=6, cell=(0.0, 0.0, 1.0), depth=0):
    """The leaves (u0, v0, w, depth)."""
    if depth == levels or not flatness(restrict(P, *cell)) > flat:
        return [(*cell, depth)]
    u, v, h = cell[0], cell[1], cell[2] / 2
    return [leaf for q in [(u, v, h), (u + h, v, h), (u, v + h, h), (u + h, v + h, h)] for leaf in quadtree(P, flat, levels, q, depth + 1)]


class Tile:
    def __init__(self, P, cell):
        u0, v0, w = cell; size = 1 + 2 * GROW
        grown = restrict(P, u0 - GROW * w, v0 - GROW * w, size * w)
        c, su, sv = at(grown, 0.5, 0.5)
        self.C, self.A, self.B = c, su / size, sv / size
        own, k = restrict(P, *cell), np.arange(4) / 3 - 0.5
        lin = c + k[:, None, None] * self.A + k[None, :, None] * self.B
        r = 1e-6 * (1 + sum(np.linalg.norm(x) for x in (c, su, sv)))
        self.off = np.linalg.norm(own - lin, axis=-1).max() + r
        bu = np.linalg.norm(3 * (grown[1:] - grown[:-1]) - su, axis=-1).max()
        bv = np.linalg.norm(3 * (grown[:, 1:] - grown[:, :-1]) - sv, axis=-1).max()
        self.bend = 0.5 * (bu + bv) + r

    def verdict(self, o, d):
        """'none' | 'one' | 'unknown', the crossing (s, t) with the plane and the half sizes that `off` and `bend` add there."""
        q, au, av = o - self.C, np.cross(d, self.B), np.cross(self.A, d)
        det = self.A @ au
        st = np.array([q @ au, q @ av]) / det
        reach = np.array([np.linalg.norm(au), np.linalg.norm(av)]) / abs(det)
        off, bend = self.off * reach, self.bend * reach
        if (abs(st) > 0.5 + off).any():
            v = 'none'
        elif (abs(st) < 0.5 + GROW - bend).all():
            v = 'one'
        else:
            v = 'unknown'
        return v, st, off, bend


def planes(d):
    d = d / np.linalg.norm(d)
    e = np.zeros(3); e[np.argmin(abs(d))] = 1
    n1 = np.cross(d, e); n1 /= np.linalg.norm(n1)
    return n1, np.cross(d, n1)


def project(P, o, d):
    """The net of g: (4, 4, 2)."""
    n1, n2 = planes(d)
    return np.stack([(P - o) @ n1, (P - o) @ n2], -1)


def krawczyk(G):
    """On the unit square: (verdict, centre of K, half sizes of K)."""
    du, dv = 3 * (G[1:] - G[:-1]), 3 * (G[:, 1:] - G[:, :-1])
    b3, b2 = np.array([1, 3, 3, 1]) / 8, np.array([1, 2, 1]) / 4
    value = np.einsum('i,j,ijk->k', b3, b3, G)
    J = np.stack([np.einsum('i,j,ijk->k', b2, b3, du), np.einsum('i,j,ijk->k', b3, b2, dv)], -1)
    det = np.linalg.det(J); scale = abs(J[0]).sum() * abs(J[1]).sum()
    if not abs(det) > 1e-12 * scale:
        return 'unknown', None, None
    Y = np.linalg.inv(J); centre = 0.5 - Y @ value
    lo = np.stack([du.reshape(-1, 2).min(0), dv.reshape(-1, 2).min(0)], -1)
    hi = np.stack([du.reshape(-1, 2).max(0), dv.reshape(-1, 2).max(0)], -1)
    half = np.zeros(2)
    for axis in range(2):
        for col in range(2):
            a = sorted(Y[axis, 0] * np.array([lo[0, col], hi[0, col]])); b = sorted(Y[axis, 1] * np.array([lo[1, col], hi[1, col]]))
            delta = float(axis == col)
            half[axis] += 0.5 * max(abs(delta - a[1] - b[1]), abs(delta - a[0] - b[0]))
    pad = 1e-13 * abs(Y).sum(1)
    if (centre - half > 1 + 1e-6 + pad).any() or (centre + half < -1e-6 - pad).any():
        return 'none', centre, half
    if (centre - half >= 0).all() and (centre + half <= 1).all():
        return 'one', centre, half
    return 'unknown', centre, half


def halve(G, in_u):
    a = blossom(0, .5), blossom(.5, 1)
    return [np.einsum('ai,ij...->aj...' if in_u else 'bj,ij...->ib...', m, G) for m in a]


def cell_roots(G, area=(0., 0., 1., 1.), uneven=64.0, most=12288, pad=1e-13):
    """roots.rt: cell_roots. Returns the estimates and every sub-cell looked at: (level, area, fate)."""
    level, found, seen, depth, splits = [(G, area)], [], [], 0, 0
    while level:
        nxt = []
        for g, (u, v, w, h) in level:
            splits += depth > 0
            lo, hi = g.reshape(-1, 2).min(0), g.reshape(-1, 2).max(0)
            if (lo > pad).any() or (hi < -pad).any():
                seen.append((depth, (u, v, w, h), 'hull')); continue
            if (hi - lo <= 2 * pad).all():
                seen.append((depth, (u, v, w, h), 'one')); found.append((u + w / 2, v + h / 2)); continue
            verdict, c, _ = krawczyk(g)
            if verdict != 'unknown':
                seen.append((depth, (u, v, w, h), verdict))
                if verdict == 'one':
                    found.append((u + c[0] * w, v + c[1] * h))
                continue
            if splits >= most or max(w, h) < 1e-7:
                seen.append((depth, (u, v, w, h), 'given up')); found.append((u + w / 2, v + h / 2)); continue
            seen.append((depth, (u, v, w, h), 'split'))
            by_u, by_v = abs(3 * (g[1:] - g[:-1])).max(), abs(3 * (g[:, 1:] - g[:, :-1])).max()
            longer = uneven if w > h else 1 / uneven if w < h else 1.0
            if longer * by_u > by_v:
                a, b = halve(g, True); nxt += [(a, (u, v, w / 2, h)), (b, (u + w / 2, v, w / 2, h))]
            else:
                a, b = halve(g, False); nxt += [(a, (u, v, w, h / 2)), (b, (u, v + h / 2, w, h / 2))]
        level = nxt; depth += 1
    return found, seen


def solve(a, b, c, d):
    with np.errstate(all='ignore'):
        det = lambda x, y, z: x @ np.cross(y, z)
        return np.array([det(d, b, c), det(a, d, c), det(a, b, d)]) / det(a, b, c)


def refine(P, o, d, est, parts=(1.0, .25, .0625), border=True, clamp=True, refined=1e-12, steps=32):
    """newton.rt: refine. Returns the guesses (u, v, t, |gap|) and how each was reached."""
    cl = (lambda x: np.clip(x, 0, 1)) if clamp else (lambda x: x)
    def nearest(uv):
        s, su, sv = at(P, *uv); t = (s - o) @ d / (d @ d)
        return uv, t, s - o - t * d, su, sv
    def guess(uv, t):
        s, su, sv = at(P, *uv); return uv, t, s - o - t * d, su, sv
    best = nearest(cl(np.array(est, float))); path, how = [best], ['start']
    for _ in range(steps):
        uv, t, gap, su, sv = best
        if abs(gap).max() < refined: break
        x = solve(su, sv, -d, gap)
        if not np.isfinite(x).all(): break
        to, tt = uv - x[:2], t - x[2]
        new = None
        for part in parts:
            g = guess(cl(uv + part * (to - uv)), t + part * (tt - t))
            if g[2] @ g[2] < gap @ gap: new = g, f'{part:g}'; break
        if new is None and border and (cl(to) != to).any():
            held = (to < 0) | (to > 1)
            beside = nearest(np.where(held, np.clip(to, 0, 1), uv))
            if held.all(): g = beside
            else:
                k = int(np.argmin(held)); slope = beside[3 + k]
                along = solve(np.cross(slope, d), slope, -d, beside[2])[1]
                uv2 = beside[0].copy(); uv2[k] = np.clip(uv2[k] - along, 0, 1); g = nearest(uv2)
            if g[2] @ g[2] < gap @ gap: new = g, 'border'
        if new is None: break
        best = new[0]; path.append(best); how.append(new[1])
    return [(*g[0], g[1], np.linalg.norm(g[2])) for g in path], how


if __name__ == '__main__':
    # ch12 holds the teapot and the teacup, each in one rotation; `boom --scene ch12 --ray-stats` prints 47282 parts of quadtrees
    import re
    text = ''.join(open(f'{REPO}/scenes/{s}.scene.edn').read() for s in ('ch12', 'showcase'))
    leaves = inner = 0
    for name, model in [('teapot', teapot()), ('teacup', teacup())]:
        scales = [float(x) for x in re.findall(r':model :%s\b[^}]*?:scale ([\d.]+)' % name, text)]
        for P in model:
            n = len(quadtree(P, flat_limit(model, max(scales)))); leaves += n; inner += (n - 1) // 3
    print('leaves', leaves, 'parts', leaves + inner)
    rng, wrong, count = np.random.default_rng(1), 0, dict(none=0, one=0, unknown=0)
    for _ in range(3000):       # aimed at a known point of a cell: never 'none', and 'one' names that point
        P = teapot()[rng.integers(32)]; w = 2.0 ** -rng.integers(2, 6); cell = (*(rng.integers(1 / w, size=2) * w), w)
        st = rng.random(2); x = at(P, cell[0] + st[0] * w, cell[1] + st[1] * w)[0]; d = rng.normal(size=3); d /= np.linalg.norm(d)
        v, got, *_ = Tile(P, cell).verdict(x - 3 * d, d); count[v] += 1
        wrong += v == 'none' or v == 'one' and np.abs(got + .5 - st).max() > .5
    print('tile:', count, 'wrong', wrong)
