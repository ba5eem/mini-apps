#!/usr/bin/env python3
"""Pretend photos to try to mislead the mended ../explain.py with.  SIMULATION ONLY.  The true fault of each is written here, before the tool is run on it.

    python3 photos.py FOLDER NAME [NAME ...]     makes FOLDER/NAME.heic (or .jpg).  One to three minutes for the first of a scene, less for the others
    python3 photos.py list                       the names and the true faults

"close" is ../../nearer/close.py, "other" is ../../other-camera/camera.py.  The bytes are the page's own.  Places are in cells from the code's top left
corner as it stands in the photo (across, down).  The slow part of a scene is kept in FOLDER and used again.
"""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..', '..')
H, W = 3024, 4032

# name -> (camera, screen, settings, seed)
SCENES = {
    'K': ('close', 'exact', dict(nits=360, time=1 / 90, speed=6, m=5.6, mid=1.15, side=1.9, tiltx=-3.5, tilty=4.5, rotate=3.5, shiftx=5.0, shifty=-4.0), 7101),
    'K-soft': ('close', 'tablet', dict(nits=360, time=1 / 90, speed=4, m=5.8, mid=2.7, side=3.2, tiltx=1.5, tilty=-3.0, rotate=-2.0, shiftx=-3.0, shifty=2.0), 7102),
    'K-cut': ('close', 'exact', dict(nits=360, time=1 / 90, speed=6, m=6.2, mid=1.0, side=1.6, tiltx=2.0, tilty=2.0, rotate=-88.0, shiftx=6.0, shifty=72.0), 7103),
    'K-bend': ('bent', 'exact', dict(nits=360, time=1 / 90, speed=6, m=5.8, mid=1.15, side=1.9, tiltx=-2.0, tilty=3.0, rotate=1.0, shiftx=3.0, shifty=3.0, wave=15), 7104),
    'K-bend-less': ('bent', 'exact', dict(nits=360, time=1 / 90, speed=6, m=5.8, mid=1.15, side=1.9, tiltx=-2.0, tilty=3.0, rotate=1.0, shiftx=3.0, shifty=3.0, wave=7), 7105),
    'O': ('other', 'tablet', dict(mm=55.0, tip=4.0, tip_way=200.0, turn=-7.0, off_x=60.0, off_y=-30.0, blur=1.15, blur_corner=2.5, shake=4.0, shake_way=70.0), 7201),
    'O-shaken': ('other', 'tablet', dict(mm=54.0, tip=5.0, tip_way=100.0, turn=4.0, blur=1.1, blur_corner=2.3, shake=36.0, open=1 / 40, shake_way=115.0), 7202),
    'O-tipped': ('other', 'tablet', dict(mm=57.0, tip=17.0, tip_way=300.0, turn=2.0, blur=1.1, blur_corner=2.3, shake=4.0), 7203),
}
# name -> (scene, what is put in, what is really wrong, what I expect of the reader)
PHOTOS = {
    'fine-other': ('O', {}, 'nothing', 'read'),
    'fine-rough': ('K', dict(clouds=.035, veil=(.02, .09)), 'next to nothing: the light is cloudy by 3.5% (patches about 40 cells wide), and a lit room lays 2% of white over the left side growing to 9% at the right', 'read'),
    'dust': ('O', dict(dust=70, scratch=1), 'slight: 70 specks of dust, 2 to 6 cells wide, all over, and one thin scratch from the upper left to the right side', 'read'),
    'finger-right': ('K', dict(finger_side=7), 'a finger along the whole right side, over the outermost 7 cells and the frame', 'not read: no frame on the right'),
    'window-half': ('K', dict(window=(-20, 175, .55)), 'a window with bars mirrored over the whole left half, .55 of white', 'not sure'),
    'low-quality': ('K', dict(jpeg=15), 'nothing in the shot; an app saved it again as a JPEG at quality 15, full size', 'not sure'),
    'bend': ('K-bend', {}, 'the phone\'s straightening left a bend: 15 camera pixels, in and out again from the middle to the photo\'s corner', 'not read'),
    'cut-turned': ('K-cut', {}, 'cut off: the bottom 4 to 5% of the code, as it stands in the photo, is outside it; and it is turned a quarter', 'not read'),
    'soft-tube': ('K-soft', dict(tube=(300, 185, 13, 1.0)), 'two: out of focus everywhere (2.7 / 3.2), and an upright tube lamp mirrored right of the middle, 1.0 of white', 'not read'),
    'night': ('O', dict(warm=(1.0, .62, .33)), 'the screen\'s evening colours (Night Shift): green light at 62%, blue at 33%, and the phone turns them up again', 'not sure'),
    'small-2400': ('O', dict(small=2400), 'nothing in the shot; an app made it 2400 pixels wide, JPEG quality 80', 'not sure'),
    'darkish': ('O', dict(nits=90.0, open=1 / 75), 'too dark: about 430 electrons for white, noise .05 straight ahead and more to the corners', 'not sure'),
    'shaken': ('O-shaken', {}, 'shaken: a smear of about 26 camera pixels at 115 degrees', 'not read'),
    'tipped': ('O-tipped', {}, 'the phone is tipped by 17 degrees, so one side is out of focus', 'not sure'),
    # two more, thought of after the fifteen others had been looked at, and also written down before the tool was run on them
    'window-inside': ('K', dict(window=(70, 320, .5), window_down=(60, 330)), 'a window with bars mirrored over the inside of the code, about half of it, .5 of white; the frame is clear', 'not sure'),
    'bend-less': ('K-bend-less', {}, 'the phone\'s straightening left half the bend of "bend": 7 camera pixels', 'not sure'),
    'keyboard': ('none', {}, 'no code: a keyboard with square dark keys', 'not read'),
}


