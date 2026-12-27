"""Patches and trees: patch, shapes, quadtree, tree4, copies."""
import json
from style import *

def patch():
    fig, (a, b) = plt.subplots(1, 2, figsize=(COLUMN, 1.75), gridspec_kw=dict(width_ratios=[1.05, 1], left=0, right=1, top=.92, bottom=0.01, wspace=.02))
    T, eye = g.teapot(), Eye(20, 25)
    eye1 = Eye(*VIEW1)
    P = T[VIEW1_PATCH]
    facets(a, eye1, quads(P, 24), SKY)
    for k in np.linspace(0, 1, 5):
        t = np.linspace(0, 1, 40)
        a.plot(*eye1(curve(P, k, t)).T, color=BLUE, lw=.5, zorder=2); a.plot(*eye1(curve(P, t, k)).T, color=BLUE, lw=.5, zorder=2)
    net = eye1(P)
    a.add_collection(LineCollection([net[i] for i in range(4)] + [net[:, j] for j in range(4)], colors=RED, linewidths=.9, zorder=3))
    a.plot(*net.reshape(-1, 2).T, 'o', color='w', mec=RED, mew=.9, ms=3.4, zorder=4)
    on = net[[0, 0, 3, 3], [0, 3, 0, 3]]
    a.plot(*on.T, 'o', color=RED, ms=3.4, zorder=5)
    for (i, j), off in LABELS.items():
        a.annotate(f'$P_{{{i}{j}}}$', net[i, j], xytext=off, textcoords='offset points', fontsize=7.5, color=INK, ha='center', va='center')
    bare(a); a.margins(.1); a.set_ylim(a.get_ylim()[0], a.get_ylim()[1] + .06); title(a, '(a) one patch and its net')
    q = [quads(p, 7) for p in T]
    tone = [[SKY, '#F2C879', '#A9D8C6', '#E3B7CF'][k % 4] for k in range(32)]
    facets(b, eye, np.concatenate(q), np.repeat(tone, 49))
    bare(b); b.autoscale(); b.margins(.02); title(b, '(b) the teapot: 32 patches')
    save(fig, 'patch')


VIEW1, VIEW1_PATCH = (38, 30), 2
LABELS = {(0, 0): (10, 5), (3, 3): (0, -8), (0, 3): (0, 8), (3, 0): (-10, 0)}


