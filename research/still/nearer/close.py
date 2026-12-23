#!/usr/bin/env python3
"""Pretend photos of a still code taken from very near with an iPhone's close-up (ultra-wide) camera.  SIMULATION ONLY.

    python3 close.py RUNG PHOTO[,PHOTO ...] TRUTH SCREEN CAMERA [name=value ...]      one code of fresh random bytes
    python3 close.py list                                                            the screens and cameras there are

The screen is drawn by ../../chart/pretend.py and ../check2/make.py.  This file has its own camera, because from 4 to 9 cm
these things matter that those leave out:
  blur        grows from the middle to the corners (mid, side: sigma in camera pixels in the middle and 35 degrees out; it goes
              on growing in the same way), and more where the screen lies out of the plane of focus because the phone is tipped
  the screen  gets darker the more slanted it is seen (lcd / oled: as a power of the cosine), each colour a little differently
  the lens    gets darker towards the corners; the phone puts that right in an ordinary photo, and the noise there grows with it
  the bend    raw: what the sensor sees is bent like a barrel.  An ordinary photo has been straightened, but not quite
  the glass   the screen's cells lie `glass` millimetres under its surface, which shifts them the more slanted they are seen
Noise, unevenness of the screen, what a phone does to a photo, and saving are as in those files.
"""
import json, os, re, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', 'check2'), os.path.join(HERE, '..', '..', 'chart')]
import cellcode, make, pretend                          # noqa: E402

# cell in mm; how the page is drawn; how fast the light falls with the angle (red, green, blue); see screens.txt
SCREENS = dict(exact=dict(cell=.2268, sub=2, rescale=1.0, lcd=(5.0, 5.0, 5.3), glass=1.0), usual=dict(cell=.1975, sub=2, rescale=.8707, lcd=(5.0, 5.0, 5.3), glass=1.0),
               tablet=dict(cell=.1924, sub=2, rescale=1.0, lcd=(5.0, 5.0, 5.3), glass=1.0), phone=dict(cell=.1657, sub=3, rescale=1.0, lcd=(2.2, 2.0, 1.7), glass=.8, diamond=1))
# f: focal length in camera pixels.  m: camera pixels to a cell.  open: the lens opening in mm.  blur: edges.txt says what real photos have
WIDE12 = dict(f=1586, m=6.6, open=1.01)                 # 14 Pro, 15 Pro, 16: the whole 12-megapixel photo, code as big as it will go
FAR12 = dict(f=1586, m=4.6, open=1.01)                  # the same from further back: corners at 38 degrees
CROP48 = dict(f=2797, m=7.2, open=1.01, quad=1)         # 16 Pro, 17, 17 Pro, 18 Pro: the middle of the 48-megapixel photo, as the phone's own 1x close-up
MAIN = dict(f=2797, m=3.2, open=3.82)                    # 14 Pro, 15 Pro: the main camera at 20 cm, to compare (give m=2.8 for the usual Mac, 2.7 for a tablet, 2.3 for a phone)
CAMERAS = dict(wide=dict(WIDE12, mid=0.8, side=1.2), wide_careful=dict(WIDE12, mid=1.2, side=2.0), far=dict(FAR12, mid=0.8, side=1.2), far_careful=dict(FAR12, mid=1.2, side=2.0),
               crop=dict(CROP48, mid=0.7, side=1.0), crop_careful=dict(CROP48, mid=1.2, side=1.8),
               main=dict(MAIN, mid=0.8, side=0.8), main_careful=dict(MAIN, mid=1.2, side=1.2))
USUAL = dict(noise=.02, white=.6, uneven=.02, tiltx=3.0, tilty=-2.5, rotate=1.5, shiftx=2.0, shifty=-1.5, fall=2.2, grow=2.0, bend=-.004, barrel=.12, fringe=.0004,
             sharpen=0.6, contrast=.8, quality=60, disc=1.0, clean=0.0, quad=0, wide=4032, high=3024, lcdscale=1.0)


def page(code, screen):
    if screen != 'phone':
        return code
    a = np.full((375 + 60, 390 + 60, 3), 8, np.uint8)   # another phone's screen: 7 page pixels of white beside the code, then black
    a[:, 24:-24] = 8
    a[:, 30:-30] = 255
    a[30:405, 37:412] = code
    return a


