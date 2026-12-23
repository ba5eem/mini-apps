"""Takes a pretend photo with a camera and screen of trial.py, reads it with a reader as far as the last fit, and keeps the
reader, so that what comes after can be tried quickly and always on the same photo (../focus/rate.py).  Simulated photos only.

    S=folder python3 state.py NAME SCREEN CAMERA RUNG SEED [light]

light: the Mac blends the light of the pixels it was given, not the numbers they were written as (only on `usual`)."""
import inspect, os, pickle, re, sys
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H, os.path.join(H, '..'), os.path.join(H, '..', 'check2'), os.path.join(H, '..', '..', 'chart')]
import trial                                                      # noqa: E402  (first: others of that name are elsewhere)
import cellcode, make, pretend, read, shoot                       # noqa: E402
import numpy as np                                                # noqa: E402

name, screen, camera, rung, seed = *sys.argv[1:5], int(sys.argv[5])
words = (trial.SCREENS[screen] + ' ' + trial.CAMERAS[camera]).split()
fx = {w.split('=')[0]: float(w.split('=')[1]) for w in words if re.match(r'[a-z]+=', w)}
opts = [w for w in words if not re.match(r'[a-z]+=', w) and w != '--phone']
ext = 'png' if camera.endswith('unsaved') else 'dng' if camera.endswith('raw') else 'heic'
path = f'{os.environ["S"]}/P_{name}.{ext}'
a = pretend.arguments().parse_args([path, '--seed', str(seed)] + opts)
data = shoot.data_for(rung, seed)
code = cellcode.make(rung, data)
if '--phone' in words:
    code = shoot.phone(code)
real = make.real_screen
if 'light' in sys.argv:
    text = inspect.getsource(real)
    line = "drawn = np.stack([ndi.map_coordinates(drawn[:, :, c], at, order=1, mode='nearest') for c in range(3)], -1)"
    assert text.count(line) == 1
    exec(text.replace(line, line.replace('drawn[:, :, c]', 'decode(drawn[:, :, c])') + '\n        drawn = encode(drawn) * 255'), pretend.__dict__)
    real = pretend.__dict__['screen']
glass = np.random.default_rng(seed + 5000)
base = make.diamond if 'diamond' in fx else real
pretend.screen = lambda rgb, per, sub, uneven, _, *more, **kw: base(rgb, per, sub, uneven, glass, *more, **kw)
take = make.camera(fx)
pretend.ndi = make.Lens(fx, a)
if ext != 'dng':
    pretend.write_processed = make.writer(fx)
take(a, rgb=code)
rd = read.Reader(path)
f = rd.look()
rd.X, rd.v = None, None
rd.coded = rd.lay.coded(data)
rd.lay._code = None
pickle.dump(rd, open(f'{os.environ["S"]}/R_{name}.pkl', 'wb'))
print(name, rung, seed, ' '.join(words), 'light' if 'light' in sys.argv else '', '|', f, flush=True)
