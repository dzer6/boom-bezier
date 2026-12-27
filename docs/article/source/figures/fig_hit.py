"""One ray against one patch: tile, planes, krawczyk, pole, newton, seam."""
from style import *
import json
from matplotlib.lines import Line2D
from find_newton import SHEET, WAVY
from matplotlib.patheffects import withStroke

HALO = [withStroke(linewidth=2, foreground='w')]


def tile():
    fig = plt.figure(figsize=(PAGE, 2.25))
    a = fig.add_axes([0, .02, .30, .86]); b = fig.add_axes([.335, .13, .29, .75]); c = fig.add_axes([.73, .2, .26, .66])
    P = g.teapot()[2]; cell = (.5, .5, .5); T = g.Tile(P, cell); eye = Eye(62, 24)
    facets(a, eye, quads(P, 14, (cell[0], cell[1], .5, .5)), SKY, zorder=2)
    n = np.cross(T.A, T.B); n /= np.linalg.norm(n)
    corner = lambda h, k: T.C + h * n + np.array([[-k, -k], [k, -k], [k, k], [-k, k]]) @ np.stack([T.A, T.B])
    for h, ls in [(T.off, ':'), (-T.off, ':')]:
        a.add_patch(Polygon(eye(corner(h, .5)), fill=False, ec=INK, lw=.8, ls=ls, zorder=4))
    a.add_patch(Polygon(eye(corner(0, .5)), fc=ORANGE, alpha=.55, ec='none', zorder=3)); a.add_patch(Polygon(eye(corner(0, .5)), fill=False, ec='#8A5F00', lw=1.2, zorder=4))
    for v, name, off in [(T.A, r'$\frac{1}{2}\mathbf{A}$', (9, 2)), (T.B, r'$\frac{1}{2}\mathbf{B}$', (-4, 7))]:
        p, q = eye(T.C), eye(T.C + .5 * v); arrow(a, p, q, INK, 1, zorder=6); a.annotate(name, q, xytext=off, textcoords='offset points', fontsize=8.5, path_effects=HALO, zorder=7, ha='center', va='center')
    a.plot(*eye(T.C), 'o', color=INK, ms=3, zorder=7); a.annotate(r'$\mathbf{C}$', eye(T.C), xytext=(-6, -7), textcoords='offset points', fontsize=8.5, path_effects=HALO, zorder=7)
    p, q = eye(corner(T.off, .5)[ARROW]), eye(corner(-T.off, .5)[ARROW]); x = OFFX
    arrow(a, p + [x, 0], q + [x, 0], INK, .7, '<|-|>', 5); a.text(*((p + q) / 2 + [x * 1.6, 0]), r'$2\,\epsilon$', fontsize=8, path_effects=HALO, zorder=8, va='center', ha='left' if x > 0 else 'right')
    bare(a); a.autoscale(); a.margins(.09); title(a, '(a) a cell and its parallelogram')
    # (b) three rays
    P = g.teapot()[2]; w = 1 / 8; cell = (.25, .5, w); T = g.Tile(P, cell)
    b.add_patch(Rectangle((-.7, -.7), 1.4, 1.4, fc='#FBF3E2', ec=ORANGE, lw=1, ls='--')); b.add_patch(Rectangle((-.5, -.5), 1, 1, fc='#F3DFB0', ec='#8A5F00', lw=1.2))
    rng = np.random.default_rng(3); want = dict(none=(-.72, .62), one=(.12, -.12), unknown=(.55, .5)); n = np.cross(T.A, T.B); n /= np.linalg.norm(n)
    tone = dict(none=BLUE, one=GREEN, unknown=RED); mark = dict(none='s', one='o', unknown='^')
    for name, (s, t) in want.items():
        sine = dict(none=.35, one=.45, unknown=.10)[name]
        d = np.cos(np.arcsin(sine)) * (T.A / np.linalg.norm(T.A) * .7 + T.B / np.linalg.norm(T.B) * .714) + sine * n; d /= np.linalg.norm(d)
        v, st, off, bend = T.verdict(T.C + s * T.A + t * T.B - 2 * d, d); assert v == name, (v, name, off, bend)
        print('tile', name, st, off, bend)
        if name != 'one': b.add_patch(Rectangle(st - off, *(2 * off), fc=tone[name], alpha=.25)); b.add_patch(Rectangle(st - off, *(2 * off), fill=False, ec=tone[name], lw=1))
        if name != 'none': b.add_patch(Rectangle(st - bend, *(2 * bend), fill=False, ec=tone[name], lw=1, ls=(0, (2, 1.5))))
        b.plot(*st, mark[name], color=tone[name], ms=4)
    b.annotate('no crossing', want['none'], xytext=(-.98, .87), fontsize=7.5, color=BLUE, va='center', bbox=dict(fc='w', ec='none', pad=.5))
    b.annotate('exactly one', want['one'], xytext=(.12, -.05), fontsize=7.5, color='#00694D', ha='center')
    b.annotate('undecided', want['unknown'], xytext=(.98, .87), fontsize=7.5, color='#A34700', ha='right', va='center')
    b.text(-.47, -.47, 'cell', fontsize=7, color='#6B4A00'); b.text(-.67, -.66, r'grown cell ($1.4\times$)', fontsize=7, color='#8A5F00')
    b.set(xlim=(-1, 1), ylim=(-1, 1.05), xticks=[-.5, 0, .5], yticks=[-.5, 0, .5]); b.set_xlabel('$s$', labelpad=0); b.set_ylabel('$t$', labelpad=-4); b.set_aspect('equal')
    title(b, '(b) three rays, seen in the tile’s plane')
    # (c) measured: figures/variants.sh stats, --render-mode pathtrace --width 240 --height 135 --samples 4 --ray-stats
    counts = dict(teatime=(475406, 731748, 161606), ch12=(329446, 385074, 86482), catalogue=(292868, 307186, 66636), gallery=(110924, 118388, 41946), everything=(138118, 152172, 44590))
    for y, (name, n) in enumerate(counts.items()):
        share, x = 100 * np.array(n) / sum(n), 0
        for part, col, hatch, dark in zip(share, (BLUE, GREEN, RED), ('', '', '////'), (1, 1, 0)):
            c.barh(-y, part, left=x, color=col if dark else '#F6CDB4', ec='w' if dark else RED, lw=.5, hatch=hatch, height=.68)
            c.text(x + part / 2, -y, f'{part:.0f}', ha='center', va='center_baseline', fontsize=7, color='w' if dark else INK, bbox=None if dark else dict(fc='#F6CDB4', ec='none', pad=.6)); x += part
    c.set_yticks([-y for y in range(5)], list(counts)); c.tick_params(axis='y', length=0); c.spines['left'].set_visible(False); c.set_xlim(0, 100); c.set_xlabel('% of the flat cells reached')
    title(c, '(c) verdicts per scene'); x = 0
    for text, col, x in [('none', BLUE, 20), ('exactly one', '#00694D', 62), ('undecided', '#A34700', 100)]:
        c.text(x, .52, text, color=col, fontsize=7, ha='center' if x < 100 else 'right', va='bottom')
    c.set_ylim(-4.5, .95)
    save(fig, 'tile')


