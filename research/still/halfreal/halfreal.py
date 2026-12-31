#!/usr/bin/env python3
"""A half-real iPhone: our picture of cells in, a photo out, the way a real iPhone's file would look as far as published photos tell.

    from halfreal import photo
    picture, notes = photo(cells, seed=1, lens='close', screen='usual', kind='likely')           cells: (375, 375, 3), 0 to 255.  picture: (3024, 4032, 3), 0 to 255, ready to be saved
    python3 halfreal.py CELLS.npy OUT.heic SEED LENS SCREEN [kind=harsh shot=1 name=value ...]

LENS     close    0.5x from 5 cm.  Kernel, leftover noise, tone curve: 14 Pro, 0.5x (DCID, photos of monitors).  Softness of the sides: 16 Pro Max, 0.5x from 5 to 10 cm (trunks), up to 34 degrees
         close13  the same with the sides of the 13 Pro Max, the only one of which a flat known thing was found (a banknote from 1.3 cm).  How that carries over to 5 cm is a guess: see SIDES
         main     1x in front of a monitor.  14 Pro (DCID)              main13   the same, XR and 13 (UHDM)
SCREEN   exact, usual, tablet, phone, desk24, as in ../zoom/check/camera.py

What is REAL (numbers measured in other people's photos, kernels.json, made by build.py): how each fineness of brightness and colour comes through, sharpening and colour smoothing with it; how it gets
softer outwards and across; how strong what is left over is at each fineness, and how it grows with the detail that is shown; the tone curve.
What is PRETEND, from ../zoom/check/near.py: where the phone is held, the screen with its stripes and its fall of light to the side, shake, stray light, red and blue shifted apart, HEIC at 60.
What is GUESSED is marked GUESS here and listed in README.md.

KIND     kind, likely, harsh: how much of the uncertain is put in, see KINDS
Words that may be given: left (how much of what was left over is put in: 1 all, 0 none), sides (times the measured softness of the sides), expose (times
the light, so .7 is a darker photo), law (see KINDS), shot=1, 2 (the second, third photo of the same screen: the phone held
anew), and all settings of near.py that say how the phone is held
and what the screen does (mm, tip, turn, shake, nits, fringe, lift ...).  blur, colour, sharp and quiet do nothing here: the measured kernel stands in their place.
"""
import importlib.util, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
PRE = dict(close=.5, main=.7)                                                         # GUESS: the part of the middle's softness that is the lens's, in light.  The measured kernel is divided by it, so it only
#                                                                                       says in what order things happen
DEG = np.array([0, 13, 18.5, 23.5, 28.5, 34, 45, 52.])
SIDES = dict(                                                                         # extra sigma in pixels of the whole photo, outwards and across, at DEG
    close=(np.array([0, .46, .90, 1.32, 1.56, 2.36, 3.5, 4.4]),                       # to 34 degrees results/bark.txt times 1586/2796; GUESS beyond: it goes on growing with the tangent, as the banknote's does
           np.array([0, .27, .35, .45, .72, .87, 1.3, 1.6])),                         # to 34 degrees as above; GUESS beyond
    close13=(np.array([0, .9, 1.35, 1.8, 2.5, 3.7, 6.0, 7.5]),                        # GUESS: the banknote's (results/note.txt) times .4, which lies between "as the distance" (.25) and what the 14 to 16 did (.67)
             np.array([0, .1, .1, .2, .4, .8, 4.0, 4.5])),
    main=(np.array([0, .6, .9, 1.0, .95, .9, .9, .9]), np.zeros(8)),                  # build.py, m_: softer outwards, not across; nothing measured beyond 31 degrees
    main13=(np.array([0, .7, .75, .85, 1.05, 1.2, 1.4, 1.5]), np.array([0, .6, .85, .95, 1.2, 1.4, 1.5, 1.6])))         # build.py, u_; nothing measured beyond 34 degrees
