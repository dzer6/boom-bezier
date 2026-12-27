"""Exact values of the functions in src/math/libm.rt, from mpmath: records of six little-endian numbers, function (u64),
x, y, the nearest f64 to the result, what that misses, and the size of its last place. usage: gen.py OUT"""
import math
import random
import struct
import sys

import mpmath as m

COUNT = 6000   # of each row below
r = random.Random(12345)


def any_size(low, high):
    return r.choice((-1, 1)) * 10 ** r.uniform(low, high)


ROWS = [
    (0, m.sin, lambda: (r.uniform(-50, 50), 0.0)), (0, m.sin, lambda: (any_size(-9, 12), 0.0)),
    (1, m.cos, lambda: (r.uniform(-50, 50), 0.0)), (1, m.cos, lambda: (any_size(-9, 12), 0.0)),
    # next to the multiples of pi/2, where what is left of x is tiny
    (0, m.sin, lambda: (r.randint(-10 ** 6, 10 ** 6) * (math.pi / 2), 0.0)),
    (1, m.cos, lambda: (r.randint(-10 ** 6, 10 ** 6) * (math.pi / 2), 0.0)),
    (2, m.atan2, lambda: (r.uniform(-1, 1), r.uniform(-1, 1))), (2, m.atan2, lambda: (any_size(-300, 300), any_size(-300, 300))),
    (2, m.atan2, lambda: (any_size(-3, 3), any_size(-3, 3))),
    (3, m.tan, lambda: (r.uniform(-1.57, 1.57), 0.0)), (4, m.acos, lambda: (r.uniform(-1, 1), 0.0)),
    (5, m.power, lambda: (r.uniform(0, 1), 5.0)), (5, m.power, lambda: (r.uniform(0, 1), 18.0)),
]

with open(sys.argv[1], 'wb') as out:
    for number, function, inputs in ROWS:
        for _ in range(COUNT):
            x, y = inputs()
            m.mp.prec = 1200 if abs(x) > 1e4 or 0 < abs(y) < 1e-4 or 0 < abs(x) < 1e-4 else 220
            true = function(m.mpf(x), m.mpf(y)) if number in (2, 5) else function(m.mpf(x))
            near = float(true)
            out.write(struct.pack('<Qddddd', number, x, y, near, float(true - m.mpf(near)), math.ulp(near)))
