#!/usr/bin/env python3
"""Compares what the renderer makes today with approved results: pictures (tests/saved/*.png, every pixel), depth and normal
files (their sha256), console texts and exit codes (tests/saved/texts.txt), for every case of tests/cases.txt and every scene file.
The results are the same bits on every machine. So any difference comes from a change, wanted or not.

usage: tests/saved.py [--docker rosetta|qemu] [--pictures] [--approve] [--jobs N] BINARY [NAME...]
  BINARY      tools/rust-native.sh builds one for this machine; a Rattle build (x86-64 Linux) needs --docker on a Mac
  NAME        only cases whose name or arguments contain this
  --pictures  only the cases that render a picture. With TRUTH_PROVE=1 and the checker (tests/truth/build.sh) as BINARY this also
              proves that every ray of these pictures finds its nearest crossing
  --approve   saves today's results. First look at the panels (saved | today | difference) that a run without it writes
Exit 0 = everything as saved. Today's results are in GATE_DIR (default /tmp/boom-gate/saved)."""
import argparse, difflib, glob, hashlib, os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

REPO = os.path.realpath(os.path.join(os.path.dirname(__file__), '..'))
SAVED = os.path.join(REPO, 'tests/saved')
TODAY = os.path.realpath(os.environ.get('GATE_DIR', '/tmp/boom-gate/saved'))
IMAGES = {'rosetta': ('linux/amd64', 'boom-rattle:latest', []), 'qemu': ('linux/arm64', 'boom-qemu:latest', ['qemu-x86_64', '-cpu', 'max'])}
TIMES = [(r'built in [0-9.]+ ms', 'built in X ms'), (r'build=[0-9.]+ ms', 'build=X ms'), (r'traced in [0-9.]+ ms', 'traced in X ms'),
         (r'\b(min|median|max|wallMs|nsPerRay)=[0-9.]+', r'\1=X'),
         (r'render: [0-9.]+ ms', 'render: X ms'), (r'wall [0-9.]+ ms, [0-9.]+ ns', 'wall X ms, X ns'), (r'"compute_ms": *[0-9.]+', '"compute_ms": X')]


def cases():
    """(name, arguments); the name is empty when no picture is expected."""
    listed = [line.split('|', 1) for line in open(os.path.join(REPO, 'tests/cases.txt')) if line.strip() and line[0] != '#']
    found = [(name.strip(), arguments.split()) for name, arguments in listed]
    for pattern in 'scenes/*', 'tests/scenes/features/*', 'tests/scenes/fixtures/*/*':
        for path in sorted(glob.glob(pattern + '.scene.edn', root_dir=REPO)):
            if path != 'tests/scenes/fixtures/include/base.scene.edn':   # only a part of a scene
                name = os.path.basename(path).removesuffix('.scene.edn')
                size = '--render-mode pathtrace --width 120 --height 90 --samples 4 --seed 3'
                found.append((os.path.basename(os.path.dirname(path)) + '-' + name, ['--scene-file', path] + size.split()))
    for path in sorted(glob.glob('tests/scenes/errors/*.scene.edn', root_dir=REPO)):
        found.append(('', ['--scene-file', path] + '--render-mode pathtrace --width 8 --height 8 --samples 1'.split()))
    names = [name for name, _ in found if name]
    assert len(names) == len(set(names)), 'two cases have the same name'
    return found


def run(command, number, case):
    """Runs one case; gives its text: the arguments, console text, .json files, the hashes of the .f32 files and the exit code."""
    name, arguments = case
    out = os.path.join(TODAY, 'files', str(number))
    os.makedirs(out)
    picture = os.path.join(TODAY, name + '.png') if name else os.path.join(out, 'picture.png')
    # --output comes first: some cases end in an option without its value
    line = command + ['--output', picture] + [word.replace('OUT', out) for word in arguments]
    done = subprocess.run(line, cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=900)
    notes = [open(path).read().rstrip('\n') + '\n' for path in sorted(glob.glob(out + '/*.json'))]
    text = ''.join([done.stdout.decode()] + notes).replace(picture, 'PICTURE').replace(out, 'OUT').replace(REPO, 'REPO')
    for pattern, masked in TIMES:
        text = re.sub(pattern, masked, text)
    for path in sorted(glob.glob(out + '/*.f32')):
        text += f'{os.path.basename(path)} sha256 {hashlib.sha256(open(path, "rb").read()).hexdigest()}\n'
    return f'$ {" ".join(arguments)}\n{text}exit {done.returncode}\n', done.stderr.decode()