ARROW, OFFX = 3, -.02


def planes():
    fig = plt.figure(figsize=(PAGE, 2.1)); T = g.teapot(); P = T[2]
    a = fig.add_axes([0, 0, .34, .9]); axes = [fig.add_axes([.40, .14, .27, .72]), fig.add_axes([.72, .14, .27, .72])]
    eye = Eye(38, 22)
    facets(a, eye, quads(P, 16), SKY, zorder=2)
    s = g.at(P, .45, .55)[0]; d = np.array([-.55, -.25, -1.]); d /= np.linalg.norm(d); n1, n2 = g.planes(d); o = s - .75 * d
    for n, col, ls in [(n1, RED, '-'), (n2, BLUE, '--')]:
        q = np.array([o - .0 * d + .33 * n, o + .0 * d - .33 * n, s + .45 * d - .33 * n, s + .45 * d + .33 * n])
        a.add_patch(Polygon(eye(q), fc=col, alpha=.16, zorder=3)); a.add_patch(Polygon(eye(q), fill=False, ec=col, lw=.9, ls=ls, zorder=4))
    a.plot(*eye(np.array([o, s])).T, color=INK, lw=1.3, zorder=6); arrow(a, eye(s + .3 * d), eye(s + .5 * d), INK, 1.3, zorder=6); a.plot(*eye(np.array([s, s + .4 * d])).T, color=INK, lw=.8, ls=':', zorder=6)
    a.plot(*eye(s), 'o', color='w', mec=INK, ms=4, zorder=7); a.annotate('ray', eye(o), xytext=(-6, -11), textcoords='offset points', fontsize=8)
    bare(a); a.autoscale(); a.margins(.03); title(a, '(a) the ray as two planes')
    for ax, target, text in [(axes[0], None, '(b) $g_1>0$ at every control point: no crossing'), (axes[1], s, '(c) the origin lies in the hull: look closer')]:
        o1 = o if target is not None else o + .62 * n1 * -1
        G = g.project(P, o1, d)
        q = np.stack([curve(P, k, np.linspace(0, 1, 40)) for k in np.linspace(0, 1, 9)] + [curve(P, np.linspace(0, 1, 40), k) for k in np.linspace(0, 1, 9)])
        flat = np.stack([(q - o1) @ n1, (q - o1) @ n2], -1)
        ax.add_collection(LineCollection(flat, colors=SKY, linewidths=.7, zorder=2))
        ax.add_collection(LineCollection([G[i] for i in range(4)] + [G[:, j] for j in range(4)], colors=GREY, linewidths=.5, zorder=3))
        ax.plot(*G.reshape(-1, 2).T, 'o', color='w', mec=RED, mew=.9, ms=3.4, zorder=4)
        ax.axhline(0, color=BLUE, lw=.9, ls='--', zorder=1); ax.axvline(0, color=RED, lw=.9, zorder=1); ax.plot(0, 0, 'o', color=INK, ms=4, zorder=5)
        ax.autoscale(); ax.margins(.08); ax.set_xlabel('$g_1$', labelpad=1); ax.set_ylabel('$g_2$', labelpad=0); ax.set_xticks([]); ax.set_yticks([]); title(ax, text)
        ax.annotate('the ray', (0, 0), xytext=(5, -9), textcoords='offset points', fontsize=7.5, zorder=6, bbox=dict(fc='w', ec='none', pad=.3, alpha=.8))
        if target is None: ax.set_xlim(min(-.08, G[..., 0].min() - .1), None)
        print('planes', G[..., 0].min(), G[..., 1].min())
    save(fig, 'planes')


