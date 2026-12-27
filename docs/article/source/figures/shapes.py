"""How near the patches of the built-in shapes are to the surfaces they stand for: the renderer itself makes the patches, formulas
judge them. usage: shapes.py VARIANTS   (the folder variants.sh made); prints a table, writes shapes.json for the figure `shapes`."""
import json, os, subprocess, sys
import numpy as np
import geometry as g

HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.abspath(sys.argv[1])
K = 0.5522847498307936
N = np.linspace(0, 1, 81)


def patches(objects, models=''):
    """The patches (n, 4, 4, 3) that the renderer makes of the :objects of a scene file."""
    file = f'{V}/shapes.scene.edn'
    open(file, 'w').write('{:camera {:from [0 0 9] :at [0 0 0] :vfov 40} :models {%s} :materials {:m {:lambertian [1 1 1]}} :objects [%s]}' % (models, objects))
    out = subprocess.run([f'{V}/patches/boom-rustc', '--scene-file', file, '--output', f'{V}/none.png'], capture_output=True, text=True, cwd=g.REPO).stdout
    rows = [line.split()[1:] for line in out.splitlines() if line.startswith('PATCH')]
    assert rows, out
    return np.array(rows, float).reshape(-1, 4, 4, 3)


def points(P):
    """81 x 81 points of every patch, and the unit normals."""
    u, v = np.meshgrid(N, N, indexing='ij')
    s, su, sv = zip(*(g.at(p, u, v) for p in P))
    n = np.cross(su, sv)
    return np.array(s), n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-300)


def edn(points):
    return '[' + ' '.join('[' + ' '.join(repr(float(x)) for x in p) + ']' for p in points) + ']'


def circle(r):
    """A closed profile: the circle of radius r as four cubics."""
    q = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    out = []
    for k in range(4):
        a, b = np.array(q[k]), np.array(q[(k + 1) % 4])
        out += [r * a, r * (a + K * b), r * (b + K * a)]
    return np.array(out + [out[0]])


def report(name, error, unit):
    print(f'{name:58s} {np.abs(error).max():.2e}   from {np.min(error):+.2e} to {np.max(error):+.2e}   of {unit}')


def deformation(kind, amount, p, c, length):
    """What freeform.rt does to a point, along x."""
    x, y, z = np.moveaxis(p - c, -1, 0)
    if kind == 'bend':
        r = length / amount
        return c + np.stack([(r - y) * np.sin(x / r), r - (r - y) * np.cos(x / r), z], -1)
    if kind == 'twist':
        a = amount * x / length
        return c + np.stack([x, np.cos(a) * y - np.sin(a) * z, np.sin(a) * y + np.cos(a) * z], -1)
    k = 1 + amount * x / length
    return c + np.stack([x, y * k, z * k], -1)


def deformed(name, make, models=''):
    before = patches(make(''), models)
    q = before.reshape(-1, 3); lo, hi = q.min(0), q.max(0); c, length = (lo + hi) / 2, (hi - lo)[0]
    size = (hi - lo).max()
    for kind, key, amounts in ('bend', 'angle', (15, 30, 45, 90)), ('twist', 'angle', (15, 45, 90)), ('taper', 'factor', (0.3, 0.5)):
        for amount in amounts:
            after = patches(make(':deform [{:%s {:axis :x :%s %s}}]' % (kind, key, amount)), models)
            true = deformation(kind, np.radians(amount) if key == 'angle' else amount, points(before)[0], c, length)
            # the distance at the same (u, v), and to the nearest of the true points: the surface is at most as far as the second
            s = points(after)[0]
            same = np.linalg.norm(s - true, axis=-1)
            near = np.array([nearest(a[::4, ::4].reshape(-1, 3), t.reshape(-1, 3)) for a, t in zip(s, true)])
            print(f'{name + ", " + kind + " " + str(amount):58s} same (u, v) {same.max() / size:.2e}   nearest point {near.max() / size:.2e}   of its longest side')


def nearest(a, b):
    return np.sqrt(np.maximum(0, (a * a).sum(1)[:, None] + (b * b).sum(1)[None] - 2 * a @ b.T).min(1))


