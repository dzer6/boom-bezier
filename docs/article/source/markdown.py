#!/usr/bin/env python3
"""Writes ../article.md and ../illustrations/ from main.tex, after build.sh has run LaTeX (numbers of figures, sections and references come from
main.aux, the list of references from main.bbl). Needs pandoc and pdftocairo."""
import os, re, shutil, subprocess

os.chdir(os.path.dirname(os.path.abspath(__file__)))
tex, aux, bbl = (open('main.' + kind).read() for kind in ('tex', 'aux', 'bbl'))
number = dict(re.findall(r'\\newlabel\{([^}]+)\}\{\{([^}]*)\}', aux))
cited = dict(re.findall(r'\\bibcite\{([^}]+)\}\{\{(\d+)\}', aux))
authors = dict(re.findall(r'\\bibcite\{([^}]+)\}\{\{\d+\}\{\d*\}\{\{(.*?)\}\}\{\{', aux))
OUT = '../illustrations'
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)


def group(text, start):
    """The text in the braces that open at or after `start`, and the place behind them."""
    begin = text.index('{', start)
    depth = 0
    for k in range(begin, len(text)):
        depth += (text[k] == '{') - (text[k] == '}')
        if depth == 0:
            return text[begin + 1:k], k + 1


def pandoc(text):
    macros = '\n'.join(re.findall(r'^\\newcommand\{\\(?:vect|eps|ten|by)\}.*$', tex, re.M)) + '\n'
    done = subprocess.run(['pandoc', '-f', 'latex', '-t', 'gfm+tex_math_dollars-tex_math_gfm', '--wrap=none', '--shift-heading-level-by=1'],
                          input=macros + text, capture_output=True, text=True, check=True)
    assert not done.stderr, done.stderr
    return done.stdout.strip()


def plain_numbers(text):
    """References by number: figures, tables, sections, equations and the literature."""
    text = re.sub(r'\\figs\{([^}]*)\}\{([^}]*)\}', r'Figures~\\ref{fig:\1} and~\\ref{fig:\2}', text)
    for short, long, kind in ('fig', 'Figure', 'fig'), ('tab', 'Table', 'tab'), ('sect', 'Section', 'sec'):
        text = re.sub(r'\\%s\{([^}]*)\}' % short, lambda m: f'{long}~\\ref{{{kind}:{m[1]}}}', text)
    text = re.sub(r'\\eqref\{([^}]*)\}', lambda m: f'({number[m[1]]})', text)
    text = re.sub(r'\\ref\{([^}]*)\}', lambda m: number[m[1]], text)
    text = re.sub(r'\\citet\{([^},]*)\}', lambda m: f'{authors[m[1]]} [{cited[m[1]]}]', text)
    text = re.sub(r'~?\\cite\{([^}]*)\}', lambda m: ' [' + ', '.join(sorted((cited[k.strip()] for k in m[1].split(',')), key=int)) + ']', text)
    assert not re.search(r'\\(cite|[a-z]*ref\b)', text), text
    return text


def equation(match):
    """A display with the numbers of its labels."""
    body = re.sub(r'\\label\{([^}]*)\}', lambda m: f'\\tag{{{number[m[1]]}}}', match[2])
    if match[1] == 'align':   # one display for each line: a \tag may stand only once in it
        return '\n\n'.join('\\[' + re.sub(r'(?<!\\)&&?', r'\\quad ', line) + '\\]' for line in body.split(r'\\') if line.strip())
    return '\\[' + body + '\\]'


def picture(body):
    caption, _ = group(body, body.index(r'\caption'))
    label = re.search(r'\\label\{(fig:[^}]*)\}', body)[1]
    title = f'**Figure {number[label]}:** ' + pandoc(plain_numbers(re.sub(r'\\label\{[^}]*\}', '', caption))).replace('\n', ' ')
    file = re.search(r'\\includegraphics\[[^]]*\]\{([^}]*)\}', body)
    if not file:
        return '```rust\n' + re.search(r'\\begin\{verbatim\}\n(.*?)\\end\{verbatim\}', body, re.S)[1] + '```\n\n' + title
    name = f'{int(number[label]):02d}-' + os.path.splitext(file[1])[0]
    if file[1].endswith('.pdf'):
        subprocess.run(['pdftocairo', '-png', '-singlefile', '-r', '220', 'figures/' + file[1], f'{OUT}/{name}'], check=True)
        name += '.png'
    else:
        name += os.path.splitext(file[1])[1]
        shutil.copy('figures/' + file[1], f'{OUT}/{name}')
    return f'![Figure {number[label]}](illustrations/{name})\n\n{title}'