def krawczyk():
    """Sub-cells of a real search: a cell of the body, wide enough to need all three answers."""
    fig, axes = plt.subplots(1, 3, figsize=(COLUMN, 1.5), gridspec_kw=dict(left=.03, right=.99, top=.86, bottom=.12, wspace=.12))
    P = g.teapot()[2]; found = {}
    rng = np.random.default_rng(5)
    for _ in range(4000):
        w = 2. ** -rng.integers(0, 3); cell = (*(rng.integers(1 / w, size=2) * w), w); st = rng.random(2) * 1.6 - .3
        uv = np.array(cell[:2]) + w * st; x = g.at(P, *uv)[0]; d = rng.normal(size=3); d /= np.linalg.norm(d)
        G = g.project(g.restrict(P, *cell), x - 2 * d, d)
        lo, hi = G.reshape(-1, 2).min(0), G.reshape(-1, 2).max(0)
        v, c, half = g.krawczyk(G)
        if c is None or not (lo < 0).all() or not (hi > 0).all(): continue
        inside = ((st > 0) & (st < 1)).all()
        if (v == 'none') == inside: continue
        score = abs(half - dict(one=.16, none=.22, unknown=.42)[v]).sum() + (abs(c - .5).max() * .2)
        if v == 'none': score += abs(np.clip(c, -.6, 1.6) - c).sum() * 9 + abs(max(c[0], 1.45) - c[0]) * 3
        if v == 'one': score += 2 * max(0, .15 - abs(c - .5).min())
        score += max(0, .08 - np.linalg.norm(st - c)) * 6
        if v not in found or score < found[v][0]: found[v] = score, c, half, st
    for ax, v, col, text in zip(axes, ('one', 'none', 'unknown'), (GREEN, BLUE, RED), ('$K\\subset X$: one', '$K\\cap X=\\emptyset$: none', 'neither: halve $X$')):
        _, c, half, st = found[v]
        ax.add_patch(Rectangle((0, 0), 1, 1, fc='#F2F2F2', ec=INK, lw=1)); ax.add_patch(Rectangle(c - half, *(2 * half), fc=col, alpha=.25)); ax.add_patch(Rectangle(c - half, *(2 * half), fill=False, ec=col, lw=1.1, ls='--'))
        ax.plot(.5, .5, '+', color=INK, ms=5, mew=.8); ax.plot(*st, '*', color=INK, ms=6, mew=0); ax.plot(*c, 'o', color=col, ms=3)
        ax.text(.03, .97, '$X$', va='top', fontsize=8); ax.text(c[0] + half[0] * (v == 'none'), c[1] + half[1] + .03, '$K$', ha='center', va='bottom', color=INK, fontsize=8) if v != 'unknown' else ax.text(*(c + half - .03), '$K$', ha='right', va='top', fontsize=8)
        lim = [min(-.12, *(c - half - .08)), max(1.12, *(c + half + .08))]; mid, r = np.mean(lim), np.ptp(lim) / 2
        ax.set(xlim=(mid - r, mid + r), ylim=(mid - r, mid + r)); bare(ax); ax.set_title(text, pad=3, fontsize=7.5); print('krawczyk', v, c, half, st)
    fig.legend(handles=[Line2D([], [], marker='+', ls='', color=INK, ms=5, label='middle of $X$'), Line2D([], [], marker='o', ls='', color=GREY, ms=3, label='middle of $K$'), Line2D([], [], marker='*', ls='', color=INK, ms=6, mew=0, label='true crossing')],
               loc='lower center', ncol=3, fontsize=7, handletextpad=.1, columnspacing=1.2, borderpad=0)
    save(fig, 'krawczyk')


