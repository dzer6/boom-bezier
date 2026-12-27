# The article

The article is [bezier-path-tracing.pdf](../../../bezier-path-tracing.pdf), and as Markdown [article.md](../article.md) with its illustrations/.
All of it is made from `main.tex`, `references.bib` and `figures/` here: change these, not the results.

- **To make it:** `./build.sh` (Docker with the image `texlive/texlive:latest-medium`, pandoc, poppler). It prints undefined references and overfull lines; no line means none.
- **The drawn figures:** `python3 figures/fig_structure.py`, `fig_hit.py`, `fig_light.py` (numpy, matplotlib, mpmath, pillow). A figure's name as argument draws only that one.
  `geometry.py` is a second, small implementation of cell, tile and search in Python; the figures use it. `find_newton.py` finds the two rays of the Newton figure (`newton-cases.json`).
- **The rendered pictures in figures:** `figures/variants.sh OUTDIR` builds the renderer and changed copies of it, then `python3 figures/renders.py OUTDIR`.
- **How exact the shapes are:** `python3 figures/shapes.py OUTDIR` after `variants.sh`; it also writes `shapes.json`, the patches of the shapes figure.
- **Other measurements made for the article:** `figures/accuracy.sh OUTDIR` (hits against ground truth) and `figures/cost.sh BINARY OUTDIR` (instructions and memory, macOS).
- **Where each claim comes from:** `claims.md`. Change a number there and in `main.tex` together.