def load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STILL, *path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def places(k):
    """-> across, down on the code, in cells, at every camera pixel (flat: the tilt is left out)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    x, y = (xx - k['corner'][0]) / k['m'], (yy - k['corner'][1]) / k['m']
    c, s = np.cos(np.radians(k['turn'])), np.sin(np.radians(k['turn']))
    return x * c + y * s, -x * s + y * c


def scene(folder, name):
    which, screen, more, seed = SCENES[name]
    code, kept = load('first_photos', 'explain', 'check', 'photos.py').page_picture('p100'), os.path.join(folder, f'scene-{name}.npy')
    if which in ('close', 'bent'):
        sys.path.insert(0, os.path.join(STILL, 'nearer'))
        if which == 'bent':
            D = load('harsh', 'nearer', 'verify', 'harsh.py').load(seed)
        else:
            import close
            D = vars(close)
        s, a = D['settings'](screen, 'wide', [f'{k}={v}' for k, v in more.items()])
        s['sub'] = int(s['sub'])
        rot = np.radians(a['rotate'])
        corner = (W / 2 + (a['shiftx'] - 187.5 * np.cos(rot) + 187.5 * np.sin(rot)) * a['m'], H / 2 + (a['shifty'] - 187.5 * np.sin(rot) - 187.5 * np.cos(rot)) * a['m'])
        if not os.path.exists(kept):
            dn, _, lens, _ = D['camera'](D['page'](code, screen), s, dict(a, raw=False), np.random.default_rng(seed), np.random.default_rng(seed + 1))
            np.save(kept, dn); np.save(kept[:-4] + '.lens.npy', lens)
        return 'close', np.load(kept), np.load(kept[:-4] + '.lens.npy'), dict(D=D, a=a, m=a['m'], corner=corner, turn=a['rotate'])
    camera = load('camera', 'other-camera', 'camera.py')
    s = dict(camera.draw(np.random.default_rng(seed), 'middle'), **more, screen=screen)
    c = camera.Seat(s).corners(camera.half_mm(s))
    if not os.path.exists(kept):
        light, shade, _ = camera.seen(code, s)
        np.save(kept, light.astype(np.float16)); np.save(kept[:-4] + '.lens.npy', shade.astype(np.float32))
    return 'other', np.load(kept).astype(np.float32), np.load(kept[:-4] + '.lens.npy'), dict(camera=camera, s=s, m=float(np.linalg.norm(c - np.roll(c, 1, 0), axis=1).mean() / 375),
                                                                                            corner=tuple(c[0]), turn=float(np.degrees(np.arctan2(*(c[1] - c[0])[::-1]))))


def laid(put, k, seed):
    """What lies in front or on the screen: how much of the code's light gets through (0 to 1), and how much is added (share of white)."""
    u, v = places(k)
    rng, through, added = np.random.default_rng(seed), np.ones((H, W), np.float32), np.zeros((H, W), np.float32)
    if 'clouds' in put:
        z = ndi.gaussian_filter(rng.standard_normal((H // 16, W // 16)), 40 / 2.35 * k['m'] / 16)
        through *= 1 + put['clouds'] * ndi.zoom(z / z.std(), 16, order=1).astype(np.float32)
    if 'veil' in put:
        a, b = put['veil']
        added += a + (b - a) * np.clip(u / 375, 0, 1)
    if 'finger_side' in put:
        edge = 375 - put['finger_side'] + 1.5 * np.sin(v / 40)
        q = np.clip((u - edge) / 1.5 + .5, 0, 1) * np.clip((edge + 70 - u) / 1.5, 0, 1)
        through *= 1 - q
        added += .06 * q
    if 'window' in put:
        left, right, much = put['window']
        a, b = u + .06 * v, v
        top, end = put.get('window_down', (-40, 420))
        q = np.clip((a - left) / 4, 0, 1) * np.clip((right - a) / 4, 0, 1) * np.clip((b - top) / 4, 0, 1) * np.clip((end - b) / 4, 0, 1)
        for bar in (90, 240):
            q *= np.clip(np.abs(b - bar) / 4 - 1, 0, 1)
        added += much * q
    if 'tube' in put:
        x, y, wide, much = put['tube']
        r = np.hypot((u - x) / wide, (v - y) / (9 * wide))
        added += much * np.clip(1.5 - r, 0, 1) ** 2
    if 'dust' in put:
        spots = np.zeros((H, W), np.float32)
        for _ in range(put['dust']):
            x, y, wide = rng.uniform(0, 375), rng.uniform(0, 375), rng.uniform(1, 3)
            c, s = np.cos(np.radians(k['turn'])), np.sin(np.radians(k['turn']))
            px, py = k['corner'][0] + (x * c - y * s) * k['m'], k['corner'][1] + (x * s + y * c) * k['m']
            n = int(wide * k['m'] * 1.5) + 3
            y0, x0 = max(0, int(py) - n), max(0, int(px) - n)
            box = (slice(y0, int(py) + n), slice(x0, int(px) + n))
            spots[box] = np.maximum(spots[box], np.clip((wide - np.hypot(u[box] - x, (v[box] - y) * rng.uniform(1, 1.8))) * 1.5 + .5, 0, 1))
        through *= 1 - .8 * spots
        added += .04 * spots
    if 'scratch' in put:
        q = np.clip(1.2 - np.abs(v - (70 + .45 * u + 6 * np.sin(u / 60))), 0, 1) * ((u > 20) & (u < 360))
        through *= 1 - .6 * q
        added += .35 * q
    return through, added


class Said:
    """Chance for other-camera/camera.py's white balance, which is asked for it once: the gains the phone chooses."""
    def __init__(self, gains, off):
        self.g = (np.array(gains) - 1) / off

    def uniform(self, *_):
        return self.g


def keyboard(out):
    img = Image.new('RGB', (W + 600, H + 600), (178, 180, 184))
    d, rng = ImageDraw.Draw(img), np.random.default_rng(5)
    for row in range(9):
        for col in range(12):
            x, y = 60 + col * 392 + (row % 3) * 60, 60 + row * 400
            d.rounded_rectangle((x, y, x + 330, y + 330), 34, fill=(34, 34, 37))
            for _ in range(3):
                a, b = rng.integers(90, 220, 2)
                d.line((x + a, y + b, x + a + int(rng.integers(-60, 60)), y + b + int(rng.integers(-60, 60))), fill=(225, 225, 225), width=16)
    x = np.asarray(img.rotate(5, Image.BICUBIC).crop((300, 300, 300 + W, 300 + H))).astype(np.float32)
    x = np.stack([ndi.gaussian_filter(x[:, :, c], 2.0) for c in range(3)], -1)
    yy, xx = np.mgrid[-1:1:H * 1j, -1:1:W * 1j]
    x = x * (1.05 - .4 * ((xx - .3) ** 2 + yy * yy))[..., None] + rng.normal(0, 4, x.shape)
    Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).save(out, quality=60)


def make(folder, name):
    import pillow_heif
    pillow_heif.register_heif_opener()
    on, put, wrong, _ = PHOTOS[name]
    again = 'small' in put or 'jpeg' in put
    out = os.path.join(folder, name + ('.jpg' if again else '.heic'))
    if on == 'none':
        keyboard(out)
        return print(name, 'made (simulated):', wrong, flush=True)
    which, got, lens, k = scene(folder, on)
    seed = SCENES[on][3] + 50
    through, added = laid(put, k, seed) if set(put) - {'small', 'jpeg', 'warm', 'nits', 'open'} else (None, None)
    first = out + '.first.heic' if again else out
    if which == 'close':
        D, a = k['D'], k['a']
        P = D['pretend']
        cfa = np.add.outer(np.arange(H) % 2, np.arange(W) % 2).astype(np.int8)
        x = got.astype(np.float32) - P.BLACK
        if through is not None:
            white = np.array([np.percentile(x[cfa == p], 99.5) for p in range(3)], np.float32)[cfa]
            x = x * through + added * white
        full = float((x > P.WHITE - P.BLACK).mean())
        x = np.round(np.clip(x, -P.BLACK, P.WHITE - P.BLACK))
        dn = P.BLACK + np.clip(x / lens, None, P.WHITE - P.BLACK)                                      # as in close.py's shoot
        D['make'].writer({})(first, dn, cfa, type('A', (), dict(white=a['white'], sharpen=a['sharpen'], contrast=a['contrast'], quality=int(a['quality']), sensor=(W, H))))
    else:
        camera, s = k['camera'], dict(k['s'], **{q: put[q] for q in ('nits', 'open') if q in put})
        rng = np.random.default_rng(seed)
        if through is not None:
            got = got * through[..., None] + (added * lens)[..., None]
        chance = rng
        if 'warm' in put:
            got = got * np.array(put['warm'], np.float32)
            seen = camera.SEES @ np.array(put['warm']) / camera.SEES.sum(1)
            gains = (seen[1] / seen) ** .8                                                             # the phone evens out most of the colour, not all
            chance = Said(gains, s['white_off'])
        raw, cfa, white, full = camera.sense(got, s, rng)
        camera.save(camera.develop(raw, cfa, lens, white, s, chance), first, s['quality'])
    if again:
        img = Image.open(first).convert('RGB')
        if 'small' in put:
            img = img.resize((put['small'], put['small'] * H // W), Image.LANCZOS)
        img.save(out, 'JPEG', quality=put.get('jpeg', 80), subsampling=2)
        os.remove(first)
    print(name, f"made (simulated): {wrong}.  {k['m']:.2f} camera pixels to a cell, {100 * full:.2f}% of the sensor full, {os.path.getsize(out) / 1e6:.1f} MB", flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'list':
        for n, p in PHOTOS.items():
            print(f'{n:14s} {SCENES[p[0]][0] if p[0] in SCENES else "-":6s} {p[2]}.  Reader, my guess: {p[3]}')
        sys.exit()
    for n in sys.argv[2:]:
        make(sys.argv[1], n)
