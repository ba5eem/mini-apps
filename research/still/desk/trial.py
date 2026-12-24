#!/usr/bin/env python3
"""Whole reads of pretend photos of a code on a screen with BIG pixels, a desk monitor or a TV, taken with an iPhone's ordinary (1x) camera.  SIMULATION ONLY.

    python3 trial.py OUT.jsonl SEED RUNG SCREEN CAMERA PHOTOS [name=value ...] [all] [cheap | bad | tv | tvpc]

A page pixel on a MacBook is 0.2 mm wide.  On a 24-inch 1080p monitor it is 0.275 mm, one real pixel, and on a 43-inch 1080p TV 0.49 mm.  The bigger it is, the
more of its own pixels the 1x camera has for each cell from the nearest it can focus, and every iPhone has that camera.

SCREEN  one real pixel to a cell: desk24, desk27 (1080p), desk27q, desk32q (1440p), tv43.  Two each way: desk27x4, tv43x4 (4K at 200%).  Not whole (flaws.py: zoom, soft):
        laptop125, desk27x15.  And those of ../nearer/close.py
CAMERA  main20 (14 Pro, 15 Pro), main15 (13), main13p (13 Pro), main16 (15, 16, 17, Air), main12 (12).  See CAMERAS.  The phone is held at the nearest it focuses, or as far
        away as makes a cell 6.4 camera pixels, or as far as the code and 10 cells round it need to be in the photo, whichever is farthest, and up to 10% farther than the first two.
The pretend camera is ../nearer/close.py as changed by ../nearer/verify/harsh.py, with another lens, sensor and screen.  Held by hand: tipped by up to 10 degrees,
turned by up to 5, the code up to 30 cells off the middle, the hand moving at 2 to 8 mm a second, open for 1/120 s, a white of 200 nits give or take a quarter.
  all              the camera's flaws together, as a checker put them together (../nearer/verify/harsh.py, ../worst/trial.py)
  cheap bad tv tvpc, and the names in flaws.py: what the screen does wrong
  near=300         the phone is no nearer than so many mm        loose=1   held loosely: tipped by up to 20 degrees, turned by up to 15, 60 cells off, the hand moving at 5 to 20 mm a second
  raw=1            raw photos.  And every name of close.py and harsh.py
The same SEED and words give the same bytes, hold, light and noise, and two lines with one SEED differ in nothing but what was put in.  Photos are made and read only
when 5000 MB are free.  READER=folder of ../ : here "desk", which is ../reader/ and says besides how much its first look carries (read.py).

scout.jsonl was made with an earlier version of this file: cells of .2767, the light of 250 nits, main15 with an opening of 3.3 mm, no standing back when the code does not fit.
Those photos come back with cell=.2767 open=3.3 nits=250 fit=0.
"""
import fcntl, importlib.util, json, os, re, subprocess, sys, tempfile, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import flaws                                                             # noqa: E402
WORDS = dict(flaws.WORDS, all='nr=1 red=1.2 blue=1.4 local=.2 glare=.03 wave=4'.split())
LCD = dict(lcd=(5.0, 5.0, 5.3), glass=.5, rescale=1.0)
# cell: the side of a page pixel in mm (sources.txt, part 4).  sub: real pixels to it, each way
SCREENS = dict(desk24=dict(cell=.2745, sub=1), desk27=dict(cell=.3113, sub=1), desk27q=dict(cell=.2335, sub=1), desk32q=dict(cell=.2724, sub=1), tv43=dict(cell=.4902, sub=1),
               desk27x4=dict(cell=.3113, sub=2), tv43x4=dict(cell=.4902, sub=2), laptop125=dict(cell=.2248, sub=1), desk27x15=dict(cell=.2335, sub=1))
# f: focal length in camera pixels of the 12-megapixel photo.  open: the lens opening in mm.  stop, site: f-number, and side of a (binned) photosite in micrometres.
# near: the nearest it focuses, mm (sources.txt, parts 1 and 3; for main16 15 cm is a guess between reports of 10 and 20, for main12 it is that of the 12 Pro)
CAMERAS = dict(main20=dict(f=2797, open=3.82, stop=1.78, site=2.44, near=200), main15=dict(f=3028, open=3.19, stop=1.6, site=1.7, near=150),
               main13p=dict(f=3028, open=3.8, stop=1.5, site=1.9, near=150), main16=dict(f=3028, open=3.73, stop=1.6, site=2.0, near=150), main12=dict(f=3028, open=2.6, stop=1.6, site=1.4, near=120))
