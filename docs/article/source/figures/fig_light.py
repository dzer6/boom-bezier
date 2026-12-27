"""Everything after the crossing, the pipeline and the measurements: pipeline, start, sphere, numbers, lamps, balls, colour, turn, costs."""
import sys
import mpmath as mp
from PIL import Image
from matplotlib.lines import Line2D
from style import *


def pipeline():
    fig = plt.figure(figsize=(PAGE, 1.62)); ax = fig.add_axes([0, 0, 1, 1]); ax.set(xlim=(0, 70), ylim=(0, 16.2)); ax.set_axis_off()
    def box(x, w, head, text, col, y=5.6, h=8.2):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=.7', fc=col, ec=GREY, lw=.8, alpha=.28)); ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=.7', fill=False, ec=GREY, lw=.8))
        ax.text(x + w / 2, y + h - 1.35, head, ha='center', va='center', fontsize=8.5, weight='bold'); ax.text(x + w / 2, y + (h - 2.4) / 2, text, ha='center', va='center', fontsize=7.3, linespacing=1.12)
    box(.4, 10.8, 'Scene tree', 'four boxes per node;\nitems: spheres, parts\nof patches', SKY); box(14, 10.8, 'Quadtree', 'one per patch, down\nto flat cells; boxes\nof four quarters', SKY)
    box(27.6, 10.8, 'Tile', 'parallelogram with\nerror bounds: none,\none, or undecided', ORANGE); box(41.2, 13, 'Newton', 'shorter steps, steps along\nthe border; accepted only\nwith a gap near rounding', GREEN); box(57, 12.6, 'Path', 'nearest crossing;\nmaterial; next ray,\nsome aimed at lamps', PINK)
    box(27.6, 10.8, 'Fallback search', '', RED, y=.4, h=2.9)
    for a, b, y, t in [(11.2, 14, 9.7, ''), (24.8, 27.6, 9.7, ''), (38.4, 41.2, 9.7, ''), (54.2, 57, 9.7, '')]: arrow(ax, (a + .15, y), (b - .15, y), INK, 1)
    ax.texts[-1].set_position((33, 1.85)); arrow(ax, (33, 5.5), (33, 3.45), INK, 1); ax.text(33.5, 4.45, 'undecided: 10–16 %', fontsize=7, va='center')
    ax.plot([38.4, 47.7], [1.85, 1.85], color=INK, lw=1); arrow(ax, (47.7, 1.85), (47.7, 5.5), INK, 1); ax.text(48.1, 3.1, 'each crossing isolated', fontsize=7, va='center')
    ax.plot([63.3, 63.3, 5.8], [13.95, 15.4, 15.4], color=INK, lw=1); arrow(ax, (5.8, 15.4), (5.8, 13.95), INK, 1); ax.text(34.5, 15.35, 'the next ray, from a start distance relative to the scene', fontsize=7.3, ha='center', va='center', bbox=dict(fc='w', ec='none', pad=1.5))
    save(fig, 'pipeline')


def picture(ax, name, crop=None):
    im = Image.open(f'{HERE}/{name}.png').convert('RGB'); im = im.crop(crop) if crop else im
    ax.imshow(np.asarray(im), interpolation='nearest'); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_visible(True); s.set_color(GREY); s.set_linewidth(.5)


def start():
    fig = plt.figure(figsize=(COLUMN, 2.6)); a = fig.add_axes([.27, .64, .70, .25])
    for y, (name, false, real, limit) in enumerate([('patch,\nin its scale', 1e-9, 1e-6, 1e-8), ('coordinates', 1e-12, 1e-5, 1e-10)]):
        a.barh(-y, np.log10(false) + 15, left=-15, color=RED, height=.5, alpha=.85); a.barh(-y, 0 - np.log10(real), left=np.log10(real), color=BLUE, height=.5, alpha=.85)
        a.plot([np.log10(limit)] * 2, [-y - .38, -y + .38], color=INK, lw=1.6)
        a.text(np.log10(limit) + .15, -y, f'$10^{{{round(np.log10(limit))}}}$', ha='left', va='center', fontsize=7.5)
    a.set_yticks([0, -1], ['× scale of\nthe copy', '× size of the\ncoordinates']); a.tick_params(axis='y', length=0); a.set(xlim=(-15, 0), ylim=(-1.45, .5)); a.set_xticks([-15, -12, -9, -6, -3, 0], [f'$10^{{{k}}}$' for k in (-15, -12, -9, -6, -3)] + ['1'])
    a.text(-14.7, 0, 'false hits', color='w', fontsize=7, va='center'); a.text(-2.9, 0, 'real hits', color='w', fontsize=7, va='center', ha='center')
    fig.text(.01, .985, '(a) distance of the next hit on the same patch, no limit', fontsize=8, va='top')
    for x, name, t in [(.0, 'still-fixed', '(b) fixed limit $t=0.001$'), (.505, 'still-relative', '(c) relative limit')]:
        b = fig.add_axes([x + .002, .0, .492, .44]); picture(b, name); b.set_title(t, loc='left', fontsize=8, pad=2)
    save(fig, 'start')