def shapes():
    """The patches of (b), (c) and (d) come from the renderer (shapes.py wrote them)."""
    made = json.load(open(f'{HERE}/shapes.json')); K = 0.5522847498
    fig = plt.figure(figsize=(PAGE, 1.95))
    a, b, c, d = (fig.add_axes([x, 0, w, .86]) for x, w in ((0, .2), (.2, .21), (.415, .2), (.625, .18)))
    e = fig.add_axes([.86, .2, .13, .62])
    tones = [SKY, '#F2C879', '#A9D8C6', '#E3B7CF']

    def draw(ax, eye, P, colours, n=12):
        q = [quads(p, n) for p in P]
        facets(ax, eye, np.concatenate(q), np.repeat(np.array(colours, object), n * n))

    # a vase: two segments of profile, four patches each
    eye = Eye(20, 24)
    profile = np.array([(.42, 0), (.95, .25), (.95, .85), (.45, 1.15), (.22, 1.32), (.22, 1.5), (.5, 1.75)])
    q = np.array([(1, 0), (0, 1), (-1, 0), (0, -1)], float); P, tone = [], []
    for k in range(2):
        for r in range(4):
            m, n = q[r], q[(r + 1) % 4]; ring = np.array([m, m + K * n, n + K * m, n])
            P.append([[(p[0] * x, p[1], p[0] * z) for p in profile[3 * k:3 * k + 4]] for x, z in ring]); tone.append(tones[(r + k) % 4])
    draw(a, eye, np.array(P), tone)
    side = np.stack([profile[:, 0], profile[:, 1], 0 * profile[:, 0]], 1)
    flat = eye(side @ np.array([[np.cos(.35), 0, np.sin(.35)], [0, 1, 0], [-np.sin(.35), 0, np.cos(.35)]])) + [1.42, .12]
    line = np.concatenate([g.bern(np.linspace(0, 1, 30)) @ flat[3 * k:3 * k + 4] for k in range(2)])
    a.plot(*flat.T, color=RED, lw=.7, ls=':'); a.plot(*line.T, color=RED, lw=1.4); a.plot(*flat.T, 'o', color='w', mec=RED, mew=.9, ms=2.8, zorder=4)
    axis = eye([[0, 1.55, 0], [0, 2.25, 0]]); a.plot(*axis.T, color=INK, lw=.7, ls='-.')
    a.annotate('', axis[1] + [.3, -.12], axis[1] + [-.3, -.12], arrowprops=dict(arrowstyle='-|>', connectionstyle='arc3,rad=.5', color=INK, lw=.7, mutation_scale=6))
    fig.text(0, .92, '(a) a profile turned')

    # a profile moved along a path
    eye = Eye(-12, 28); pipe = np.array(made['pipe']); path = np.array(made['path'], float)
    draw(b, eye, pipe, tones, 16)
    p2 = eye(path); b.plot(*p2.T, color=RED, lw=.7, ls=':', zorder=5); b.plot(*(g.bern(np.linspace(0, 1, 40)) @ p2).T, color=RED, lw=1.4, zorder=5)
    b.plot(*p2.T, 'o', color='w', mec=RED, mew=.9, ms=2.8, zorder=6)
    for i in range(4):   # the four copies of the profile's control points
        ring = np.concatenate([p[i, :3] for p in pipe]); ring = eye(np.concatenate([ring, ring[:1]]))
        b.plot(*ring.T, color=BLUE, lw=.6, zorder=4)
    fig.text(.205, .92, '(b) a profile moved')

    eye = Eye(28, 28); box = np.array(made['rounded'])
    draw(c, eye, box, [{1: SKY, 2: '#F2C879', 3: '#D98C6A'}[k] for k in made['kinds']], 10)
    fig.text(.42, .92, '(c) a rounded box')

    # the bent box, seen from the side
    long = [p for p in np.array(made['bent']) if np.ptp(p[..., 2]) > .1 and np.ptp(p[..., 0]) > .3][:2]
    t = np.linspace(0, 1, 60); lines, r = [], 4 / np.pi   # (:size are half sides)
    for P in long:
        net = P[:, 0, :2] if np.ptp(P[:, 0, 0]) > .3 else P[0, :, :2]
        lines.append(g.bern(t) @ net)
        d.plot(*net.T, 'o', color='w', mec=RED, mew=.9, ms=2.8, zorder=5); d.plot(*net.T, color=RED, lw=.6, ls=':', zorder=4)
    edge = np.concatenate([lines[0], lines[1][::-1]] if np.linalg.norm(lines[0][-1] - lines[1][-1]) < .3 else [lines[0], lines[1]])
    d.add_patch(Polygon(edge, fc=SKY, ec=BLUE, lw=.8, alpha=.75))
    for y in -.2, .2:
        w = (t - .5) * np.pi / 2; d.plot((r - y) * np.sin(w), r - (r - y) * np.cos(w), color=INK, lw=.8, ls='--', zorder=3)
    d.add_patch(Rectangle((-1, -1.05), 2, .4, fc=PALE, ec=GREY, lw=.7))
    for y in -1.05, -.65:
        d.plot(np.linspace(-1, 1, 4), [y] * 4, 'o', color='w', mec=RED, mew=.9, ms=2.8, zorder=5)
    arrow(d, (0, -.58), (0, -.27), INK, .8)
    fig.text(.625, .92, r'(d) a box bent by 90$^\circ$')

    curve2 = g.bern(t) @ np.array([(1, 0), (1, K), (K, 1), (0, 1)])
    e.plot(np.degrees(np.arctan2(curve2[:, 1], curve2[:, 0])), (np.hypot(*curve2.T) - 1) * 1e4, color=BLUE)
    e.axhline(0, color=INK, lw=.6, ls='--'); e.set(xticks=[0, 45, 90], xlim=(0, 90), yticks=[0, 1, 2, 3], ylim=(-.3, 3)); e.set_xlabel('angle (degrees)', labelpad=1)
    e.set_ylabel(r'error $\times10^4$', labelpad=2); fig.text(.825, .92, '(e) a quarter circle')
    for ax in a, b, c, d:
        bare(ax); ax.autoscale(); ax.margins(.06)
    save(fig, 'shapes')