def camera(code, s, a, rng, glass_rng):
    """-> raw numbers (rows, columns), which colour each photosite sees, and the lens's own darkening at each."""
    if s.get('diamond'):
        fine, margin, ss = make.diamond(code, 4, 3, a['uneven'], glass_rng)
    else:
        fine, margin, ss = make.real_screen(code, 6, s['sub'], a['uneven'], glass_rng, s['rescale'])
    H, W = code.shape[:2]
    SH, SW, f = int(a['high']), int(a['wide']), a['f']
    dist = f / a['m']                                                       # cells
    rot, tx, ty = np.deg2rad([a['rotate'], a['tiltx'], a['tilty']])
    Rz = np.array([[np.cos(rot), -np.sin(rot), 0], [np.sin(rot), np.cos(rot), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(tx), -np.sin(tx)], [0, np.sin(tx), np.cos(tx)]])
    Ry = np.array([[np.cos(ty), 0, np.sin(ty)], [0, 1, 0], [-np.sin(ty), 0, np.cos(ty)]])
    R = Ry @ Rx @ Rz
    eu, ev, normal = R[:, 0], R[:, 1], R[:, 2]
    P0 = np.array([a['shiftx'], a['shifty'], dist])
    half = np.hypot(SW, SH) / 2
    yy, xx = np.mgrid[0:SH, 0:SW]
    cfa = ((yy // 2 % 2 + xx // 2 % 2) if a['quad'] else (yy % 2 + xx % 2)).astype(np.int8)
    U, V, B = (np.empty((SH, SW), np.float32) for _ in range(3))
    light = np.empty((SH, SW, 3), np.float32)
    lens = np.empty((SH, SW), np.float32)
    t = s['glass'] / s['cell']                                              # glass, in cells
    fall = np.array(s['lcd']) * a['lcdscale']
    bend = a['barrel'] if a['raw'] else a['bend']
    for y0 in range(0, SH, 256):
        sl = slice(y0, min(SH, y0 + 256))
        scale = 1 + a['fringe'] * (cfa[sl].astype(np.float32) - 1)
        x, y = (xx[sl] - (SW - 1) / 2) * scale, (yy[sl] - (SH - 1) / 2) * scale
        r2 = (x * x + y * y) / half ** 2
        k = 1 + bend * r2
        d = np.stack([x * k, y * k, np.full(x.shape, f)], -1)
        out = np.arctan(np.hypot(d[..., 0], d[..., 1]) / f)                 # how far off the lens's axis, radians
        dn = d @ normal
        X = d * ((P0 @ normal) / dn)[..., None] - P0
        cosv = np.clip(dn / np.linalg.norm(d, axis=-1), 1e-3, 1)            # how slanted the screen is seen
        sinv = np.sqrt(1 - cosv ** 2)
        side = d - dn[..., None] * normal                                   # along the screen, away from the lens
        side /= np.linalg.norm(side, axis=-1, keepdims=True) + 1e-9
        X = X + side * (t * (sinv / 1.5) / np.sqrt(1 - (sinv / 1.5) ** 2))[..., None]
        U[sl], V[sl] = X @ eu + W / 2, X @ ev + H / 2
        light[sl] = cosv[..., None] ** fall
        lens[sl] = np.cos(out) ** a['fall']
        z = (X + P0)[..., 2] * s['cell']                                    # mm in front of the lens
        off = a['open'] / 2 * f * np.abs(1 / z - 1 / (dist * s['cell'])) / 2
        g = (out / np.deg2rad(35)) ** a['grow']
        B[sl] = np.sqrt(a['mid'] ** 2 + (a['side'] ** 2 - a['mid'] ** 2) * np.minimum(g, 4) + off ** 2)
    # The screen as seen through each of a ladder of blurs; each photosite takes a mix of the two next to its own.
    lo, hi = float(B.min()), float(B.max())
    steps = np.geomspace(lo, hi * 1.001, max(2, int(np.ceil(np.log(hi / lo) / np.log(1.22))) + 1)) if hi / lo > 1.02 else np.array([lo, lo * 1.05])
    raw = np.zeros((SH, SW), np.float32)
    v2 = B * B
    XT = pretend.XT
    inside = (U > -margin) & (U < W + margin) & (V > -margin) & (V < H + margin)
    for i, b in enumerate(steps):
        w = np.zeros_like(B)
        if i:
            q = (v2 - steps[i - 1] ** 2) / (b * b - steps[i - 1] ** 2)
            w = np.where((q >= 0) & (q < 1), q, w)
        if i + 1 < len(steps):
            q = (steps[i + 1] ** 2 - v2) / (steps[i + 1] ** 2 - b * b)
            w = np.where((q > 0) & (q <= 1), q, w)
        use = w > 0
        if not use.any():
            continue
        lensblur = make.Lens({'disc': a['disc']} if a['disc'] else {'disc': 1e-9}, type('A', (), dict(blur=float(b))))
        sig = np.sqrt(b * b + 1 / 12) * ss / a['m']
        soft = np.stack([lensblur.gaussian_filter(fine[:, :, c], sig, mode='reflect') for c in range(3)], -1)
        for p in range(3):
            me = np.nonzero(use & (cfa == p) & inside)
            at = np.stack([(V[me] + margin) * ss - .5, (U[me] + margin) * ss - .5])
            val = sum(XT[p, c] * light[me][:, c] * ndi.map_coordinates(soft[:, :, c], at, order=1, mode='nearest') for c in range(3))
            raw[me] += w[me] * val * pretend.SENS[p]
        del soft
    for p in range(3):                                                      # beyond what was drawn the screen is plain white
        me = (cfa == p) & ~inside
        raw[me] = (light[me] @ XT[p]) * pretend.HI * pretend.SENS[p] * (0 if s.get('diamond') else 1)
    raw *= lens
    n, unit = a['noise'], pretend.SENS[cfa]
    raw = raw + rng.normal(0, 1, raw.shape).astype(np.float32) * pretend.NOISE_GAIN[cfa] * unit * np.sqrt((.2 * n) ** 2 + (n * n - (.2 * n) ** 2) * np.clip(raw / unit, 0, None))
    raw *= a['white'] / (pretend.HI * pretend.SENS[1])
    return np.clip(np.round(pretend.BLACK + raw * (pretend.WHITE - pretend.BLACK)), 0, pretend.WHITE).astype(np.uint16), cfa, lens, B


def shoot(photo, code, s, a, rng, glass_seed):
    a = dict(a, raw=photo.endswith('.dng'))
    if a['raw']:
        a['quad'] = 0
    dn, cfa, lens, B = camera(code, s, a, rng, np.random.default_rng(glass_seed))
    if a['raw']:
        pretend.write_dng(photo, dn)
    else:
        # the phone makes up for the lens's dark corners before anything else, and brightens the noise there with it
        lit = (dn.astype(np.float32) - pretend.BLACK) / lens
        dn = pretend.BLACK + np.clip(lit, None, (pretend.WHITE - pretend.BLACK))
        args = type('A', (), dict(white=a['white'], sharpen=a['sharpen'], contrast=a['contrast'], quality=int(a['quality']), sensor=(int(a['wide']), int(a['high']))))
        fx = {k: 1.0 for k in ('quad',) if a[k]}
        if a['clean']:
            fx['clean'] = a['clean']
        make.writer(fx)(photo, dn, cfa, args)
    corner = B[[0, 0, -1, -1], [0, -1, 0, -1]].mean()
    return float(B[B.shape[0] // 2, B.shape[1] // 2]), float(corner)


def settings(screen, cam, more=()):
    s, a = dict(SCREENS[screen]), dict(USUAL, **CAMERAS[cam])
    for e in more:
        k, v = e.split('=')
        assert k in a or k in s, k
        (a if k in a else s)[k] = float(v)
    return s, a


def main():
    if sys.argv[1] == 'list':
        print(json.dumps(dict(screens=SCREENS, cameras=CAMERAS, otherwise=USUAL), indent=1)); return
    rung, photos, truth, screen, cam = sys.argv[1], sys.argv[2].split(','), *sys.argv[3:6]
    s, a = settings(screen, cam, sys.argv[6:])
    fresh = lambda: int.from_bytes(os.urandom(4), 'big')
    data = os.urandom(cellcode.layout(rung).nbytes)
    open(truth, 'wb').write(data)
    code, glass = page(cellcode.make(rung, data), screen), fresh()
    for n, photo in enumerate(photos):
        b, seed = dict(a), fresh()
        rng = np.random.default_rng(seed)
        if n:                                                               # the hand has moved since the last one
            for k, by in dict(tiltx=.7, tilty=.7, rotate=.7, shiftx=2, shifty=2).items():
                b[k] += rng.normal(0, by)
            b['m'] *= 1 + rng.normal(0, .01)
        mid, corner = shoot(photo, code, s, b, rng, glass)
        d = b['f'] / b['m'] * s['cell']
        print(f"  {rung} {len(data)} bytes, {screen}, {cam}, seed {seed}: from {d:.0f} mm, m {b['m']:.2f}, code's corner at {np.degrees(np.arctan(187.5 * 2 ** .5 * b['m'] / b['f'])):.0f} degrees, "
              f"blur {mid:.2f} in the middle, {corner:.2f} in the photo's corner, file {os.path.getsize(photo)} bytes  (simulation)", flush=True)


if __name__ == '__main__':
    main()
