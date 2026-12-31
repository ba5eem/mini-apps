#!/usr/bin/env python3
"""Fresh pretend photos to attack ../read.py with.  SIMULATION ONLY.

    python3 take.py KIND SEED SIZE SCREEN COUNT ENDING FOLDER TRUTH PLACES [name=value ...]

KIND    close   the 0.5x camera from about 5 cm: ../../nearer/verify/harsh.py, held at random, with the bends of ../../crooked/check/trial.py
        other   ../../other-camera/camera.py, another pretend close-up camera from another hand.  SCREEN: tablet or laptop
        typical, careful, typical_raw ...   the main camera from 20 cm: ../../realcam/trial.py's settings, by ../../final/trial.py
ENDING  heic, jpg, png or dng
The bytes, the hold, the light and the noise come from SEED.  TRUTH gets the bytes, and PLACES-0.npz ... (close only) where every eighth green
camera pixel looks.  Neither is ever shown to a reader.  Names of my own:
  turn=1     the finished photo is turned by so many quarters, and only then saved (quality=.. is how finely)
  p3=1       the screen has wider colours than the page (../../final/verify/take.py)
All others go to the cameras.
"""
import importlib.util, io, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
STILL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
HELD = 'hold=10 m=5.9 nits=400 time=.025 speed=5 vary=1'.split()
OWN = ('one', 'ripple', 'kink', 'tear', 'slip')


def module(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STILL, *path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def close(seed, size, screen, photos, truth, places, more, wide):
    sys.path.insert(0, os.path.join(STILL, 'nearer', 'verify'))
    import harsh
    bent = module('bends', 'crooked', 'check', 'trial.py').bent
    own = {k: float(v) for k, v in (e.split('=') for e in more) if k in OWN}
    line, mark = 'd = np.stack([x * k, y * k, np.full(x.shape, f)], -1)', '    # The screen as seen through each of a ladder'

    def opened(path, *a, **k):
        t = open(path, *a, **k).read()
        assert t.count(line) == t.count(mark) == 1
        t = t.replace(line, 'g_ = BENT(x, y); d = np.stack([x * k + g_[0], y * k + g_[1], np.full(x.shape, f)], -1)') if own else t
        return io.StringIO(t.replace(mark, '    PLACES(U, V)\n' + mark))
    harsh.open, no = opened, iter(range(99))
    D = harsh.load(seed)
    D['BENT'] = lambda x, y: bent(x, y, **own)
    D['PLACES'] = lambda U, V: np.savez(f'{places}-{next(no)}.npz', U=U[0::8, 1::8], V=V[0::8, 1::8])
    if wide:
        D['make'].real_screen = module('verify_take', 'final', 'verify', 'take.py').screen(dict(p3=1))
    sys.argv = ['close.py', size, ','.join(photos), truth, screen, 'wide_careful'] + HELD + [e for e in more if e.split('=')[0] not in OWN]
    D['main']()


def far(seed, size, screen, camera, photos, truth, more):
    import re
    os.urandom = np.random.default_rng(seed).bytes
    sys.path.insert(0, os.path.join(STILL, 'realcam'))
    from trial import CAMERAS, SCREENS
    t = module('final_trial', 'final', 'trial.py')
    words = (SCREENS[screen] + ' ' + CAMERAS[camera]).split() + more
    effects = [w for w in words if re.match(r'[a-z0-9]+=', w)]
    t.make([size, ','.join(photos), truth] + effects + ['--'] + [w for w in words if w not in effects] + t.held())


def other(seed, size, screen, photos, truth, more):
    sys.path.insert(0, os.path.join(STILL, 'nearer'))
    import cellcode
    cam, rng, given = module('other_camera', 'other-camera', 'camera.py'), np.random.default_rng(seed), dict(e.split('=') for e in more)
    s = None
    while s is None or not cam.fits(s):
        s = dict(cam.draw(rng, given.get('camera', 'careful')), screen=screen)
        s.update({k: type(s[k])(float(v)) for k, v in given.items() if k != 'camera'})
    data = rng.bytes(cellcode.layout(size).nbytes)
    open(truth, 'wb').write(data)
    photo, facts = cam.shoot(cellcode.make(size, data), s, rng)
    cam.save(photo, photos[0], s['quality'])
    print(f'  {size} {len(data)} bytes, {screen}, {facts}, { {k: round(v, 3) if isinstance(v, float) else v for k, v in s.items()} }  (simulation)')


def main():
    kind, seed, size, screen, count, ending, folder, truth, places, *more = sys.argv[1:]
    mine = {k: float(v) for k, v in (e.split('=') for e in more) if k in ('turn', 'p3')}
    turn, more = int(mine.get('turn', 0)), [e for e in more if e.split('=')[0] not in ('turn', 'p3')]
    photos = [f'{folder}/{i}.{"png" if turn else ending}' for i in range(int(count))]
    if kind == 'close':
        close(int(seed), size, screen, photos, truth, places, more, mine.get('p3'))
    elif kind == 'other':
        other(int(seed), size, screen, photos, truth, more)
    else:
        far(int(seed), size, screen, kind, photos, truth, more)
    if turn:
        import pillow_heif
        from PIL import Image
        pillow_heif.register_heif_opener()
        quality = int(dict(e.split('=') for e in more).get('quality', 60))
        for p in photos:
            Image.fromarray(np.rot90(np.asarray(Image.open(p)), turn)).save(p[:-3] + ending, quality=quality)
            os.remove(p)
            print(f'  turned by {turn} quarters, saved as {ending} at quality {quality}, {os.path.getsize(p[:-3] + ending)} bytes  (simulation)')


if __name__ == '__main__':
    main()
