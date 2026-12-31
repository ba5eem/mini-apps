#!/usr/bin/env python3
"""Pretend pairs: pictures of the sets, "photographed" with the project's second pretend camera, whose settings are known.  SIMULATED.  To see whether the measuring gives back what was put in, and to hold
real photos against pretend ones of the same pictures.

    python3 pretend.py SHOWN.jpg OUT-FOLDER NAME LENS [name=value ...]        writes NAME_photo.jpg and NAME_shown.jpg

LENS   main15   ../zoom/check/near.py at 1x, 2.03 camera pixels to a screen pixel, as in ../realcolour/cameras.py (window 720 x 960 screen pixels, more with big=1)
       close    its 0.5x lens, set as far from a monitor as the DCID photos are (1.05 camera pixels to a screen pixel), the screen in the middle of the photo
Other words change the camera (colour=, blur=, blur_corner=, sharp=, quiet= ...).  flow=0.3: the shown picture is pulled about by smooth ripples of that size (pixels, root mean square), as a dense flow
would, and drawn once more by straight lines.
Everything else is ../realcolour/cameras.py: every second pixel of the shown file is a screen pixel; the photo is saved as HEIC 60, then as JPEG 95 with colour at half size; so is the shown picture.
"""
import importlib.util, os, sys, tempfile
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))


def theirs(name, *path):
    p = os.path.join(HERE, '..', *path)
    sys.path.insert(0, os.path.dirname(p))
    s = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def main():
    import pillow_heif
    pillow_heif.register_heif_opener()
    path, out, name, lens, *words = sys.argv[1:]
    more = {k: float(v) for k, v in (w.split('=') for w in words)}
    flow, big, seed = more.pop('flow', 0.), more.pop('big', 0.), 1 + sum(map(ord, name))
    C = theirs('cameras', 'realcolour', 'cameras.py')
    N = C.module('near', 'zoom', 'check', 'near.py')
    if lens == 'close':
        C.HIGH, C.WIDE, M = 1040, 1440, 1.05
    else:
        M = C.M
        if big:
            C.HIGH, C.WIDE = 1040, 1440
    cells = C.screen(path)
    H, W = cells.shape[:2]
    m = N.load(lens)
    rng = np.random.default_rng(seed)
    s = N.draw(rng, 'tablet', lens, 'near-' + lens)
    room = 1.0 if lens == 'main15' else 1.55
    high, wide = [int(q * M * room - 12) // 24 * 24 if room == 1 else int(np.ceil(q * M * room / 504)) * 504 for q in (H, W)]      # near.py wants whole tiles of 126 where it draws the page beyond the screen
    s.update(tip=0.0, turn=0.0, off_x=0.0, off_y=0.0, nits=200.0, focus_off=0.0, shake=0.0, wide=float(wide), high=float(high), mm=s['f'] * C.CELL / M)
    s.update(more)
    light = C.decode(cells / 255)
    light = (light * (1 + np.random.default_rng(s['screen_seed']).normal(0, s['uneven_screen'], light.shape))).astype(np.float32)
    m.panel, m.half_mm = lambda code, s: (light, 1 / C.CELL, (W / 2, H / 2)), lambda s: max(H, W) / 2 * C.CELL
    photo, notes = N.camera.shoot(m, cells, s, rng)
    if room > 1:                                                              # beyond the screen the camera repeats its last pixels: a plain grey there instead
        a, b = [int((n - q * M) / 2) for n, q in ((high, H), (wide, W))]
        mask = np.ones(photo.shape[:2], bool); mask[a:-a, b:-b] = False
        photo = photo.copy(); photo[mask] = 40
    with tempfile.TemporaryDirectory(dir=out) as d:
        m.save(photo, d + '/p.heic', s['quality'])
        Image.open(d + '/p.heic').convert('RGB').save(f'{out}/{name}_photo.jpg', quality=95, subsampling=2)
    if lens == 'close':                                                       # DCID's shown picture has the size of the 1x photo
        big_h, big_w = int(H * 1.9), int(W * 1.9)
        C.M = 1.9
        shown = C.shown(cells, big_h, big_w)
    else:
        shown = C.shown(cells, high, wide)
    if flow:
        r = np.random.default_rng(seed + 1)
        h, w = shown.shape[:2]
        f = [ndi.zoom(ndi.gaussian_filter(r.normal(size=(h // 16 + 2, w // 16 + 2)), 3), 16, order=1)[:h, :w] for _ in 'yx']
        f = [q * flow / np.sqrt((f[0] ** 2 + f[1] ** 2).mean()) for q in f]
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        shown = np.stack([ndi.map_coordinates(shown[..., c], [y + f[0], x + f[1]], order=1, mode='nearest') for c in range(3)], -1)
    Image.fromarray(np.uint8(np.clip(np.round(shown), 0, 255))).save(f'{out}/{name}_shown.jpg', quality=95, subsampling=2)
    print(name, lens, more, photo.shape, 'electrons of white', notes.get('white_electrons'), 'blur', s['blur'], s['blur_corner'], 'colour', s['colour'], 'fringe', round(s['fringe'], 2), flush=True)


if __name__ == '__main__':
    main()