def needle(wide):
    """A patch whose side u = 0 is one point."""
    return np.array([[(i / 3) * np.array([1, wide * j / 3, .1 * ((3 * i + 1) % 7) / 7]) for j in range(4)] for i in range(4)], float)


def pole():
    P = needle(.1); fig = plt.figure(figsize=(COLUMN, 2.35))
    c = fig.add_axes([0, .0, .32, .9]); axes = [fig.add_axes([.43, .16, .25, .70]), fig.add_axes([.74, .16, .25, .70])]
    d = np.array([.25, -.3, -1.]); d /= np.linalg.norm(d); through = 1e-5 * np.array([1, .4 * P[3, 3, 1], 0]); o = through - d
    G = g.project(P, o, d)
    for ax, uneven, name in [(axes[0], 1e300, '(b) longer side'), (axes[1], 64., '(c) our rule')]:
        found, seen = g.cell_roots(G, uneven=uneven)
        n = sum(1 for s in seen); low = 2. ** -20
        for depth, (u, v, w, h), fate in seen:
            if fate == 'split': continue
            x0, x1 = np.log2(max(u, low)), np.log2(max(u + w, low * 1.0001))
            ax.add_patch(Rectangle((x0, v), x1 - x0, h, fc={'hull': '#D9D9D9', 'none': SKY, 'one': RED, 'given up': YELLOW}[fate], ec=INK, lw=.35 if n < 400 else .06))
        ax.set(xlim=(-20, 0), ylim=(0, 1), xticks=[-20, -10, 0], yticks=[0, 1]); ax.set_xticklabels(['$2^{-20}$', '$2^{-10}$', '$1$']); ax.set_xlabel('$u$', labelpad=0)
        ax.set_title(f'{name}:\n{n:,} sub-cells'.replace(',', '\u2009'), fontsize=7.5, pad=3, loc='left'); print('pole', name, n, found)
    axes[0].set_ylabel('$v$', labelpad=-5); axes[1].set_yticks([])
    eye = Eye(-50, 35)
    facets(c, eye, quads(P, 14), SKY, zorder=1)
    for k in np.linspace(0, 1, 6):
        t = np.linspace(0, 1, 30); c.plot(*eye(curve(P, t, k)).T, color=BLUE, lw=.4, zorder=2); c.plot(*eye(curve(P, k, t)).T, color=BLUE, lw=.4, zorder=2)
    p0 = eye(P[0, 0]); c.plot(*p0, 'o', color=RED, ms=4, zorder=5); c.annotate('pole: the\nside $u=0$\nis a point', p0, xytext=(-13, 17), textcoords='offset points', fontsize=7, ha='left', linespacing=1)
    q = eye(np.array([through - .55 * d, through + .22 * d])); c.plot(*q.T, color=INK, lw=1, zorder=4); arrow(c, q[0] + .8 * (q[1] - q[0]), q[1], INK, 1, zorder=4)
    bare(c); c.autoscale(); c.margins(.08); c.set_title('(a) a line close\nto a pole', loc='left', fontsize=7.5, pad=3)
    save(fig, 'pole')