def sphere():
    fig = plt.figure(figsize=(COLUMN, 1.7)); a = fig.add_axes([0, 0, .42, .88]); b = fig.add_axes([.62, .24, .37, .60])
    t = np.linspace(0, 2 * np.pi, 200); a.plot(np.cos(t), np.sin(t), color=BLUE, lw=1.2); a.add_patch(Polygon(np.stack([np.cos(t), np.sin(t)], 1), fc=SKY, alpha=.18))
    p, q = np.array([np.cos(2.75), np.sin(2.75)]), np.array([np.cos(.55), np.sin(.55)]); m = (p + q) / 2
    arrow(a, p, q + .18 * (q - p) / np.linalg.norm(q - p), INK, 1.1); a.plot([0, m[0]], [0, m[1]], color=GREY, lw=.9, ls='--'); a.plot(0, 0, '.', color=INK, ms=4)
    for x, name, off in [(p, '$\\mathbf{o}$', (-6, 4)), (m, '$t_m$', (2, 6)), (q, '$2t_m$', (11, -4))]: a.plot(*x, 'o', color='w', mec=RED, ms=4, mew=1.1); a.annotate(name, x, xytext=off, textcoords='offset points', ha='center', fontsize=8)
    bare(a); a.set(xlim=(-1.35, 1.5), ylim=(-1.08, 1.25)); a.set_title('(a) the other end', loc='left', fontsize=8, pad=2)
    rng, R = np.random.default_rng(1), 10. ** np.arange(0, 7); worst = []
    for r in R:         # rays that leave the point where another ray met the sphere, as the program computes it
        c = np.array([0, -r, 0]); w = []
        for _ in range(400):
            o1 = np.array([*rng.normal(size=2) * .1, 0]) * [r, 0, 0] + [0, 2, rng.normal()]; d1 = np.array([.1 * rng.normal(), -1., .1 * rng.normal()])
            oc = o1 - c; A, B, C = d1 @ d1, -oc @ d1, oc @ oc - r * r; t1 = (B - np.sqrt(B * B - A * C)) / A; p1 = o1 + t1 * d1
            n = (p1 - c) / r; l = np.cross(n, rng.normal(size=3)); d = l / np.linalg.norm(l) + 1e-3 * n
            oc = p1 - c; A, B, C = d @ d, -oc @ d, oc @ oc - r * r; D = B * B - A * C
            ts = [(B - np.sqrt(D)) / A, (B + np.sqrt(D)) / A] if D > 0 else [0]; w.append(max(0, max(ts)))     # outwards: no hit is right
        worst.append(max(w))
    b.loglog(R, np.maximum(worst, 1e-17), 'o-', color=RED, ms=3); print('sphere', dict(zip(R, worst)))
    b.set_xlabel('radius of the sphere', labelpad=1); b.set_ylabel('false hit at $t$', labelpad=1); b.set_xticks([1, 1e3, 1e6]); b.set_title('(b) the quadratic', loc='left', fontsize=8, pad=2)
    save(fig, 'sphere')


# ---------------------------------------------------------------- random numbers (math/rng.rt)
M = 0xffffffff


def hash32(x):
    x = np.asarray(x, np.uint64) & M; x ^= x >> 16; x = x * 0x7feb352d & M; x ^= x >> 15; x = x * 0x846ca68b & M; return x ^ x >> 16


def reverse(x):
    x = np.asarray(x, np.uint64) & M; out = np.zeros_like(x)
    for k in range(32): out |= (x >> k & 1) << (31 - k)
    return out


