"""The other pretend camera (../../other-camera/camera.py, written by somebody who had not read the maker's) put in front of a desk monitor or a TV.  SIMULATION ONLY.

It shares nothing with ../trial.py, ../flaws.py, ../../nearer/close.py and ../../../chart/pretend.py: another screen, lens, sensor, noise, way of filling in the colours, tone curve and
sharpening.  What was changed in it for the 1x camera, by replacing lines of its text when it is loaded (../../other-camera/ stays as it is):
  - the focal length, the opening and the photosite of three 1x cameras, and photos of 12 or 24 megapixels
  - "corner" of the blur is now 24 degrees off the axis (tan .45) and not 45, because that is as far out as the code reaches
  - the lens may focus on a bowl and not on a plane (bowl), and the phone may have focused on another distance (focus_off)
  - the monitor: one real pixel a cell (or 2 x 2), in sRGB or in wider colours, with flaws of kinds that ../flaws.py does not have (see screen())
"""
import importlib.util, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
OTHER = os.path.join(HERE, '..', '..', 'other-camera', 'camera.py')

# width of a page pixel in mm, real pixels to it each way.  Worked out here from the diagonal: 23.8 in x 25.4 x 16 / sqrt(337) / 1920, and so on
SCREENS = dict(desk24=(.27445, 1), desk27=(.31134, 1), desk24x4=(.27445, 2), tv43x4=(.49585, 2), tv43=(.49585, 1))
# focal length in photo pixels: the true one in mm over the photosite (6.86 / .00244, 5.1 / .0017, 5.96 / .002)
PHONES = dict(pro20=dict(f=2811, fnumber=1.78, photosite=2.44, near=200), plain15=dict(f=3000, fnumber=1.6, photosite=1.7, near=150), big15=dict(f=2980, fnumber=1.6, photosite=2.0, near=150))
CORNER = .45


def load():
    text = open(OTHER).read()
    for old, new in (
        ("    rc = min(r, 1.25)\n", "    rc = min(r / CORNER, 1.25)\n"),
        ("abs(1 / z - 1 / (s['mm'] + s['focus_off']))", "abs(1 / z - 1 / (s['mm'] + s['focus_off'] - s['bowl'] * s['mm'] * r * r / 2))"),
        ("    otf = (1 - s['halo']) * otf", "    if s['matt_share']:\n        otf = otf * (1 - s['matt_share'] + s['matt_share'] * np.exp(-2 * np.pi ** 2 * s['matt_px'] ** 2 * (fx * fx + fy * fy)))\n    otf = (1 - s['halo']) * otf"),
        ("(1 / (1 + (ang / s['half_angle']) ** 2.7))[..., None]\n", "(1 / (1 + (ang / s['half_angle']) ** 2.7))[..., None] * PAPER\n"),
    ):
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    spec = importlib.util.spec_from_loader('other_camera', loader=None)
    m = importlib.util.module_from_spec(spec)
    m.CORNER, m.PAPER = CORNER, np.ones(3, np.float32)
    exec(compile(text, 'other-camera/camera.py, changed', 'exec'), m.__dict__)
    m.panel, m.half_mm = lambda code, s: screen(m, code, s), lambda s: 187.5 * SCREENS[s['screen']][0]
    return m