def quadtree():
    T = g.teapot()
    fig = plt.figure(figsize=(PAGE, 2.15))
    a = fig.add_axes([0, 0.02, .40, .88]); b = fig.add_axes([.435, .12, .225, .74]); c = fig.add_axes([.735, .2, .26, .62])
    eye, ramp = Eye(20, 25), ['#FFFFFF', '#EAF2F9', '#CFE2F1', '#A9CDE6', '#CFE2F1', '#7DB3DA', '#1F6FB0']
    q, col = [], []
    for P in T:
        for (u, v, w, d) in g.quadtree(P, 0.02):
            n = 1 if d > 3 else 2 if d > 2 else 4 if d > 1 else 8
            f = quads(P, n, (u, v, w, w)); q.append(f); col += [ramp[d]] * len(f)
    facets(a, eye, np.concatenate(q), col, lw=.1)
    # the borders of the cells that face the eye
    for P in T:
        for (u, v, w, d) in g.quadtree(P, 0.02):
            s, su, sv = g.at(P, u + w / 2, v + w / 2)
            n = np.cross(su, sv)
            if visible(T, eye, s):
                t = np.linspace(0, w, 7)
                loop = np.concatenate([curve(P, u + t, v), curve(P, u + w, v + t), curve(P, u + w - t, v + w), curve(P, u, v + w - t)])
                a.plot(*eye(loop).T, color=INK, lw=.25, zorder=3)
    bare(a); a.autoscale(); a.margins(.01); title(a, r'(a) the cells on the surface ($\tau_m=0.02$, for the eye)')
    flat = g.flat_limit(T, 1.9)
    leaves = max((g.quadtree(P, flat) for P in T), key=lambda leaves: min(np.bincount([l[3] for l in leaves], minlength=7)[4:]))
    for (u, v, w, d) in leaves:
        b.add_patch(Rectangle((u, v), w, w, fc=ramp[d], ec=INK, lw=.25))
    b.set(xlim=(0, 1), ylim=(0, 1), xticks=[0, .5, 1], yticks=[0, .5, 1]); b.set_aspect('equal')
    b.set_xlabel('$u$', labelpad=0); b.set_ylabel('$v$', labelpad=0)
    title(b, f'(b) one patch at the real $\\tau_m$: {len(leaves)} cells')
    counts = np.zeros(7, int)
    for P in T:
        for leaf in g.quadtree(P, flat): counts[leaf[3]] += 1
    bars = c.bar(range(7), counts, color=ramp, ec=INK, lw=.5, width=.75)
    for k, n in enumerate(counts): c.text(k, n + counts.max() * .02, f'{n}', ha='center', fontsize=6.5)
    c.set_ylim(0, counts.max() * 1.14); c.set_xlabel('depth in the quadtree'); c.set_yticks([]); c.spines['left'].set_visible(False)
    title(c, f'(c) the cells of all 32 patches: {counts.sum()}')
    print('quadtree', len(leaves), counts, counts.sum(), 'flat', flat)
    save(fig, 'quadtree')


_front = {}


def visible(T, eye, s):
    """Whether nothing of the model lies in front of the point (by a depth map)."""
    key = id(eye)
    if key not in _front:
        t = (np.arange(300) + .5) / 300
        u, v = np.meshgrid(t, t, indexing='ij')
        pts = np.concatenate([curve(P, u, v).reshape(-1, 3) for P in T])
        xy, z = eye(pts), eye.depth(pts)
        ij = np.floor((xy + 1.2) / .012).astype(int)
        m = np.full((200, 200), -9.); np.maximum.at(m, (ij[:, 0], ij[:, 1]), z); _front[key] = m
    i, j = np.floor((eye(s) + 1.2) / .012).astype(int)
    return eye.depth(s) > _front[key][i, j] - .04


# ---------------------------------------------------------------- the scene's tree

def boxes_of(T):
    out = []
    for P in T:
        for i in range(4):
            for j in range(4):
                q = g.restrict(P, i / 4, j / 4, .25).reshape(-1, 3); out.append((q.min(0), q.max(0)))
    return np.array(out)


def area(b):
    e = b[1] - b[0]; return 2 * (e[0] * e[1] + e[1] * e[2] + e[2] * e[0])


