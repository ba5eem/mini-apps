#!/usr/bin/env python3
"""The second lot of pretend photos for explain.py, made after its verdict was mended.  SIMULATION ONLY.  Results: results-2.txt.

    python3 photos2.py FOLDER NAME [NAME ...]     makes FOLDER/NAME.heic (or .jpg)
    python3 photos2.py list                       the names and the true faults

SCENES are shots with a pretend camera: "close" is ../nearer/close.py, "other" is ../other-camera/camera.py.  The slow part of a scene is kept in
FOLDER, and PHOTOS put things in front of it: a lamp mirrored in the screen adds light, a finger takes it away, grease (on the screen, so part of the
scene) spreads it.  Places are in cells from the code's top left corner as it stands in the photo.
The photos whose names begin with "try" were used while the tool was being mended.  The others were made to be tried on once, afterwards.
"""
import os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(HERE, 'check'))
import photos as first                                                    # noqa: E402

# name -> (camera, screen, settings).  rung: another code of the page, or "other bytes".  grease: (across, down, how wide, how much of the light)
SCENES = {
    'A': ('close', 'tablet', dict(nits=400, time=1 / 80, speed=5, m=5.9, mid=1.0, side=1.7, tiltx=3.0, tilty=2.0, rotate=2.0, shiftx=2.0, shifty=1.5)),
    'A-shaken': ('close', 'tablet', dict(nits=400, time=1 / 30, speed=18, m=5.9, mid=1.0, side=1.7, tiltx=3.0, tilty=2.0, rotate=2.0, shiftx=2.0, shifty=1.5)),
    'A-wild': ('close', 'tablet', dict(nits=400, time=1 / 30, speed=48, m=5.9, mid=1.0, side=1.7, tiltx=3.0, tilty=2.0, rotate=2.0, shiftx=2.0, shifty=1.5)),
    'A-grease': ('close', 'tablet', dict(nits=400, time=1 / 80, speed=5, m=5.9, mid=1.0, side=1.7, tiltx=3.0, tilty=2.0, rotate=2.0, shiftx=2.0, shifty=1.5, grease=((120, 250, 60, .75),))),
    'A-bytes': ('close', 'tablet', dict(rung='other bytes', nits=400, time=1 / 80, speed=5, m=5.9, mid=1.0, side=1.7, tiltx=3.0, tilty=2.0, rotate=2.0)),
    'B': ('close', 'exact', dict(nits=480, time=1 / 100, speed=6, m=5.7, mid=1.1, side=2.0, tiltx=-2.5, tilty=-4.0, rotate=-4.0, shiftx=-4.0, shifty=-2.0)),
    'B-grease': ('close', 'exact', dict(nits=480, time=1 / 100, speed=6, m=5.7, mid=1.1, side=2.0, tiltx=-2.5, tilty=-4.0, rotate=-4.0, shiftx=-4.0, shifty=-2.0, grease=((280, 90, 45, .85), (60, 300, 50, .8)))),
    'B-dark': ('close', 'exact', dict(nits=90, time=1 / 240, speed=6, m=5.7, mid=1.1, side=2.0, tiltx=-2.5, tilty=-4.0, rotate=-4.0, shiftx=-4.0, shifty=-2.0)),
    'B-bytes': ('close', 'exact', dict(rung='other bytes', nits=480, time=1 / 100, speed=6, m=6.0, mid=.9, side=1.5, tiltx=4.0, tilty=1.0, rotate=88.0)),
    'B-far': ('close', 'exact', dict(nits=480, time=1 / 100, speed=6, m=2.4, mid=1.1, side=1.6, tiltx=-2.5, tilty=-4.0, rotate=-4.0)),
    'C': ('other', 'tablet', dict(shake=3.0, blur=1.05, blur_corner=2.3)),
    'C-shaken': ('other', 'tablet', dict(shake=28.0, open=1 / 45, blur=1.05, blur_corner=2.3)),
    'D': ('other', 'laptop', dict(shake=3.0, blur=1.05, blur_corner=2.2, blend='linear')),
}
# name -> (scene, what is put in front, what is really wrong).  lamp: (across, down, how wide, times white).  finger: (across, down, how wide).  grain: (across, down, how wide, times white).
# light: the exposure, times what the scene has.  small: an app made it so many pixels wide and saved it again.
PHOTOS = {
    'try-none': ('A', {}, 'nothing'),
    'try-lamp-weak': ('A', dict(lamp=(260, 130, 45, .35)), 'a dim lamp mirrored in the screen, up and right of the middle'),
    'try-lamp-strong': ('A', dict(lamp=(90, 120, 40, 1.8)), 'a bright lamp mirrored in the screen, up and left of the middle'),
    'try-finger-corner': ('A', dict(finger=(5, 370, 45)), 'a finger over the bottom left corner'),
    'try-finger-side': ('A', dict(finger=(375, 200, 28)), 'a finger over the middle of the right side'),
    'try-small': ('A', dict(small=1536), 'an app made the photo 1536 pixels wide'),
    'try-grease': ('A-grease', {}, 'one greasy patch on the screen, down and left of the middle'),
    'try-bright-wild': ('A-wild', dict(light=4.5), 'two: blown out, and shaken so much (about 50 camera pixels) that little is left'),
    'try-bright-shaken': ('A-shaken', dict(light=4.5), 'two: blown out, and shaken'),
    'try-bytes': ('A-bytes', {}, 'a p100 code with other bytes than the page\'s'),
    'none-mac': ('B', {}, 'nothing'),
    'none-other': ('C', {}, 'nothing'),
    'lamp-low-right': ('B', dict(lamp=(300, 290, 35, .9)), 'a lamp mirrored in the screen, down and right of the middle'),
    'lamp-tube': ('C', dict(lamp=(120, 60, 30, 1.2), tube=3.0), 'a long lamp mirrored in the screen, across the upper left'),
    'finger-top': ('B', dict(finger=(150, -5, 35)), 'a finger over the top edge, left of its middle'),
    'finger-corner-other': ('C', dict(finger=(380, 380, 60)), 'a finger over the bottom right corner'),
    'finger-inside': ('B', dict(finger=(200, 200, 30)), 'something dark on the middle of the code, touching no edge'),
    'grease-two': ('B-grease', {}, 'two greasy patches on the screen: up and right of the middle, and down and left of it'),
    'small-other': ('C', dict(small=1280), 'an app made the photo 1280 pixels wide'),
    'far': ('B-far', {}, 'too far: the whole photo is there, and the code fills 30% of its short side'),
    'dark': ('B-dark', {}, 'too dark: noise about .066 where the screen is white'),
    'bright-shaken': ('C-shaken', dict(light=3.0), 'two: blown out, and shaken'),
    'bytes-sideways': ('B-bytes', {}, 'a p100 code with other bytes than the page\'s, turned a quarter'),
    'usual-lamp': ('D', dict(lamp=(330, 60, 40, .8)), 'a Mac at its usual setting, and a lamp mirrored in the top right corner'),
    'grain-patch': ('B', dict(grain=(90, 250, 45, .35)), 'strong grain in one patch, down and left of the middle, and nowhere else: nothing the tool has a name for'),
    'no-code': ('none', {}, 'no code: a wall of small coloured tiles, not one of the page\'s codes'),
}


