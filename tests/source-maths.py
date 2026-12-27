#!/usr/bin/env python3
"""Finds vector maths written out component by component instead of with the operators of V3 (docs/STYLE.md R1):
  lines   three neighbouring lines that differ only in the axis (px = o.x + d.x * t; py = ...; pz = ...)
  triple  v3(..) or [.., .., ..] whose three entries differ only in the axis
  dot     a.x * b.x + a.y * b.y + a.z * b.z
usage: tests/source-maths.py [SRC_DIR=src]   (exit 0 = clean; prints every hit; reads sub-folders)"""
import os, re, sys

# Files whose triples are no vectors: V3 itself, alone and four at a time, the elementary functions, colour planes of a JPEG, text readers.
SKIP = {'vec3.rt', 'lanes.rt', 'libm.rt', 'jpeg.rt', 'edn.rt', 'numbers.rt'}
# The remaining places, each with the reason why it is not V3 arithmetic: (file, text on the line).
ALLOWED = [
    ('pose.rt',  'v3(p.dot(x), p.dot(y), p.dot(z))'),            # a matrix times a vector: x, y, z are its rows
    ('patch.rt', 'points[0] * weights[0] + points[1]'),          # the blend of four control points, not of axes
    ('ray.rt', 'v3(1.0 / dir.x, 1.0 / dir.y, 1.0 / dir.z)'),     # reciprocals, the one place that needs them
]
TERM = r'((?:[^\[\](),]|\[[^\[\]]*\]|\([^()]*\))+)'
TRIPLE = re.compile(r'(?:\[|v3\()' + ','.join([TERM] * 3) + r'(?:\]|\))')
PRODUCT = re.compile(r'([\w.]+(?:\[0\]|\.x))\*([\w.]+(?:\[0\]|\.x))\+')

def marked(text, axis):
    """The text with every mark of this axis (.x, [0], px, px0) replaced by @."""
    text, c = text.replace(f'[{axis}]', '[@]'), 'xyz'[axis]
    text = re.sub(rf'\b([a-z_]*?){c}(\d?)\b', r'\1@\2', text)
    return re.sub(r'\s+', '', text).rstrip(',;')

def same_but_axis(parts):
    a, b, c = (marked(part, axis) for axis, part in enumerate(parts))
    return a == b == c and '@' in a and len(a) > 1

def on_axis(name, axis):
    return name.replace('[0]', f'[{axis}]') if '[0]' in name else name[:-1] + 'xyz'[axis]

def hits(lines):
    for i, line in enumerate(lines):
        three = lines[i:i + 3]
        loop = line.strip().startswith('for ')                    # nested loops over x, y, z are no arithmetic
        if len(three) == 3 and len(line.strip()) >= 8 and not loop and same_but_axis(three):
            yield i, 'lines'
        for m in TRIPLE.finditer(line):
            if same_but_axis(m.groups()):
                yield i, 'triple'
        dense = re.sub(r'\s+', '', line)
        for m in PRODUCT.finditer(dense):
            if all(f'{on_axis(m[1], k)}*{on_axis(m[2], k)}' in dense for k in (1, 2)):
                yield i, 'dot'

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else 'src'
    count = 0
    for folder, _, files in sorted(os.walk(src)):
        for name in sorted(files):
            if not name.endswith('.rt') or name in SKIP:
                continue
            path = os.path.join(folder, name)
            lines = [line.split('//')[0].rstrip() for line in open(path)]
            for i, kind in hits(lines):
                if not any(name == f and text in lines[i] for f, text in ALLOWED):
                    count += 1
                    print(f'{path}:{i + 1}: component maths ({kind}), write it with V3: {lines[i].strip()[:110]}')
    sys.exit(count > 0)

main()
