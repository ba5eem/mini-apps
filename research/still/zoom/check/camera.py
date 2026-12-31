"""A second pretend 2x camera, written to attack ../README.md.  SIMULATION ONLY: no phone, no screen, no real photo.

It starts from ../../other-camera/camera.py, whose writer had read none of the maker's cameras, as ../../desk/check/camera.py did.  It shares nothing with ../trial.py, ../../nearer/close.py,
../../check2/make.py and ../../../chart/pretend.py.  ../../other-camera/ stays as it is: lines of its text are replaced when it is loaded.  What was changed, each with its reason:

  the sensor     patches of one colour cover 2 x 2 photosites, one photosite to a pixel of the photo (Apple, ../sources.txt part 1).  1.22 um, f/1.78, focal length 5600 pixels, or
                 1.0 um, f/1.6 and 5960 (part 5).  The light is counted in electrons, so a 2x pixel is twice as noisy as a 1x pixel
  filling in     in two steps, as the makers of such sensors say they do it: first the blocks are turned into the ordinary pattern ("on-chip remosaic ... 48 MP Bayer output"), then an ordinary
                 filling in follows (sources.txt here).  Both go along the edge they think they see, and carry the detail of one colour over to the others.  Where they guess wrong they make
                 false colours and pairs of pixels, which ../trial.py cannot
  noise          weaker on brightness and stronger on colour (quiet, quiet_colour), keeping edges, as in ../../other-camera/; and then the colour differences are smoothed once more (colour).
                 Real photos have colour edges two to six times as wide as brightness edges (../chart.txt)
  sharpening     of the brightness, held back at strong edges, as in ../../other-camera/
  saving         HEIC at quality 60 with the colour at half the fineness (../../other-camera/)
  the lens       a blur of its own mix (disc and Gaussian), softer outwards, lopsided, red and blue shifted apart and softer (1.2 and 1.4 times, "all" of ../trial.py), and focused on a bowl and
                 not on a plane: owners of a 15 Pro, 16 Pro and 17 Pro find flat pages soft at the edges (forum posts, low trust)
  the screens    MacBook at its exact and its usual setting, tablet (../../other-camera/'s own panel), 24-inch monitor with the likely flaws of a cheap one (../../desk/check/camera.py), and a
                 phone's screen written for this file: a green dot in every pixel, a red or a blue one in every second

LENSES says how soft.  edges.py measures each with the project's own star and colour-edge measures and edges.txt has the numbers.
"""
import importlib.util, os
import numpy as np
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..', '..')
OTHER = os.path.join(STILL, 'other-camera', 'camera.py')
CORNER = .45                                     # tangent of the angle where blur_corner holds: the corner of a 2x photo, 24 degrees.  The code's corners are at .19 to .28
CELL = dict(exact=.2268, usual=.1975, tablet=.1924, phone=.1657, desk24=.27445)      # mm, exact, usual and phone as in ../../explain/explain.py, tablet 264 pixels an inch, desk24 as in ../../desk/check/
PHONES = dict(pro2=dict(f=5600, fnumber=1.78, photosite=1.22, near=200), plain2=dict(f=5960, fnumber=1.6, photosite=1.0, near=200))
# blur: sigma of the lens in the middle, in pixels of the 2x photo.  colour: the smoothing of the colour differences.  Set by edges.py, before any whole read
LENSES = dict(likely=dict(blur=.9, blur_corner=1.35, colour=2.2, quiet=.6, quiet_colour=1.0, sharp=.5, bowl=.3),
              harsh=dict(blur=1.85, blur_corner=2.8, colour=2.2, quiet=1.0, quiet_colour=1.3, sharp=.6, bowl=1.0))


