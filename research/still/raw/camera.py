#!/usr/bin/env python3
"""A pretend camera that hands out bare raw photos as real iPhones do.  SIMULATION ONLY: no phone, no screen, no real photo of a code.

    python3 camera.py SEED SIZE SCREEN WAY FORMAT LENS PHOTO[,PHOTO ...] TRUTH [name=value ...]

It is ../nearer/close.py as changed by ../nearer/verify/harsh.py and ../zoom/trial.py, changed once more.  None of those files is touched: lines of their text are replaced when they are
loaded, and each old line must be there exactly once.  What the older "raw=1" photos already had: one number a photosite, 12 bits, the bend of the lens left in, dark corners left in, no
sharpening, no cleaning, nothing filled in.  What was missing or too kind, and is put in here (M measured on real files by files/, P published by others, C computed, G a guess):

  dark corners   the very numbers an iPhone 15 Pro writes into its raw files for each camera (falloff.py), in place of a power of the cosine; and a colour tint, red weaker and
                 blue stronger towards the corners (tint=; G, seen by others on a telephoto camera, never measured at 0.5x)                                                       P, G
  bend           a second term (barrel4=).  0.5x: .12 as before (G).  bendlike=15pro takes the first three numbers a 15 Pro writes down for its 0.5x camera; the published copy may
                 not be whole (sources.txt part 4).  1x: -.045 and +.05, one iPhone 12 Pro in front of a monitor                                                                 M for 1x
  colours apart  red and blue land further out than green: 0.5x by .5 and .6 photosites half way to the corner, blue by 1.0 further out (a Huawei's 0.5x camera); 1x by .15 and .4     M
  the filters    how the camera's red, green and blue see the screen's: worked out from the colour table a 13 Pro writes into its raw files, for a screen of the wider colours
                 (P3: Mac, tablet, phone; the page's colours are changed into those first, rounded to 8 bits, as such a screen does) or a plain one (monitor).  Careful: the older guess of ../../chart/pretend.py, mixed more     C, G
  white          red .43 and blue .55 of green on a white monitor (12 Pro)                                                                                                       M
  noise          grows with the light as five iPhone cameras have it: 1.4 times what noise_of() in close.py says for the same screen, red 1.31 and blue 1.21 times green's, and a
                 floor of .0006 of the range.  Careful: red 1.6 and blue 1.5 as before                                                                                           M, C
  greens mixed   a green photosite shares its noise with its four corner neighbours (.31), as on every iPhone from the 8 on.  Over a cell the noise is as big as without          M
  how full       the white of the page fills as much of the range as the light, the time and the lowest ISO give: about .15 at 0.5x, 1/120 s and 300 nits (C), not .6 always
  black          528 is what the file says; the true black is off by up to 2 of 4095 steps, for each colour another way (G; a dark photo gave 527.26, P)
  dead spots     one photosite in 50,000 shows any number at all.  This was a guess (G) and it was WRONG: in 220 real raw photos no photosite is wrong twice (M, dead-spots.txt).  It stays the
                 setting that is taken if nothing is said, because count.jobs was run with it.  Give dead=0.  rows=: whole rows a little lighter or darker; 0, because none was found (M)
  the file       4224 numbers wide with 4032 of picture from column 96 on, and the rim is noise; the 1x camera of the 13, 14 and 15 Pro begins with blue, 0.5x with red            P, M

Not put in, because it was looked for and not found: photosites for focusing that stand out (0.3% at most), stripes.  Not known, so not in: anything a phone does to raw photos from near.

SCREEN  exact, usual, tablet, phone (../nearer/close.py); desk24 (../desk/trial.py) with the likely flaws of a cheap monitor ("cheap" in ../desk/flaws.py)
WAY     close   the 0.5x camera (14 Pro and later), 5.9 camera pixels to a cell, 4.5 to 6 cm away
        main13p the 1x camera of a 13 Pro from 15 cm         main20  the 1x camera of a 14 or 15 Pro from 20 cm         main12p  the 1x camera of a 12 Pro from 12 cm
FORMAT  raw       a .dng
        ordinary  a .heic of the same moment, as the phone makes it: straightened, corners brightened, colours filled in, noise taken out, sharpened, dark parts lifted, colour differences
                  smoothed (colour=2.2 unless given; 2.5 is the middle of the published photos for this camera, 1.2 to 3.2 their range: ../realcolour/README.md), HEIC 60.
                  A real phone may join several frames for it, which is not in here
LENS    likely, careful: files/results/settings.txt.  Careful is also a dimmer screen (200 nits in place of 300)
Every photo: held at random (tipped by up to 10 degrees, turned by up to 5), a hand moving at 2 to 8 mm a second, focus missed by up to 2 mm (1x: 5), light 25% more or less, 3% stray
light, open for time= seconds (1/120 unless given).  A leftover bend of 4 pixels ("wave") in raw and ordinary alike.
The same SEED, SIZE, SCREEN and WAY give the same bytes, hold, light and hand, whatever the FORMAT and LENS.  Several photos: the hand has moved in between.
PLACES=folder in the environment: where each 8th green photosite looks is written there, for looking into failures.  It never lies where the reader could see it.
"""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..')


