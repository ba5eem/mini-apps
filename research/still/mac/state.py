"""Takes a pretend photo with a screen and camera of ../realcam/trial.py, reads it as far as the last fit of the first part,
and keeps the reader, so that what comes after can be tried quickly and always on the same photo.  Simulated photos only.

    S=folder python3 state.py NAME SCREEN CAMERA RUNG SEED [RULE] [PHOTOS]

RULE: how the Mac blends (screen.py).  The bytes come from the seed.  As ../realcam/state.py, which knows only one other rule."""
import os, pickle, re, sys
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(H, '..', 'realcam'), os.path.join(H, '..'), os.path.join(H, '..', 'check2'), os.path.join(H, '..', '..', 'chart')]
import trial                                                      # noqa: E402  (first: others of that name are elsewhere)
import cellcode, make, pretend, shoot                             # noqa: E402
sys.path[:0] = [os.path.join(H, '..', 'focus')]
import read                                                       # noqa: E402
import numpy as np                                                # noqa: E402
sys.path.insert(0, H)
import screen as glass                                            # noqa: E402

name, screen, camera, rung, seed = *sys.argv[1:5], int(sys.argv[5])
rule, count = (sys.argv[6] if len(sys.argv) > 6 else ''), int(sys.argv[7]) if len(sys.argv) > 7 else 1
words = (trial.SCREENS[screen] + ' ' + trial.CAMERAS[camera]).split()
fx = {w.split('=')[0]: float(w.split('=')[1]) for w in words if re.match(r'[a-z]+=', w)}
opts = [w for w in words if not re.match(r'[a-z]+=', w) and w != '--phone']
ext = 'png' if camera.endswith('unsaved') else 'dng' if camera.endswith('raw') else 'heic'
data = shoot.data_for(rung, seed)
code = cellcode.make(rung, data)
if '--phone' in words:
    code = shoot.phone(code)
base = make.diamond if 'diamond' in fx else glass.real_screen(rule)
pretend.screen = lambda rgb, per, sub, uneven, _, *more, **kw: base(rgb, per, sub, uneven, np.random.default_rng(seed + 5000), *more, **kw)
take = make.camera(fx)
if ext != 'dng':
    pretend.write_processed = make.writer(fx)
for n in range(count):
    path = f'{os.environ["S"]}/P_{name}{n or ""}.{ext}'
    a = pretend.arguments().parse_args([path, '--seed', str(seed + 100 * n)] + opts)
    if n:
        hand = np.random.default_rng([seed, n])
        a.tilt, a.shift = [t + d for t, d in zip(a.tilt, hand.normal(0, 0.7, 2))], [t + d for t, d in zip(a.shift, hand.normal(0, 3, 2))]
        a.rotate, a.m = a.rotate + hand.normal(0, 0.7), a.m * (1 + hand.normal(0, 0.01))
    pretend.ndi = make.Lens(fx, a)
    take(a, rgb=code)
    rd = read.Reader(path)
    f = rd.look()
    rd.X, rd.v = None, None
    rd.coded = rd.lay.coded(data)
    rd.lay._code = None
    pickle.dump(rd, open(f'{os.environ["S"]}/R_{name}{n or ""}.pkl', 'wb'))
    print(name, n, rung, seed, ' '.join(words), rule, '|', f, flush=True)