def newton():
    """(a) the gap after a part of Newton's first step, on a folded sheet; (b) a step that leaves a wavy patch. Rays of find_newton.py."""
    fig = plt.figure(figsize=(COLUMN, 1.95)); cases = json.load(open(f'{HERE}/newton-cases.json'))
    def first(P, c):
        o, d = np.array(c['o']), np.array(c['d']); path, how = g.refine(P, o, d, c['est']); u, v, t, gap = path[0]; uv = np.array([u, v])
        s, su, sv = g.at(P, u, v); x = g.solve(su, sv, -d, s - o - t * d)
        after = lambda part: np.linalg.norm(g.at(P, *np.clip(uv - part * x[:2], 0, 1))[0] - o - (t - part * x[2]) * d)
        return uv, uv - x[:2], gap, after, np.array([q[:2] for q in path]), how, [q[3] for q in path]
    uv, to, gap, after, path, how, gaps = first(SHEET, cases['sheet']); print('newton a', how, ['%.2g' % q for q in gaps], [after(p) / gap for p in (1, .25, .0625)])
    ax = fig.add_axes([.105, .17, .36, .63]); part = np.linspace(0, 1.05, 300); ax.plot(part, [after(p) / gap for p in part], color=GREY, lw=1.1); ax.axhline(1, color=LIGHT, lw=.7, zorder=0)
    ax.plot(0, 1, 'o', color='w', mec=INK, ms=4, zorder=4)
    for p, mk, col, t, off in [(1, 's', BLUE, 'whole step:\nfarther', (-5, 2)), (.25, 'o', RED, 'a quarter:\nnearer', (4, -20))]:
        ax.plot(p, after(p) / gap, mk, color=col, ms=4.5, zorder=4); ax.annotate(t, (p, after(p) / gap), xytext=off, textcoords='offset points', fontsize=7, color=dict(s=BLUE, o='#A34700')[mk], ha='right' if mk == 's' else 'left', va='bottom' if mk == 's' else 'center', linespacing=.95)
    ax.set(xlim=(-.05, 1.08), ylim=(0, 1.75), xticks=[0, .25, 1], yticks=[0, 1]); ax.set_xticklabels(['0', '1/4', '1']); ax.set_xlabel('part of the step taken', labelpad=0); ax.set_ylabel('gap / gap before', labelpad=0)
    fig.text(0, .985, '(a) a shorter step, on\na sheet folded over itself', fontsize=8, va='top', linespacing=1)
    uv, to, gap, after, path, how, gaps = first(WAVY, cases['wavy']); print('newton b', how, uv, to, path[1], ['%.2g' % q for q in gaps]); assert how[1] == 'border'
    ax = fig.add_axes([.565, .17, .42, .63]); ax.add_patch(Rectangle((0, -1), 1, 1, fc='w', hatch='////', ec=LIGHT, lw=0)); ax.axhline(0, color=INK, lw=1.1); ax.set(xlim=(.9592, .9662), ylim=(-.0036, .0092))
    out = uv + (to - uv) * .0100 / (uv - to)[1]; arrow(ax, uv, out, BLUE, 1.1, ls='--', zorder=4); ax.annotate('', (uv[0], .0003), uv, arrowprops=dict(arrowstyle='-|>', color=GREY, lw=.8, ls=':', shrinkA=2, shrinkB=0, mutation_scale=6))
    arrow(ax, (uv[0], 0), path[1] + [.00012, 0], RED, 1.6, zorder=5); ax.plot(*uv, 'o', color='w', mec=INK, ms=4, zorder=6); ax.plot(*path[-1], '*', color=INK, ms=8, mew=0, zorder=7)
    ax.text(uv[0] - .0004, .0080, 'estimate', fontsize=7, ha='center', va='bottom'); ax.text(.9612, .0050, 'whole step:\nfar outside', fontsize=7, color=BLUE, ha='center', va='center', linespacing=.95)
    ax.text(.9643, -.0016, 'along the border', fontsize=7, color='#A34700', ha='center', va='center', bbox=dict(fc='w', ec='none', pad=.8)); ax.set_xticks([]); ax.set_yticks([0]); ax.set_xlabel('$u$', labelpad=2); ax.set_ylabel('$v$', labelpad=-3)
    ax.text(.9606, .0004, 'crossing', fontsize=7, ha='center', va='bottom')
    fig.text(.515, .985, '(b) a step along the border\nof a wavy patch', fontsize=8, va='top', linespacing=1)
    save(fig, 'newton')


