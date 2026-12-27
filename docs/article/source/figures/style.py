"""What all figures share: sizes, the colours (Okabe and Ito's, told apart by colour-blind readers; lines also differ in dash or
marker, areas in hatching or lightness, for prints in grey), and a small orthographic drawer of patches."""
import os
import matplotlib
matplotlib.use('pdf')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle
import geometry as g

HERE = os.path.dirname(os.path.abspath(__file__))
BLUE, ORANGE, GREEN, RED, SKY, PINK, YELLOW = '#0072B2', '#E69F00', '#009E73', '#D55E00', '#56B4E9', '#CC79A7', '#F0E442'
INK, GREY, LIGHT, PALE = '#222222', '#777777', '#BBBBBB', '#E8EDF2'
COLUMN, PAGE = 3.35, 7.0
plt.rcParams.update({
    'font.family': 'STIXGeneral', 'mathtext.fontset': 'stix', 'font.size': 8, 'axes.titlesize': 8, 'axes.labelsize': 8,
    'xtick.labelsize': 7, 'ytick.labelsize': 7, 'legend.fontsize': 7, 'axes.linewidth': 0.6, 'lines.linewidth': 1.1,
    'xtick.major.width': 0.5, 'ytick.major.width': 0.5, 'xtick.major.size': 2.5, 'ytick.major.size': 2.5, 'hatch.linewidth': 0.5,
    'legend.frameon': False, 'axes.spines.top': False, 'axes.spines.right': False, 'pdf.fonttype': 42, 'text.color': INK,
    'axes.edgecolor': GREY, 'axes.labelcolor': INK, 'xtick.color': INK, 'ytick.color': INK, 'savefig.dpi': 300})


def save(fig, name):
    fig.savefig(f'{HERE}/{name}.pdf', metadata={'CreationDate': None}); plt.close(fig)


def bare(ax, equal=True):
    ax.set_axis_off()
    if equal:
        ax.set_aspect('equal')


def title(ax, text, **kw):
    ax.set_title(text, loc='left', pad=3, **kw)


def arrow(ax, a, b, colour=INK, lw=1.0, style='-|>', size=7, **kw):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=size, color=colour, lw=lw, shrinkA=0, shrinkB=0, **kw))


class Eye:
    """An orthographic view from `yaw` and `pitch` degrees, y up: points to (x, y) on the page and the depth towards the eye."""
    def __init__(self, yaw, pitch, up='y'):
        a, b = np.radians([yaw, pitch])
        back = np.array([np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)])
        right = np.array([np.cos(a), 0, -np.sin(a)])
        self.m = np.stack([right, np.cross(back, right), back])
        if up == 'z':
            self.m = self.m[:, [0, 2, 1]] * [1, -1, 1] if False else self.m @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])

    def __call__(self, p):
        q = np.asarray(p, float) @ self.m.T
        return q[..., :2]

    def depth(self, p):
        return np.asarray(p, float) @ self.m[2]


def shade(colour, n, eye):
    light = eye.m.T @ np.array([-0.4, 0.55, 0.73])
    k = 0.72 + 0.28 * abs(n @ light) / (np.linalg.norm(n) + 1e-300)
    return np.array(matplotlib.colors.to_rgb(colour)) * k


def quads(P, n, area=(0, 0, 1, 1), m=None):
    """The patch over the area as n x m facets: corners (.., 4, 3)."""
    m = m or n
    u, v = np.meshgrid(area[0] + area[2] * np.linspace(0, 1, n + 1), area[1] + area[3] * np.linspace(0, 1, m + 1), indexing='ij')
    s = g.at(P, u, v)[0]
    return np.stack([s[:-1, :-1], s[1:, :-1], s[1:, 1:], s[:-1, 1:]], 2).reshape(-1, 4, 3)


def facets(ax, eye, q, colours, edge=None, lw=0.2, alpha=1, zorder=1):
    """Painted from back to front."""
    colours = np.asarray(colours, object) if not isinstance(colours, str) else np.array([colours] * len(q), object)
    order = np.argsort(eye.depth(q.mean(1)))
    n = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])
    fill = [shade(colours[k], n[k], eye) for k in order]
    ax.add_collection(PolyCollection(eye(q[order]), facecolors=fill, edgecolors=edge or fill, linewidths=lw, alpha=alpha, zorder=zorder))


def curve(P, u, v):
    return g.at(P, u, v)[0]
