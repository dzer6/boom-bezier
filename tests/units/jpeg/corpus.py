#!/usr/bin/env python3
"""Damaged-JPEG corpus for tests/units/jpeg (deterministic): every header truncation of earth.jpg (DRI) and wood.jpg
(9 KB APP2 ICC), big APPn/COM segments cut inside the SOS (fill-boundary checks), random scan truncations and
random byte corruptions of all three textures. OUTDIR/tables: quantisation tables far too large (samples out of range,
32-bit overflow in the inverse DCT), without colour profiles. usage: corpus.py REPO OUTDIR"""
import os, random, sys
repo, out = sys.argv[1], sys.argv[2]
os.makedirs(os.path.join(out, 'tables'), exist_ok=True)
tex = lambda f: open(os.path.join(repo, 'models/textures', f + '.jpg'), 'rb').read()
def w(name, data):
    open(os.path.join(out, name), 'wb').write(data)
e, wd = tex('earth'), tex('wood')
for n in range(2, 831):
    w('e%04d.jpg' % n, e[:n])
for n in range(2, 9901, 3):
    w('w%05d.jpg' % n, wd[:n])
for n in range(9860, 9901):
    w('w%05d.jpg' % n, wd[:n])
for m in list(range(0xE0, 0xF0)) + [0xFE]:
    seg = bytes([0xFF, m, 6000 >> 8, 6000 & 255]) + bytes([0x55]) * 5998
    f = e[:2] + seg + e[2:]
    w('m%02x.jpg' % m, f[:816 + len(seg)])
    w('m%02x-full.jpg' % m, f)
random.seed(7)
for f in ['earth', 'tiles', 'wood']:
    b = tex(f)
    for i in range(40):
        n = random.randrange(10000, len(b))
        w('%s-t%d.jpg' % (f, n), b[:n])
    for i in range(25):
        x = bytearray(b)
        for _ in range(random.choice([1, 1, 3])):
            x[random.randrange(10000, len(b))] = random.randrange(256)
        w('%s-f%d.jpg' % (f, i), bytes(x))

def requantised(data, precision, value):
    """data without its colour profile (APP2), every quantisation table replaced by one of the given precision whose
    entry k is value(k)."""
    parts, at = [data[:2]], 2
    while data[at + 1] != 0xDA:
        end = at + 2 + int.from_bytes(data[at + 2:at + 4], 'big')
        if data[at + 1] == 0xDB:
            size, body, at = 128 if precision else 64, b'', at + 4
            while at < end:
                values = b''.join(value(k).to_bytes(2 if precision else 1, 'big') for k in range(64))
                body += bytes([precision << 4 | data[at] & 15]) + values
                at += 129 if data[at] >> 4 else 65
            parts.append(b'\xff\xdb' + (len(body) + 2).to_bytes(2, 'big') + body)
        elif data[at + 1] != 0xE2:
            parts.append(data[at:end])
        at = end
    return b''.join(parts) + data[at:]
for f in ['earth', 'tiles', 'wood']:
    for q in [0, 30, 90, 255]:
        w('tables/%s-q%d.jpg' % (f, q), requantised(tex(f), 0, lambda k: q))
    for q in [256, 1000, 32768, 65535]:
        w('tables/%s-Q%d.jpg' % (f, q), requantised(tex(f), 1, lambda k: q))
    for i in range(6):
        w('tables/%s-qr%d.jpg' % (f, i), requantised(tex(f), i % 2, lambda k: random.randrange(65536 if i % 2 else 256)))