def around(B):
    return np.stack([B[:, 0].min(0), B[:, 1].max(0)])


def sah_split(B):
    """bvh.rt: split. A mask of the first half."""
    c = B.mean(1); lo, hi = c.min(0), c.max(0); k = int(np.argmax(hi - lo))
    bins = np.minimum(((c[:, k] - lo[k]) * 16 / (hi - lo)[k]).astype(int), 15)
    def cost(i):
        l = bins <= i
        return area(around(B[l])) * l.sum() + area(around(B[~l])) * (~l).sum() if l.any() and not l.all() else np.inf
    return bins <= min(range(15), key=cost)


def four(B):
    """The four groups of a node: the part with the largest box is split until there are four."""
    parts = [np.arange(len(B))]
    while len(parts) < 4:
        k = max((k for k in range(len(parts)) if len(parts[k]) > 1), key=lambda k: area(around(B[parts[k]])))
        p = parts.pop(k); m = sah_split(B[p]); parts += [p[m], p[~m]]
    return parts


def tree4():
    T = g.teapot(); c, s_ = np.cos(.785), np.sin(.785); T = T @ np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])
    B = boxes_of(T); B = B[(B[:, 0, 2] <= 0) & (B[:, 1, 2] >= 0)]      # those that the plane of the picture cuts
    eye = Eye(0, 0)
    fig = plt.figure(figsize=(PAGE, 1.75))
    a = fig.add_axes([0, 0, .33, .9]); b = fig.add_axes([.335, 0, .33, .9]); c = fig.add_axes([.68, 0, .32, .9])
    o, d = np.array([-1.25, .5]), np.array([2.5, -.62])
    cols, dash = [BLUE, RED, GREEN, PINK], ['-', '--', '-.', ':']
    def picture(ax, parts, B, all_=None):
        facets(ax, eye, np.concatenate([quads(P, 6) for P in T]), '#DDDDDD')
        ent = []
        for k, p in enumerate(parts):
            lo, hi = around(B[p]); lo, hi = lo[:2], hi[:2]
            ax.add_patch(Rectangle(lo, *(hi - lo), fc=cols[k], alpha=.10, zorder=3)); ax.add_patch(Rectangle(lo, *(hi - lo), fill=False, ec=cols[k], lw=1.2, ls=dash[k], zorder=4))
            t = np.sort(np.stack([(lo - o) / d, (hi - o) / d]), 0); e, l = t[0].max(), t[1].min()
            ent.append(e if e <= l else np.inf)
        ax.plot([o[0], o[0] + d[0]], [o[1], o[1] + d[1]], color=INK, lw=1, zorder=6)
        arrow(ax, o + .97 * d, o + d, zorder=6)
        for n, k in enumerate(np.argsort(ent)):
            if ent[k] < np.inf:
                x = o + ent[k] * d
                ax.plot(*x, 'o', color='w', mec=cols[k], ms=7.5, mew=1.1, zorder=7); ax.text(*x, str(n + 1), ha='center', va='center_baseline', fontsize=6.5, zorder=8)
        bare(ax); ax.set(xlim=(-1.3, 1.3), ylim=(-.78, .82))
        return ent
    parts = four(B); ent = picture(a, parts, B); title(a, '(a) the four boxes of the root')
    for (x, y), t, col in [((-.92, -.66), 'box 1', BLUE), ((-.02, .38), 'box 2', '#A34700'), ((.26, -.66), 'box 3', '#00694D'), ((.98, -.36), 'box 4', '#9C4F7C')]:
        a.text(x, y, t, color=col, fontsize=7, zorder=9)
    k = 2
    sub = B[parts[k]]; picture(b, four(sub), sub); title(b, '(b) the four boxes inside box 3')
    print('tree4', [len(p) for p in parts], ent, 'child', k)
    # (c) the record
    c.set(xlim=(0, 10), ylim=(0, 6.1)); c.set_axis_off(); title(c, '(c) one node, one test')
    rows = [('6 faces', 'four boxes, a face of all\nfour beside each other'), ('entry $t$', '')]
    for j in range(4):
        c.add_patch(Rectangle((2.05 + 1.95 * j, 4.35), 1.75, 1.05, fc=cols[j], alpha=.18)); c.add_patch(Rectangle((2.05 + 1.95 * j, 4.35), 1.75, 1.05, fill=False, ec=cols[j], lw=1, ls=dash[j]))
        c.text(2.92 + 1.95 * j, 4.87, 'box %d' % (j + 1), ha='center', va='center', fontsize=7)
        arrow(c, (2.92 + 1.95 * j, 4.3), (2.92 + 1.95 * j, 3.45), GREY, .7, size=6)
        t = ent[j]
        c.add_patch(Rectangle((2.05 + 1.95 * j, 2.6), 1.75, .8, fill=False, ec=GREY, lw=.7))
        c.text(2.92 + 1.95 * j, 3.0, f'{t:.2f}' if t < np.inf else r'$\infty$ (miss)', ha='center', va='center', fontsize=7)
    c.text(1.85, 4.87, 'boxes', ha='right', va='center', fontsize=7); c.text(1.85, 3.0, 'entry $t$', ha='right', va='center', fontsize=7)
    c.text(5.85, 3.87, 'one slab test in four SIMD lanes', ha='center', va='center', zorder=9, fontsize=7, bbox=dict(fc='w', ec='none', pad=2))
    order = [k for k in np.argsort(ent) if ent[k] < np.inf]
    c.text(1.85, 1.25, 'stack', ha='right', va='center', fontsize=7)
    for n, k in enumerate(order):
        c.add_patch(Rectangle((2.05 + 1.95 * n, .8), 1.75, .9, fc=cols[k], alpha=.18)); c.add_patch(Rectangle((2.05 + 1.95 * n, .8), 1.75, .9, fill=False, ec=cols[k], lw=1, ls=dash[k]))
        c.text(2.92 + 1.95 * n, 1.25, 'box %d' % (k + 1), ha='center', va='center', fontsize=7)
    c.text(2.05, .35, 'nearest entry on top (left); a box that is\nentered behind the nearest hit is dropped', ha='left', va='top', fontsize=7, linespacing=1.0)
    c.set_ylim(-.9, 6.1)
    save(fig, 'tree4')


