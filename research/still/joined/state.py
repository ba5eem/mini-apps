"""Takes a pretend photo with a camera and screen of ../realcam/trial.py (and more effects of ../check2/make.py if wanted), reads it as
far as the last fit, and keeps the reader, so that what comes after can be tried quickly and always on the same photo (carried.py).
Simulated photos only.  As ../realcam/state.py, for the sizes in this folder.

    S=folder python3 state.py NAME SCREEN CAMERA RUNG SEED [PHOTOS] [EFFECT=NUMBER ...]"""
import os, pickle, re, sys
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(H, '..', 'realcam'), H, os.path.join(H, '..'), os.path.join(H, '..', 'check2'), os.path.join(H, '..', '..', 'chart')]
import trial                                                      # noqa: E402  (first: others of that name are elsewhere)
sys.path.remove(os.path.join(H, '..', 'realcam'))
sys.path.remove(H)
sys.path.insert(0, H)
import cellcode, make, pretend, read, shoot                       # noqa: E402
import numpy as np                                                # noqa: E402

name, screen, camera, rung, seed, rest = *sys.argv[1:5], int(sys.argv[5]), sys.argv[6:]
count = int(rest.pop(0)) if rest and rest[0].isdigit() else 1
words = (trial.SCREENS[screen] + ' ' + trial.CAMERAS[camera]).split() + rest
fx = {w.split('=')[0]: float(w.split('=')[1]) for w in words if re.match(r'[a-z]+=', w)}
opts = [w for w in words if not re.match(r'[a-z]+=', w) and w != '--phone']
ext = 'png' if camera.endswith('unsaved') else 'dng' if camera.endswith('raw') else 'heic'
data = np.random.default_rng([seed, 77]).integers(0, 256, cellcode.layout(rung).nbytes, dtype=np.uint8).tobytes()
code = cellcode.make(rung, data)
if '--phone' in words:
    code = shoot.phone(code)
base = make.diamond if 'diamond' in fx else make.real_screen
write = pretend.write_processed
for n in range(count):
    path = f'{os.environ["S"]}/P_{name}{n or ""}.{ext}'
    a = pretend.arguments().parse_args([path, '--seed', str(seed + 1000 * n)] + opts)
    if n:                                                         # the hand has moved since the last one
        hand = np.random.default_rng([seed, n])
        a.tilt = [t + d for t, d in zip(a.tilt, hand.normal(0, 0.7, 2))]
        a.shift = [t + d for t, d in zip(a.shift, hand.normal(0, 3, 2))]
        a.rotate += hand.normal(0, 0.7)
        a.m *= 1 + hand.normal(0, 0.01)
    glass = np.random.default_rng(seed + 5000)                    # one screen for all of them
    pretend.screen = lambda rgb, per, sub, uneven, _, *more, **kw: base(rgb, per, sub, uneven, glass, *more, **kw)
    pretend.ndi = make.Lens(fx, a)
    if ext != 'dng':
        pretend.write_processed = make.writer(fx)
    make.camera(fx)(a, rgb=code)
    os.remove(os.path.splitext(path)[0] + '.json')
    rd = read.Reader(path)
    f = rd.look()
    rd.X, rd.v, rd.sites, rd.img = None, None, None, None
    rd.coded = rd.lay.coded(data)
    rd.lay = rd.lay.name
    pickle.dump(rd, open(f'{os.environ["S"]}/R_{name}{n or ""}.pkl', 'wb'))
    print(name, n, rung, seed, ' '.join(words), '|', {k: v for k, v in f.items()}, flush=True)