def table(body):
    caption, _ = group(body, body.index(r'\caption'))
    label = re.search(r'\\label\{(tab:[^}]*)\}', body)[1]
    rows = body[group(body, body.index(r'\begin{tabular}') + len(r'\begin{tabular}'))[1]:body.index(r'\end{tabular}')]
    rows = re.sub(r'\\multicolumn\{\d\}\{(?:[^{}]|\{[^{}]*\})*\}\{(\\emph\{[^{}]*\}[^{}\\]*)\}', r'\1', rows)   # a heading inside the table
    rows = rows.replace(r'\midrule', 'MIDRULE')
    rows = re.sub(r'\\(top|bottom)rule|\\addlinespace(\[[^]]*\])?|\\multicolumn\{\d\}\{(?:[^{}]|\{[^{}]*\})*\}', '', rows)
    parts = [[re.split(r'(?<!\\)&', row) for row in re.split(r'\\\\(?:\[[^]]*\])?', part) if row.strip()] for part in rows.split('MIDRULE')]
    assert len(parts) % 2 == 0, label   # a header, its rows, and perhaps another header with rows of its own
    cell = lambda text: pandoc(plain_numbers(text.strip())).replace("\n", " ").replace("|", "\\|").replace("<!-- -->", " ") if text.strip() else ''

    def grid(header, lines):
        """One Markdown table: a header of several lines becomes one line, and a sub-row names the row it belongs to."""
        width = max(map(len, header + lines))
        header = [[' '.join(row[k].strip() for row in header if k < len(row)) for k in range(width)]]
        parent = ''
        for line in lines:
            if line[0].strip().startswith(r'\quad'):
                line[0] = parent + ', ' + line[0].strip()[5:].strip()
            else:
                parent = line[0].strip()
        lines = ['| ' + ' | '.join(cell(text) for text in line + [''] * (width - len(line))) + ' |' for line in header + lines]
        return '\n'.join([lines[0], '|' + ' --- |' * width] + lines[1:])

    title = f'**Table {number[label]}:** ' + pandoc(plain_numbers(re.sub(r'\\label\{[^}]*\}', '', caption)))
    return '\n\n'.join([title] + [grid(header, lines) for header, lines in zip(parts[::2], parts[1::2])])


body = tex[tex.index(r'\begin{abstract}'):tex.index(r'\bibliographystyle') if r'\bibliographystyle' in tex else tex.index(r'\end{document}')]
kept = []


def keep(text):
    """Finished Markdown, put back when pandoc is through."""
    kept.append(text)
    return f'\n\nKEPT{len(kept) - 1}KEPT\n\n'


top = tex[:tex.index(r'\begin{abstract}')]
teaser = picture(top[top.index(r'\includegraphics'):].replace(r'\captionof{figure}', r'\caption'))
abstract = body[body.index(r'\noindent') + 9:body.index(r'\end{abstract}')]
body = body[body.index(r'\section'):]
body = re.sub(r'\\begin\{figure(\*?)\}(.*?)\\end\{figure\1\}', lambda m: keep(picture(m[2])), body, flags=re.S)
body = re.sub(r'\\begin\{table(\*?)\}(.*?)\\end\{table\1\}', lambda m: keep(table(m[2])), body, flags=re.S)
body = body.replace(r'\appendix', '')
body = re.sub(r'\\begin\{(equation|align)\}(.*?)\\end\{\1\}', equation, body, flags=re.S)


counters = [0, 0, 0]


def numbered(match):
    """The number that LaTeX gives a heading, written out."""
    level = match[1].count('sub')
    if match[2]:
        return match[0]
    counters[level] += 1
    counters[level + 1:] = [0] * (2 - level)
    own = '.'.join(str(n) for n in counters[:level + 1])
    if 'Constants' in body[match.end():match.end() + 12]:
        own = 'A'
    return f'\\{match[1]}section{{{own} '


body = re.sub(r'\\((?:sub)*)section(\*?)\{', numbered, body)
body = re.sub(r'\\label\{[^}]*\}', '', body)
text = pandoc(plain_numbers(body)).replace('<!-- -->', '')
text = re.sub(r'\s*\$\$\s*(.*?)\s*\$\$\s*', r'\n\n$$\n\1\n$$\n\n', text, flags=re.S)   # a display is a paragraph
text = re.sub(r'^##### (.*)\n+', r'**\1** ', text, flags=re.M)   # LaTeX's run-in headings
text = re.sub(r'\n{3,}', '\n\n', re.sub(r'KEPT(\d+)KEPT', lambda m: kept[int(m[1])], text))

entries = re.split(r'\\bibitem\[(?:[^\[\]{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\]\{[^}]*\}', bbl[:bbl.index(r'\end{thebibliography}')])[1:]
literature = [pandoc(re.sub(r'\\doi\{([^}]*)\}', r'\\href{https://doi.org/\1}{doi:\1}', e.replace(r'\newblock', '').replace(r'\penalty0', ''))).replace('\n', ' ') for e in entries]
assert len(literature) == len(cited), (len(literature), len(cited))
open('../article.md', 'w').write('\n\n'.join([
    '# Path Tracing Bicubic Bézier Patches without Triangles: Proven Cells, a Numerical Search for the Rest', 'Andrew Panfilov, December 2026',
    '*As a PDF: [bezier-path-tracing.pdf](../../bezier-path-tracing.pdf). This file is made from source/main.tex by source/build.sh.*',
    teaser, '## Abstract', pandoc(plain_numbers(abstract)), text, '## References',
    '\n'.join(f'{k}. {entry}' for k, entry in enumerate(literature, 1))]) + '\n')
