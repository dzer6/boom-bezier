"""The rendered pictures of the figures. usage: renders.py VARIANTS   (the folder variants.sh made); writes *.png beside this file."""
import os, subprocess, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(f'{HERE}/../../../..'); V = os.path.abspath(sys.argv[1])
MODELS = f':models {{:t {{:bpt "{REPO}/models/teapotrim.bpt" :transform :teapot}}}}'


def render(name, variant, scene, width, height, samples, *more):
    file = f'{V}/{name}.scene.edn'
    open(file, 'w').write(scene if scene.startswith('{') else open(f'{REPO}/scenes/{scene}.scene.edn').read())
    subprocess.run([f'{V}/{variant}/boom-rustc', '--scene-file', file, '--render-mode', 'pathtrace', '--width', str(width), '--height', str(height), '--samples', str(samples),
                    '--threads', '2', '--seed', '1', '--output', f'{HERE}/{name}.png', *more], check=True, stdout=subprocess.DEVNULL, cwd=REPO)


def still_life(size):
    """That of tests/behaviour.py."""
    v = lambda *p: '[' + ' '.join(repr(x * size) for x in p) + ']'
    return f'''{{:camera {{:from {v(0, 2, 6)} :at {v(0, .8, 0)} :vfov 28}} :sky {{:horizon [1 1 1] :zenith [0.4 0.6 1]}} {MODELS}
 :materials {{:glass {{:dielectric 1.5}} :red {{:lambertian [0.8 0.3 0.2]}} :blue {{:lambertian [0.3 0.45 0.7]}}}}
 :objects [{{:sphere {{:center {v(-1.2, 1, 0)} :radius {size}}} :material :glass}} {{:sphere {{:center {v(0, -100, 0)} :radius {100 * size}}} :material :blue}}
  {{:model :t :at {v(1.3, 0.7, 0)} :scale {1.1 * size} :material :red}} {{:shape :box :size {v(0.6, 0.6, 0.6)} :at {v(0, 0.3, 1.6)} :material :red}}]}}'''


BALLS = '''{:camera {:from [0 2.6 9] :at [0 0.86 0] :vfov 15.5}
 :sky {:stops [[0 [0.9 0.95 1]] [0.5 [0.95 0.97 1]] [1 [0.25 0.45 0.85]]]}
 :textures {:check {:checker 0.5 :color [0.12 0.14 0.17] :world true} :grey {:checker 0.4 :color [0.1 0.1 0.1]}}
 :materials {:floor {:lambertian [0.85 0.85 0.82] :texture :check}
   :g0 {:dielectric 1.5} :g1 {:dielectric 1.5 :fuzz 0.1} :g2 {:dielectric 1.5 :fuzz 0.4} :g3 {:dielectric 1.5 :dust :grey}}
 :objects [{:sphere {:center [0 -1000 0] :radius 1000} :material :floor}
   {:sphere {:center [-3.15 0.95 0] :radius 0.95} :material :g0} {:sphere {:center [-1.05 0.95 0] :radius 0.95} :material :g1}
   {:sphere {:center [1.05 0.95 0] :radius 0.95} :material :g2} {:sphere {:center [3.15 0.95 0] :radius 0.95} :material :g3}]}'''

POTS = {'plain': '{:metal [0.95 0.55 0.35] :fuzz 0.05}', 'hammered': '{:metal [0.95 0.55 0.35] :fuzz 0.05 :bump :hammered}', 'space': '{:lambertian [0.85 0.85 0.82] :texture :space}',
        'uv': '{:lambertian [0.85 0.85 0.82] :texture :uv}', 'marble': '{:lambertian [0.9 0.9 0.9] :texture :marble}', 'earth': '{:lambertian [1 1 1] :texture :earth}'}


def pot(material):
    """One teapot, six looks; the hammer marks are those of scenes/teatime.scene.edn."""
    return f'''{{:camera {{:from [0 2.1 6] :at [0 0.36 0] :vfov 12.8}} :sky {{:stops [[0 [0.35 0.33 0.32]] [0.5 [0.95 0.95 1]] [0.75 [0.5 0.6 0.8]] [1 [1.5 1.5 1.5]]]}} {MODELS}
 :textures {{:wood {{:image "{REPO}/models/textures/wood.jpg" :size 3}} :space {{:checker 0.25 :color [0.1 0.35 0.6]}} :uv {{:uv-checker 4 :color [0.1 0.35 0.6]}}
   :marble {{:marble 4}} :earth {{:image "{REPO}/models/textures/earth.jpg"}}}}
 :bumps {{:hammered {{:noise 4 :strength 0.05}}}}
 :materials {{:floor {{:lambertian [1 1 1] :texture :wood}} :pot {material}}}
 :objects [{{:sphere {{:center [0 -1000 0] :radius 1000}} :material :floor}} {{:model :t :at [0 0.55 0] :rotate [0 -20 0] :scale 1.25 :material :pot}}]}}'''


if __name__ == '__main__':

    render('still-fixed', 'fixed', still_life(1e-4), 420, 280, 64); render('still-relative', 'base', still_life(1e-4), 420, 280, 64)
    render('lamps-chance', 'noaim', 'example', 480, 320, 16); render('lamps-aimed', 'base', 'example', 480, 320, 16)
    render('balls', 'base', BALLS, 1200, 320, 256)
    for name, material in POTS.items():
        render(f'pot-{name}', 'base', pot(material), 450, 270, 256)
        Image.open(f'{HERE}/pot-{name}.png').save(f'{HERE}/pot-{name}.png', optimize=True)
