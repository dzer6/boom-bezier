"""Looks for the two rays of the figure `newton` among random ones and keeps them in newton-cases.json: (a) a line through two near points
of a folded sheet that whole Newton steps lose and shorter ones find, (b) a ray that almost touches a wavy patch in a point of its border."""
import json, os, time
import numpy as np
import geometry as g

to = np.array([-1., 1, -1, 1])
SHEET = np.array([[[to[i], to[j], .01 * ((i * j) % 3)] for j in range(4)] for i in range(4)])
WAVY = np.array([[[i / 3, j / 3, .2 * ((3 * i + 5 * j + i * j) % 7)] for j in range(4)] for i in range(4)], float)

if __name__ == '__main__':
    rng, best, end, n = np.random.default_rng(2), None, time.time() + 240, 0
    while time.time() < end:
        size = 10. ** -rng.integers(0, 3); a = rng.random(2); b = np.clip(a + (rng.random(2) - .5) * size, 0, 1); n += 1
        p, q = g.at(SHEET, *a)[0], g.at(SHEET, *b)[0]; d = q - p; o = p - d
        if np.linalg.norm(d) < 1e-3: continue
        found, seen = g.cell_roots(g.project(SHEET, o, d), most=300)
        if len(seen) > 300: continue
        for est in found:
            full = g.refine(SHEET, o, d, est, parts=(1.,), border=False)[0]; part, how = g.refine(SHEET, o, d, est)
            if full[-1][3] > 1e-6 and part[-1][3] < 1e-11 and 'border' not in how:
                p0, p1 = np.array(part[0][:2]), np.array(part[-1][:2]); far = np.linalg.norm(p1 - p0)
                if best is None or far > best[0]: best = far, dict(o=o.tolist(), d=d.tolist(), est=list(map(float, est))); print(n, far, how, full[-1], flush=True)
    a, best, end, k = best, None, time.time() + 200, 0
    while time.time() < end:
        k += 1; x, sine = rng.random(), 10. ** -rng.integers(2, 6)
        u, v = [(0., x), (1., x), (x, 0.), (x, 1.)][k % 4]; s, su, sv = g.at(WAVY, u, v); nn = np.cross(su, sv); nn /= np.linalg.norm(nn)
        w = rng.normal(size=2); l = w[0] * su / np.linalg.norm(su) + w[1] * sv / np.linalg.norm(sv); d = l / np.linalg.norm(l) + sine * nn; o = s - d
        found, seen = g.cell_roots(g.project(WAVY, o, d), most=300)
        for est in found:
            no = g.refine(WAVY, o, d, est, border=False)[0]; yes, how = g.refine(WAVY, o, d, est)
            if no[-1][3] > 1e-8 and yes[-1][3] < 1e-11 and 'border' in how:
                far = np.hypot(yes[0][0] - u, yes[0][1] - v)
                if best is None or far > best[0]: best = far, dict(o=o.tolist(), d=d.tolist(), est=list(map(float, est)), at=[u, v], sine=float(sine)); print(k, far, how, no[-1], yes[-1], flush=True)
    json.dump(dict(sheet=a and a[1], wavy=best and best[1]), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'newton-cases.json'), 'w'), indent=1)