def scramble(x, seed):
    x = x ^ x * 0x3d20adea & M; x = x + seed & M; x = x * (seed >> 16 | 1) & M; x = x ^ x * 0x05526c56 & M; return x ^ x * 0x53a22864 & M


def second(x):
    for s, m in [(16, 0xFFFF0000), (8, 0xFF00FF00), (4, 0xF0F0F0F0), (2, 0xCCCCCCCC), (1, 0xAAAAAAAA)]: x = x ^ (x & m) >> s
    return x


def pairs(pixel, pair, n):
    seed = hash32(np.uint64(pixel + pair * 0x9e3779b9 & M)); index = reverse(scramble(reverse(np.arange(n, dtype=np.uint64)), seed))
    return np.stack([reverse(scramble(index, hash32(seed ^ np.uint64(1)))), reverse(scramble(second(index), hash32(seed ^ np.uint64(2))))], -1) / 2. ** 32


def numbers():
    fig = plt.figure(figsize=(PAGE, 1.85)); rng = np.random.default_rng(7); ours = pairs(12345, 3, 64)
    for x, p, name in [(.005, rng.random((64, 2)), '(a) 64 independent pairs'), (.245, ours, '(b) 64 of the renderer')]:
        a = fig.add_axes([x, .04, .222, .84]); a.set(xlim=(0, 1), ylim=(0, 1), xticks=[], yticks=[]); a.set_aspect('equal', anchor='W')
        cell = np.floor(p * 8).astype(int); n = np.zeros((8, 8), int); np.add.at(n, (cell[:, 0], cell[:, 1]), 1)
        for i in range(8):
            for j in range(8):
                if n[i, j] != 1: a.add_patch(Rectangle((i / 8, j / 8), 1 / 8, 1 / 8, fc='#F6CDB4' if n[i, j] else '#E4E4E4', ec='none'))
        for k in range(1, 8): a.axhline(k / 8, color=LIGHT, lw=.4); a.axvline(k / 8, color=LIGHT, lw=.4)
        a.plot(*p.T, 'o', color=BLUE, ms=2.6, mew=0); title(a, name); print('numbers', name, 'cells with one', (n == 1).sum())
        for s in a.spines.values(): s.set_visible(True)
    for c, r in [(1, 64), (2, 32), (4, 16), (16, 4), (32, 2), (64, 1)]: assert len({(int(x * c), int(y * r)) for x, y in ours}) == 64
    a = fig.add_axes([.545, .20, .175, .67]); N = 2 ** np.arange(0, 11); f = lambda p: np.exp(-3 * ((p[..., 0] - .3) ** 2 + (p[..., 1] - .6) ** 2))
    g1 = (np.arange(2000) + .5) / 2000; truth = f(np.stack(np.meshgrid(g1, g1), -1)).mean()
    ind = [np.sqrt(np.mean([(f(rng.random((n, 2))).mean() - truth) ** 2 for _ in range(200)])) for n in N]; own = [np.sqrt(np.mean([(f(pairs(1000 + k * 7919, 3, int(n))).mean() - truth) ** 2 for k in range(200)])) for n in N]
    a.loglog(N, ind, 's--', color=RED, ms=2.6); a.loglog(N, own, 'o-', color=BLUE, ms=2.6); a.text(70, ind[6] * 1.6, 'independent', color='#A34700', fontsize=7); a.text(2, own[4] * .32, 'renderer', color=BLUE, fontsize=7)
    a.set_xlabel('samples', labelpad=1); a.set_xticks([1, 32, 1024], ['1', '32', '1024']); title(a, '(c) error of a mean'); print('numbers error at 64', ind[6], own[6])
    a = fig.add_axes([.79, .20, .20, .67]); x = np.linspace(0, .25, 300); a.plot(x, np.minimum(1, x * 16), color=BLUE); a.plot(x, np.maximum(x, 1 / 16), color=RED, ls='--')
    a.set(xlim=(0, .25), ylim=(0, 1.08), xticks=[0, 1 / 16, .25], yticks=[0, 1]); a.set_xticklabels(['0', '1/16', '1/4']); a.set_xlabel('light the path carries', labelpad=1)
    a.text(.085, .88, 'chance to go on', color=BLUE, fontsize=7); a.text(.075, .22, 'light if it does', color='#A34700', fontsize=7); title(a, '(d) faint paths')
    save(fig, 'numbers')