def draw(rng, screen, phone, kind):
    """The settings of one photo.  kind: 'fair' (as I would expect a careful person's photo to be), 'hard' (the bad end of what is likely), 'middle' (always the same)."""
    u = rng.uniform if kind != 'middle' else lambda a, b: 35.0 if (a, b) == (0, 360) else (a + b) / 2
    hard, p = kind == 'hard', PHONES[phone]
    s = dict(kind=kind, screen=screen, phone=phone, f=float(p['f']), wide=4032.0, high=3024.0, fnumber=p['fnumber'], photosite=p['photosite'],
             nits=u(120, 200) if hard else u(160, 260), open=u(1 / 120, 1 / 50) if hard else u(1 / 120, 1 / 80), mm=p['near'] * u(1.0, 1.1),
             tip=u(3, 11) if hard else u(0, 7), tip_way=u(0, 360), turn=u(-5, 5), quarter=0, off_x=u(-120, 120), off_y=u(-90, 90),
             # E38, measured: 0.7 to 1.3 in the middle of good photos of screens, 1.0 to 1.6 in their corners, one photo in six softer than 1.5
             blur=u(1.1, 1.35) if hard else u(.8, 1.15), blur_corner=u(1.4, 1.8) if hard else u(1.0, 1.5), disc=u(.4, .8), stretch=u(.05, .2), coma=u(.2, .6), halo=u(.02, .06),
             glare=u(.01, .03) if hard else u(.005, .02), focus_off=u(-5, 5) if hard else u(-2, 2), bowl=u(.1, .4) if hard else u(0, .2), fringe=u(.5, 1.5), bend=u(.2, 1.0),
             shake=u(3, 8) if hard else u(2, 6), shake_way=u(0, 360), readout=.012,
             half_angle=u(27, 33) if hard else u(33, 40), gamma_side=u(.1, .35) if hard else u(0, .06), gap_x=u(.25, .4), gap_y=u(.1, .2), panel_x=0.0, panel_y=0.0,
             peak=u(.80, .92), read=1.8, uneven=.006, shading_left=u(0, .1), white_off=.03, colour_left=u(0, .1),
             quiet=u(.7, 1.2) if hard else u(.4, .8), quiet_colour=u(.9, 1.3) if hard else .8, lift=u(.1, .3) if hard else u(.05, .15), curve=u(.1, .2) if hard else u(.06, .12),
             sharp=u(.5, 1.0) if hard else u(.3, .7), sharp_radius=1.0, quality=60,
             # the screen, see screen()
             sparkle=u(.025, .045) if hard else u(.015, .03), matt_share=u(.15, .3) if hard else u(.05, .15), matt=u(.12, .2), polarity=u(.01, .02) if hard else u(0, .01),
             frc=1.0 if hard else .5, gamma=2.2 if not hard else u(2.0, 2.5), srgb=0.0 if hard else 1.0, wide_colours=0.0, evening=0.0, crush=0.0, slope=u(.03, .1), dark=u(.001, .004),
             room=u(.01, .04) if hard else u(.005, .02), hz=0.0, lit=.5, soft_edge=.1, paired=0.0)
    s['blur_corner'] = max(s['blur_corner'], s['blur'])
    return s