if __name__ == '__main__':
    at = lambda s: '{:shape %s :material :m}' % s
    # exact ones: the distance from the planes of the solid
    for name, s, size in ('box', ':box :size [1 0.7 0.4]', 1), ('icosahedron', ':icosahedron', 1), ('dodecahedron', ':dodecahedron', 1), ('pyramid', ':pyramid :half 1 :height 1.5', 1), \
            ('star of 10 corners', ':polygon :points ' + edn([[r * np.cos(a), r * np.sin(a), 0] for k in range(10) for r, a in [((1, .4)[k % 2], k * np.pi / 5)]]), 1):
        s, n = points(patches(at(s)))
        m = n[:, 40:41, 40:41]
        report(name + ': from the plane of the patch', ((s - s[:, 40:41, 40:41]) * m).sum(-1), 'its size 1')
    p = patches(at(':extrude :profile %s :height 2' % edn(circle(1))))
    curve = np.array([g.bern(N) @ circle(1)[3 * k:3 * k + 4] for k in range(4)])
    true = np.stack([np.broadcast_to(curve[:, None, :, 0], (4, 81, 81)), np.broadcast_to(2 * N[None, :, None], (4, 81, 81)), np.broadcast_to(curve[:, None, :, 1], (4, 81, 81))], -1)
    report('extrusion of a closed curve, against curve x line', points(p)[0] - true, 'its size 1')
    # round ones: relative to the radius
    s, n = points(patches(at(':cylinder :r 1 :h 2')))
    report('cylinder', np.hypot(s[..., 0], s[..., 2]) - 1, 'the radius')
    away = np.cross(n, np.stack([s[..., 0], 0 * s[..., 0], s[..., 2]], -1))
    report('cylinder: tilt of the normal, in degrees', np.degrees(np.arcsin(np.linalg.norm(away, axis=-1) / np.hypot(s[..., 0], s[..., 2]))), '-')
    report('  control: the same against a radius of 1.001', np.hypot(s[..., 0], s[..., 2]) - 1.001, 'the radius')
    s, _ = points(patches(at(':torus :R 1 :r 0.4')))
    report('torus R 1, r 0.4', np.hypot(np.hypot(s[..., 0], s[..., 2]) - 1, s[..., 1]) - 0.4, 'R')
    box = patches(at(':rounded-box :size [2 1.4 1] :radius 0.25'))
    s, _ = points(box)
    q = np.abs(s) - (np.array([1, .7, .5]) - 0.25)
    error = np.linalg.norm(np.maximum(q, 0), axis=-1) - 0.25
    kinds = np.array([(np.maximum(k, 0) > 1e-6).any((0, 1)).sum() for k in q])
    print('rounded box:', len(box), 'patches; faces, edges, corners:', *[(kinds == k).sum() for k in (1, 2, 3)])
    for k, name in (1, 'faces'), (2, 'edges'), (3, 'corners'):
        report('rounded box, ' + name, error[kinds == k] / 0.25, 'the radius')
    centre = np.sign(s) * (np.array([1, .7, .5]) - 0.25)
    ball = (s - centre) / np.linalg.norm(s - centre, axis=-1, keepdims=True)
    _, n = points(box)
    tilt = np.degrees(np.arccos(np.clip(np.abs((ball * n).sum(-1)), 0, 1)))[kinds == 3][:, 1:-1, 1:-1]   # (one side is a point: no normal there)
    report('rounded box, corners: tilt of the normal, in degrees', tilt, '-')
    # a pipe
    for name, path, true in ('straight', [(0, y, 0) for y in np.linspace(0, 2, 4)], lambda s: np.hypot(s[..., 0], s[..., 2])), \
            ('quarter circle', [(1, 0, 0), (1, K, 0), (K, 1, 0), (0, 1, 0)], lambda s: np.hypot(np.hypot(s[..., 0], s[..., 1]) - 1, s[..., 2])):
        pipe = patches(at(':sweep :profile %s :path %s' % (edn(circle(.2)), edn(path))))
        report(f'pipe of radius 0.2 along a {name} of radius 1', (true(points(pipe)[0]) - 0.2) / 0.2, 'the pipe\'s radius')
    # curves that a patch must contain
    c = [np.array(x, float) for x in ([(0, 0, 0), (0, 1, .4), (0, 2, .4), (0, 3, 0)], [(3, 0, 0), (3.5, 1, -.4), (3.2, 2, -.4), (3, 3, 0)],
                                      [(0, 0, 0), (1, -.3, .8), (2, 0, .8), (3, 0, 0)], [(0, 3, 0), (1, 3.4, -.8), (2, 3, -.8), (3, 3, 0)])]
    p = patches(at(':coons :c0 %s :c1 %s :d0 %s :d1 %s' % tuple(map(edn, c))))
    u, v = np.meshgrid(N, N, indexing='ij'); u, v = u[..., None], v[..., None]
    f = [g.bern(N) @ x for x in c]
    corner = (1 - u) * (1 - v) * c[0][0] + (1 - u) * v * c[0][3] + u * (1 - v) * c[1][0] + u * v * c[1][3]
    formula = (1 - u) * f[0][None] + u * f[1][None] + (1 - v) * f[2][:, None] + v * f[3][:, None] - corner
    report('Coons patch, against Coons\'s formula', points(p)[0][0] - formula, 'its size 3')
    sections = [np.array([(0, x, z) for x, z in ((0, 0), (1, .3 * k), (2, -.4), (3, 0))]) + [k, 0, .3 * k * k] for k in range(4)]
    loft = patches(at(':loft :sections [%s]' % ' '.join(map(edn, sections))))
    ends = max(max(np.abs(loft[k][0] - sections[k]).max(), np.abs(loft[k][3] - sections[k + 1]).max()) for k in range(3))
    slope = max(np.abs((loft[k][3] - loft[k][2]) - (loft[k + 1][1] - loft[k + 1][0])).max() for k in range(2))
    print(f'loft of 4 sections: {len(loft)} patches; from the sections {ends:.1e}; slopes of neighbours differ by {slope:.1e}')
    # a mesh in another basis, against the formula of the uniform cubic B-spline
    rng = np.random.default_rng(1); net = rng.uniform(-1, 1, (4, 4, 3))
    file = f'{V}/spline.rib'
    open(file, 'w').write('WorldBegin\nBasis "b-spline" 1 "b-spline" 1\nPatch "bicubic" "P" [%s]\nWorldEnd\n' % ' '.join(repr(float(x)) for x in net.reshape(-1)))
    p = patches('{:model :s :material :m}', ':s {:rib "%s"}' % file)
    b = np.stack([(1 - N) ** 3, 3 * N ** 3 - 6 * N ** 2 + 4, -3 * N ** 3 + 3 * N ** 2 + 3 * N + 1, N ** 3], -1) / 6
    true = np.einsum('ui,vj,ijk->uvk', b, b, net); got = points(p)[0][0]
    # the renderer moves and scales a model: undo that with two points (or, as the mesh may be read with u and v swapped, two again)
    fit = lambda t: np.abs((got - got[40, 40]) * (np.linalg.norm(t[80, 80] - t[40, 40]) / np.linalg.norm(got[80, 80] - got[40, 40])) - (t - t[40, 40])).max()
    print(f'B-spline mesh from a RIB file, against its formula: {min(fit(true), fit(true.swapaxes(0, 1))):.1e}; control, a net moved by 1e-3: '
          f'{min(fit(true + 1e-3 * np.sin(9 * true)), fit((true + 1e-3 * np.sin(9 * true)).swapaxes(0, 1))):.1e}')
    # deformations
    deformed('box of 6 patches', lambda d: '{:shape :box :size [1 0.2 0.3] :material :m %s}' % d)
    deformed('teapot', lambda d: '{:model :t :material :m %s}' % d, ':t {:bpt "%s/models/teapotrim.bpt" :transform :teapot}' % g.REPO)
    for cells in 1, 2, 4, 8:   # the same box, its long sides cut into cells
        bar = [np.array([[[-.5 + (k + i / 3) / cells, y, -.15 + .1 * j] for j in range(4)] for i in range(4)]) for k in range(cells) for y in (-.1, .1)]
        file = f'{V}/bar.bpt'
        open(file, 'w').write(f'{len(bar)}\n' + ''.join('3 3\n' + ''.join('%r %r %r\n' % tuple(map(float, x)) for x in b.reshape(-1, 3)) for b in bar))
        s = points(patches('{:patches "%s" :material :m :deform [{:bend {:axis :x :angle 90}}]}' % file))[0]
        true = deformation('bend', np.pi / 2, points(bar)[0], np.zeros(3), 1.0)
        print(f'top and bottom of the box in {cells} patches each, bend 90: {np.linalg.norm(s - true, axis=-1).max():.2e}')
    bent = patches('{:shape :box :size [1 0.2 0.3] :material :m :deform [{:bend {:axis :x :angle 90}}]}')
    path = [(0, 0, 0), (1.6, 0, 0), (1.2, 1.6, .5), (2.6, 1.6, 0)]
    pipe = patches(at(':sweep :profile %s :path %s' % (edn(circle(.35)), edn(path))))
    json.dump({'rounded': box.round(6).tolist(), 'kinds': kinds.tolist(), 'bent': bent.round(6).tolist(), 'pipe': pipe.round(6).tolist(), 'path': path},
              open(f'{HERE}/shapes.json', 'w'))