def module(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STILL, *path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# rows: camera red, green, blue; columns: the screen's.  Each row sums to 1.  From ColorMatrix2 (daylight) of an iPhone 13 Pro's raw file and the screens' own colours
XT = dict(p3=[[.934, .005, .061], [.095, .794, .111], [.002, .250, .748]], srgb=[[.770, .175, .055], [.106, .792, .102], [.023, .297, .680]],
          careful=[[.781, .195, .024], [.092, .709, .199], [.016, .177, .807]])                    # careful: the older guess of ../../chart/pretend.py, whose red and green are mixed more
SENS = [.43, 1.0, .55]
P3 = np.array([[.8225, .1774, 0], [.0332, .9669, 0], [.0171, .0724, .9108]])                      # light of a page's colours -> light of a P3 screen (../worst/trial.py)
DARK = {1: [3.3654, 4.7727, 11.3054, -27.3820, 14.3737], 2: [3.2396, -4.1549, 11.2457, -14.1997, 7.0304]}       # 1: 0.5x, 2: 1x.  How many times too dark: 1 + k0 r^2 + k1 r^4 ...
PRO15 = dict(barrel=-.115, barrel4=.67)                                                            # 1 / (1.0035 + .1153 r^2 - .6594 r^4), as a bend from the photo to the straight picture
FLOOR = .0006
# iso: the lowest.  own: whose dark corners.  first: 0 red, 1 blue
WAYS = dict(close=dict(f=1586, open=1.01, stop=2.2, site=1.4, iso=32, own=1, bggr=0, near=0, focus=2),
            main13p=dict(f=3028, open=3.8, stop=1.5, site=1.9, iso=50, own=2, bggr=1, near=150, focus=5),
            main20=dict(f=2797, open=3.82, stop=1.78, site=2.44, iso=55, own=2, bggr=1, near=200, focus=5),
            main12p=dict(f=3028, open=2.6, stop=1.6, site=1.4, iso=32, own=2, bggr=0, near=120, focus=5))
LENS = dict(close=dict(likely='mid=.8 side=1.2 red=1.2 blue=1.4 redout=.5 blueout=.6 tint=.15 barrel=.12 barrel4=0 bright=300',
                       careful='mid=1.2 side=2.0 red=1.4 blue=1.6 redout=.75 blueout=.9 tint=.3 barrel=.12 barrel4=0 bright=200 rednoise=1.6 bluenoise=1.5'),
            main=dict(likely='mid=.8 side=1.4 red=1.2 blue=1.2 redout=.15 blueout=.4 tint=.1 barrel=-.045 barrel4=.05 bright=300',
                      careful='mid=1.2 side=1.8 red=1.4 blue=1.4 redout=.2 blueout=.5 tint=.2 barrel=-.045 barrel4=.05 bright=200 rednoise=1.6 bluenoise=1.5'))
ALWAYS = 'hold=10 time=.0083 speed=5 glare=.03 wave=4 sharpen=.6 quality=60'.split()
ORDINARY = 'nr=1 local=.2 colour=2.2 redout=0 blueout=0 fringe=.0004'.split()                      # what the phone does.  It puts most of the colours' shift right
MINE = dict(own=0.0, bggr=0.0, redout=0.0, blueout=0.0, tint=0.0, barrel4=0.0, rows=0.0, dead=2e-5, off=1.0, rednoise=1.31, bluenoise=1.21, colour=0.0, miss=0.0, crop=1.0, iso=32.0, ordinary=0.0)

# close.py's text after harsh.py's and zoom/trial.py's changes, changed once more
CHANGES = (
    ("(yy % 2 + xx % 2)).astype(np.int8)\n", "(yy % 2 + xx % 2)).astype(np.int8)\n    cfa = 2 - cfa if a['bggr'] else cfa\n"),
    ("scale = 1 + a['fringe'] * (cfa[sl].astype(np.float32) - 1)\n", "scale = 1 + a['fringe'] * (cfa[sl].astype(np.float32) - 1) - further_out(a, cfa[sl], xx[sl] - (SW - 1) / 2, yy[sl] - (SH - 1) / 2, half)\n"),
    ("k = 1 + bend * r2 / a['crop'] ** 2\n", "k = 1 + bend * r2 / a['crop'] ** 2 + (a['barrel4'] * np.minimum(r2, .5) ** 2 if a['raw'] else 0)\n"),
    ("lens[sl] = np.cos(out) ** a['fall']\n", "lens[sl] = dark(a, np.sqrt(r2), cfa[sl], x / half)\n"),
    ("    # The screen as seen through each of a ladder", "    places(U, V)\n    # The screen as seen through each of a ladder"),
    ("    raw = raw + rng.normal(0, 1, raw.shape).astype(np.float32) * pretend.NOISE_GAIN[cfa] * unit * np.sqrt((.2 * n) ** 2 + (n * n - (.2 * n) ** 2) * np.clip(raw / unit, 0, None))\n",
     "    raw = raw + noise(a, raw, cfa, unit, n, rng)\n"),
    ("np.round(pretend.BLACK + raw * (pretend.WHITE - pretend.BLACK))", "np.round(pretend.BLACK + true_black(a, cfa) + raw * (pretend.WHITE - pretend.BLACK))"))


def further_out(a, cfa, x, y, half):
    """How much smaller each colour's place on the screen is, because red and blue land further out than green."""
    r = np.sqrt(x * x + y * y).astype(np.float32) + 1
    q = r / half / .5
    return np.where(cfa == 0, a['redout'] * np.minimum(q, 1.2), np.where(cfa == 2, a['blueout'] * np.minimum(q, 1.7), 0)).astype(np.float32) / r


def dark(a, r, cfa, x):
    """The share of the light that gets there, for each photosite.  An ordinary photo has been straightened: its places are looked up where they lay on the sensor."""
    if not a['raw']:
        s = r
        for _ in range(6):
            s = r / (1 + a['barrel'] * s * s + a['barrel4'] * np.minimum(s * s, .5) ** 2)
        r = s
    q = r * r
    gain = 1 + sum(k * q ** (i + 1) for i, k in enumerate(DARK[int(a['own'])]))
    side = a['tint'] * q * (1 + .3 * x)                                                            # not the same on both sides
    return (np.where(cfa == 0, 1 - side, np.where(cfa == 2, 1 + .5 * side, 1)) / gain).astype(np.float32)


def noise(a, raw, cfa, unit, n, rng, HI=.95):
    """raw: light, with 1 for a green photosite looking at light 1."""
    z = rng.normal(0, 1, raw.shape).astype(np.float32)
    gain = np.array([a['rednoise'], 1.0, a['bluenoise']], np.float32)[cfa]
    z *= np.sqrt((FLOOR * HI / a['white']) ** 2 + (gain * unit * n) ** 2 * np.clip(raw / unit, 0, None))
    diagonal = np.array([[1, 0, 1], [0, 0, 0], [1, 0, 1]], np.float32)
    z = np.where(cfa == 1, 1.115 * (.6 * z + .1 * ndi.convolve(z, diagonal, mode='mirror')), z)    # neighbours alike by .31 (measured .30); over a cell as big as before
    if a['rows']:
        z += rng.normal(0, a['rows'] * HI / a['white'], (len(z), 1))
    return z.astype(np.float32)


def true_black(a, cfa):
    return np.array([1.5, -.7, -2.0], np.float32)[cfa] * a['off'] if a['raw'] else 0


def write_dng(path, dn, bggr, white_of=(.43, 1.0, .55)):
    """As an iPhone's camera hands it out: 4224 numbers wide, the picture from column 96 on.  The file says which part is picture, which colour is first, black and white."""
    import tifffile
    H, W = dn.shape
    full = np.random.default_rng(1).normal(528, 3, (H, W + 192)).round().astype(np.uint16)
    full[:, 96:96 + W] = dn
    ratio = lambda vals: [n for v in vals for n in (int(round(v * 10000)), 10000)]
    matrix = [.8994, -.3349, -.1228, -.4201, 1.3086, .0877, -.1105, .2243, .5673]                   # that of an iPhone 13 Pro, to four places; the reader does not use it
    tags = [(33421, 'H', 2, (2, 2), True), (33422, 'B', 4, bytes([2, 1, 1, 0] if bggr else [0, 1, 1, 2]), True), (50706, 'B', 4, bytes([1, 4, 0, 0]), True),
            (50707, 'B', 4, bytes([1, 1, 0, 0]), True), (50708, 's', 0, 'Bitzy Pretend Camera', True), (50710, 'B', 3, bytes([0, 1, 2]), True), (50711, 'H', 1, 1, True),
            (50714, 'H', 1, 528, True), (50717, 'H', 1, 4095, True), (50721, '2i', 9, ratio(matrix), True), (50778, 'H', 1, 21, True), (50728, '2I', 3, ratio(white_of), True),
            (50829, 'I', 4, (0, 96, H, 96 + W), True)]
    tifffile.imwrite(path, full, photometric=32803, compression=None, extratags=tags, metadata=None, software='Bitzy camera.py (simulation)')


def shoot(seed, size, screen, way, form, lens, photos, truth, more):
    Z = module('zoom_trial', 'zoom', 'trial.py')
    Z.CLOSE = Z.CLOSE + CHANGES
    desk, flaws = Z.desk, Z.flaws
    D = Z.harsh_changed()['load'](seed)
    if size == 'k100':
        D['cellcode'] = module('codes', 'final', 'cellcode.py')
    F, near, raw = dict(flaws.NAMES), way == 'close', form == 'raw'
    words = ALWAYS + LENS['close' if near else 'main'][lens].split() + ['fringe=0'] + ([] if raw else ORDINARY)
    if screen == 'desk24':
        words += flaws.WORDS['cheap']
    given = [w for e in more for w in ([f'{k}={v}' for k, v in PRO15.items()] if e == 'bendlike=15pro' else [e])]
    set_ = {k: float(v) for k, v in (e.split('=') for e in words + given)}
    F.update({k: set_.pop(k) for k in list(set_) if k in F})
    bright, way_ = set_.pop('bright'), dict(WAYS[way])
    near_mm, focus = set_.pop('near', way_.pop('near')), set_.pop('focus', way_.pop('focus'))
    way_.pop('near', 0), way_.pop('focus', 0)
    D['USUAL'].update(MINE)
    D['CAMERAS'][way] = dict(way_, mid=1.0, side=1.0)
    D['SCREENS'].update(Z.SCREENS)
    plain, plain_camera, now, shot = D['settings'], D['camera'], {}, [0]

    def settings(screen, cam, _=()):
        cell = D['SCREENS'][screen]['cell']
        D['USUAL']['m'] = 5.9 if near else min(6.4, way_['f'] * cell / near_mm)
        s, a = plain(screen, cam, [f'{k}={v}' for k, v in set_.items()])
        chance = np.random.default_rng(int.from_bytes(D['os'].urandom(4), 'big'))
        light, speed, miss, m, sx, sy = chance.uniform(.75, 1.25), chance.uniform(2, 8), chance.uniform(-1, 1), chance.uniform(0, 1), *chance.uniform(-1, 1, 2)
        a.update(m=a['m'] * (.96 + .08 * m) if near else a['m'] / (1 + .1 * m), speed=speed * a['speed'] / 5, miss=focus * miss)
        a.update(shiftx=(5 if near else 30) * sx, shifty=(5 if near else 30) * sy)
        real = bright * light                                                                      # nits; close.py's noise_of is told half, which makes 1.4 times the noise
        a['nits'] = real * .51
        a['white'] = float(min(.9, np.pi * real * .9 / (4 * a['stop'] ** 2) * a['time'] / (78 / a['iso'])))
        while not near and (np.abs(desk.corners(a)) > [a['wide'] / 2, a['high'] / 2]).any():
            a['m'] *= .99
        print(f"  {way} {form} {lens}: a page of {real:.0f} nits, white fills {a['white']:.2f} of the range, focus {a['miss']:+.1f} mm behind the screen (simulation)")
        return s, a
    D['settings'] = settings
    P = D['pretend']
    P.XT, P.SENS = np.array(XT['careful' if lens == 'careful' else 'srgb' if screen == 'desk24' else 'p3']), np.array(SENS)
    P.XT = P.XT / P.XT.sum(1, keepdims=True)
    P.NOISE_GAIN = np.array([set_.get('rednoise', MINE['rednoise']), 1.0, set_.get('bluenoise', MINE['bluenoise'])])           # the phone's noise reduction is told these
    if screen != 'desk24':
        page, code = D['page'], D['cellcode']
        D['page'] = lambda rgb, *k: page(np.round(255 * np.clip(code.encode_srgb(code.decode_srgb(np.asarray(rgb) / 255) @ P3.T), 0, 1)).astype(np.uint8), *k)
    P.write_dng = lambda path, dn: write_dng(path, dn, WAYS[way]['bggr'])

    def places(U, V):
        if os.environ.get('PLACES'):
            np.savez(f"{os.environ['PLACES']}/places-{shot[0]}.npz", U=U[0::8, 1::8], V=V[0::8, 1::8])            # row 0, column 1 is green either way

    def real_screen(code, per, sub, uneven, glass_rng, rescale=1.0):
        assert rescale == 1
        return flaws.screen(code, sub, uneven, glass_rng, F, now['a'], now['rng'], P)

    def camera_(code, s, a, rng, glass_rng):
        shot[0] += 1
        now.update(a=a, rng=np.random.default_rng([seed, shot[0]]))
        if s.get('diamond') or s['rescale'] != 1:
            D['make'].real_screen = P.screen
        dn, cfa, lens_, B = plain_camera(code, s, a, rng, glass_rng)
        if raw and a['dead']:
            bad = np.random.default_rng([seed, 77])                                                # the same places in each photo of one phone
            k = bad.choice(dn.size, int(dn.size * a['dead']), replace=False)
            dn.ravel()[k] = bad.integers(P.BLACK, P.WHITE + 1, len(k))
        return dn, cfa, lens_, B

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
    D.update(further_out=further_out, dark=dark, noise=noise, true_black=true_black, places=places, camera=camera_, Blurs=Blurs)
    D['make'].real_screen = real_screen
    sys.argv = ['close.py', size, ','.join(photos), truth, screen, way]
    D['main']()


if __name__ == '__main__':
    seed, size, screen, way, form, lens, photos, truth, *more = sys.argv[1:]
    assert all(p.endswith('.dng' if form == 'raw' else '.heic') for p in photos.split(','))
    shoot(int(seed), size, screen, way, form, lens, photos.split(','), truth, more)
