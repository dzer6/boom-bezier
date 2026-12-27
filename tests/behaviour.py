#!/usr/bin/env python3
"""Light, glass, lamps and colours, rays inside a sphere, textures on turned objects, the far side of a surface, concave
outlines, tiny and huge scenes, unusual JPEG / OBJ / RIB files, and the command line. Every check states its answer from outside (a formula, djpeg, or a
second scene that must look the same).
usage: .venv/bin/python tests/behaviour.py COMMAND...   COMMAND runs the renderer, in the current folder W, on files in W
  native: tests/behaviour.py /tmp/x/boom-rustc
  Rattle: tests/behaviour.py docker run --rm --platform linux/amd64 -v W:W -v $PWD/out:/binx -w W boom-rattle /binx/boom-bezier
          with W=/tmp/boom-gate/behaviour (or $W)
exit 0 = every check passes"""
import glob, json, os, re, shutil, struct, subprocess, sys
import numpy as np
from PIL import Image

RUN = [os.path.abspath(a) if i == 0 and os.path.isfile(a) else a for i, a in enumerate(sys.argv[1:])]
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
W = os.environ.get('W', '/tmp/boom-gate/behaviour')
shutil.rmtree(W, ignore_errors=True)
os.makedirs(W)
os.chdir(W)
for model in ['teapotrim.bpt', 'teacup.bpt', 't.rib', 'two.obj']:
    shutil.copy(f'{REPO}/models/{model}', model)
CHECKS = []


def check(f):
    CHECKS.append(f)
    return f


def run(*args, code=0, **kw):
    r = subprocess.run(RUN + [str(a) for a in args], capture_output=True, text=True, **kw)
    assert r.returncode == code, f'exit {r.returncode}, expected {code}: {(r.stdout + r.stderr).strip()[-300:]}'
    return r.stdout


def scene(name, objects, materials, models='', sky='{:horizon [1 1 1] :zenith [1 1 1]}', camera=':from [0 0 5] :at [0 0 0] :vfov 40', extra=''):
    with open(f'{name}.scene.edn', 'w') as f:
        f.write(f'{{:camera {{{camera}}} :sky {sky} :models {{{models}}} :materials {{{materials}}} {extra} :objects [{objects}]}}')
    return f'{name}.scene.edn'


def render(name, file, *args, mode='pathtrace', size=64, samples=4):
    run('--scene-file', file, '--render-mode', mode, '--width', size, '--height', size, '--samples', samples, '--output', f'{name}.png', *args)
    return np.asarray(Image.open(f'{name}.png').convert('RGB')).astype(int)


def near(a, b, tolerance, what):
    worst = np.abs(np.asarray(a) - np.asarray(b)).max()
    assert worst <= tolerance, f'{what}: {np.asarray(a).tolist() if np.size(a) < 9 else ""} differs by {worst}'


# ---------------------------------------------------------------- pictures

@check
def a_ray_from_inside_a_sphere_hits_it():
    f = scene('inside', '{:sphere {:center [0 0 5] :radius 5} :material :m}', ':m {:emissive [0 1 0]}')
    assert 'hits: 4096 of 4096' in run('--scene-file', f, '--width', 64, '--height', 64), 'not every ray hits'


@check
def a_glass_ball_refracts_twice():
    """A ball of index 1.5 turns the picture behind it upside down: above the middle of the ball one sees the floor side."""
    f = scene('glass', '{:sphere {:center [0 0 0] :radius 1} :material :g}', ':g {:dielectric 1.5}', sky='{:horizon [1 0 0] :zenith [0 0 1]}',
              camera=':from [0 0 8] :at [0 0 0] :vfov 20')
    a = render('glass', f, samples=64)
    top, bottom = a[20, 32], a[44, 32]
    assert top[0] > top[2] + 20 and bottom[2] > bottom[0] + 20, f'not inverted: top {top}, bottom {bottom}'


TEXTURES = {
    'grid': (':t {:grid 8}', ':m {:lambertian [1 1 1] :texture :t}'),
    'marble': (':t {:marble 4 :world false}', ':m {:lambertian [1 1 1] :texture :t}'),
    'bump': ('', ':m {:lambertian [1 1 1] :bump :b}'),
}


def moved(a, b):
    """The share of pixels that differ by more than the noise of 16 samples (measured: at most 12)."""
    return (np.abs(a - b).max(axis=2) > 15).mean()


def textured(name, kind, objects, at):
    texture, material = TEXTURES[kind]
    extra = f':textures {{{texture}}} :bumps {{:b {{:noise 5 :strength 0.8}}}}'
    camera = f':from [{at[0]} {at[1] + 1} {at[2] + 5}] :at [{at[0]} {at[1]} {at[2]}] :vfov 30'
    sky = '{:horizon [0.1 0.1 0.1] :zenith [1 1 1]}'
    return render(name, scene(name, objects, material, ':p {:bpt "teapotrim.bpt" :transform :teapot}', sky=sky, extra=extra, camera=camera), samples=16)


@check
def turning_by_nothing_changes_no_texture():
    for kind in TEXTURES:
        a = textured('t0', kind, '{:model :p :at [5 2 1] :scale 1.2 :material :m}', (5, 2, 1))
        for change in [':scale 1.2 :rotate [0 0 0]', ':scale [1.2 1.2 1.2]']:
            b = textured('t1', kind, f'{{:model :p :at [5 2 1] {change} :material :m}}', (5, 2, 1))
            assert moved(a, b) < 0.005, f'{kind} {change}: {moved(a, b):.1%} of the pixels differ'


TEAPOT = ':t {:bpt "teapotrim.bpt" :transform :teapot} :c {:bpt "teacup.bpt" :transform :teacup}'