def thing(kind, place, m, corner, turn, H, W, tube=1.0):
    """-> how much of the lamp's light, or of the finger, is at each camera pixel (0 to 1)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    x, y = (xx - corner[0]) / m, (yy - corner[1]) / m
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    a, b = x * c + y * s - place[0], -x * s + y * c - place[1]
    r = np.hypot(a / tube, b) / place[2]
    return np.clip(1.5 - r, 0, 1) ** 2 if kind == 'lamp' else np.clip((1.06 - r) / .12, 0, 1)                   # soft edges


def grease(code, spots):
    lin = (code.astype(np.float32) / 255) ** 2.2
    n = len(lin)
    yy, xx = np.mgrid[0:n, 0:n] * 375.0 / n
    soft = np.stack([ndi.gaussian_filter(lin[:, :, c], 12 * n / 375, mode='nearest') for c in range(3)], -1)
    rough = ndi.gaussian_filter(np.random.default_rng(int.from_bytes(os.urandom(4), 'big')).normal(size=(n, n)), 6)
    for x, y, wide, much in spots:
        w = much * np.clip(1.6 - np.hypot(xx - x, yy - y) / wide * 1.2 + .25 * rough / rough.std(), 0, 1)[..., None]
        lin = lin * (1 - w) + w * soft
    return np.round(np.clip(lin, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


def scene(folder, name):
    """The slow part, kept in the folder: what the sensor got before anything is put in front."""
    kept = os.path.join(folder, f'scene-{name}.npy')
    which, screen, more = SCENES[name]
    more = dict(more)
    code = first.page_picture(more.pop('rung', 'p100'))
    spots = more.pop('grease', None)
    if spots:
        code = grease(code, spots)
    seed = int.from_bytes(os.urandom(4), 'big')
    if which == 'close':
        sys.path.insert(0, os.path.join(STILL, 'nearer'))
        import close
        s, a = close.settings(screen, 'wide', [f'{k}={v}' for k, v in more.items()])
        s['sub'], a['raw'] = int(s['sub']), False
        m = a['m']
        rot = np.radians(a['rotate'])
        corner = (2016 + (a['shiftx'] - 187.5 * np.cos(rot) + 187.5 * np.sin(rot)) * m, 1512 + (a['shifty'] - 187.5 * np.sin(rot) - 187.5 * np.cos(rot)) * m)
        info = dict(m=m, corner=corner, turn=a['rotate'], s=s, a=a)
        if not os.path.exists(kept):
            dn, cfa, lens, _ = close.camera(close.page(code, screen), s, a, np.random.default_rng(seed), np.random.default_rng(seed + 1))
            np.save(kept, dn); np.save(kept[:-4] + '.lens.npy', lens.astype(np.float16))
    else:
        sys.path.insert(0, os.path.join(STILL, 'other-camera'))
        import camera
        rng = np.random.default_rng(seed)
        s = dict(camera.draw(rng, 'middle'), **more, screen=screen)
        c = camera.Seat(s).corners(camera.half_mm(s))
        m = float(np.linalg.norm(c - np.roll(c, 1, 0), axis=1).mean() / 375)
        info = dict(m=m, corner=tuple(c[0]), turn=float(np.degrees(np.arctan2(*(c[1] - c[0])[::-1]))), s=s)
        if not os.path.exists(kept):
            light, shade, _ = camera.seen(code, s)
            np.save(kept, light.astype(np.float16)); np.save(kept[:-4] + '.lens.npy', shade.astype(np.float32))
    return which, np.load(kept, mmap_mode='r'), np.load(kept[:-4] + '.lens.npy', mmap_mode='r').astype(np.float32), info


def no_code():
    rng = np.random.default_rng(int.from_bytes(os.urandom(4), 'big'))
    x = np.repeat(np.repeat(rng.integers(30, 255, (76, 101, 3)), 40, 0), 40, 1)[:3024, :4032].astype(np.float32)
    x = np.stack([ndi.gaussian_filter(x[:, :, c], 2) for c in range(3)], -1)
    return np.clip(x + rng.normal(0, 3, x.shape), 0, 255).astype(np.uint8)


def make(folder, name):
    import pillow_heif
    pillow_heif.register_heif_opener()
    on, more, wrong = PHOTOS[name]
    out = os.path.join(folder, name + ('.jpg' if 'small' in more else '.heic'))
    if on == 'none':
        Image.fromarray(no_code()).save(out, quality=60)
        return print(name, 'made (simulated):', wrong, flush=True)
    which, got, lens, k = scene(folder, on)
    H, W = got.shape[:2]
    put = {w: thing(w, more[w], k['m'], k['corner'], k['turn'], H, W, more.get('tube', 1.0)) for w in ('lamp', 'finger', 'grain') if w in more}
    first_out = out + '.first.heic' if 'small' in more else out
    if which == 'close':
        import close
        P = close.pretend
        cfa = np.add.outer(np.arange(H) % 2, np.arange(W) % 2).astype(np.int8)
        x = got.astype(np.float32) - P.BLACK
        white = np.array([np.percentile(x[cfa == p], 99.5) for p in range(3)], np.float32)[cfa]
        if 'lamp' in put:
            x += more['lamp'][3] * white * put['lamp']
        if 'finger' in put:
            x = x * (1 - put['finger']) + np.array([.10, .06, .045], np.float32)[cfa] * white * put['finger']
        if 'grain' in put:
            x += more['grain'][3] * white * put['grain'] * np.random.default_rng(int.from_bytes(os.urandom(4), 'big')).standard_normal(x.shape, dtype=np.float32)
        x *= more.get('light', 1.0)
        dn = np.clip(x + P.BLACK, 0, P.WHITE)
        dn = P.BLACK + np.clip((dn - P.BLACK) / lens, None, P.WHITE - P.BLACK)                         # as in close.py's shoot
        a = k['a']
        args = type('A', (), dict(white=a['white'], sharpen=a['sharpen'], contrast=a['contrast'], quality=int(a['quality']), sensor=(W, H)))
        close.make.writer({})(first_out, dn, cfa, args)
        full = float((x > P.WHITE - P.BLACK).mean())
    else:
        import camera
        light, s = got.astype(np.float32), dict(k['s'])
        if 'lamp' in put:
            light += (more['lamp'][3] * put['lamp'] * lens)[..., None]
        if 'finger' in put:
            light = light * (1 - put['finger'])[..., None] + (put['finger'] * lens)[..., None] * np.array([.12, .07, .05], np.float32)
        s['peak'] *= more.get('light', 1.0)
        rng = np.random.default_rng(int.from_bytes(os.urandom(4), 'big'))
        raw, cfa, white, full = camera.sense(light, s, rng)
        camera.save(camera.develop(raw, cfa, lens, white, s, rng), first_out, s['quality'])
    if 'small' in more:
        img = Image.open(first_out).convert('RGB')
        img.resize((more['small'], more['small'] * H // W), Image.LANCZOS).save(out, 'JPEG', quality=75, subsampling=2)
        os.remove(first_out)
    print(name, f"made (simulated): {wrong}.  {k['m']:.2f} camera pixels to a cell, {100 * full:.2f}% of the sensor full", flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'list':
        for n, p in PHOTOS.items():
            print(f'{n:20s} {p[0]:9s} {p[2]}')
        sys.exit()
    for n in sys.argv[2:]:
        make(sys.argv[1], n)