def module(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STILL, *path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def blocks(H, W):
    y, x = np.mgrid[0:H, 0:W]
    return (y // 2 % 2 + x // 2 % 2).astype(np.int8)


def along(q):
    """Green in the red and blue places, worked out along the rows, and how much there is to change along them."""
    W = q.shape[1]
    x = np.arange(W)
    at = lambda k: np.take(q, np.clip(x // 2 * 2 + k, 0, W - 1), axis=1)
    l, r, a, b = at(-1), at(2), at(0), at(1)                               # the green on both sides of a pair, and the pair itself
    slope = (r - l) / 3
    more = ((b - a) - slope) / 2                                           # the step inside the pair is carried over to green
    return np.where(x % 2, l + 2 * slope + more, l + slope - more), np.abs(b - a) + np.abs(r - l) * .5


def remosaic(q, cfa, hard=4):
    """Blocks of 2 x 2 -> the ordinary pattern.  q: the photosites, white balanced.  Green first, across or down, whichever changes less.  Red and blue then follow as differences from
    green.  Photosites that already have the right colour are kept as they are."""
    H, W = q.shape
    gh, ch = along(q)
    gv, cv = [a.T for a in along(q.T)]
    ch, cv = nd.uniform_filter(ch, 5), nd.uniform_filter(cv, 5)
    w = (cv + 1e-4) ** hard / ((ch + 1e-4) ** hard + (cv + 1e-4) ** hard)
    green = np.where(cfa == 1, q, w * gh + (1 - w) * gv).astype(np.float32)
    t = np.array([1, 2, 3, 4, 3, 2, 1], np.float32)                        # red and blue blocks repeat every 4 photosites
    s = lambda a: nd.correlate1d(nd.correlate1d(a, t, axis=0, mode='mirror'), t, axis=1, mode='mirror')
    full = [None, green, None]
    for c in (0, 2):
        me = (cfa == c).astype(np.float32)
        full[c] = green + s((q - green) * me) / s(me)
    y, x = np.mgrid[0:H, 0:W]
    bayer = (y % 2 + x % 2).astype(np.int8)
    return np.where(cfa == bayer, q, np.choose(bayer, full)).astype(np.float32), bayer


def plain(q, cfa):
    """Each colour spread by itself, as ../../check2/make.py does it for blocks: no edge is looked for, no false colour is made and no detail is carried over.  Only with plain=1."""
    out = []
    for c, n in enumerate((4, 3, 4)):
        t = np.concatenate([np.arange(1, n + 1), np.arange(n - 1, 0, -1)]).astype(np.float32)
        me = (cfa == c).astype(np.float32)
        s = lambda a: nd.correlate1d(nd.correlate1d(a, t, axis=0, mode='mirror'), t, axis=1, mode='mirror')
        out.append(s(q * me) / s(me))
    return np.stack(out, -1).astype(np.float32)


def smooth(rgb, sigma):
    """The colour differences smoothed, the brightness left alone."""
    if not sigma:
        return rgb
    y = rgb @ np.array([.25, .6, .15], np.float32)
    out = np.empty_like(rgb)
    for c in range(3):
        out[..., c] = y + nd.gaussian_filter(rgb[..., c] - y, sigma)
    return np.maximum(out, 0)


_even = {}


def dots(real, s, p, px, py, foot):
    """A phone's screen (OLED): how brightly the place px, py shines in colour p.  Green: a round dot in every pixel.  Red and blue: a square on its tip in every second pixel."""
    def lit(px, py):
        ix, iy = np.floor(px), np.floor(py)
        ux, uy = px - ix, py - iy
        if p == 1:
            return np.clip((.22 - np.hypot(ux - .25, uy - .25)) / foot + .5, 0, 1)
        return np.clip((.25 - np.abs(ux - .75) - np.abs(uy - .75)) / foot + .5, 0, 1) * ((ix + iy) % 2 == (0 if p == 0 else 1))
    key = (p, round(foot, 3))
    if key not in _even:
        g = (np.arange(400) + .5) / 100                                      # 4 x 4 pixels
        _even[key] = float(lit(g[None], g[:, None]).mean())
    ix = np.clip(np.floor(px), 0, real.shape[1] - 1).astype(np.int32)
    iy = np.clip(np.floor(py), 0, real.shape[0] - 1).astype(np.int32)
    return (lit(px, py) / _even[key]).astype(np.float32), real[iy, ix, p]


def panel(m, code, s):
    """-> light of each colour of each real pixel, real pixels a mm, the code's middle."""
    kind = s['screen']
    if kind == 'desk24':
        return DESK.screen(m, code, s)
    rng = np.random.default_rng(s['screen_seed'])
    if kind == 'phone':                                                     # 390 page pixels wide, the code in the middle, white above and below, black beside
        pad = 24
        num = np.round(255 * np.clip(m.to_number(m.to_light(code / 255.0) @ m.TO_P3.T), 0, 1))
        big = np.full((375 + 2 * pad,) * 2 + (3,), 255.0)
        big[:, :pad - 7] = big[:, pad + 375 + 8:] = 0
        big[pad:-pad, pad:-pad] = num
        light = m.to_light(np.repeat(np.repeat(big, 3, 0), 3, 1) / 255)
        k = np.array([[0, .125, 0], [.125, .5, .125], [0, .125, 0]])
        for c in (0, 2):                                                    # there are half as many red and blue dots as pixels: each stands for its neighbours too
            light[..., c] = nd.convolve(light[..., c], k, mode='nearest')
        out, ppmm, mid = light, 3 / CELL['phone'], ((pad + 187.5) * 3,) * 2
    else:
        out, ppmm, mid = m.panel0(code, dict(s, screen='laptop' if kind == 'usual' else 'tablet'))
        if kind == 'exact':
            ppmm = 224 / 25.4
    return (out * (1 + rng.normal(0, s['uneven_screen'], out.shape))).astype(np.float32), ppmm, mid


DESK = None


def load():
    global DESK
    DESK = module('desk_check_camera', 'desk', 'check', 'camera.py')
    text = open(OTHER).read()
    for old, new in (
        # as ../../desk/check/camera.py changes it
        ("    rc = min(r, 1.25)\n", "    rc = min(r / CORNER, 1.25)\n"),
        ("abs(1 / z - 1 / (s['mm'] + s['focus_off']))", "abs(1 / z - 1 / (s['mm'] + s['focus_off'] - s['bowl'] * s['mm'] * r * r / 2))"),
        ("    otf = (1 - s['halo']) * otf", "    if s['matt_share']:\n        otf = otf * (1 - s['matt_share'] + s['matt_share'] * np.exp(-2 * np.pi ** 2 * s['matt_px'] ** 2 * (fx * fx + fy * fy)))\n    otf = (1 - s['halo']) * otf"),
        ("(1 / (1 + (ang / s['half_angle']) ** 2.7))[..., None]\n", "(1 / (1 + (ang / s['half_angle']) ** 2.7))[..., None] * PAPER\n"),
        # mine
        ("    sig *= (1.03, 1.0, 1.08)[p]\n", "    sig *= (s['red'], 1.0, s['blue'])[p]\n"),
        ("    cfa = np.zeros((H, W), np.int8); cfa[0::2, 1::2] = 1; cfa[1::2, 0::2] = 1; cfa[1::2, 1::2] = 2\n", "    cfa = blocks(H, W)\n"),
        ("    rgb = demosaic(m.astype(np.float32), cfa)\n", "    rgb = plain(m.astype(np.float32), cfa) if s['plain'] else demosaic(*remosaic(m.astype(np.float32), cfa))\n"),
        ("        rgb = quieten(rgb, noise, s)\n", "        rgb = quieten(rgb, noise, s)\n    rgb = smooth(rgb, 0 if s['coded'] else s['colour'])\n"),
        ("    # sharpening of the brightness, held back where it would leave a halo\n", "    v = smooth(v, s['colour'] if s['coded'] else 0)\n"),
        ("                v = real[:, :, p].ravel()[flat]\n", "                v = real[:, :, p].ravel()[flat]\n                if s['screen'] == 'phone':\n                    lit, v = dots(real, s, p, px, py, foot)\n"),
        ("            if x0 + TILE < lo[0] or", "            if s['screen'] != 'phone' and (x0 + TILE < lo[0] or"),
        ("y0 > hi[1]:\n", "y0 > hi[1]):\n"),
    ):
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader('other_camera', loader=None))
    m.__dict__.update(CORNER=CORNER, PAPER=np.ones(3, np.float32), blocks=blocks, remosaic=remosaic, plain=plain, smooth=smooth, dots=dots)
    exec(compile(text, 'other-camera/camera.py, changed', 'exec'), m.__dict__)
    m.panel0 = m.panel
    m.panel, m.half_mm = lambda code, s: panel(m, code, s), lambda s: 187.5 * CELL[s['screen']]
    return m


def common():
    """What does not change from photo to photo and is not the lens's."""
    return dict(quarter=0, disc=.6, stretch=.12, coma=.4, halo=.04, red=1.2, blue=1.4, readout=.012, half_angle=33.0, gamma_side=.03, gap_x=.3, gap_y=.12, read=1.8, uneven=.006,
                shading_left=.05, white_off=.03, colour_left=.05, lift=.2, curve=.12, sharp_radius=1.0, quality=60, uneven_screen=.02, matt_share=0.0, matt=.16, room=0.0, matt_px=0.0,
                coded=0.0,                                               # 1: the colour differences are smoothed at the very end, in the numbers of the file, and not in the light
                plain=0.0)                                               # 1: filled in plainly, as the maker's camera does it


def draw(rng, screen, phone, lens):
    """The settings of one photo.  Held by hand and with the flaws of the count, as ../trial.py has them ("all", and "cheap" for the monitor); the lens as LENSES says."""
    u, p = rng.uniform, PHONES[phone]
    way, tip = u(0, 360), 10 * np.sqrt(u(0, 1))
    cell = CELL[screen] * p['f'] / p['near']
    s = dict(common(), lens=lens, screen=screen, phone=phone, f=float(p['f']), wide=4032.0, high=3024.0, fnumber=p['fnumber'], photosite=p['photosite'],
             nits=200 * u(.75, 1.25), open=1 / 120, mm=p['near'] * u(1, 1.1), tip=tip, tip_way=way, turn=u(-5, 5), off_x=u(-30, 30) * cell, off_y=u(-30, 30) * cell,
             glare=u(.01, .03), focus_off=u(-5, 5), fringe=u(1, 3), bend=u(.2, 1.0), shake=u(2, 8), shake_way=u(0, 360), panel_x=u(0, 1), panel_y=u(0, 1),
             blend=str(rng.choice(['area', 'linear', 'cubic'])), peak=u(.80, .92), screen_seed=int(rng.integers(2 ** 31)), **LENSES[lens])
    if screen == 'desk24':                                                  # the likely flaws of a cheap monitor, as "hard" of ../../desk/check/camera.py has them
        s.update(sparkle=u(.025, .045), matt_share=u(.15, .3), polarity=u(.01, .02), frc=1.0, gamma=u(2.0, 2.5), srgb=0.0, wide_colours=0.0, evening=0.0, crush=0.0, slope=u(.03, .1),
                 dark=u(.001, .004), room=u(.01, .04), panel_x=0.0, panel_y=0.0)
    return s


def inside(m, s, more=10):
    m.W, m.H, m.FOCAL = int(s['wide']), int(s['high']), s['f']
    c = m.Seat(s).corners(m.half_mm(s) * (1 + more / 187.5))
    return c.min() > 0 and c[:, 0].max() < m.W and c[:, 1].max() < m.H


def shoot(m, code, s, rng):
    m.W, m.H, m.FOCAL = int(s['wide']), int(s['high']), s['f']
    m.PAPER = np.ones(3, np.float32)
    s['matt_px'] = s['matt'] * CELL[s['screen']] * s['f'] / s['mm']
    plain = m.seen

    def seen(code, s):
        light, shade, seat = plain(code, s)
        if s['room']:
            yy, xx = np.mgrid[0:m.H, 0:m.W].astype(np.float32)
            light += (s['room'] * shade * (1 + (xx / m.W - .5) + .5 * (yy / m.H - .5)))[..., None]
        return light, shade, seat
    m.seen = seen
    try:
        return m.shoot(code, s, rng)
    finally:
        m.seen = plain