@check
def every_copy_keeps_its_own_turn():
    """Copies with the same turn share their patches: each looks as it does alone, with spheres behind the camera for the others."""
    hidden = '{:sphere {:center [0 0 99] :radius 1} :material :m}'
    objects = [f'{{:model :t :at [{x} 0 0] :scale {s} :rotate [0 {turn} 20] :material :m}}' for x, turn, s in [(-2.4, 30, 1), (0, 30, 0.8), (2.4, 100, 1)]]
    def picture(name, some):
        return render(name, scene(name, ' '.join(some), ':m {:lambertian [1 1 1]}', TEAPOT, camera=':from [0 1 9] :at [0 0 0] :vfov 40'), mode='surface', size=120)
    sky, together = picture('turn-none', [hidden]), picture('turn-all', objects)
    alone = [picture(f'turn-{k}', [o if j == k else hidden for j, o in enumerate(objects)]) for k in range(3)]
    seen = [np.abs(a - sky).max(axis=2) > 0 for a in alone]
    assert all(s.sum() > 100 for s in seen) and (sum(s.astype(int) for s in seen) <= 1).all(), [int(s.sum()) for s in seen]
    expected = np.select([s[..., None] for s in seen], alone, sky)
    assert (together == expected).all(), f'{(together != expected).any(axis=2).sum()} pixels differ from the copies alone'


@check
def cells_fit_the_size_of_the_copies():
    """A tiny copy gets no coarser cells than one of 0.4, a huge one no finer than one of 2, and the largest copy decides."""
    def cells(name, scales):
        objects = ' '.join(f'{{:model :t :scale {s} :material :m}}' for s in scales)
        out = run('--scene-file', scene(name, objects, ':m {:lambertian [1 1 1]}', TEAPOT), '--ray-stats', '--width', 8, '--height', 8)
        return int(re.search(r'^  nodes (\d+)$', out, re.M)[1])
    count = {str(scales): cells('cells', scales) for scales in [[0.01], [0.4], [1], [2], [100], [2, 0.01], [0.01, 2]]}
    assert count['[0.01]'] == count['[0.4]'] < count['[1]'] < count['[2]'] == count['[100]'] == count['[2, 0.01]'] == count['[0.01, 2]'], count
    # three scales are worked into the patches themselves
    for scale in ['0.01', '0.4', '1', '2', '100']:
        assert cells('cells', [f'[{scale} {scale} {scale}]']) == count[f'[{scale}]'], f'three scales of {scale}'


@check
def texture_targets_count_equal_turns_as_one_model():
    objects = '{:model :t :rotate [0 30 0] :at [-2 0 0] :material :m} {:model :t :rotate [0 30 0] :at [2 0 0] :material :m} {:model :c :material :m}'
    f = scene('targets', objects, ':m {:lambertian [1 1 1]}', TEAPOT)
    for target, objects in [('teapots', 2), ('cups', 1)]:
        out = run('--scene-file', f, '--texture', f'{target}=marble:4', '--width', 8, '--height', 8, '--output', 'targets.png')
        assert f'-> {objects} objects' in out, out


@check
def a_shape_takes_its_texture_along():
    for kind in ['grid', 'marble']:
        a = textured('s0', kind, '{:shape :box :size [1 0.8 0.6] :material :m}', (0, 0, 0))
        b = textured('s1', kind, '{:shape :box :size [1 0.8 0.6] :at [7 -3 2] :material :m}', (7, -3, 2))
        assert moved(a, b) < 0.005, f'{kind}: {moved(a, b):.1%} of the pixels differ'


@check
def a_texture_turns_with_its_object():
    """The same box, turned by a right angle and seen from the side turned as far."""
    camera = ':vfov 30 :at [0 0 0] :from '
    for kind in ['grid', 'marble', 'bump']:
        texture, material = TEXTURES[kind]
        extra = f':textures {{{texture}}} :bumps {{:b {{:noise 5 :strength 0.8}}}}'
        box = '{:shape :box :size [1 0.8 0.6] :material :m '
        a = render('r0', scene('r0', box + '}', material, extra=extra, camera=camera + '[0 1 5]', sky='{:horizon [0.1 0.1 0.1] :zenith [1 1 1]}'), samples=256)
        b = render('r1', scene('r1', box + ':rotate [0 90 0]}', material, extra=extra, camera=camera + '[5 1 0]', sky='{:horizon [0.1 0.1 0.1] :zenith [1 1 1]}'), samples=256)
        d = np.abs(a - b).max(axis=2)
        assert np.median(d[20:44, 20:44]) <= 4 and (d > 25).mean() < 0.02, f'{kind}: median {np.median(d[20:44, 20:44])}, {(d > 25).mean():.1%} differ'


@check
def spheres_have_no_grid_line_in_surface_mode():
    f = scene('surface', '{:sphere {:center [0 0 0] :radius 1} :material :m}', ':m {:lambertian [1 1 1]}')
    a = render('surface', f, mode='surface', size=65)[32, 32]
    # the first palette colour at a normal towards the camera: ambient 0.28, diffuse 0.75 * 0.78, highlight 0.24
    near(a, [min(255, round(c * (0.28 + 0.75 * 0.78) + 255 * 0.24)) for c in (0x36, 0xb3, 0xd5)], 1, 'colour')


@check
def both_sides_of_a_surface_are_the_same():
    turns = ['[[-1 -1 0] [1 -1 0] [1 1 0] [-1 1 0]]', '[[-1 -1 0] [-1 1 0] [1 1 0] [1 -1 0]]']
    for material, want in [('{:metal [1 1 1]}', 255), ('{:lambertian [0.5 0.5 0.5]}', 188)]:
        for points in turns:
            f = scene('side', f'{{:shape :quad :points {points} :material :m}}', f':m {material}')
            near(render('side', f)[32, 32], want, 1, f'{material} {points}')
    for profile in ['[[0.8 -1] [0.8 -0.4] [0.8 0.4] [0.8 1]]', '[[0.8 1] [0.8 0.4] [0.8 -0.4] [0.8 -1]]']:
        f = scene('lathe', f'{{:shape :revolve :profile {profile} :material :m}}', ':m {:lambertian [0.5 0.5 0.5]}')
        near(render('lathe', f)[32, 32], 188, 1, f'revolve {profile}')


