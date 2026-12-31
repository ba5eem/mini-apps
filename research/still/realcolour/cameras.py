#!/usr/bin/env python3
"""Pretend photos of the pictures of the two sets, taken with the cameras the code was counted with.  SIMULATED.

    python3 cameras.py SHOWN.jpg OUT-FOLDER NAME CAMERA [CAMERA ...]        writes CAMERA_NAME_photo.jpg and CAMERA_NAME_shown.jpg

The shown file is taken at every second pixel: that is the screen, one number for each screen pixel and colour.  The camera sees 2.03 of its pixels to a screen pixel, straight on, in focus, with a
still hand.  Only the window with the most colour detail is taken (720 x 960 screen pixels, about 1430 x 1920 of the photo), because the maker's camera needs much memory.
The photo is saved as the phone would (HEIC, quality 60, colour at half size), opened, and saved once more as the sets are (JPEG 95, colour at half size).  "Shown" is the screen drawn at the
photo's size by straight lines between pixels, as the sets' makers most likely did, saved the same way.  So all that a real pair went through, a pretend pair goes through too.

CAMERA is a name and what is changed, with commas:
  maker             ../nearer/close.py as changed by ../nearer/verify/harsh.py with "all": red=1.2 blue=1.4 nr=1 local=.2 glare=.03 wave=4, lens and sensor of main15 in ../desk/trial.py (blur 1.2, f/1.6,
                    1.7 um), 200 nits, 1/120 s.  This is the camera of the desk-monitor count.  That of the close-up is the same program with blur 1.2 in the middle too, 1.4 um and f/2.2
  maker,colour=1.5  the same, with the smoothing of colour differences that ../zoom/trial.py added (on the numbers, after the tone curve is on)
  near,colour=1.5   ../zoom/check/near.py, main15: that check's camera at 1x.  colour= as there (in light); with coded=1 on the numbers.  Any other name of ../zoom/check/camera.py can be given too
The leftover bend of the maker's camera (wave) is made smaller by as much as this photo is smaller than a whole one.  "local" and glare work on the whole small photo.
"""
import importlib.util, os, sys, tempfile
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..')
M, CELL, HIGH, WIDE = 2.03, .25, 720, 960                                    # camera pixels to a screen pixel; mm; screen pixels


def module(name, *path):
    p = os.path.join(STILL, *path)
    sys.path.insert(0, os.path.dirname(p))
    s = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def encode(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055)


def decode(v):
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4).astype(np.float32)


def screen(path):
    """-> the window with the most colour detail, 8-bit numbers, one for each screen pixel."""
    J = module('waves_jpeg', 'realcolour', 'waves', 'jpeg.py')
    im = np.uint8(np.round(255 * encode(J.light(path, True)[1::2, 1::2])))
    H, W = im.shape[:2]
    h, w = min(H, HIGH), min(W, WIDE)
    v = im.astype(np.float32); y = v @ np.array([.25, .6, .15], np.float32)
    d = sum((q - ndi.gaussian_filter(q, 3)) ** 2 for q in (v[..., 0] - y, v[..., 2] - y))
    c = np.pad(d.cumsum(0, dtype=np.float64).cumsum(1), ((1, 0), (1, 0)))
    s = c[h:, w:] - c[:-h, w:] - c[h:, :-w] + c[:-h, :-w]
    a, b = np.unravel_index(s.argmax(), s.shape)
    return im[a:a + h, b:b + w].copy()


def maker(cells, path, more, seed):
    Z = module('zoom_trial', 'zoom', 'trial.py')
    D = Z.harsh_changed()['load'](seed)
    H, W = cells.shape[:2]
    a = dict(D['USUAL'], colour=0.0, miss=0.0, crop=1.0, f=3028, open=3.19, stop=1.6, site=1.7, mid=1.2, side=1.8, m=M, nits=200, time=.0083, tiltx=0, tilty=0, rotate=0, shiftx=0, shifty=0,
             nr=1.0, red=1.2, blue=1.4, local=.2, glare=.03, wide=int(W * M) // 2 * 2 - 24, high=int(H * M) // 2 * 2 - 24)
    a['side'] = a['mid'] + (a['side'] - a['mid']) * 1.0
    a.update(more)
    a['wave'] = 4 * np.hypot(a['wide'], a['high']) / np.hypot(4032, 3024)

    class Blurs(D['Blurs']):                                                  # as in ../desk/trial.py: only the colour that is asked for is worked out
        def __call__(self, b):
            return type('One', (), dict(__getitem__=lambda _, at: self.one(b, at[2])))()

        def one(self, b, c):
            whole, self.F = self.F, self.F[c:c + 1]
            try:
                return super().__call__(b)[:, :, 0]
            finally:
                self.F = whole
    D['Blurs'] = Blurs
    s = dict(cell=CELL, sub=1, rescale=1.0, lcd=(5.0, 5.0, 5.3), glass=.5)
    print('   blur, middle and corner', D['shoot'](path, cells, s, a, np.random.default_rng(seed), seed), flush=True)
    return a['high'], a['wide']


def near(cells, path, more, seed):
    N = module('near', 'zoom', 'check', 'near.py')
    m = N.load('main15')
    rng = np.random.default_rng(seed)
    s = N.draw(rng, 'tablet', 'main15', 'near-main15')
    H, W = cells.shape[:2]
    high, wide = [int(q * M - 12) // 24 * 24 for q in (H, W)]
    s.update(tip=0.0, turn=0.0, off_x=0.0, off_y=0.0, nits=200.0, focus_off=0.0, shake=0.0, wide=float(wide), high=float(high), mm=s['f'] * CELL / M)
    s.update(more)
    light = decode(cells / 255)
    light = (light * (1 + np.random.default_rng(s['screen_seed']).normal(0, s['uneven_screen'], light.shape))).astype(np.float32)
    m.panel, m.half_mm = lambda code, s: (light, 1 / CELL, (W / 2, H / 2)), lambda s: 1000.0
    photo, notes = N.camera.shoot(m, cells, s, rng)
    print('   ', {k: notes[k] for k in ('white_electrons', 'clipped')}, flush=True)
    m.save(photo, path, s['quality'])
    return high, wide


def shown(cells, h, w):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    H, W = cells.shape[:2]
    at = [(y - (h - 1) / 2) / M + H / 2 - .5, (x - (w - 1) / 2) / M + W / 2 - .5]
    return np.stack([ndi.map_coordinates(cells[..., c].astype(np.float32), at, order=1, mode='nearest') for c in range(3)], -1)


def main():
    import pillow_heif
    pillow_heif.register_heif_opener()
    path, out, name, cams = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    cells = screen(path)
    for cam in cams:
        o = f'{out}/{cam}_{name}'
        if os.path.exists(o + '_photo.jpg'):
            continue
        kind, *more = cam.split(',')
        more = {k: float(v) for k, v in (e.split('=') for e in more)}
        with tempfile.TemporaryDirectory(dir=out) as d:
            h, w = dict(maker=maker, near=near)[kind](cells, d + '/p.heic', more, 1 + sum(map(ord, name)))
            img = Image.open(d + '/p.heic').convert('RGB')
            assert img.size == (w, h), (img.size, w, h)
            Image.fromarray(np.uint8(np.clip(np.round(shown(cells, h, w)), 0, 255))).save(o + '_shown.jpg', quality=95, subsampling=2)
            img.save(o + '_photo.jpg', quality=95, subsampling=2)
        print(cam, name, h, w, flush=True)


if __name__ == '__main__':
    main()