LENS = dict(mid=1.2, side=1.8, barrel=.03)       # "careful" of ../realcam/trial.py, softer towards the sides.  barrel: how bent a raw photo is, a guess
HOLD = 'hold=10 nits=200 time=.0083 speed=5'.split()
MINE = dict(near=0.0, loose=0.0, fit=1.0)


def corners(a, more=10):
    """Where the corners of the code and some cells round it lie in the photo, in camera pixels from its middle."""
    rot, tx, ty = np.deg2rad([a['rotate'], a['tiltx'], a['tilty']])
    Rz = np.array([[np.cos(rot), -np.sin(rot), 0], [np.sin(rot), np.cos(rot), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(tx), -np.sin(tx)], [0, np.sin(tx), np.cos(tx)]])
    Ry = np.array([[np.cos(ty), 0, np.sin(ty)], [0, 1, 0], [-np.sin(ty), 0, np.cos(ty)]])
    h = 187.5 + more
    X = np.array([[x, y, 0] for x in (-h, h) for y in (-h, h)]) @ (Ry @ Rx @ Rz).T + [a['shiftx'], a['shifty'], a['f'] / a['m']]
    return a['f'] * X[:, :2] / X[:, 2:]


def shoot(seed, rung, screen, camera, photos, truth, more):
    spec = importlib.util.spec_from_file_location('harsh', os.path.join(STILL, 'nearer', 'verify', 'harsh.py'))
    harsh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(harsh)
    D = harsh.load(seed)
    if rung == 'k100':
        spec = importlib.util.spec_from_file_location('codes', os.path.join(STILL, 'final', 'cellcode.py'))
        D['cellcode'] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(D['cellcode'])
    F, mine = dict(flaws.NAMES), dict(MINE)
    for e in list(more):
        k, v = e.split('=')
        for own in (F, mine):
            if k in own:
                own[k] = float(v)
                more.remove(e)
    D['SCREENS'].update({k: dict(LCD, **v) for k, v in SCREENS.items()})
    c = dict(CAMERAS[camera], **LENS)
    near = mine['near'] or c.pop('near')
    c.pop('near', 0)
    D['CAMERAS'][camera] = c
    plain, plain_camera, now, shot = D['settings'], D['camera'], {}, [0]

    def settings(screen, cam, more=()):
        cell = float(([e[5:] for e in more if e.startswith('cell=')] or [D['SCREENS'][screen]['cell']])[-1]) * (F['over'] or 1)
        D['USUAL']['m'] = min(6.4, c['f'] * cell / near)
        s, a = plain(screen, cam, more)
        s['cell'] = s['cell'] * (F['over'] or 1)
        chance = np.random.default_rng(int.from_bytes(D['os'].urandom(4), 'big'))
        a.update(m=a['m'] / chance.uniform(1, 1.1), nits=a['nits'] * chance.uniform(.75, 1.25), speed=chance.uniform(2, 8), shiftx=chance.uniform(-30, 30), shifty=chance.uniform(-30, 30))
        if mine['loose']:
            a.update(tiltx=2 * a['tiltx'], tilty=2 * a['tilty'], rotate=3 * a['rotate'], speed=2.5 * a['speed'], shiftx=2 * a['shiftx'], shifty=2 * a['shifty'])
        while mine['fit'] and (np.abs(corners(a)) > [a['wide'] / 2, a['high'] / 2]).any():
            a['m'] *= .99
        out = corners(a, 0)
        print(f"  the code's corners are {min(a['wide'] / 2 - np.abs(out[:, 0]).max(), a['high'] / 2 - np.abs(out[:, 1]).max()) / a['m']:.0f} cells or more inside the photo (simulation)")
        return s, a
    D['settings'] = settings

    def real_screen(code, per, sub, uneven, glass_rng, rescale=1.0):
        assert rescale == 1
        return flaws.screen(code, sub, uneven, glass_rng, F, now['a'], now['rng'], D['pretend'])

    def camera_(code, s, a, rng, glass_rng):
        now.update(a=a, rng=np.random.default_rng([seed, shot[0]]))
        shot[0] += 1
        if s.get('diamond') or s['rescale'] != 1:                        # the screens of ../nearer/close.py, as they are there
            assert not any(v for k, v in F.items() if k not in ('share', 'lit', 'hz')), 'flaws only for the screens named here'
            D['make'].real_screen = D['pretend'].screen
        dn, cfa, lens, B = plain_camera(code, s, a, rng, glass_rng)
        if F['hz']:
            lit = flaws.bands(F, a, len(dn), now['rng'])
            black = D['pretend'].BLACK
            dn = np.clip(np.round(black + (dn.astype(np.float32) - black) * lit[:, None]), 0, D['pretend'].WHITE).astype(np.uint16)
            print(f'  bands: from {lit.min():.2f} to {lit.max():.2f} of the mean (simulation)')
        return dn, cfa, lens, B
    class Blurs(D['Blurs']):
        """The same, but only the colour that is asked for is worked out.  ../nearer/verify/harsh.py asks for the three one by one and gets all three each time."""
        def __call__(self, b):
            return type('One', (), dict(__getitem__=lambda _, at: self.one(b, at[2])))()

        def one(self, b, c):
            whole, self.F = self.F, self.F[c:c + 1]
            try:
                return super().__call__(b)[:, :, 0]
            finally:
                self.F = whole
    D['make'].real_screen, D['camera'], D['Blurs'] = real_screen, camera_, Blurs
    sys.argv = ['close.py', rung, ','.join(photos), truth, screen, camera] + more
    D['main']()