def lamps():
    fig = plt.figure(figsize=(COLUMN, 3.0)); a = fig.add_axes([0, .47, 1, .48]); a.set(xlim=(-3.4, 3.9), ylim=(-.25, 2.35)); a.set_aspect('equal'); a.set_axis_off()
    a.plot([-3.3, 3.8], [0, 0], color=INK, lw=1.2); a.add_patch(Rectangle((-3.3, -.2), 7.1, .2, fc='#DDDDDD', ec='none'))
    t = np.linspace(0, np.pi, 100); a.add_patch(Polygon(np.stack([.8 * np.sin(t) * np.cos(t), .8 * np.sin(t) ** 2], 1) * 1.25, fc=SKY, alpha=.45, ec=BLUE, lw=.8))
    c, r = np.array([-2.35, 1.7]), .42; e = np.linalg.norm(c); s = r / e; ax_ = c / e; perp = np.array([-ax_[1], ax_[0]]); L = np.sqrt(e * e - r * r)
    k = np.array([L * (np.sqrt(1 - s * s) * ax_ + s * perp), L * (np.sqrt(1 - s * s) * ax_ - s * perp)])
    a.add_patch(Polygon([[0, 0], *k], fc=ORANGE, alpha=.22)); a.plot([0, k[0, 0]], [0, k[0, 1]], color='#8A5F00', lw=.8); a.plot([0, k[1, 0]], [0, k[1, 1]], color='#8A5F00', lw=.8)
    a.add_patch(plt.Circle(c, r, fc=YELLOW, ec='#8A5F00', lw=1, zorder=3)); a.text(*c, 'ball', ha='center', va='center', fontsize=7.5, zorder=4)
    ang = np.radians(-18); R = np.array([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]]); h = np.array([.75, .17]); m = np.array([2.35, 1.6])
    q = (np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * h) @ R.T + m; an = np.arctan2(q[:, 1], q[:, 0]); a.add_patch(Polygon([[0, 0], q[an.argmin()], q[an.argmax()]], fc=ORANGE, alpha=.22)); [a.plot([0, z[0]], [0, z[1]], color='#8A5F00', lw=.8) for z in (q[an.argmin()], q[an.argmax()])]
    a.add_patch(Polygon(q, fc=YELLOW, ec='#8A5F00', lw=1, zorder=3)); a.text(*m, 'box', ha='center', va='center', fontsize=7.5, zorder=4, rotation=-18)
    d = m / np.linalg.norm(m); P = np.stack([(z @ R) for z in q]); ts = []
    dl, ml = d @ R, -m @ R
    lo, hi = np.sort(np.stack([(-h - ml) / dl, (h - ml) / dl]), 0); t0, t1 = lo.max(), hi.min()
    arrow(a, (0, 0), t0 * d, INK, .9, zorder=5); [a.plot(*(z * d), 'o', color='w', mec=RED, ms=3.6, mew=1, zorder=6) for z in (t0, t1)]
    a.plot(0, 0, 'o', color=INK, ms=3.5); a.text(0, 1.15, 'cosine lobe', fontsize=7, ha='center', color=BLUE); a.text(-.05, -.12, '$\\mathbf{p}$', fontsize=8, ha='center', va='center')
    a.text(3.85, .52, 'two points of the\nsurface share\none direction', fontsize=7, ha='right', va='center', linespacing=1); a.text(-3.3, .75, 'uniform over the\ncone of the ball', fontsize=7, va='center', linespacing=1)
    fig.text(.0, .985, '(a) two ways to choose a direction from $\\mathbf{p}$', fontsize=8, va='top')
    for x, name, t in [(0, 'lamps-chance', '(b) lamp hit by chance'), (.505, 'lamps-aimed', '(c) with aimed rays')]:
        b = fig.add_axes([x + .002, 0, .492, .40]); picture(b, name, (90, 105, 390, 300)); b.set_title(t, loc='left', fontsize=8, pad=2)
    save(fig, 'lamps')


