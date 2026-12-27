#!/usr/bin/env python3
"""The folders of src/ depend one way only (docs/STYLE.md section 4): each may use the ones listed before it, never a later one.
Also fails on a folder that is not listed, a folder with a single file, and a file main.rt does not declare.
usage: tests/source-layers.py [SRC_DIR=src]   (exit 0 = clean; prints the graph and every back edge)"""
import os, re, sys

ORDER = ['io', 'math', 'bezier', 'shapes', 'shading', 'scene', 'render', 'app']

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else 'src'
    bad = []
    modules = dict(re.findall(r'^mod (\w+) \{(.*?)^\}', open(f'{src}/main.rt').read(), re.M | re.S))
    for folder in sorted(f for f in os.listdir(src) if os.path.isdir(os.path.join(src, f))):
        if folder not in ORDER:
            bad.append(f'{src}/{folder}: not in the ORDER of tests/source-layers.py')
    for rank, folder in enumerate(ORDER):
        uses, files = set(), sorted(f for f in os.listdir(os.path.join(src, folder)) if f.endswith('.rt'))
        declared = set(re.findall(r'pub mod (\w+);', modules.get(folder, '')))
        if len(files) < 2:
            bad.append(f'{src}/{folder}: a folder with {len(files)} file(s)')
        bad += [f'{src}/{folder}/{f}: not declared in main.rt' for f in files if f[:-3] not in declared]
        for f in files:
            for number, line in enumerate(open(f'{src}/{folder}/{f}'), 1):
                for target in re.findall(r'\b(?:crate|super::super)::(\w+)', line.split('//')[0]):
                    if target not in ORDER:
                        bad.append(f'{src}/{folder}/{f}:{number}: unknown folder {target}: {line.strip()}')
                    elif ORDER.index(target) > rank:
                        bad.append(f'{src}/{folder}/{f}:{number}: back edge {folder} -> {target}: {line.strip()}')
                    elif target != folder:
                        uses.add(target)
        print(f'{folder:8s} -> {" ".join(t for t in ORDER if t in uses) or "-"}')
    print('\n'.join(bad + [f'layers: {len(bad)} problem(s) in {src}']))
    sys.exit(bool(bad))

main()