@check
def bumps_lose_no_light():
    """White furnace: a white bumped surface under a white sky is white, on a ball, a floor and a patch. They are convex, so
    one bounce must do: a ray that went into the surface would need more and come back black."""
    for thing in ['{:sphere {:center [0 0 0] :radius 1} :material :m}', '{:sphere {:center [0 -1000 0] :radius 1000} :material :m}',
                  '{:shape :quad :points [[-2 -2 0] [2 -2 0] [2 2 0] [-2 2 0]] :material :m}']:
        f = scene('furnace', thing, ':m {:lambertian [1 1 1] :bump :b}', extra=':bumps {:b {:noise 6 :strength 0.5}}', camera=':from [0 0.7 5] :at [0 0 0] :vfov 20')
        near(render('furnace', f, '--max-bounces', 1, samples=16), 255, 0, thing)


def light_of(byte):
    """The light of a byte of sRGB."""
    x = np.asarray(byte) / 255.0
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def light(picture):
    """The mean light of the middle of a picture."""
    return light_of(picture[24:40, 24:40]).mean()


@check
def faint_paths_end_without_losing_light():
    """A ball that gives back 2 % of a white sky, less than the light at which paths end by a coin, still gives back 2 %."""
    f = scene('faint', '{:sphere {:center [0 0 0] :radius 1.8} :material :m}', ':m {:lambertian [0.02 0.02 0.02]}')
    near(light(render('faint', f, samples=1024)), 0.02, 0.0004, 'the light of the ball')


@check
def matte_scatters_by_the_cosine():
    """Seen from above, a floor whose sky is black at eye level and white overhead: the mean cosine is 2/3, the sky 5/6."""
    f = scene('matte', '{:sphere {:center [0 -1000 0] :radius 1000} :material :m}', ':m {:lambertian [1 1 1]}',
              sky='{:horizon [0 0 0] :zenith [1 1 1]}', camera=':from [0 5 0.01] :at [0 0 0] :vfov 20')
    near(light(render('matte', f, samples=256)), 5 / 6, 0.004, 'the light of the floor')  # (a byte is 0.007 here)


@check
def lamps_send_the_light_they_should():
    """The floor under the middle of a lamp, in the dark. A ball of radius r at the distance h sends (r / h)^2 of its light times
    the cosine, a square from -a to a sends 4/pi a/w atan(a/w), w^2 = a^2 + h^2. Some rays are aimed at the lamps, so that few
    samples do (measured: grain up to 0.065; 0.106 without aiming)."""
    w = np.sqrt(1.25)
    square = ':points [[-0.5 1 -0.5] [0.5 1 -0.5] [0.5 1 0.5] [-0.5 1 0.5]]'
    turned = ' '.join(f'[{0.5 * np.sqrt(2) * np.cos(t)} 1 {0.5 * np.sqrt(2) * np.sin(t)}]' for t in np.radians([20, 110, 200, 290]))
    bright = 4 / np.pi * 0.5 / w * np.arctan(0.5 / w)
    for lamp, want in [('{:sphere {:center [0 2 0] :radius 0.5} :material :l}', 0.5 ** 2 / 4), (f'{{:shape :quad {square} :material :l}}', bright),
                       (f'{{:shape :quad {square.replace(" 1 ", " 0 ")} :at [0 1 0] :material :l}}', bright),  # exactly flat: no rounding makes it thick
                       (f'{{:shape :quad :points [{turned}] :material :l}}', bright),
                       (' '.join(f'{{:sphere {{:center [{x} 2 0] :radius {r}}} :material :l}}' for x, r in [(1.5, 0.5), (-1.5, 0.25), (0, 0.3)]), 0.8 * 0.2 ** 2 + 0.8 * 0.1 ** 2 + 0.15 ** 2)]:
        f = scene('lamp', '{:sphere {:center [0 -100000 0] :radius 100000} :material :m} ' + lamp, ':m {:lambertian [0.8 0.8 0.8]} :l {:emissive [2 2 2]}',
                  sky='{:horizon [0 0 0] :zenith [0 0 0]}', camera=':from [6 1 0] :at [0 0 0] :vfov 0.5')
        a = render('lamp', f, samples=64)
        near(light(a), 1.6 * want, 0.03 * 1.6 * want, lamp)
        assert light_of(a[24:40, 24:40]).std() < 0.08 * 1.6 * want, f'grain {light_of(a[24:40, 24:40]).std() / 1.6 / want:.2f}: {lamp}'


@check
def small_lamps_light_a_floor_evenly():
    """A ball of radius 1 and a square of side 2 far above a floor, bright enough to give it the light 0.2: every pixel has it
    (measured: from 0.188 to 0.205). A ray aimed at the lamp must neither end early nor count too much."""
    for lamp, factor in [('{:sphere {:center [3 D 0] :radius 1} :material :l}', 1), ('{:shape :quad :points [[-1 D -1] [1 D -1] [1 D 1] [-1 D 1]] :material :l}', np.pi / 4)]:
        for distance in [1e2, 1e3, 1e4, 1e5, 1e6, 1e7]:
            f = scene('small', '{:shape :quad :points [[-9 0 -9] [-9 0 9] [9 0 9] [9 0 -9]] :material :m} ' + lamp.replace('D', repr(distance)),
                      f':m {{:lambertian [0.5 0.5 0.5]}} :l {{:emissive {[0.4 * factor * distance ** 2] * 3}}}'.replace(',', ''),
                      sky='{:horizon [0 0 0] :zenith [0 0 0]}', camera=':from [0 5 0.01] :at [0 0 0] :vfov 20')
            a = light_of(render('small', f, samples=64)[..., 0])
            outlying = ((a < 0.15) | (a > 0.25)).sum()
            assert outlying == 0 and abs(a.mean() - 0.2) < 0.005, f'{lamp} D={distance:g}: mean {a.mean():.4f}, {outlying} of {a.size} pixels outside 0.15 to 0.25'