def texture():
    fig = plt.figure(figsize=(PAGE, 2.62)); w, h, gap = .2425, .2425 * 7 * .6 / 2.62, .01
    pots = {0: ('plain', '(a) copper'), 1: ('hammered', '(b) the same with a bump'), 4: ('space', '(d) checker in space'), 5: ('uv', r'(e) checker in $(u,v)$'),
            6: ('marble', '(f) marble'), 7: ('earth', '(g) a photograph, wound round')}
    for k, (name, t) in pots.items():
        a = fig.add_axes([(w + gap) * (k % 4), .5 * (k < 4), w, h]); a.imshow(np.asarray(Image.open(f'{HERE}/pot-{name}.png'))); a.set_axis_off(); title(a, t)
    a = fig.add_axes([2 * (w + gap) + .01, .5, 2 * w + gap - .01, h]); a.set(xlim=(0, 10), ylim=(-.35, 3.2)); a.set_axis_off(); title(a, '(c) how a bump works')
    x = np.linspace(0, 10, 500); height = lambda x: .22 * np.sin(1.9 * x) + .10 * np.sin(4.3 * x + 1); slope = lambda x: .418 * np.cos(1.9 * x) + .43 * np.cos(4.3 * x + 1)
    a.fill_between(x, -.3, 0, color=PALE, lw=0); a.plot(x, 0 * x, color=INK, lw=1.3)
    a.plot(x, 2.45 + height(x), color=BLUE, lw=1); a.text(0, 2.98, 'the height $h$ is only read, never drawn', fontsize=7, color=BLUE)
    for c in np.linspace(.6, 9.4, 12):
        tilt = -.9 * slope(c); n = np.array([tilt, 1]) / np.hypot(tilt, 1)
        a.plot([c, c], [0, 1.0], color=GREY, lw=.8, ls=':'); arrow(a, (c, 0), (c + 1.15 * n[0], 1.15 * n[1]), ORANGE, 1.1)
        t = slope(c) / np.hypot(1, slope(c)); u = 1 / np.hypot(1, slope(c)); a.plot([c - .28 * u, c + .28 * u], [2.45 + height(c) - .28 * t, 2.45 + height(c) + .28 * t], color=RED, lw=1.4)
    a.text(0, 1.62, 'its slope tilts the normal (dotted: before, orange: after)', fontsize=7)
    save(fig, 'texture')