KINDS = dict(kind=dict(left=.5, sides=.7, law='1x'), likely=dict(left=.75, sides=1., law='1x'), harsh=dict(left=1., sides=1.4, law='own'))
#   left   in brightness .44 of what is left over (as mean square) is alike in two photos of the same screen (twice.py), so not noise: .75 is the rest of it.  1: all is taken for noise.  .5: GUESS
#   law    how what is left over grows with the detail that is shown.  'own': as in the 0.5x photos of DCID, where a monitor's pixel was as large as a photo's, the worst there is for moire: coloured detail
#          shown leaves much in brightness (.20 of it).  '1x': as in the 1x photos of the same screens by the same phone, a monitor's pixel 1.9 of the photo's: .01.  At 5 cm a Mac's pixel is 3 of the photo's,
#          so '1x' is nearer to our case.  Besides, a sharpened photo of our picture leaves much over without any noise, by running off the scale, and with 'own' that is counted twice (README.md)
#   sides  1.4 is a GUESS for 5 cm: the trunks lay at 5 to 10 cm, and a card at 1.5 cm gave 1.6 times theirs
FILE = dict(close='w_', close13='w_', main='m_', main13='u_')
TO = np.array([[.25, .6, .15], [.75, -.6, -.15], [-.25, -.6, .85]], np.float32)       # R G B -> Y, R - Y, B - Y
BACK = np.linalg.inv(TO).astype(np.float32)
number = lambda v: np.where(v <= .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
light = lambda n: np.where(n <= .04045, n / 12.92, ((np.maximum(n, 0) + .055) / 1.055) ** 2.4)


def load(name, *path):
    p = os.path.join(HERE, *path)
    if os.path.dirname(p) not in sys.path:
        sys.path.insert(0, os.path.dirname(p))
    s = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def transfer(sides, pre):
    """What happens to the light on its way: the lens's own softness, softer to the sides, shake, red and blue apart.  Takes the place of ../other-camera/camera.py's."""
    def f(s, fx, fy, r, ux, uy, disc, zpx, p):
        deg = np.degrees(np.arctan(r))
        o, a = [s['sides'] * np.interp(deg, DEG, q) for q in SIDES[sides]]
        fr, ft = fx * ux + fy * uy, -fx * uy + fy * ux
        k = pre ** 2 + disc ** 2 / 4
        otf = np.exp(-2 * np.pi ** 2 * ((k + o * o) * fr ** 2 + (k + a * a) * ft ** 2))
        way = np.radians(s['shake_way']); far = s['shake'] * s['open'] * zpx
        otf = otf * np.sinc(far * (fx * np.cos(way) + fy * np.sin(way)))
        return (otf * np.exp(-2j * np.pi * fr * s['fringe'] * r * (.5, 0., -.5)[p])).astype(np.complex64)
    return f


def rings(v, f, dc=None):
    """a table at 0, 1/n ... of the fineness -> its values at f"""
    v = np.asarray(v, float)
    if dc is not None:
        v = v.copy(); v[0] = dc
    step = .5 / (len(v) - 1)
    return np.interp(f, np.arange(len(v)) * step, v).astype(np.float32)


def developed(B, pre, s, rng, box):
    """What the phone makes of the light: measured, all of it."""
    from scipy import fft, ndimage as ndi

    def f(raw, cfa, shade, white, s_, rng_):
        rgb = raw / shade[..., None] ** (1 - s['shading_left']) * s['expose']
        H, W = rgb.shape[:2]
        y = rgb @ TO[0]                                                               # the dark parts are lifted, as in near.py
        small = y.reshape(H // 12, 12, W // 12, 12).mean((1, 3))
        base = np.exp(ndi.gaussian_filter(np.log(small + .01), 14))
        rgb = rgb * ndi.zoom((base / base.max()) ** (-s['lift']), 12, order=1, mode='nearest').astype(np.float32)[..., None]
        fy, fx = np.fft.fftfreq(H)[:, None].astype(np.float32), np.fft.rfftfreq(W)[None].astype(np.float32)
        q = np.hypot(fy, fx)
        under = np.sinc(np.minimum(q, .5)) * np.exp(-2 * np.pi ** 2 * pre ** 2 * np.minimum(q, .5) ** 2)              # already done to the light: the photosite's width and the lens's own softness
        M = np.array(B['mid'])
        if s['colour_in_light']:                                                      # NOT what real phones do (where-smooth.py): as near.py has it, only to see what that changes
            T = rgb @ TO.T
            for o in (1, 2):
                T[..., o] = fft.irfft2(sum(fft.rfft2(T[..., c]) * rings(M[:, o, c], q, float(o == c)) for c in (1, 2)) / under, s=(H, W))
            rgb = T @ BACK.T; M = M.copy(); M[:, 1:] = np.eye(3)[1:]
        T = number(np.clip(rgb, 0, 1.3)).astype(np.float32) @ TO.T
        F = [fft.rfft2(T[..., c]) for c in range(3)]
        out = np.empty_like(T)
        for o in range(3):
            G = sum(F[c] * rings(M[:, o, c], q, float(o == c)) for c in range(3)) / (1 if o and s['colour_in_light'] else under)
            out[..., o] = fft.irfft2(G, s=(H, W))
        del F, G
        # what is left over: noise with the measured strength at each fineness.  GUESS: that it falls at random, and that it grows as measured up to pictures as busy as the code
        a, b, c, d = box
        n = 128; w = np.outer(np.hanning(n), np.hanning(n)); A = np.zeros((33, 3)); k = 0
        fi = np.round(np.hypot(np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None]) * 64).astype(int); ok = fi < 33
        for yy in range(a, b - n, n):
            for xx in range(c, d - n, n):
                t = T[yy:yy + n, xx:xx + n]
                P = np.abs(np.fft.rfft2((t - t.mean((0, 1))) * w[..., None], axes=(0, 1))) ** 2
                A += np.stack([np.bincount(fi[ok], P[..., j][ok], 33) for j in range(3)], -1); k += 1
        A *= 2 / k / (np.hanning(n) ** 2).sum() ** 2 / n ** 2
        ring = 2 * np.pi * np.arange(33) / 64 / 64; ring[0] = np.pi * (.5 / 64) ** 2
        still = np.array(B['still']); grow = np.array(B['grows_y']) * A[2:14, 0].sum() + np.array(B['grows_c']) * A[2:14, 1:].sum()
        still[:2] *= 0; grow[:2] *= 0                                                 # what is broader than 40 pixels is tone, not noise
        X = np.array(B['cross'])
        act = ndi.gaussian_filter((T[..., 0] - ndi.gaussian_filter(T[..., 0], 5)) ** 2, 8)
        act = np.sqrt(np.clip(act / act[a:b, c:d].mean(), 0, 2))
        added = np.zeros(2)
        for j, V in enumerate((still, grow)):
            root = np.stack([np.linalg.cholesky(x * .98 + .02 * np.eye(3)) for x in X])                              # how the three go together
            Z = [fft.rfft2(rng.standard_normal((H, W), dtype=np.float32)) for _ in range(3)]
            for o in range(3):
                amp = rings(np.sqrt(V[:, o] / ring), q)
                e = fft.irfft2(sum(Z[c_] * rings(root[:, o, c_], q) for c_ in range(o + 1)) * amp, s=(H, W)) * s['left']
                e = e * act if j else e
                out[..., o] += e
                added[j] += (e[a:b, c:d] ** 2).mean() if o == 0 else 0
        s['noise_y'], s['shown_y'], s['shown_c'] = [round(100 * float(v), 2) for v in (np.sqrt(added.sum()), np.sqrt(A[2:14, 0].sum()), np.sqrt(A[2:14, 1:].sum()))]
        num = out @ BACK.T
        s['too_dark'], s['too_bright'] = [round(100 * float(v), 1) for v in ((num[a:b, c:d] < 0).mean(), (num[a:b, c:d] > 1).mean())]          # % of the code's red, green and blue numbers that sharpening drove off the scale
        lin = light(np.clip(num, 0, 1.2)).astype(np.float32) @ np.array(B['mix'], np.float32).T
        ramp = np.array(B['ramps'][1]); ramp = ramp * min(1, .97 / ramp[-1])
        p = np.interp(lin, B['shown'], ramp)
        return np.round(255 * np.clip(number(p), 0, 1)).astype(np.uint8)
    return f


def photo(cells, seed, lens='close', screen='usual', kind='likely', shot=0, table=None, **words):
    """-> the photo, and what was done.  table: another kernels.json."""
    group = lens[:-2] if lens.endswith('13') else lens
    phone = 'close' if group == 'close' else 'main15'
    N = load('near', '..', 'zoom', 'check', 'near.py')
    B = json.load(open(table or os.path.join(HERE, 'kernels.json')))
    laws, B = dict(own=B[FILE[lens]], **{'1x': B['m_']}), B[FILE[lens]]
    m, rng = N.load(phone), np.random.default_rng([int(seed), 77])
    s = N.draw(rng, screen, phone, 'near-' + phone)
    for _ in range(int(shot)):                                                        # the same screen, lens and light, held anew, as ../zoom/check/trial.py does
        t = N.draw(rng, screen, phone, 'near-' + phone)
        s = dict(s, **{k: t[k] for k in ('mm', 'tip', 'tip_way', 'turn', 'off_x', 'off_y', 'focus_off', 'shake', 'shake_way')})
    s.update(KINDS[kind], expose=1., colour_in_light=0)
    for k, v in words.items():
        s[k] = type(s[k])(v)
    B = dict(B, **{k: laws[s['law']][k] for k in ('still', 'grows_y', 'grows_c', 'cross')})
    while not N.camera.inside(m, s):                                                  # stand back until the code and 10 cells round it are in the photo, as ../zoom/check/trial.py does
        s['mm'] *= 1.005
    c = m.Seat(s).corners(m.half_mm(s))
    box = [int(v) for v in (max(c[0, 1], c[1, 1]) + 20, min(c[2, 1], c[3, 1]) - 20, max(c[0, 0], c[3, 0]) + 20, min(c[1, 0], c[2, 0]) - 20)]
    m.transfer = transfer(lens, PRE[group])
    m.sense = lambda li, s_, r: (li, None, 1., 0.)
    m.develop = developed(B, PRE[group], s, rng, box)
    out, facts = N.camera.shoot(m, cells, s, rng)
    r = np.hypot(c[:, 0] - m.W / 2, c[:, 1] - m.H / 2) / m.FOCAL
    return out, dict(facts, corners_degrees=np.degrees(np.arctan(r)).round(1).tolist(), **{k: v for k, v in s.items() if isinstance(v, (int, float, str))})


if __name__ == '__main__':
    import pillow_heif
    from PIL import Image
    pillow_heif.register_heif_opener()
    cells, out, seed, lens, screen, *more = sys.argv[1:]
    p, notes = photo(np.load(cells), int(seed), lens, screen, **dict(w.split('=') for w in more))
    Image.fromarray(p).save(out, quality=60, chroma=420)
    print(json.dumps(notes))