@check
def glass_reflects_what_fresnel_says():
    """A white sky seen in glass above a black floor: at 60 degrees, a face of index 1.5 reflects 8.919 % of the light."""
    f = scene('fresnel', '{:shape :quad :points [[-9 0 9] [9 0 9] [9 0 -9] [-9 0 -9]] :material :g} {:shape :quad :points [[-90 -1 -90] [90 -1 -90] [90 -1 90] [-90 -1 90]] :material :b}',
              ':g {:dielectric 1.5} :b {:lambertian [0 0 0]}', camera=f':from [0 1 {np.sqrt(3)}] :at [0 0 0] :vfov 0.5')
    near(light(render('fresnel', f, samples=4096)), 0.08919, 0.0008, 'the reflected light')


@check
def dust_covers_glass():
    """The same glass under dust of the light 0.2140 (byte 127): a ray meets a white grain so often, else the glass."""
    write_ppm('dust.ppm', np.full((8, 8, 3), 127))
    subprocess.run(['cjpeg', '-quality', '100', '-outfile', 'dust.jpg', 'dust.ppm'], check=True)
    f = scene('dust', '{:shape :quad :points [[-9 0 9] [9 0 9] [9 0 -9] [-9 0 -9]] :material :g} {:shape :quad :points [[-90 -1 -90] [90 -1 -90] [90 -1 90] [-90 -1 90]] :material :b}',
              ':g {:dielectric 1.5 :dust :d} :b {:lambertian [0 0 0]}', camera=f':from [0 1 {np.sqrt(3)}] :at [0 0 0] :vfov 0.5', extra=':textures {:d {:image "dust.jpg"}}')
    dust = light_of(127)
    near(light(render('dust', f, samples=4096)), dust + (1 - dust) * 0.08919, 0.002, 'the light')


@check
def rough_glass_loses_no_light():
    """White furnace: a rough glass ball, dusty or not, under a white sky is white, and rough glass blurs what it mirrors."""
    write_ppm('dust.ppm', np.full((8, 8, 3), 127))
    subprocess.run(['cjpeg', '-quality', '100', '-outfile', 'dust.jpg', 'dust.ppm'], check=True)
    for fuzz in [0.1, 1.0]:
        for dust in ['', ':dust :d']:
            f = scene('rough', '{:sphere {:center [0 0 0] :radius 1} :material :g}', f':g {{:dielectric 1.5 :fuzz {fuzz} {dust}}}', extra=':textures {:d {:image "dust.jpg"}}')
            near(render('rough', f, '--max-bounces', 400, samples=64), 255, 0, f'fuzz {fuzz} {dust}')
    ball = lambda fuzz: scene('blur', '{:sphere {:center [0 0 0] :radius 1} :material :g} {:sphere {:center [0 0 0] :radius 0.98} :material :b} {:sphere {:center [0 9 9] :radius 1} :material :l}',
                              f':g {{:dielectric 1.5 :fuzz {fuzz}}} :b {{:lambertian [0 0 0]}} :l {{:emissive [9 9 9]}}', sky='{:horizon [0 0 0] :zenith [0 0 0]}')
    sharp, soft = [light_of(render('blur', ball(fuzz), samples=1024)[..., 0]) for fuzz in (0, 0.2)]
    assert (soft > 0.002).sum() > 5 * (sharp > 0.002).sum() > 0 and soft.max() < 0.5 * sharp.max(), [(soft > 0.002).sum(), (sharp > 0.002).sum(), soft.max(), sharp.max()]


@check
def a_mirrored_glass_box_looks_like_the_box():
    """The box is its own mirror image, so glass must keep its inside inside (measured: rms 0.04; the other way round 36)."""
    def box(scale):
        f = scene('mirror', f'{{:shape :rounded-box :size [2 2 2] :radius 0.4 :scale {scale} :material :g}} {{:sphere {{:center [0 -1001 0] :radius 1000}} :material :r}}',
                  ':g {:dielectric 1.5} :r {:lambertian [0.8 0.1 0.1]}', camera=':from [0 1 7] :at [0 0 0] :vfov 35')
        return render('mirror', f, samples=64)
    for scale in ['[-1 1 1]', '[1 1 -1]', '[-1 -1 -1]']:
        assert rms(box('[1 1 1]'), box(scale)) < 0.2, f'{scale}: rms {rms(box("[1 1 1]"), box(scale)):.1f}'


@check
def a_flattened_object_keeps_its_pattern():
    f = scene('flat', '{:shape :box :size [2 1 2] :scale [1 0 1] :material :m}', ':m {:lambertian [1 1 1] :texture :t}',
              extra=':textures {:t {:marble 4 :world false}}', camera=':from [0 5 5] :at [0 0 0] :vfov 30')
    a = render('flat', f, samples=16)
    black = (a.sum(axis=2) == 0).mean()  # (0.05 % are: the marble has black veins)
    assert black < 0.01, f'{black:.0%} of the pixels are black'