def glass():
    fig = plt.figure(figsize=(PAGE, 3.12)); im = fig.add_axes([0, .0, 1, .60]); picture(im, 'balls'); im.set_aspect('equal')
    for x, t in [(.135, 'smooth'), (.38, 'fuzz 0.1'), (.625, 'fuzz 0.4'), (.865, 'dust')]: fig.text(x, .015, t, ha='center', fontsize=8, bbox=dict(fc='w', ec='none', pad=1.2, alpha=.85))
    a = fig.add_axes([.0, .65, .30, .30]); x = np.linspace(-3, 3, 13); rng = np.random.default_rng(5); y = np.concatenate([[0], np.cumsum(rng.normal(size=12) * .16)]); y -= np.linspace(0, y[-1], 13)
    a.add_patch(Polygon(np.concatenate([np.stack([x, y], 1), [[3, -1.25], [-3, -1.25]]]), fc=SKY, alpha=.35)); a.plot(x, y, color=BLUE, lw=1.2)
    k = 6; p = np.array([(x[k] + x[k + 1]) / 2, (y[k] + y[k + 1]) / 2]); f = np.array([-(y[k + 1] - y[k]), x[k + 1] - x[k]]); f /= np.linalg.norm(f); d = np.array([.62, -.79]); d /= np.linalg.norm(d)
    r = d - 2 * (d @ f) * f; c = -d @ f; e = 1 / 1.5; tr = e * d + (e * c - np.sqrt(1 - e * e * (1 - c * c))) * f
    arrow(a, p - 1.5 * d, p, INK, 1); arrow(a, p, p + 1.4 * r, RED, 1); arrow(a, p, p + 1.2 * tr, GREEN, 1); arrow(a, p, p + 1.2 * f, GREY, .9, ls='--'); a.plot([p[0]] * 2, [p[1], p[1] + 1.25], color=LIGHT, lw=.9, ls=':')
    a.text(*(p + 1.33 * f + [-.02, .02]), '$\\mathbf{m}$', fontsize=8, ha='center'); a.text(*(p + 1.4 * r + [.1, 0]), 'mirrored', fontsize=7, va='center', color='#A34700'); a.text(*(p + 1.0 * tr + [.12, .08]), 'refracted', fontsize=7, va='center', color='#00694D')
    bare(a); a.set(xlim=(-3, 3), ylim=(-1.25, 1.55)); title(a, '(a) one tiny face per ray')
    a = fig.add_axes([.38, .755, .22, .185]); th = np.radians(np.linspace(0, 60, 400)); [a.plot(np.degrees(th), np.tan(th) ** 2 / (np.tan(th) ** 2 + z * z), color=col, ls=ls) for z, col, ls in ((.1, BLUE, '-'), (.4, RED, '--'))]
    a.axhline(.5, color=LIGHT, lw=.7, zorder=0); [a.plot(np.degrees(np.arctan(z)), .5, 'o', color=c, ms=3.5) for z, c in ((.1, BLUE), (.4, RED))]; a.set(xlim=(0, 60), ylim=(0, 1), yticks=[0, .5, 1]); a.set_xlabel('tilt of the face (degrees)', labelpad=0)
    a.text(13, .66, 'fuzz 0.1', color=BLUE, fontsize=7); a.text(33, .55, 'fuzz 0.4', color='#A34700', fontsize=7); title(a, '(b) share of faces tilted less')
    a = fig.add_axes([.68, .65, .32, .30]); a.add_patch(Rectangle((-3, -1.2), 6, 1.2, fc=SKY, alpha=.35)); a.plot([-3, 3], [0, 0], color=BLUE, lw=1.2)
    for gx in (-2.3, -1.9, -1.5, -.2, .2, 1.9, 2.4): a.add_patch(plt.Circle((gx, .1), .13, fc='w', ec=GREY, lw=.8, zorder=3))
    arrow(a, (-3, 1.4), (-1.95, .25), INK, 1); [arrow(a, (-1.9, .24), (-1.9 + 1. * np.cos(z), .24 + 1. * np.sin(z)), RED, .8, size=5) for z in (.45, 1.1, 1.8)]
    arrow(a, (0, 1.4), (1.05, .02), INK, 1); arrow(a, (1.05, 0), (1.62, -1.1), GREEN, 1); arrow(a, (1.05, 0), (2.0, 1.25), RED, .8, size=5)
    a.text(-1.9, -.55, 'chance $q$: a grain,\nscatters as matte', fontsize=7, ha='center', va='center', linespacing=1); a.text(2.42, -.55, '$1-q$:\nthe glass', fontsize=7, ha='center', va='center', linespacing=1)
    a.set(xlim=(-3, 3), ylim=(-1.2, 1.5)); a.set_axis_off(); title(a, '(c) dust on the outside')
    save(fig, 'glass')


def colour():
    fig, axes = plt.subplots(1, 3, figsize=(COLUMN, 1.45), gridspec_kw=dict(left=.075, right=.97, top=.86, bottom=.22, wspace=.38)); x = np.linspace(0, 1, 300)
    a, b, c = axes; srgb = np.where(x <= .0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - .055); a.plot(x, 255 * srgb, color=BLUE); a.plot(x, 255 * np.sqrt(x), color=RED, ls='--'); print('colour: most', np.abs(255 * (srgb - np.sqrt(x))).max())
    a.set(xlim=(0, 1), ylim=(0, 260), xticks=[0, 1], yticks=[0, 255]); a.set_xlabel('light', labelpad=-5); a.tick_params(pad=1); a.set_title('(a) byte', loc='left', fontsize=7.5, pad=3)
    a.text(.97, 100, 'sRGB', color=BLUE, fontsize=7, ha='right'); a.text(.97, 50, r'$\sqrt{\ }$', color='#A34700', fontsize=7, ha='right')
    th = np.radians(np.linspace(-90, 90, 200)); b.plot(np.sin(th) * np.cos(th), np.cos(th) ** 2, color=BLUE); b.plot(np.sin(th) * np.cos(th) ** 3 * 2, 2 * np.cos(th) ** 4, color=RED, ls='--'); b.axhline(0, color=INK, lw=.8); bare(b); b.set_title('(b) matte', loc='left', fontsize=7.5, pad=3)
    b.text(.62, .62, r'$\cos$', color=BLUE, fontsize=7, ha='left'); b.text(.50, 1.75, r'$\cos^3$', color='#A34700', fontsize=7, ha='left'); b.set(xlim=(-.85, .95), ylim=(-.05, 2.05))
    t = np.radians(np.linspace(0, 90, 300)); co = np.cos(t); ct = np.sqrt(1 - np.sin(t) ** 2 / 2.25); F = .5 * (((co - 1.5 * ct) / (co + 1.5 * ct)) ** 2 + ((ct - 1.5 * co) / (ct + 1.5 * co)) ** 2); S = .04 + .96 * (1 - co) ** 5
    k = np.argmin(abs(np.degrees(t) - 60)); print('colour: Fresnel, Schlick at 60', F[k], S[k])
    c.plot(np.degrees(t), 100 * F, color=BLUE); c.plot(np.degrees(t), 100 * S, color=RED, ls='--'); c.set(xlim=(30, 80), ylim=(0, 40), xticks=[30, 80], yticks=[0, 40]); c.set_xticklabels(['30°', '80°']); c.set_xlabel('angle', labelpad=-5); c.tick_params(pad=1); c.set_title('(c) mirrored, %', loc='left', fontsize=7.5, pad=3)
    c.text(65, 20, 'Fresnel', color=BLUE, fontsize=7, ha='right'); c.text(79.5, 2.2, 'Schlick', color='#A34700', fontsize=7, ha='right')
    save(fig, 'colour')


