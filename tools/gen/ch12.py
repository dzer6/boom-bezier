#!/usr/bin/env python3
"""scenes/ch12.scene.edn: the random scene of the Clojure ray tracer (ch12_random_scene.clj), written out. The ground and
three teapots, a grid of teacups and a grid of small spheres, each jittered and of a random material; the ones too close
to the metal teapot are left out. SEED moves the random cups and spheres.
usage: tools/gen/ch12.py [SEED=42] > scenes/ch12.scene.edn"""
import math, sys

MASK = 0xFFFFFFFF

def mix(x):
    """Rng.hash: the "lowbias32" integer finaliser."""
    x &= MASK
    x = (x ^ x >> 16) * 0x7FEB352D & MASK
    x = (x ^ x >> 15) * 0x846CA68B & MASK
    return x ^ x >> 16

class Stream:
    def __init__(self, seed):
        self.state = mix(seed)

    def between(self, low, high):
        self.state = (self.state * 747796405 + 0xACB4F2BB) & MASK
        return low + (high - low) * ((mix(self.state) >> 8) / 16777216)

def triple(values):
    return '[%s]' % ' '.join(map(repr, values))

def material(choose, random):
    if choose < 0.6:
        return '{:lambertian %s}' % triple([random.between(0.0, 1.0) ** 2 for _ in range(3)])
    if choose < 0.9:
        return '{:metal %s :fuzz %r}' % (triple([random.between(0.5, 1.0) for _ in range(3)]), random.between(0.0, 1.0))
    return '{:dielectric %r}' % random.between(1.0, 2.0)

def scattered(step, random):
    """(x, z, material) on a grid from -11 to 11; the draws are the jitter, the choice, then the material."""
    for a in range(-11, 11, step):
        for b in range(-11, 11, step):
            x, z = a + random.between(0.0, 0.9), b + random.between(0.0, 0.9)
            choose = random.between(0.0, 1.0)
            if math.hypot(x - 4.0, z) > 0.9:
                yield x, z, material(choose, random)

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 42
random = Stream(seed)
cups = list(scattered(2, random))
balls = list(scattered(3, random))
materials = [':cup-%d %s' % (i, m) for i, (_, _, m) in enumerate(cups)] + [':ball-%d %s' % (i, m) for i, (_, _, m) in enumerate(balls)]
objects = ['{:model :teacup :at [%r 0.2 %r] :scale 0.4 :material :cup-%d}' % (x, z, i) for i, (x, z, _) in enumerate(cups)] \
    + ['{:sphere {:center [%r 0.2 %r] :radius 0.2} :material :ball-%d}' % (x, z, i) for i, (x, z, _) in enumerate(balls)]
print(''';; The random scene of the Clojure ray tracer: three teapots among teacups and small spheres.
;; Written by tools/gen/ch12.py %d; the cups and spheres are random, the rest is showcase.scene.edn.
{:include ["showcase.scene.edn"]
 :models {:teacup {:bpt "../models/teacup.bpt" :transform :teacup}}
 :materials {%s}
 :objects [%s]}''' % (seed, '\n             '.join(materials), '\n           '.join(objects)))
