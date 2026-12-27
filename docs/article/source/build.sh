#!/bin/bash
# Makes the article: bezier-path-tracing.pdf in the root of the repository, ../article.md and ../illustrations/.
# LaTeX runs in Docker; markdown.py needs pandoc and pdftocairo (brew install pandoc poppler).
cd "$(dirname "$0")" || exit 1
docker run --rm -v "$PWD:/w" -w /w texlive/texlive:latest-medium latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex > /dev/null || { tail -20 main.log; exit 1; }
grep -n 'undefined\|Overfull\|^!' main.log
mv main.pdf ../../../bezier-path-tracing.pdf && ./markdown.py