def turn():
    fig = plt.figure(figsize=(COLUMN, 1.5)); a = fig.add_axes([0, 0, .44, .95]); t = np.linspace(0, np.pi / 2, 100); a.plot(np.cos(t), np.sin(t), color=INK, lw=1)
    for k in range(65): z = k * np.pi / 128; r = .93 if k % 8 else .87; a.plot([r * np.cos(z), np.cos(z)], [r * np.sin(z), np.sin(z)], color=BLUE, lw=.5 if k % 8 else 1)
    x = .73; k = round(x * 128 / np.pi); a.plot([0, np.cos(x)], [0, np.sin(x)], color=RED, lw=1); a.add_patch(Rectangle((np.cos(x) - .045, np.sin(x) - .045), .09, .09, fill=False, ec=RED, lw=.8)); a.text(.3, .36, '$x$', fontsize=8.5, color='#A34700')
    a.plot([0, 1], [0, 0], color=GREY, lw=.7); a.plot([0, 0], [0, 1], color=GREY, lw=.7); bare(a); a.set(xlim=(-.05, 1.08), ylim=(-.05, 1.08))
    b = fig.add_axes([.52, 0, .48, .95]); b.set(xlim=(0, 1), ylim=(0, 1)); b.set_axis_off(); b.add_patch(Rectangle((.0, .03), .99, .94, fill=False, ec=RED, lw=.8)); f = lambda z: np.array([.5, .55]) + 11 * (np.array([np.cos(z), np.sin(z)]) - [np.cos(x), np.sin(x)])
    q = np.array([f(z) for z in np.linspace(x - .034, x + .034, 30)]); b.plot(*q.T, color=INK, lw=1)
    for j in (k - 1, k, k + 1):
        z = j * np.pi / 128; p = f(z); n = np.array([np.cos(z), np.sin(z)])
        b.plot(*np.array([p, p - .13 * n]).T, color=BLUE, lw=1)
    p, z = f(x), k * np.pi / 128; b.plot(*np.array([p, p + .10 * np.array([np.cos(x), np.sin(x)])]).T, color=RED, lw=1.2); b.plot(*np.array([f(w) for w in np.linspace(z, x, 5)]).T, color=ORANGE, lw=3, solid_capstyle='butt', alpha=.9)
    print('turn', k, x - z); b.annotate('$k\\,\\pi/128$: from the table', f(z) - .13 * np.array([np.cos(z), np.sin(z)]), xytext=(.03, .13), fontsize=7.2, arrowprops=dict(arrowstyle='-', lw=.5, color=GREY)); b.annotate('rest $r$: a short series', (f(z) + p) / 2, xytext=(.32, .87), fontsize=7.2, arrowprops=dict(arrowstyle='-', lw=.5, color=GREY))
    save(fig, 'turn')