def copies():
    T = g.teapot(); fig, ax = plt.subplots(figsize=(COLUMN, 1.75)); fig.subplots_adjust(0, 0, 1, 1)
    eye = Eye(0, 12)
    def rot(P, deg):
        a = np.radians(deg); return P @ np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])
    def pot(x, y, s, deg, colour, z=2):
        q = np.concatenate([quads(P, 5) for P in rot(T, deg)]) * s; order = np.argsort(eye.depth(q.mean(1)))
        n = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])
        fill = [shade(colour, n[k], eye) for k in order]
        ax.add_collection(PolyCollection(eye(q[order]) + [x, y], facecolors=fill, edgecolors=fill, linewidths=.1, zorder=z))
    for y, deg, colour, name in [(2.9, 20, SKY, 'turn A'), (1.0, -40, '#F2B96B', 'turn B')]:
        ax.add_patch(FancyBboxPatch((.1, y - .85), 3.75, 1.7, boxstyle='round,pad=0,rounding_size=.12', fc='#F6F6F6', ec=GREY, lw=.7))
        pot(1.02, y - .1, .8, deg, colour); ax.text(1.98, y, f'{name}: stored\nonce: 32 patches,\ntheir quadtrees\nand tiles', fontsize=6.8, va='center', linespacing=1.05)
    for (x, y, s, deg, colour, y0) in [(5.25, 3.35, .5, 20, SKY, 2.9), (6.35, 2.45, .62, 20, SKY, 2.9), (7.5, 3.1, .8, 20, SKY, 2.9), (5.6, 1.3, .6, -40, '#F2B96B', 1.), (7.1, .75, .85, -40, '#F2B96B', 1.)]:
        pot(x, y, s, deg, colour); arrow(ax, (3.85, y0), (x - 1.12 * s, y), GREY, .7, size=6, zorder=1)
    ax.text(6.2, 4.12, 'five objects: a centre and a scale each', ha='center', fontsize=7)
    ax.set(xlim=(0, 8.3), ylim=(0, 4.35)); bare(ax)
    save(fig, 'copies')


if __name__ == '__main__':
    patch(); shapes(); quadtree(); tree4(); copies()