def screen(m, code, s):
    """-> the light of each stripe of each real pixel, real pixels to a mm, the code's middle.
      wide_colours=1  a Mac with a wide-colour monitor: the page's colours are changed into the monitor's own and rounded to 8 bits before they are sent, so a red cell lights the green stripe a little
      evening=.5      the "night light" of Windows and macOS: at 1 blue has .4 and green .75 of its light, worked out on the 8-bit numbers and rounded
      crush=8         contrast set too high on the monitor: every number above 255 - 8 shows as white
      gamma, srgb=0   a plain power curve in place of the page's own
      sparkle         the matt surface: every colour of every real pixel by chance, other in each photo
      polarity=.02    LCDs turn the voltage round from picture to picture and from column to column.  A short photo catches one picture: every second stripe is a little brighter
      frc=1           a panel of 64 steps that flips: which pixels round up is drawn by a rule of its own (a diagonal pattern, one for each colour), not the 4 x 4 one of ../flaws.py
      slope=.05       the light behind the panel falls off by so much from one side of the code to the other
    """
    rng = np.random.default_rng(s['screen_seed'])
    mm, sub = SCREENS[s['screen']]
    pad = 60
    n = np.full((375 + 2 * pad,) * 2 + (3,), 255.0)
    n[pad:-pad, pad:-pad] = code

    def steps(n):
        if s['wide_colours']:
            n = np.round(255 * np.clip(m.to_number(m.to_light(n / 255) @ m.TO_P3.T), 0, 1))
        if s['evening']:
            keep = 1 - s['evening'] * np.array([0, .25, .6])
            n = np.round(255 * m.to_number(m.to_light(n / 255) * keep))
        if s['crush']:
            n = np.minimum(255, n * 255 / (255 - s['crush']))
        return n
    n = steps(n)
    n = np.repeat(np.repeat(n, sub, 0), sub, 1)
    y, x = np.indices(n.shape[:2])
    if s['frc']:
        for c in range(3):
            t = ((x + 2 * y + c + rng.integers(4)) % 4 + .5) / 4
            up = np.minimum(4 * np.floor(n[:, :, c] / 4 + t), 252 + 3 * (n[:, :, c] > 252))
            n[:, :, c] += s['frc'] * (up - n[:, :, c])
    n = np.clip(n / 255, 0, 1)
    light = m.to_light(n) if s['srgb'] else n ** s['gamma']
    light = s['dark'] + (1 - s['dark']) * light
    m.PAPER = np.float32(light[:5, :5].mean((0, 1)))
    stripe = 3 * x[..., None] + np.arange(3)
    light = light * (1 + s['polarity'] * np.where((stripe + y[..., None]) % 2, 1, -1))
    light = light * (1 + rng.normal(0, s['sparkle'], light.shape))
    way = rng.uniform(0, 2 * np.pi)
    light = light * (1 + s['slope'] * ((x - x.mean()) * np.cos(way) + (y - y.mean()) * np.sin(way))[..., None] / (375 * sub))
    return light.astype(np.float32), sub / mm, ((pad + 187.5) * sub,) * 2


def shoot(m, code, s, rng):
    m.W, m.H, m.FOCAL = int(s['wide']), int(s['high']), s['f']
    s['matt_px'] = s['matt'] * SCREENS[s['screen']][0] * s['f'] / s['mm']
    plain = m.seen

    def seen(code, s):
        light, shade, seat = plain(code, s)
        H, W = shade.shape
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        light += (s['room'] * shade * (1 + (xx / W - .5) + .5 * (yy / H - .5)))[..., None]            # the room, seen in the matt surface: more on one side
        if s['hz']:                                                           # the light goes on and off, with a slow edge; each row of the photo is open at its own time
            t = np.arange(4000) / 4000
            wave = np.clip((s['lit'] / 2 - np.abs(t - .5)) / s['soft_edge'] + .5, 0, 1)
            total = np.concatenate([[0], np.cumsum(wave / wave.mean()) / 4000])
            on = lambda x: np.floor(x) + np.interp(x % 1, np.arange(4001) / 4000, total)
            start = np.arange(H) / H * s['readout'] * s['hz'] + rng.uniform(0, 1)
            light *= np.float32((on(start + s['open'] * s['hz']) - on(start)) / (s['open'] * s['hz']))[:, None, None]
        return light, shade, seat
    m.seen = seen
    try:
        photo, notes = m.shoot(code, s, rng)
        if s['paired']:                                                       # seen in real photos of screens (E38): pixels in pairs across.  1: their colour is the same, 2: brightness too
            v = photo[:, 1:-1].astype(np.float32).reshape(m.H, -1, 2, 3)      # not in step with the pairs that the saving makes
            grey = v @ np.float32([.25, .6, .15])
            both = v.mean(2, keepdims=True)
            v = np.broadcast_to(both, v.shape) if s['paired'] > 1 else both + (grey - grey.mean(2, keepdims=True))[..., None]
            photo[:, 1:-1] = np.clip(np.round(v), 0, 255).reshape(m.H, -1, 3)
        return photo, notes
    finally:
        m.seen = plain


def fits(m, s):
    m.W, m.H, m.FOCAL = int(s['wide']), int(s['high']), s['f']
    c = m.Seat(s).corners(m.half_mm(s) * (1 + 20 / 375))
    return c.min() > 5 and c[:, 0].max() < m.W - 5 and c[:, 1].max() < m.H - 5