def costs():
    """All numbers from docs/engine-choices.md."""
    fig = plt.figure(figsize=(PAGE, 2.35)); a = fig.add_axes([.185, .17, .215, .70]); m = fig.add_axes([.415, .17, .10, .70]); b = fig.add_axes([.60, .17, .14, .70]); c = fig.add_axes([.84, .17, .155, .70])
    rows = ['one box at a time', 'binary, 4 boxes per record', 'spheres in the tree', 'four boxes per node', 'compact quadtrees', 'items 2 levels down (kept)', 'items 1 level down', 'items are whole patches']
    cpu = dict(ch12=[1.442, 1, .950, .831, .738, .742, .753, .794], everything=[1.2, 1, .992, .940, .880, .878, .896, .915], catalogue=[1.294, 1, 1.006, .920, .846, .841, .867, .898], gallery=[1.214, 1, 1.051, .927, .867, .863, .887, .915])
    mb = [36, 71, 71, 50, 50, 16, 12, 12]; y = -np.arange(8)
    a.axhspan(-5.45, -4.55, color='#F3DFB0', alpha=.6, lw=0); m.axhspan(-5.45, -4.55, color='#F3DFB0', alpha=.6, lw=0)
    for (name, v), col, mk in zip(cpu.items(), (BLUE, RED, GREEN, PINK), 'os^D'): a.plot(v, y, ls='', marker=mk, color=col, ms=3.6, label=name, mew=0)
    a.axvline(1, color=LIGHT, lw=.7, zorder=0); a.set_yticks(y, rows); a.tick_params(axis='y', length=0); a.set(xlim=(.68, 1.5), ylim=(-7.6, .6)); a.set_xlabel('CPU per sample, ratio', labelpad=1); a.legend(loc='upper right', handletextpad=0, borderpad=0, labelspacing=.25, bbox_to_anchor=(1.03, .86)); title(a, '(a) the trees')
    m.barh(y, mb, color=GREY, height=.6); [m.text(v + 2, k, f'{v}', va='center', fontsize=6.5) for v, k in zip(mb, y)]; m.set_yticks([]); m.set(xlim=(0, 92), ylim=(-7.6, .6), xticks=[0, 50]); m.set_xlabel('MB, ch12', labelpad=1)
    tile = dict(teatime=(.603, .603, .609), ch12=(.624, .617, .631), catalogue=(.699, .695, .725), gallery=(.767, .757, .767), everything=(.801, .801, .809))
    for k, (name, (v, lo, hi)) in enumerate(tile.items()): b.plot([v, 1], [-k, -k], color=LIGHT, lw=1.5, zorder=1); b.plot([lo, hi], [-k, -k], color=BLUE, lw=4, solid_capstyle='butt', alpha=.45); b.plot(v, -k, 'o', color=BLUE, ms=4); b.plot(1, -k, 'o', color='w', mec=GREY, ms=4); b.text(v, -k + .22, f'{v:.2f}', ha='center', fontsize=7)
    b.set_yticks(-np.arange(5), list(tile)); b.tick_params(axis='y', length=0); b.set(xlim=(.5, 1.05), ylim=(-4.4, .6), xticks=[.6, .8, 1]); b.set_xlabel('CPU per sample, ratio', labelpad=1); title(b, '(b) tiles and Newton')
    noise = dict(ch12=(2.97, 2.23), gallery=(5.12, 3.19), catalogue=(4.29, 3.39), everything=(3.53, 3.09), example=(2.89, 2.19))
    for k, (name, (p, q)) in enumerate(noise.items()): c.plot([p, q], [-k, -k], color=LIGHT, lw=1.5, zorder=1); c.plot(p, -k, 'o', color='w', mec=GREY, ms=4); c.plot(q, -k, 'o', color=BLUE, ms=4); c.text(q - .15, -k, f'{q:.1f}', ha='right', va='center', fontsize=7); c.text(p + .15, -k, f'{p:.1f}', ha='left', va='center', fontsize=7)
    c.set_yticks(-np.arange(5), list(noise)); c.tick_params(axis='y', length=0); c.set(xlim=(1.4, 6), ylim=(-4.4, .6), xticks=[2, 4, 6]); c.set_xlabel('rms noise, of 255', labelpad=1); title(c, '(c) scrambled Sobol')
    save(fig, 'costs')


if __name__ == '__main__':
    for f in sys.argv[1:] or ('pipeline', 'start', 'sphere', 'numbers', 'lamps', 'texture', 'glass', 'colour', 'turn', 'costs'): globals()[f]()