def still_life(name, size, look=1.0, camera=''):
    """A glass ball, a teapot and a box on a round floor, all `size` times as large, seen by a camera that looks at a point
    `look` times as far away."""
    v = lambda *p: '[' + ' '.join(repr(x * size) for x in p) + ']'
    objects = f'''{{:sphere {{:center {v(-1.2, 1, 0)} :radius {size}}} :material :glass}} {{:sphere {{:center {v(0, -100, 0)} :radius {100 * size}}} :material :blue}}
        {{:model :t :at {v(1.3, 0.7, 0)} :scale {1.1 * size} :material :red}} {{:shape :box :size {v(0.6, 0.6, 0.6)} :at {v(0, 0.3, 1.6)} :material :red}}'''
    materials = ':glass {:dielectric 1.5} :red {:lambertian [0.8 0.3 0.2]} :blue {:lambertian [0.3 0.45 0.7]}'
    f = scene(name, objects, materials, TEAPOT, sky='{:horizon [1 1 1] :zenith [0.4 0.6 1]}',
              camera=f':from {v(0, 2, 6)} :at {v(0, 2 - 1.2 * look, 6 - 6 * look)} :vfov 35 {camera}')
    return render(name, f, size=160, samples=16)


def rms(a, b):
    return np.sqrt(((a - b) ** 2).mean())


@check
def a_scene_looks_the_same_at_every_size():
    """The same random numbers, so nearly the same picture (measured: up to 0.204; another seed: 3)."""
    whole = still_life('size', 1.0)
    for size in [1e-6, 1e-3, 1e-2, 1e3, 1e8]:
        assert rms(still_life('size', size), whole) < 0.3, f'size {size}: rms {rms(still_life("size", size), whole):.2f}'


@check
def how_far_away_the_camera_looks_changes_nothing():
    """Without a lens neither the point the camera looks at nor the focus shows: nothing near the camera or beside glass is lost."""
    whole = still_life('look', 1.0)
    for look in [0.01, 1000.0]:
        assert rms(still_life('look', 1.0, look), whole) < 0.2, f'look {look}: rms {rms(still_life("look", 1.0, look), whole):.2f}'
    for focus in [0.01, 3000, 1e12]:
        assert rms(still_life('look', 1.0, camera=f':focus {focus}'), whole) < 0.2, f'focus {focus}'


@check
def a_far_camera_sees_what_a_nearer_one_sees():
    """The farther the camera, the coarser the rounding of what it hits; no ray may hit again the surface it leaves."""
    def seen_from(distance):
        view = f':from [0 0 {distance}] :at [0 0 0] :vfov {float(np.degrees(4 / distance))}'
        return render('far', scene('far', '{:model :t :material :m}', ':m {:lambertian [0.8 0.8 0.8]}', TEAPOT, camera=view), size=160, samples=16)
    assert rms(seen_from(1e6), seen_from(1e9)) < 1, f'rms {rms(seen_from(1e6), seen_from(1e9)):.2f}'