def seam():
    """Rays aimed at the common border of two patches of the body; Newton without the clamp on both."""
    T = g.teapot(); L, R = T[2], T[3]
    fig = plt.figure(figsize=(COLUMN, 1.85)); a = fig.add_axes([0, 0, .42, .84]); b = fig.add_axes([.60, .19, .38, .62]); eye = Eye(45, 18)
    side = lambda P, k: dict(u0=P[0], u1=P[3], v0=P[:, 0], v1=P[:, 3])[k]
    pair = [(x, y) for x in ('u0', 'u1', 'v0', 'v1') for y in ('u0', 'u1', 'v0', 'v1') if np.allclose(side(L, x), side(R, y), atol=1e-12)]; (x, y), = pair; print('seam', x, y)
    facets(a, eye, np.concatenate([quads(L, 14), quads(R, 14)]), [SKY] * 196 + ['#F2C879'] * 196)
    line = eye(curve(L, *((float(x[1]), np.linspace(0, 1, 30)) if x[0] == 'u' else (np.linspace(0, 1, 30), float(x[1]))))); a.plot(*line.T, color=INK, lw=1.2)
    a.text(*eye(g.at(L, .5, .5)[0]), 'A', ha='center', va='center', fontsize=9); a.text(*eye(g.at(R, .5, .5)[0]), 'B', ha='center', va='center', fontsize=9)
    bare(a); a.autoscale(); a.margins(.05); fig.text(.01, .985, '(a) two patches that\nshare a border', fontsize=7.5, va='top', linespacing=1.05)
    rng, out = np.random.default_rng(4), []
    beyond = lambda r, k: (r - 1 if k[1] == '1' else -r) / 2. ** -53
    for _ in range(1500):
        t = rng.random(); s = g.at(L, *((float(x[1]), t) if x[0] == 'u' else (t, float(x[1]))))[0]; d = rng.normal(size=3); d /= np.linalg.norm(d); o = s - 3 * d; r = []
        for P, k in ((L, x), (R, y)):
            other = min(np.linspace(0, 1, 33), key=lambda q: np.linalg.norm(g.at(P, *((float(k[1]), q) if k[0] == 'u' else (q, float(k[1]))))[0] - s))
            est = (abs(float(k[1]) - .01), other) if k[0] == 'u' else (other, abs(float(k[1]) - .01))
            p, _ = g.refine(P, o, d, est, clamp=False, border=False, refined=0); r.append(beyond(p[-1][0 if k[0] == 'u' else 1], k) if p[-1][3] < 1e-12 else np.nan)
        out.append(r)
    q = np.array(out); q = q[np.isfinite(q).all(1)]; lost = (q > 0).all(1); print('seam: rays', len(q), 'beyond both', lost.sum(), lost.mean())
    m = 12; b.add_patch(Rectangle((0, 0), m, m, fc='#F6CDB4', alpha=.6, lw=0)); jit = q + rng.uniform(-.3, .3, q.shape)
    b.plot(*jit[~lost].T, '.', color=GREY, ms=1.6, mew=0); b.plot(*jit[lost].T, '.', color='#A34700', ms=2.2, mew=0); b.axhline(0, color=INK, lw=.7); b.axvline(0, color=INK, lw=.7)
    b.set(xlim=(-m, m), ylim=(-m, m), xticks=[-10, 0, 10], yticks=[-10, 0, 10]); b.set_aspect('equal'); b.set_xlabel('beyond the border of A', labelpad=1); b.set_ylabel('beyond that of B', labelpad=-3)
    b.text(m - .4, m - .6, f'outside both:\n{100 * lost.mean():.0f} % of rays', ha='right', va='top', fontsize=6.5, linespacing=1); fig.text(.52, .985, '(b) where free Newton\nends (units of $2^{-53}$)', fontsize=7.5, va='top', linespacing=1.05)
    save(fig, 'seam')


if __name__ == '__main__':
    import sys
    for f in sys.argv[1:] or ('tile', 'planes', 'krawczyk', 'pole', 'newton', 'seam'): globals()[f]()