def room():
    while int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read())[1]) < 5000 * 1024:
        time.sleep(20)


def main():
    if sys.argv[1] == 'photo':
        seed, rung, screen, camera, photos, truth, *more = sys.argv[2:]
        return shoot(int(seed), rung, screen, camera, photos.split(','), truth, more)
    results, seed, rung, screen, camera, count, *rest = sys.argv[1:]
    reader = os.environ.get('READER', 'desk')
    more = HOLD + [x for e in rest if e != 'raw=1' for x in WORDS.get(e, [e])]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUNBUFFERED='1')
    with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
        os.mkdir(d + '/given')
        photos = [f'{i}.{"dng" if "raw=1" in rest else "heic"}' for i in range(int(count))]
        with open(os.path.join(tempfile.gettempdir(), 'desk-photo.lock'), 'w') as one:                  # a photo takes 3 GB to make: one at a time
            fcntl.flock(one, fcntl.LOCK_EX)
            room()
            r = subprocess.run([sys.executable, os.path.abspath(__file__), 'photo', seed, rung, screen, camera, ','.join(f'{d}/given/{p}' for p in photos), f'{d}/truth'] + more, capture_output=True, text=True, env=env)
        if r.returncode:
            sys.exit(f'{" ".join(sys.argv[2:])}: no photo, exit {r.returncode}\n' + r.stderr[-1500:])
        if os.environ.get('KEEP'):
            subprocess.run(['cp', '-r', d, os.path.join(os.environ['KEEP'], '-'.join([seed, rung, screen, camera, count] + rest))])
        room()
        t = time.time()
        with open(f'{d}/said', 'w') as f:
            try:
                q = subprocess.run([sys.executable, os.path.abspath(os.path.join(STILL, reader, 'read.py')), *photos, f'{d}/out.bin'], stdout=f, stderr=f, env=env, timeout=1500, cwd=d + '/given')
                stopped = f'by signal {-q.returncode}' if q.returncode < 0 else ''              # 9: the computer ran out of memory.  Not a result
            except subprocess.TimeoutExpired:
                stopped = 'after 1500 s'
        said = open(f'{d}/said').read().replace(d, '')
        if os.environ.get('SAID'):
            open(os.path.join(os.environ['SAID'], '-'.join([seed, rung, screen, camera, count] + rest) + '.txt'), 'w').write(r.stdout + said)
        got = open(f'{d}/out.bin', 'rb').read() if os.path.exists(f'{d}/out.bin') else None
        read = 'no' if got is None else 'yes' if got == open(f'{d}/truth', 'rb').read() else 'WRONG'
    numbers = lambda what: [float(x) for x in re.findall(what + r' ([\d.]+)', said)]
    line = dict(simulated=True, seed=int(seed), rung=rung, screen=screen, camera=camera, reader=reader, photos=int(count), changed=rest, stands_for=more, read=read, stopped=stopped,
                first=numbers('first look: the known cells carry'), carried=numbers('(?<!first look: the )(?:known cells carry|judged together:|arried:?)'), rounds=[int(x) for x in re.findall(r"'rounds': (\d+)", said)],
                seconds=round(time.time() - t), made=[l.strip() for l in r.stdout.splitlines() if 'simulation' in l], said=said.strip().splitlines()[-6:])
    with open(results, 'a') as f:
        f.write(json.dumps(line) + '\n')
    print(seed, rung, screen, camera, count, *rest, '|', read, 'first', line['first'][-1:], 'then', line['carried'][-3:], line['rounds'], line['seconds'], 's', stopped and 'STOPPED ' + stopped, '|', *line['made'][-1:], flush=True)


if __name__ == '__main__':
    main()