def pixels(path):
    return np.asarray(Image.open(path).convert('RGB'), dtype=np.int16) if os.path.exists(path) else None


def compare_picture(name):
    """What differs in a picture, or None; writes the panel of a changed one."""
    old, new = pixels(f'{SAVED}/{name}.png'), pixels(f'{TODAY}/{name}.png')
    if old is None or new is None:
        return 'no saved picture' if old is None else 'no picture was made'
    if old.shape != new.shape:
        return 'another size'
    difference = np.abs(old - new)
    if not difference.any():
        return None
    panel = np.concatenate([old, new, np.minimum(difference * 8, 255)], axis=1).astype(np.uint8)
    Image.fromarray(panel).save(f'{TODAY}/{name}-panel.png')
    changed = int(difference.any(axis=2).sum())
    return f'{changed} of {old.shape[0] * old.shape[1]} pixels differ, by at most {difference.max()}: {TODAY}/{name}-panel.png'


def approve(names, texts, all_cases):
    for name in names:
        new = pixels(f'{TODAY}/{name}.png')
        if new is None:
            sys.exit(f'{name}: no picture was made; nothing more is approved')
        old = pixels(f'{SAVED}/{name}.png')
        if old is None or not np.array_equal(old, new):
            Image.fromarray(new.astype(np.uint8)).save(f'{SAVED}/{name}.png', optimize=True)
    open(f'{SAVED}/texts.txt', 'w').write('\n'.join(texts))
    for path in glob.glob(SAVED + '/*.png') if all_cases else []:
        if os.path.basename(path)[:-4] not in names:
            print('no case uses', path)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('binary')
    parser.add_argument('only', nargs='*', metavar='NAME')
    parser.add_argument('--docker', choices=IMAGES)
    parser.add_argument('--pictures', action='store_true')
    parser.add_argument('--approve', action='store_true')
    parser.add_argument('--jobs', type=int, default=4)
    options = parser.parse_args()
    if os.path.exists(TODAY) and os.listdir(TODAY) and not os.path.isdir(TODAY + '/files'):
        sys.exit(f'{TODAY} holds something else')
    shutil.rmtree(TODAY, ignore_errors=True)
    os.makedirs(TODAY)

    chosen = [case for case in cases() if (case[0] or not options.pictures)
              and (not options.only or any(word in case[0] + ' ' + ' '.join(case[1]) for word in options.only))]
    if not chosen:
        sys.exit('no such case')
    if options.approve and (options.only or options.pictures):
        sys.exit('--approve saves all cases or none')
    binary, container = os.path.realpath(options.binary), None
    command = [binary]
    if options.docker:
        platform, image, emulator = IMAGES[options.docker]
        folders = [f'-v{folder}:{folder}' for folder in {REPO, TODAY, os.path.dirname(binary)}]
        start = ['docker', 'run', '-d', '--rm', '--platform', platform, *folders, image, 'sleep', '7200']
        container = subprocess.run(start, check=True, stdout=subprocess.PIPE, text=True).stdout.strip()
        command = ['docker', 'exec', '-w', REPO, container, *emulator, binary]
    try:
        with ThreadPoolExecutor(options.jobs) as pool:
            results = list(pool.map(lambda numbered: run(command, *numbered), enumerate(chosen)))
    finally:
        if container:
            subprocess.run(['docker', 'kill', container], stdout=subprocess.DEVNULL)

    texts, names = [text for text, _ in results], [name for name, _ in chosen if name]
    open(TODAY + '/texts.txt', 'w').write('\n'.join(texts))
    if options.approve:
        return approve(names, texts, not options.only)
    saved_texts = {part.split('\n', 1)[0]: part for part in ('\n' + open(SAVED + '/texts.txt').read()).split('\n$ ')[1:]}
    bad = 0
    for (name, arguments), (text, errors) in zip(chosen, results):
        old = '$ ' + saved_texts.get(' '.join(arguments), '(not saved)').rstrip('\n') + '\n'
        wrong = [found for found in [name and compare_picture(name)] if found]
        if old != text:
            wrong.append('\n'.join(difflib.unified_diff(old.split('\n'), text.split('\n'), 'saved', 'today', n=0, lineterm='')))
            wrong += errors.split('\n')[:3]
        if wrong:
            bad += 1
            print(f'DIFFERS {name or " ".join(arguments)}\n  ' + '\n'.join(wrong).replace('\n', '\n  '))
    print(f'saved: {len(chosen)} cases, {len(names)} of them pictures, {bad} differ')
    sys.exit(bad > 0)


main()
