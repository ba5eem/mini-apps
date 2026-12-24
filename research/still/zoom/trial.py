#!/usr/bin/env python3
"""Whole reads of pretend photos of a still code taken with an iPhone's 2x button from about 20 cm.  SIMULATION ONLY: no phone, no screen, no real photo.

    python3 trial.py OUT.jsonl SEED RUNG SCREEN CAMERA PHOTOS LENS [all] [cheap] [name=value ...]

The 2x button of an iPhone 14 Pro and of every iPhone from the 15 on saves the middle 12 megapixels of the 48-megapixel main sensor, one photosite to a pixel (Apple,
sources.txt part 1).  From the same place a cell is then twice as many camera pixels wide as at 1x.  Its pixels are called "fine pixels" here.

SCREEN  exact, usual (a MacBook at its exact and at its usual display setting), tablet, phone: those of ../nearer/close.py.  laptop: a 15.6-inch laptop of 1920 x 1080 at
        125%, as ../show.html draws it there, one real pixel of 0.18 mm to a cell (../desk/check/page.txt).  desk24: a 24-inch monitor of 1920 x 1080 (../desk/trial.py)
CAMERA  pro2    the 2x button of a 14 Pro, 15 Pro, 16 Pro, 17 Pro: 4032 x 3024 fine pixels, photosites of 1.22 um, focal length 5600 fine pixels, f/1.78
        plain2  the 2x button of a 15, 16, 17, Air: photosites of 1.0 um, focal length 5960 fine pixels, f/1.6
        pro1, plain1    the same phones at 1x and 12 megapixels FROM THE SAME PLACE: the hold is worked out for 2x, and the 1x camera stands where that one stood
        pro24, plain24  a 1x photo of 24 megapixels from the same place, made as if the sensor had 24 million colour patches of its own (as ../desk/check/ made it).
                        Kind in colour.  Only the middle 4032 x 3024 of its 5712 x 4284 pixels is made
        The phone stands at the nearest it focuses (200 mm for all: for plain2 that is the careful end, 150 is a guess and can be given as near=150), or as far as makes a
        cell 7.6 fine pixels, or as far as the code and 10 cells round it need to be in the 2x photo, whichever is farthest, and up to 10% farther than the first two.
LENS    one of these words, which stand for what sources.txt part 8 sets (blur as sigma in the camera's own pixels, in the middle and 35 degrees out):
        2x:  likely   the ordinary pattern of colours, mid=1.0 side=1.6, colour differences blurred by 1.4 more
             honest   blocks of 2 x 2 photosites of one colour as on the real sensor, filled in plainly, mid=0.7 side=1.1
             careful  blocks of 2 x 2, mid=1.0 side=1.8, noise reduction, colour differences blurred by 1.5 more
             soft     blocks of 2 x 2, mid=1.5 side=2.25, noise reduction, colour differences blurred by 2.0 more.  Not in sources.txt: it lies between careful and bad, and
                      is about 1.5 times as soft in its own pixels as the careful 1x lens, all in (README.md says how that is reckoned)
             bad      blocks of 2 x 2, mid=2.0 side=3.0, noise reduction, colour differences blurred by 2.5 more, open for 1/240 s, saved at quality 50, held loosely
        1x:  likely mid=1.0 side=1.35 ("typical" of ../realcam/), careful mid=1.2 side=1.8 (that of ../desk/trial.py), bad mid=1.5 side=2.25, held loosely.  No more colour blur
        24:  likely mid=0.7 side=1.1, careful mid=1.0 side=1.6, bad mid=1.4 side=2.1 and held loosely, in pixels of the 24-megapixel photo.  Set by eight published
             chart photos of 24 megapixels (sources.txt part 7: half the contrast left at 0.20 to 0.33 cycles of their own pixels) and quad-test.txt
all     the camera's flaws together, as ../worst/trial.py and ../desk/trial.py have them (nr=1 red=1.2 blue=1.4 local=.2 glare=.03 wave=4), and focus=5
cheap   the likely flaws of a cheap screen together (../desk/flaws.py).  Only for exact, tablet, laptop and desk24
The pretend camera is ../nearer/close.py as ../nearer/verify/harsh.py changes it, with these things more (neither file is changed; lines of their text are replaced when loaded):
  colour=1.5   the colour differences of the finished picture are blurred by so many camera pixels (as "chroma" in ../check2/make.py), with noise reduction on or off.
               (chroma= is taken: in ../desk/flaws.py it is what a TV does)
  miss=10      the lens is focused so many mm behind the screen: the phone is that much too near.    focus=5: the same, drawn at random from -5 to 5 mm for each trial
  crop         2 for a 2x camera.  What the phone leaves of the lens's bend (bend, wave) is that of the whole sensor, of which the 2x photo shows the middle
  shake=2      the hand moves so many times as fast as the 2 to 8 mm a second that are drawn       near=250   the phone is no nearer than so many mm
  loose=1      held loosely: tipped by up to 20 degrees, turned by up to 15, 60 cells off the middle, the hand 2.5 times as fast
  whole=48     the saved file is the whole 48-megapixel photo, 8064 x 6048: the 2x picture in its middle and plain page round it, as rough as the picture's rim.
  shrink=1     the 2x picture is made smaller by 0.708 before it is saved: the middle of a 24-megapixel photo that holds what a 48-megapixel frame gave it.  Harsh in
               brightness.  With whole=24 it lies in the middle of a file of 5712 x 4284
Held by hand as in ../desk/trial.py: tipped by up to 10 degrees, turned by up to 5, the code up to 30 cells off the middle, the hand moving at 2 to 8 mm a second, open for
1/120 s, a white of 200 nits give or take a quarter.  The noise is worked out from that light and the photosite's size (noise_of in close.py), so a 2x pixel has twice the noise of a 1x pixel.
The same SEED and words give the same bytes, hold, light and noise, and two lines with one SEED differ in nothing but what was put in.  Photos are made one at a time
and read only when 5000 MB are free.  READER=folder of ../ : here "desk", which is ../reader/read.py unchanged and says besides how much its first look carries (../desk/read.py).
"""
import fcntl, importlib.util, json, os, re, subprocess, sys, tempfile, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..')