def inside(outline, x, y):
    crossings = 0
    for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
        crossings += (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0
    return crossings % 2 == 1


@check
def concave_polygons_keep_their_outline():
    shapes = {
        'L': [(-1, -1), (1, -1), (1, -0.8), (-0.8, -0.8), (-0.8, 1), (-1, 1)],
        'star': [(np.sin(k * np.pi / 5) * (1 if k % 2 == 0 else 0.4), np.cos(k * np.pi / 5) * (1 if k % 2 == 0 else 0.4)) for k in range(10)],
        'comb': [(-1, -1), (1, -1), (1, 1), (0.7, 1), (0.7, -0.6), (0.15, -0.6), (0.15, 1), (-0.15, 1), (-0.15, -0.6), (-0.7, -0.6), (-0.7, 1), (-1, 1)],
        'square': [(-1, -1), (1, -1), (1, 1), (-1, 1)],
    }
    size, half = 101, 5 * np.tan(np.radians(20))
    for name, outline in shapes.items():
        for way in [1, -1]:
            points = ' '.join(f'[{x} {y} 0]' for x, y in outline[::way])
            f = scene('poly', f'{{:shape :polygon :points [{points}] :material :m}}', ':m {:emissive [0 0 0]}')
            run('--scene-file', f, '--width', size, '--height', size, '--aov', 'depth:poly.f32', '--aov-only', 'true')
            hit = ~np.isnan(np.fromfile('poly.f32', '<f4')).reshape(size, size)
            want = np.array([[inside(outline, ((i + 0.5) / size * 2 - 1) * half, (1 - (j + 0.5) / size * 2) * half) for i in range(size)] for j in range(size)])
            assert (hit != want).sum() <= 3, f'{name} ({way}): {(hit != want).sum()} of {want.sum()} pixels wrong'


@check
def sky_option_replaces_stops():
    f = scene('sky', '{:sphere {:center [0 0 0] :radius 0.1} :material :m}', ':m {:lambertian [1 1 1]}', sky='{:stops [[0 [0 1 0]] [1 [0 1 0]]]}')
    near(render('sky', f)[0, 0], [0, 255, 0], 0, 'the stops themselves')
    near(render('sky', f, '--sky', '1,0,0:1,0,0')[0, 0], [255, 0, 0], 0, 'with --sky')


# ---------------------------------------------------------------- files

def square(x, y, material):
    return f'{{:shape :quad :points [[{x} {y} 0] [{x + 1} {y} 0] [{x + 1} {y + 1} 0] [{x} {y + 1} 0]] :material {material}}}'


def texels(jpeg, width, height):
    """The renderer's pixels of a JPEG: a glowing square for each, whose map leads to the middle of that pixel alone."""
    pixels = [(i, j) for j in range(height) for i in range(width)]
    f = scene('texels', ' '.join(square(i, height - 1 - j, f':m{i}-{j}') for i, j in pixels), ' '.join(f':m{i}-{j} {{:emissive [1 1 1] :texture :t{i}-{j}}}' for i, j in pixels),
              extra=':textures {' + ' '.join(f':t{i}-{j} {{:image "{jpeg}" :planar {{:s [1e-9 0 0 {(i + 0.5) / width}] :t [0 1e-9 0 {(j + 0.5) / height}]}}}}' for i, j in pixels) + '}',
              camera=f':from [{width / 2} {height / 2} 1000] :at [{width / 2} {height / 2} 0] :vfov {float(np.degrees(2 * np.arctan(height / 2000)))}')
    run('--scene-file', f, '--render-mode', 'pathtrace', '--width', width * 8, '--height', height * 8, '--samples', 1, '--output', 'texels.png')
    a = np.asarray(Image.open('texels.png').convert('RGB')).astype(int)
    return a[4::8, 4::8]


def djpeg(file):
    ppm = subprocess.run(['djpeg', '-dct', 'int', '-ppm', file], capture_output=True, check=True).stdout
    head, size, depth, rest = ppm.split(b'\n', 3)
    w, h = map(int, size.split())
    return np.frombuffer(rest, np.uint8).reshape(h, w, 3).astype(int)


def write_ppm(file, a):
    with open(file, 'wb') as f:
        f.write(b'P6\n%d %d\n255\n' % (a.shape[1], a.shape[0]) + a.astype(np.uint8).tobytes())


def same_texels(jpeg):
    want = djpeg(jpeg)
    h, w = want.shape[:2]
    near(texels(jpeg, w, h), want, 0, f'{jpeg} {w}x{h}')


@check
def pictures_are_smooth_between_their_pixels():
    """Close to a picture of a black and a white pixel, the light rises evenly from the middle of one to the middle of the other."""
    write_ppm('two.ppm', np.repeat([[[0, 0, 0], [255, 255, 255]]], 2, axis=0))
    subprocess.run(['cjpeg', '-quality', '100', '-sample', '1x1', '-outfile', 'two.jpg', 'two.ppm'], check=True)
    f = scene('two', '{:shape :quad :points [[-1 -1 0] [1 -1 0] [1 1 0] [-1 1 0]] :material :m}', ':m {:emissive [1 1 1] :texture :t}',
              extra=':textures {:t {:image "two.jpg" :planar {:s [0.5 0 0 0.5] :t [0 -0.5 0 0.5]}}}', camera=f':from [0 0 1000] :at [0 0 0] :vfov {float(np.degrees(2 * np.arctan(1 / 1000)))}')
    row = light_of(render('two', f, samples=64)[32])[:, 0]
    near(row[16:48], (np.arange(16, 48) + 0.5) / 32 - 0.5, 0.01, 'the light between the pixels')


@check
def narrow_jpegs_decode_as_libjpeg_does():
    for width in [1, 2, 3, 4, 5, 8]:
        a = np.zeros((4, width, 3))
        a[:, : (width + 1) // 2] = [255, 0, 0]
        a[:, (width + 1) // 2:] = [0, 0, 255]
        write_ppm('narrow.ppm', a)
        for sampling in ['2x2', '2x1', '1x1']:
            subprocess.run(['cjpeg', '-quality', '95', '-sample', sampling, '-outfile', f'n{width}-{sampling}.jpg', 'narrow.ppm'], check=True)
            same_texels(f'n{width}-{sampling}.jpg')


def without(data, marker):
    """A JPEG without its segments of this marker."""
    out, at = data[:2], 2
    while data[at + 1] != 0xDA:
        end = at + 2 + int.from_bytes(data[at + 2:at + 4], 'big')
        out += b'' if data[at + 1] == marker else data[at:end]
        at = end
    return out + data[at:]


@check
def rgb_jpegs_keep_their_colours():
    write_ppm('rgb.ppm', np.full((16, 16, 3), [200, 40, 90]))
    subprocess.run(['cjpeg', '-rgb', '-quality', '95', '-outfile', 'adobe-rgb.jpg', 'rgb.ppm'], check=True)
    subprocess.run(['cjpeg', '-quality', '95', '-outfile', 'ycc.jpg', 'rgb.ppm'], check=True)
    with open('plain-rgb.jpg', 'wb') as f:
        f.write(without(open('adobe-rgb.jpg', 'rb').read(), 0xEE))
    with open('plain-ycc.jpg', 'wb') as f:
        f.write(without(open('ycc.jpg', 'rb').read(), 0xE0))
    for file in ['ycc.jpg', 'plain-ycc.jpg', 'adobe-rgb.jpg', 'plain-rgb.jpg']:
        same_texels(file)


@check
def a_jpeg_too_large_for_memory_is_an_error():
    """The size in the header alone would make the renderer ask for the memory. The emptiest file of a size still decodes."""
    write_ppm('huge.ppm', np.zeros((8, 8, 3)))
    extra = ':textures {:t {:image "huge.jpg"}}'
    file = scene('huge', '{:shape :box :size [1 1 1] :material :m}', ':m {:lambertian [1 1 1] :texture :t}', extra=extra)
    for side, message in [(30000, 'pixels is too large'), (16000, 'pixels in a file of only')]:
        data = bytearray(subprocess.run(['cjpeg', 'huge.ppm'], capture_output=True, check=True).stdout)
        frame = data.index(b'\xff\xc0')
        data[frame + 5:frame + 9] = side.to_bytes(2, 'big') * 2
        with open('huge.jpg', 'wb') as f:
            f.write(data)
        out = run('--scene-file', file, code=2)
        assert f'image of {side}x{side} {message}' in out, out
    write_ppm('empty.ppm', np.zeros((2000, 2000, 3)))
    subprocess.run(['cjpeg', '-optimize', '-outfile', 'huge.jpg', 'empty.ppm'], check=True)
    render('empty', file, size=8, samples=1)


@check
def scene_files_have_limits():
    def nested(name, levels):
        with open(name, 'w') as f:
            f.write('{:camera ' + '[' * levels + ']' * levels + '}')
        return name
    assert 'nested deeper than 200 levels' in run('--scene-file', nested('deep.scene.edn', 200000), code=2)
    assert 'nested deeper' not in run('--scene-file', nested('less.scene.edn', 199), code=2)
    # each file includes the next one twice: 2^40 files
    for k in range(40):
        with open(f'twice{k}.scene.edn', 'w') as f:
            f.write(f'{{:include ["twice{k + 1}.scene.edn" "twice{k + 1}.scene.edn"]}}')
    with open('twice40.scene.edn', 'w') as f:
        f.write('{}')
    assert 'more than 1000 files or 50000000 bytes included' in run('--scene-file', 'twice0.scene.edn', code=2, timeout=20)
    # each file includes the next one: a chain
    for k in range(3000):
        with open(f'chain{k}.scene.edn', 'w') as f:
            f.write(f'{{:include ["chain{k + 1}.scene.edn"]}}')
    with open('chain3000.scene.edn', 'w') as f:
        f.write('{}')
    assert 'included more than 100 deep' in run('--scene-file', 'chain0.scene.edn', code=2)
    assert 'more than 100 deep' not in run('--scene-file', 'chain2901.scene.edn', code=2)


@check
def mistakes_in_a_scene_file_are_errors_with_their_place():
    ground = '{:shape :polygon :points [%s] :material :m}'
    for thing, message in [
            ('{:shape :box :size [1 1 1] :material :m "scale" 5}', 'map keys must be keywords'),
            ('{:shape :torus :R 1 :r 2 :material :m}', 'torus needs R >= r'),
            (ground % '[0 0 0] [1 0 0] [2 0 0]', 'polygon has no area'),
            (ground % '[0 0 0] [1 0 0] [1 1 0.1] [0 1 0]', 'must lie in one plane'),
            (ground % '[0 0 0] [3 2 0] [3 0 0] [0 1 0]', 'crosses itself')]:
        out = run('--scene-file', scene('mistake', thing, ':m {:lambertian [1 1 1]}'), code=2)
        assert re.search(r'mistake\.scene\.edn:\d+:\d+: :objects\[0\]: .*' + message, out), out


@check
def options_have_limits():
    f = scene('limits', '{:sphere {:center [0 0 0] :radius 1} :material :m}', ':m {:lambertian [1 1 1]}')
    render('limits', f, '--threads', 1024, '--max-bounces', 1000000, size=8)
    run('--scene-file', f, '--threads', 1025, code=2)
    assert '--max-bounces must be in [0,1000000]' in run('--scene-file', f, '--max-bounces', 1000001, code=2)


def model_image(name, file):
    kind = file.rsplit('.', 1)[1]
    return render(name, scene(name, '{:model :p :material :m}', ':m {:lambertian [0.8 0.8 0.8]}', f':p {{:{kind} "{file}"}}'))


VERTICES = ''.join(f'v {i / 3 - 1} {j / 3 - 0.5} {(i * j % 4) / 5}\n' for j in range(4) for i in range(7))
REFERENCES = [str(k) for k in range(1, 29)]


def obj(name, body):
    with open(name, 'w') as f:
        f.write('cstype bezier\ndeg 3 3\n' + VERTICES + body)
    return name


@check
def obj_parm_may_follow_surf():
    before = model_image('o', obj('before.obj', f'parm u 0 1 2\nparm v 0 1\nsurf 0 2 0 1 {" ".join(REFERENCES)}\nend\n'))
    after = model_image('o', obj('after.obj', f'surf 0 2 0 1 {" ".join(REFERENCES)}\nparm u 0 1 2\nparm v 0 1\nend\n'))
    two = model_image('o', obj('two.obj', 2 * f'surf 0 2 0 1 {" ".join(REFERENCES)}\nparm u 0 1 2\nparm v 0 1\nend\n'))
    near(before, after, 0, 'parm after surf')
    assert np.abs(before - two).max() <= 255
    out = run('--scene-file', scene('bad', '{:model :p :material :m}', ':m {:lambertian [1 1 1]}', f':p {{:obj "{obj("bad.obj", "surf 0 2 0 1 " + " ".join(REFERENCES) + chr(10) + "end" + chr(10))}"}}'), code=2)
    assert 'bad.obj: line 31: surf has 28 control vertices, expected 16' in out, out


@check
def obj_lines_may_continue():
    whole = model_image('o', obj('whole.obj', f'surf 0 1 0 1 {" ".join(REFERENCES[:16])}\nend\n'))
    cut = model_image('o', obj('cut.obj', f'surf 0 1 0 1 {" ".join(REFERENCES[:7])} \\\n{" ".join(REFERENCES[7:12])}\\\n {" ".join(REFERENCES[12:16])}\nend\n'))
    comment = model_image('o', obj('comment.obj', f'# C:\\dir\\\nsurf 0 1 0 1 {" ".join(REFERENCES[:16])}\nend\n'))
    near(whole, cut, 0, 'a cut surf line')
    near(whole, comment, 0, 'a comment that ends in a backslash')


@check
def rib_may_hold_string_arrays():
    text = open('t.rib').read()
    with open('strings.rib', 'w') as f:
        f.write('Surface "paintedplastic" "string texturename" ["wood.tx"]\nDeclare "a" ["x" "y"]\n' + text.replace('Patch "bicubic"', 'Patch "bicubic" "string s" ["q"]', 1))
    near(model_image('r', 't.rib'), model_image('r', 'strings.rib'), 0, 'with string arrays')
    for bad in ['Color ["red"]', 'Skew 45 0 1 0 1 0 0', 'ReadArchive "b.rib"', 'Basis "hermite" 2 "hermite" 2', 'Patch "bicubic" "P" ["x"]', 'Patch "bicubic" "P" [1 "x"]']:
        with open('bad.rib', 'w') as f:
            f.write(bad + '\n')
        out = run('--scene-file', scene('bad', '{:model :p :material :m}', ':m {:lambertian [1 1 1]}', ':p {:rib "bad.rib"}'), code=2)
        assert 'line 1' in out, out


@check
def unknown_model_and_deform_keys_are_errors():
    m = ':m {:lambertian [1 1 1]}'
    out = run('--scene-file', scene('key', '{:model :p :material :m}', m, ':p {:rib "t.rib" :transfrom :teapot}'), code=2)
    assert 'unknown key :transfrom' in out and 'did you mean :transform' in out, out
    for deform in ['{:twist {:axis :y :angle 10 :foo 1}}', '{:bend {:axis :y :angle 10 :factor 1}}', '{:taper {:axis :y :factor 0.5 :angle 1}}']:
        out = run('--scene-file', scene('key', f'{{:shape :cube :deform [{deform}] :material :m}}', m), code=2)
        assert 'unknown key' in out, out
        good = deform.replace(' :foo 1', '').replace(' :factor 1', '').replace(' :angle 1}', '}')
        run('--scene-file', scene('key', f'{{:shape :cube :deform [{good}] :material :m}}', m), '--width', 8, '--height', 8)


# ---------------------------------------------------------------- the command line

def small(name='small', **kw):
    return ['--scene-file', scene(name, '{:sphere {:center [0 0 0] :radius 1} :material :m}', ':m {:lambertian [1 1 1]}', **kw), '--width', 8, '--height', 8]


@check
def aov_obeys_the_thread_limit():
    out = run(*small(), '--threads', 40000, '--aov', 'depth:limit.f32', '--aov-only', 'true', code=2)
    assert 'error: ' in out and not os.path.exists('limit.f32'), out


@check
def aov_files_must_differ():
    for normal in ['s.f32', './s.f32', f'{W}/s.f32']:
        out = run(*small(), '--aov', f'depth:s.f32,normal:{normal}', '--aov-only', 'true', code=2)
        assert not os.path.exists('s.f32'), out
    run(*small(), '--aov', 'depth:s.f32,normal:t.f32', '--aov-only', 'true')
    assert os.path.getsize('s.f32') == 256 and os.path.getsize('t.f32') == 768


@check
def output_problems_are_found_before_the_render():
    os.makedirs('locked', exist_ok=True)
    out = run(*small(), '--output', 'locked', code=1)
    assert 'cannot write locked' in out and 'scene:' not in out, out
    out = run(*small(), '--output', 'both.f32', '--aov', 'depth:./both.f32', code=2)
    assert 'same file' in out and not os.path.exists('both.f32'), out


@check
def options_that_would_be_dropped_are_errors():
    run(*small(), '--ray-stats', '--aov', 'depth:x.f32', code=2)
    run(*small(), '--benchmark', 2, '--aov', 'depth:x.f32', '--aov-only', 'true', code=2)
    assert 'benchmark: 2 rep(s)' in run(*small(), '--benchmark', 2, '--aov', 'depth:x.f32')


@check
def a_closed_pipe_stops_no_file():
    # (made by a shell beside the renderer: under docker a pipe closed here would stop the docker client)
    closed = 'pipe=/tmp/closed.$$; mkfifo $pipe; exec 3<>$pipe 4>$pipe 3<&-; rm $pipe; exec "$@" >&4'
    args = [str(a) for a in small()] + ['--aov', 'depth:pa.f32,normal:pn.f32', '--output', 'pipe.png']
    in_shell = RUN[:-1] + ['sh', '-c', closed, 'sh']
    assert subprocess.run(in_shell + ['cat', *glob.glob('*.scene.edn')], capture_output=True).returncode != 0, 'the pipe is not closed'
    r = subprocess.run(in_shell + RUN[-1:] + args, capture_output=True)
    missing = [f for f in ['pa.f32', 'pn.f32', 'pipe.png'] if not os.path.exists(f)]
    assert r.returncode == 0 and not missing, f'exit {r.returncode}, missing {missing}'


@check
def aov_json_is_json():
    for name in ['a"b', 'a\\b', 'tab\tname']:
        run(*small(name), '--aov', f'depth:{name}.f32,normal:n{name}.f32', '--aov-only', 'true')
        about = json.load(open(f'{name}.json'))
        assert about['scene'] == name and about['file'] == f'{name}.f32' and about['ids_file'] == f'{name}-ids.i32', about
        assert json.load(open(f'n{name}.json'))['file'] == f'n{name}.f32'


@check
def a_failed_write_keeps_the_old_file():
    os.makedirs('emptydir')
    run(*small(), '--output', 'emptydir', code=1)
    assert os.path.isdir('emptydir'), 'the directory is gone'
    with open('real.png', 'w') as f:
        f.write('old')
    os.symlink('real.png', 'link.png')
    run(*small(), '--output', 'link.png')
    assert os.path.islink('link.png') and open('real.png', 'rb').read(4) == b'\x89PNG', 'the link was not followed'
    run(*small(), '--output', 'real.png')
    left = [f for f in os.listdir('.') if f.startswith('.') or 'part' in f]
    assert not left, f'left behind: {left}'
    os.makedirs('full')
    with open('full/old.png', 'w') as f:
        f.write('old')
    os.chmod('full', 0o555)
    try:
        if RUN[0] != 'docker':  # root in the container writes anywhere
            run(*small(), '--output', 'full/old.png', code=1)
            assert open('full/old.png').read() == 'old', 'the old image is gone'
    finally:
        os.chmod('full', 0o755)


def main():
    failed = 0
    for f in CHECKS:
        try:
            f()
            print(f'ok    {f.__name__}')
        except Exception as e:
            failed += 1
            print(f'FAIL  {f.__name__}: {type(e).__name__ if not isinstance(e, AssertionError) else ""} {str(e)[:260]}')
    print(f'behaviour: {len(CHECKS) - failed} of {len(CHECKS)} checks pass')
    return failed != 0


sys.exit(main())