def module(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STILL, *path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


desk = module('desk_trial', 'desk', 'trial.py')                          # corners(), room(), its screens and flaws.py
flaws = desk.flaws
ALL = desk.WORDS['all'] + ['focus=5']
SCREENS = dict(laptop=dict(desk.LCD, cell=.1799, sub=1), desk24=dict(desk.LCD, **desk.SCREENS['desk24']))
# f: focal length in the camera's own pixels.  open: the lens opening in mm.  stop, site: f-number and the side of what one pixel of the photo collects light with, in
# micrometres.  zoom: how many fine pixels one of its pixels is wide.  crop: how much of the whole sensor's width the photo shows, one in so many (sources.txt, part 5)
PRO, PLAIN = dict(open=3.82, stop=1.78), dict(open=3.73, stop=1.6)
CAMERAS = dict(pro2=dict(PRO, f=5600, site=1.22, zoom=1, crop=2), pro1=dict(PRO, f=2800, site=2.44, zoom=2, crop=1), pro24=dict(PRO, f=3960, site=1.725, zoom=2 ** .5, crop=2 ** .5),
               plain2=dict(PLAIN, f=5960, site=1.0, zoom=1, crop=2), plain1=dict(PLAIN, f=2980, site=2.0, zoom=2, crop=1), plain24=dict(PLAIN, f=4214, site=1.414, zoom=2 ** .5, crop=2 ** .5))
FINE = dict(pro=5600, plain=5960)                                        # the focal length in fine pixels
LENSES = {1: dict(likely='quad=0 mid=1.0 side=1.6 colour=1.4', honest='quad=1 mid=0.7 side=1.1', careful='quad=1 mid=1.0 side=1.8 nr=1 colour=1.5',
                  soft='quad=1 mid=1.5 side=2.25 nr=1 colour=2.0', bad='quad=1 mid=2.0 side=3.0 nr=1 colour=2.5 time=.00417 quality=50 loose=1'),
          2: dict(likely='mid=1.0 side=1.35', careful='mid=1.2 side=1.8', bad='mid=1.5 side=2.25 loose=1'),
          2 ** .5: dict(likely='mid=0.7 side=1.1', careful='mid=1.0 side=1.6', bad='mid=1.4 side=2.1 loose=1')}
HOLD = 'hold=10 nits=200 time=.0083 speed=5 sharpen=.6 quality=60'.split()
MINE = dict(near=200.0, loose=0.0, fit=1.0, focus=0.0, shake=1.0, whole=0.0, shrink=0.0)
CAP = 7.6                                                                # fine pixels to a cell at the most, or the code and its border do not fit
# close.py's text after harsh.py's changes, changed once more.  Each old line must be there exactly once.
CLOSE = (("np.abs(1 / z - 1 / (dist * s['cell']))", "np.abs(1 / z - 1 / (dist * s['cell'] + a['miss']))"),
         ("k = 1 + bend * r2\n", "k = 1 + bend * r2 / a['crop'] ** 2\n"),
         ("k = k + a['wave'] * np.sin(2 * np.pi * q_) / (q_ * half)", "k = k + a['wave'] * a['crop'] * np.sin(2 * np.pi * q_ / a['crop']) / (q_ * half)"),
         ("else make.writer(fx))(photo", "else make.writer(dict(fx, chroma=a['colour']) if a['colour'] else fx))(photo"))
# and harsh.py's own text: its writer with noise reduction blurs the colour differences too, and it makes my changes to close.py after its own
HARSH = (("        rgb = D['cellcode'].decode_srgb(Y1[:, :, None] + C1).astype(np.float32)\n",
          "        if a['colour']:\n            C1 = np.stack([ndi.gaussian_filter(C1[:, :, c_], a['colour']) for c_ in range(3)], -1)\n"
          "        rgb = D['cellcode'].decode_srgb(Y1[:, :, None] + C1).astype(np.float32)\n"),
         ("    ):\n        assert text.count(old) == 1, old\n", "    ) + MORE:\n        assert text.count(old) == 1, old\n"))


def harsh_changed():
    path = os.path.join(STILL, 'nearer', 'verify', 'harsh.py')
    text = open(path).read()
    for old, new in HARSH:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    H = dict(__name__='harsh_zoom', __file__=path, MORE=CLOSE)
    exec(compile(text, 'harsh.py, changed', 'exec'), H)
    return H


def bigger(img, mine, rng):
    """The 2x picture as it lies in a 24 or 48-megapixel file: made smaller (shrink), and with plain page round it (whole)."""
    from PIL import Image
    if mine['shrink']:
        img = img.resize((round(img.width / 2 ** .5), round(img.height / 2 ** .5)), Image.LANCZOS)
    if not mine['whole']:
        print(f'  the file is the 2x picture made smaller, {img.width} x {img.height}: the middle of a 24-megapixel photo (simulation)')
        return img
    W, H = (8064, 6048) if mine['whole'] == 48 else (5712, 4284)
    print(f"  the file is {W} x {H}: the 2x picture{' made smaller' if mine['shrink'] else ''} in its middle, {img.width} x {img.height}, and plain page round it (simulation)")
    a = np.asarray(img)
    y0, x0 = (H - a.shape[0]) // 2, (W - a.shape[1]) // 2
    assert y0 >= 0 and x0 >= 0
    rim = np.concatenate([a[:16].reshape(-1, 3), a[-16:].reshape(-1, 3)]).astype(np.float32)
    rough = (rim - rim.mean(0)).std(0)
    from scipy import ndimage as ndi
    soft = a.copy()                                                      # the rim, smoothed along itself, is carried on outwards: no step where the picture ends
    for k in (0, -1):
        soft[k] = ndi.uniform_filter1d(a[k * 16 or None:16 if k == 0 else None].mean(0), 257, 0, mode='nearest')
        soft[:, k] = ndi.uniform_filter1d(a[:, k * 16 or None:16 if k == 0 else None].mean(1), 257, 0, mode='nearest')
    out = np.pad(soft, [(y0, H - a.shape[0] - y0), (x0, W - a.shape[1] - x0), (0, 0)], 'edge')
    for s in range(0, H, 256):
        out[s:s + 256] = np.clip(np.round(out[s:s + 256] + rng.normal(0, 1, out[s:s + 256].shape).astype(np.float32) * rough), 0, 255)
    out[y0:y0 + a.shape[0], x0:x0 + a.shape[1]] = a
    return Image.fromarray(out)


def shoot(seed, rung, screen, camera, photos, truth, more):
    D = harsh_changed()['load'](seed)
    if rung == 'k100':
        D['cellcode'] = module('codes', 'final', 'cellcode.py')
    F, mine = dict(flaws.NAMES), dict(MINE)
    for e in list(more):
        k, v = e.split('=')
        for own in (F, mine):
            if k in own:
                own[k] = float(v)
                more.remove(e)
    D['SCREENS'].update(SCREENS)
    D['USUAL'].update(colour=0.0, miss=0.0, crop=1.0)
    c = dict(CAMERAS[camera], mid=1.0, side=1.0)
    zoom, f2 = c.pop('zoom'), FINE[camera.rstrip('124')]
    D['CAMERAS'][camera] = c
    plain, plain_camera, now, shot = D['settings'], D['camera'], {}, [0]

    def settings(screen, cam, more=()):
        cell = float(([e[5:] for e in more if e.startswith('cell=')] or [D['SCREENS'][screen]['cell']])[-1])
        D['USUAL']['m'] = min(CAP, f2 * cell / mine['near'])                 # fine pixels to a cell, as the 2x camera has them from there
        s, a = plain(screen, cam, more)
        chance = np.random.default_rng(int.from_bytes(D['os'].urandom(4), 'big'))
        a.update(m=a['m'] / chance.uniform(1, 1.1), nits=a['nits'] * chance.uniform(.75, 1.25), speed=chance.uniform(2, 8) * mine['shake'], shiftx=chance.uniform(-30, 30), shifty=chance.uniform(-30, 30))
        a['miss'] += mine['focus'] * chance.uniform(-1, 1)
        if mine['loose']:
            a.update(tiltx=2 * a['tiltx'], tilty=2 * a['tilty'], rotate=3 * a['rotate'], speed=2.5 * a['speed'], shiftx=2 * a['shiftx'], shifty=2 * a['shifty'])
        twin = dict(a, f=f2, wide=4032, high=3024)                         # the 2x photo from this place: the code must fit into that one
        while mine['fit'] and (np.abs(desk.corners(twin)) > [twin['wide'] / 2, twin['high'] / 2]).any():
            twin['m'] *= .99
        out = desk.corners(twin, 0)
        print(f"  the code's corners are {min(twin['wide'] / 2 - np.abs(out[:, 0]).max(), twin['high'] / 2 - np.abs(out[:, 1]).max()) / twin['m']:.0f} cells or more inside the 2x photo; "
              f"{twin['m']:.2f} fine pixels to a cell, focus {a['miss']:+.1f} mm behind the screen (simulation)")
        a['m'] = twin['m'] / zoom
        return s, a
    D['settings'] = settings

    def real_screen(code, per, sub, uneven, glass_rng, rescale=1.0):
        assert rescale == 1
        return flaws.screen(code, sub, uneven, glass_rng, F, now['a'], now['rng'], D['pretend'])

    def camera_(code, s, a, rng, glass_rng):
        now.update(a=a, rng=np.random.default_rng([seed, shot[0]]))
        shot[0] += 1
        if s.get('diamond') or s['rescale'] != 1:                        # a phone's screen and a Mac at its usual setting, as ../nearer/close.py has them
            assert not any(v for k, v in F.items() if k not in ('share', 'lit')), 'flaws only for exact, tablet, laptop, desk24'
            D['make'].real_screen = D['pretend'].screen
        return plain_camera(code, s, a, rng, glass_rng)

    class Blurs(D['Blurs']):
        """As in ../desk/trial.py: only the colour that is asked for is worked out."""
        def __call__(self, b):
            return type('One', (), dict(__getitem__=lambda _, at: self.one(b, at[2])))()

        def one(self, b, c):
            whole, self.F = self.F, self.F[c:c + 1]
            try:
                return super().__call__(b)[:, :, 0]
            finally:
                self.F = whole
    D['make'].real_screen, D['camera'], D['Blurs'] = real_screen, camera_, Blurs
    if mine['whole'] or mine['shrink']:
        from PIL import Image
        save, rng = Image.Image.save, np.random.default_rng([seed, 99])
        Image.Image.save = lambda img, path, **kw: save(bigger(img, mine, rng) if str(path).endswith('.heic') else img, path, **kw)
    sys.argv = ['close.py', rung, ','.join(photos), truth, screen, camera] + more
    D['main']()


def words(camera, rest):
    lens = LENSES[CAMERAS[camera]['zoom']]
    assert sum(e in lens for e in rest) == 1, 'one lens: ' + ' '.join(lens)
    named = dict(flaws.WORDS, all=ALL, **{k: v.split() for k, v in lens.items()})
    return HOLD + [x for e in rest for x in named.get(e, [e])]


def main():
    if sys.argv[1] == 'photo':
        seed, rung, screen, camera, photos, truth, *more = sys.argv[2:]
        return shoot(int(seed), rung, screen, camera, photos.split(','), truth, more)
    results, seed, rung, screen, camera, count, *rest = sys.argv[1:]
    reader = os.environ.get('READER', 'desk')
    more = words(camera, rest)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUNBUFFERED='1')
    with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
        os.mkdir(d + '/given')
        photos = [f'{i}.heic' for i in range(int(count))]
        with open(os.path.join(tempfile.gettempdir(), 'zoom-photo.lock'), 'w') as one:                  # a photo takes about 3 GB to make: one at a time
            fcntl.flock(one, fcntl.LOCK_EX)
            desk.room()
            r = subprocess.run([sys.executable, os.path.abspath(__file__), 'photo', seed, rung, screen, camera, ','.join(f'{d}/given/{p}' for p in photos), f'{d}/truth'] + more, capture_output=True, text=True, env=env)
        if r.returncode:
            if r.returncode < 0:                                           # by a signal: the computer ran out of memory.  Not a result, and it is written down
                with open(results, 'a') as f:
                    f.write(json.dumps(dict(simulated=True, seed=int(seed), rung=rung, screen=screen, camera=camera, reader=reader, photos=int(count), changed=rest, stands_for=more, read='no',
                                            stopped=f'by signal {-r.returncode} while the photo was made', first=[], carried=[], rounds=[], seconds=0, made=[], said=[])) + '\n')
            sys.exit(f'{" ".join(sys.argv[2:])}: no photo, exit {r.returncode}\n' + r.stderr[-1500:])
        if os.environ.get('KEEP'):
            subprocess.run(['cp', '-r', d, os.path.join(os.environ['KEEP'], '-'.join([seed, rung, screen, camera, count] + rest))])
        desk.room()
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
