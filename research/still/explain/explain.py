#!/usr/bin/env python3
"""Says in plain words what a photo of a code on ../show.html did to it, above all when ../nearer/read.py could not read it.

    python3 explain.py photo.heic [more photos] [--json out.json] [--corners x,y,x,y,x,y,x,y] [--read] [--quiet]

The bytes of every code on the page are made from seed 1 (../page.py), so the true colour of every cell is known, and each camera
pixel can be compared with what a perfect photo would show there.  That is used to measure, never to claim that a photo can be read:
"read" is said only when ../nearer/read.py, which knows nothing of this, gave the bytes back (--read runs it too: two minutes more, or many if it struggles).

--corners   the four corners of the code in the photo, in pixels from its top left corner, going round.  For when nothing finds the code.
            They may lie outside the photo if the code is cut off.  Good to about ten pixels is enough.

  1 file      what the photo says of itself; whether it holds a position (never which)
  2 where     ../nearer/front.py looks for the frame, as the reader does.  If it fails, `seek` slides a patch of the photo over the true
              cells of every code, in many sizes and turns.  `grow` then goes from patch to patch and finds where each lies
  3 reader    the first part of ../nearer/read.py, untouched: where it puts the cells from the known ones alone.  Then the true cells
              move them to where they really lie, and the difference is what the reader still had to find
  4 regions   in 25 places, a small model: the page's colours -> the screen's own coloured stripes -> a blur of any size, longer one way
              than the other -> sharpening -> camera pixels.  What it can't explain is noise, or something else
  5 verdict   against the limits in LIMITS, each with the entry of ../../log.md it comes from
"""
import argparse, base64, importlib.util, io, json, os, subprocess, sys, tempfile, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from scipy import fft, ndimage as ndi
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..')
SIDE = 375


def load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STILL, *path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def page_codes():
    """Every code on the page, as the page draws it: name -> dict(bytes, side, folder, picture)."""
    from PIL import Image
    s = open(os.path.join(STILL, 'show.html')).read()
    at = s.index('const CODES = ') + len('const CODES = ')
    out = {}
    for c in json.JSONDecoder().raw_decode(s[at:])[0]:
        img = np.asarray(Image.open(io.BytesIO(base64.b64decode(c['png'].split(',')[1]))).convert('RGB'))
        out[c['rung']] = dict(rung=c['rung'], bytes=c['bytes'], side=c['side'], folder=c['folder'], picture=img)
    return out


# ------------------------------------------------------------------------------------------------ 1 the file

def about_file(path):
    facts = load('photo_facts', 'real2x', 'facts.py').facts
    with open(path, 'rb') as f:
        head = f.read(4_000_000)
    try:
        r = facts(head)
    except Exception:
        r = {}
    says, why = load('photo_place', '..', 'chart', 'place.py').says_where(path)
    raw = path.lower().endswith('.dng')

    def number(x):                                                         # some programs write 1/120 as a pair of whole numbers
        x = x if isinstance(x, (list, tuple)) else [x]
        try:
            return float(x[0]) / float(x[1]) if len(x) == 2 and x[1] else float(x[0])
        except (TypeError, ValueError, IndexError):
            return None

    return dict(phone=' '.join(str(x) for x in (r.get('make'), r.get('model')) if x) or None, lens=r.get('lens') or None, seconds_open=number(r.get('exposure')) or None, iso=r['iso'][0] if isinstance(r.get('iso'), (list, tuple)) and r['iso'] else r.get('iso'),
                f_number=number(r.get('f')), focal_mm=number(r.get('focal')), focal_as_35mm=number(r.get('focal35')), digital_zoom=number(r.get('zoom')), kind='raw' if raw else 'processed by the phone',
                file_bytes=os.path.getsize(path), orientation=r.get('orientation') or 1, holds_a_position=True if says or r.get('gps') and says is not False else None if says is None else False)


# ------------------------------------------------------------------------------------------------ 2 where the code is

def ncc_peak(photo, truth, reach):
    """How far `photo` lies from `truth` (same grids), at most `reach` samples: (across, down, how alike)."""
    a, b = photo - photo.mean((0, 1)), truth - truth.mean((0, 1))
    n = fft.next_fast_len(a.shape[0] + 2 * reach)
    C = sum(fft.irfft2(fft.rfft2(a[:, :, c], (n, n)) * np.conj(fft.rfft2(b[:, :, c], (n, n))), (n, n)) for c in range(a.shape[2]))
    C = np.roll(C, (reach, reach), (0, 1))[:2 * reach + 1, :2 * reach + 1] / (np.sqrt((a ** 2).sum() * (b ** 2).sum()) + 1e-9)
    i, j = np.unravel_index(np.argmax(C), C.shape)
    best, sub = C[i, j], [0.0, 0.0]
    if 0 < i < 2 * reach and 0 < j < 2 * reach:
        for k, (l, r) in enumerate(((C[i, j - 1], C[i, j + 1]), (C[i - 1, j], C[i + 1, j]))):
            sub[k] = 0.5 * (l - r) / (l - 2 * best + r - 1e-12)
    return j - reach + sub[0], i - reach + sub[1], float(best)


def mean_picture(code):
    """The code at 375 x 375, 0 to 1, as the page writes it (finer codes are averaged)."""
    x = code['picture'].astype(np.float32) / 255
    k = x.shape[0] // SIDE
    return x if k == 1 else x.reshape(SIDE, k, SIDE, k, 3).mean((1, 3))


def seek(v, codes, say):
    """Finds a code without its frame: a patch of the photo against the true cells of every code -> name, quarter turns, and
    the matrix (2 x 3) that takes places on the picture (cells) to places in the photo there; or None."""
    H, W = v.shape[:2]
    lum = v.mean(-1)
    n, size = 40, 432                                                      # the patch, in cells; the transform's size
    flat = lambda x, s: x - ndi.gaussian_filter(x, s, mode='nearest')
    pics = {}
    for name, c in codes.items():
        t = flat(mean_picture(c).mean(-1), 3)
        pics[name] = [np.conj(fft.rfft2(np.rot90(t, k), (size, size))) for k in range(4)]
    first = {k: pics[k] for k in list(pics)[:4]}                           # the ones a person is told to press; the rest if none of these
    g = np.arange(n) - (n - 1) / 2
    gx, gy = np.meshgrid(g, g)
    rest, t0 = {k: p for k, p in pics.items() if k not in first}, time.time()
    for want, spots in ((first, ((.5, .5),)), (rest, ((.5, .5),)), (first, ((.38, .42), (.62, .58), (.42, .62), (.58, .38))), (rest, ((.38, .42), (.62, .58)))):
        for cx, cy in spots:
            if time.time() - t0 > 60:                                      # it may take a minute, and is found in the first quarter of it if at all
                return None
            best = (0,)
            for octave in (2.2, 3.4, 5.2, 8.0):
                soft = ndi.gaussian_filter(lum[max(0, int(cy * H - 330)):int(cy * H + 330), max(0, int(cx * W - 330)):int(cx * W + 330)], .4 * octave)
                y0, x0 = cy * H - max(0, int(cy * H - 330)), cx * W - max(0, int(cx * W - 330))
                for m in octave * 1.035 ** np.arange(13):
                    for turn in np.deg2rad(np.arange(-14, 14.1, 2.0)):
                        co, si = m * np.cos(turn), m * np.sin(turn)
                        x = ndi.map_coordinates(soft, [y0 + si * gx + co * gy, x0 + co * gx - si * gy], order=1, mode='nearest')
                        x = flat(x, 3)
                        F = fft.rfft2(x / (x.std() + 1e-9), (size, size))
                        for name, turns in want.items():
                            for k in range(4):
                                C = fft.irfft2(np.conj(F * turns[k]), (size, size))                  # at (i, j): the patch starts there on the picture
                                z = float(C.max() / C.std())
                                if z > best[0]:
                                    best = (z, name, k, m, turn, np.unravel_index(int(np.argmax(C)), C.shape))
            if best[0] > 9:
                z, name, k, m, turn, (i, j) = best
                i, j = (i - size if i > SIDE else i), (j - size if j > SIDE else j)
                co, si = m * np.cos(turn), m * np.sin(turn)
                A = np.array([[co, -si, 0], [si, co, 0]])                  # places on the turned picture -> photo
                A[:, 2] = np.array([cx * W, cy * H]) - A[:, :2] @ np.array([j + n / 2, i + n / 2])
                say(f'found by its cells, not its frame: {name}, {m:.2f} camera pixels to a cell, stands out {z:.0f} times')
                # the turned picture's places -> the picture's own
                R = {0: [[1, 0, 0], [0, 1, 0]], 1: [[0, 1, 0], [-1, 0, SIDE]], 2: [[-1, 0, SIDE], [0, -1, SIDE]], 3: [[0, -1, SIDE], [1, 0, 0]]}[k]
                # np.rot90 k times: a place (u, v) on the picture is at R (u, v) on the turned one
                R = np.vstack([R, [0, 0, 1]])
                return name, k, (np.vstack([A, [0, 0, 1]]) @ R)[:2], (j + n / 2, i + n / 2, np.linalg.inv(R))
    return None


class Map:
    """A first idea of the places: anything that takes (u, v) in cells to camera pixels."""
    def __init__(self, f):
        self.f = f

    def __call__(self, u, v, p=1):
        return self.f(u, v)


def grow(v, pic, places, base, say, start=None):
    """Goes from patch to patch, from where the places are already good, and finds where each really lies.
    -> base.Places through all patches that were found, and a list of (u, v, x, y, how alike)."""
    H, W = v.shape[:2]
    small = np.stack([ndi.gaussian_filter(v[:, :, c], 1.0) for c in range(3)], -1)
    half, step, reach = 12, 0.5, 7                                         # cells; samples of half a cell; reach in samples
    o = np.arange(-half + step / 2, half, step)
    dx, dy = np.meshgrid(o, o)
    mids = [(a, b) for a in np.linspace(14, SIDE - 14, 15) for b in np.linspace(14, SIDE - 14, 15)]
    soft = np.stack([ndi.gaussian_filter(np.repeat(np.repeat(pic[:, :, c], 2, 0), 2, 1), .8) for c in range(3)], -1)
    centre, big = ((W - 1) / 2, (H - 1) / 2), np.hypot(W, H) / 2
    u0, v0 = start or (SIDE / 2, SIDE / 2)
    left, done, now, since = sorted(mids, key=lambda q: np.hypot(q[0] - u0, q[1] - v0)), [], places, 0

    def fit(done):
        P = np.array(done)
        if len(P) < 3:
            return places
        if len(P) < 12:
            Q = np.linalg.lstsq(np.c_[P[:, :2], np.ones(len(P))], P[:, 2:4], rcond=None)[0]
            old = np.stack(places(P[:, 0], P[:, 1], 1), -1)
            move = np.linalg.lstsq(np.c_[P[:, :2], np.ones(len(P))], P[:, 2:4] - old, rcond=1e-2)[0]
            return Map(lambda u, v: tuple(np.moveaxis(np.stack(places(u, v, 1), -1) + np.stack([u, v, np.ones_like(u)], -1) @ move, -1, 0)))
        bent = len(P) >= 40

        def miss(q):
            xs, ys = (P[:, 2] - centre[0]) / 1000, (P[:, 3] - centre[1]) / 1000
            k = 1 + (q[8] if bent else 0) * (xs * xs + ys * ys) / (big / 1000) ** 2
            w = np.stack([P[:, 0] / SIDE - .5, P[:, 1] / SIDE - .5, np.ones(len(P))], -1) @ np.append(q[:8], 1).reshape(3, 3).T
            return np.concatenate([w[:, 0] / w[:, 2] - xs * k, w[:, 1] / w[:, 2] - ys * k]) * 1000 / 5
        A = np.linalg.lstsq(np.c_[P[:, 0] / SIDE - .5, P[:, 1] / SIDE - .5, np.ones(len(P))], (P[:, 2:4] - centre) / 1000, rcond=None)[0].T
        q = least_squares(miss, np.r_[A.ravel(), 0, 0, 0], loss='soft_l1', f_scale=.2).x
        N = np.array([[1 / SIDE, 0, -.5], [0, 1 / SIDE, -.5], [0, 0, 1]])
        return base.Places(np.append(q[:8], 1).reshape(3, 3) @ N, q[8] if bent else 0.0, centre, big)
    tries = 0
    while left and tries < 3:
        rest = []
        for n, (a, b) in enumerate(left):
            uu, vv = a + dx, b + dy
            x, y = now(uu.ravel(), vv.ravel(), 1)
            if x.min() < 2 or y.min() < 2 or x.max() > W - 3 or y.max() > H - 3:
                rest.append((a, b)); continue
            X = np.stack([ndi.map_coordinates(small[:, :, c], [y, x], order=1) for c in range(3)], -1).reshape(dx.shape + (3,))
            i, j = int(round((b - half) * 2)), int(round((a - half) * 2))
            t = soft[i:i + len(o), j:j + len(o)]
            X, off = X - ndi.uniform_filter(X, (11, 11, 1)), (j / 2 - (a - half), i / 2 - (b - half))
            sx, sy, like = ncc_peak(X, t - ndi.uniform_filter(t, (11, 11, 1)), reach)
            if like < .22 or max(abs(sx), abs(sy)) > reach - 1:
                rest.append((a, b)); continue
            # the truth's place (a, b) + off lies where the photo was looked at `s` samples further on
            x, y = now(np.array([a + sx * step]), np.array([b + sy * step]), 1)
            done.append((a + off[0], b + off[1], float(x[0]), float(y[0]), like))
            since += 1
            if since >= (1 if len(done) < 12 else 12 if len(done) < 80 else 40):
                now, since = fit(done), 0
        tries = tries + 1 if len(rest) == len(left) else 0
        left = rest
        if len(done) >= 3:
            now = fit(done)
        if tries:
            break
    if len(done) < 12:
        return None, done
    # once more from the good places, so that every patch is measured from close by
    return fit(done), done


def by_hand(corners, W, H, base):
    want = np.array([[0, 0], [SIDE, 0], [SIDE, SIDE], [0, SIDE]], float)
    c = np.array(corners, float).reshape(4, 2)
    a, b = c[1] - c[0], c[2] - c[1]
    if a[0] * b[1] - a[1] * b[0] < 0:
        c = c[::-1]
    centre = ((W - 1) / 2, (H - 1) / 2)
    return base.Places(base.homography(want, (c - centre) / 1000), 0.0, centre, np.hypot(W, H) / 2)


# ------------------------------------------------------------------------------------------------ 4 regions: the small model

def to_light(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


SS = 12                                                                    # samples to a cell in the drawn screen


def blend(first, n, ratio, phase, K=1):
    """Which cells each real pixel of the screen shows, along one line of the page: pixels that lie on cells first to first + n.
    `ratio` real pixels to a page pixel; the page is drawn at two to a page pixel and shrunk in straight lines."""
    p0, p1 = int(np.floor(first * ratio + phase)), int(np.ceil((first + n) * ratio + phase))
    at = 2 * ((np.arange(p0, p1) + .5 - phase) / ratio - first) - .5       # in drawn pixels, from the first cell's edge
    lo = np.floor(at).astype(int)
    w = np.zeros((p1 - p0, n * K), np.float32)
    for k, share in ((lo, 1 - (at - lo)), (lo + 1, at - lo)):
        np.add.at(w, (np.arange(p1 - p0), np.clip(k * K // 2, 0, n * K - 1)), share)
    return p0, w


def draw(pic, i0, j0, n, glass):
    """The light of n x n cells of the page (numbers 0 to 1) as the screen shows it: (n SS, n SS, 3), 1 where white, on average."""
    kind, ratio, pu, pv = glass
    K = len(pic) // SIDE                                                   # 2: the codes with finer cells, two to a page pixel
    at = lambda a: np.clip(np.arange(a * K, (a + n) * K), -1, SIDE * K)    # beyond the code: white (pic has a rim)
    cells = pic[at(i0)][:, at(j0)]
    if kind == 'plain' or kind == 'diamond' and K > 1:
        return np.repeat(np.repeat(to_light(cells), SS // K, 0), SS // K, 1).astype(np.float32)
    if kind == 'diamond':
        rng = np.random.default_rng(0)
        return make_diamond((np.clip(cells, 0, 1) * 255).round().astype(np.uint8), 4, 3, 0, rng, margin=1)[0][SS:-SS, SS:-SS]
    (px, wx), (py, wy) = blend(j0, n, ratio, pu, K), blend(i0, n, ratio, pv, K)
    light = to_light(np.einsum('yi,ijc,xj->yxc', wy, cells, wx, optimize=True))
    def bars(first, phase, a, w):                                          # how much of each sample a lit bar (from a, w wide, once a pixel) covers
        s = (first + np.arange(n * SS + 1) / SS) * ratio + phase
        F = np.floor(s) * w + np.clip(s - np.floor(s) - a, 0, w)
        return np.diff(F) / np.diff(s) / w, np.floor((s[1:] + s[:-1]) / 2).astype(int)
    my, iy = bars(i0, pv, .05, .9)
    out = np.empty((n * SS, n * SS, 3), np.float32)
    for c in range(3):
        mx, ix = bars(j0, pu, c / 3 + .04, .25)
        out[:, :, c] = light[iy - py][:, ix - px, c] * my[:, None] * mx
    return out


class Region:
    """One small part of the picture: its camera pixels, and the drawn screen there as a Fourier transform."""
    def __init__(self, light, pl, pic, u0, v0, half=9, seed=0, most=7000):
        H, W = light.shape[:2]
        self.u0, self.v0, self.half, self.pic = u0, v0, half, pic
        g = np.linspace(-half - 1.5, half + 1.5, 8)
        gu, gv = [q.ravel() for q in np.meshgrid(u0 + g, v0 + g)]
        xy = np.mean([np.stack(pl(gu, gv, p)) for p in range(3)], 0)       # the three colours' places, middle of them
        self.mx, self.my = [float(q) for q in np.mean([np.stack(pl(np.array([u0]), np.array([v0]), p)) for p in range(3)], 0)[:, 0]]
        D = np.stack([gu - u0, gv - v0], -1)
        self.J = np.linalg.lstsq(np.c_[D, np.ones(len(D)), D ** 2, D[:, :1] * D[:, 1:]], xy.T, rcond=None)[0][:2].T              # camera pixels for a cell across, down
        poly = lambda x, y: np.stack([np.ones_like(x), x, y, x * x, x * y, y * y, x ** 3, x * x * y, x * y * y, y ** 3], -1)
        sc = np.abs(xy - np.array([[self.mx], [self.my]])).max()
        back = np.linalg.lstsq(poly((xy[0] - self.mx) / sc, (xy[1] - self.my) / sc), np.stack([gu, gv], -1), rcond=None)[0]
        x0, x1 = [int(np.clip(q, 3, W - 4)) for q in (xy[0].min(), xy[0].max())]
        y0, y1 = [int(np.clip(q, 3, H - 4)) for q in (xy[1].min(), xy[1].max())]
        yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
        yy, xx = yy.ravel(), xx.ravel()
        uv = poly((xx - self.mx) / sc, (yy - self.my) / sc) @ back
        want = 4 * half * half * abs(np.linalg.det(self.J))
        ok = (np.abs(uv[:, 0] - u0) < half) & (np.abs(uv[:, 1] - v0) < half)
        self.inside = float(ok.sum() / want)
        self.box, self.all = (y0, y1 + 1, x0, x1 + 1), np.flatnonzero(ok)
        pick = self.all if len(self.all) <= most else np.random.default_rng(seed).permutation(self.all)[:most]
        self.x, self.y, self.u, self.v = xx[pick], yy[pick], uv[pick, 0], uv[pick, 1]
        self.L = light[self.y, self.x] if len(pick) else np.zeros((0, 3))
        self.n = 2 * half + 10
        self.i0, self.j0 = int(round(v0)) - self.n // 2, int(round(u0)) - self.n // 2
        f = fft.fftfreq(self.n * SS, 1 / SS)[:, None], fft.rfftfreq(self.n * SS, 1 / SS)[None]        # cycles a cell: down, across
        B = np.linalg.inv(self.J)                                          # cells for a camera pixel
        self.fx, self.fy = [(B[0, k] * f[1] + B[1, k] * f[0]).astype(np.float32) for k in (0, 1)]     # cycles a camera pixel
        self.r2 = self.fx ** 2 + self.fy ** 2
        self.site = (np.sinc(self.fx) * np.sinc(self.fy)).astype(np.float32)                         # a camera pixel's own width
        self.at = [(self.v - self.i0) * SS - .5, (self.u - self.j0) * SS - .5]

    def show(self, glass):
        s = draw(self.pic, self.i0, self.j0, self.n, glass)
        self.F = [fft.rfft2(s[:, :, c]) for c in range(3)]

    def see(self, F):
        return ndi.map_coordinates(fft.irfft2(F, (self.n * SS,) * 2), self.at, order=1, mode='nearest')

    def blur(self, q):
        """q: spread x, y, xy (camera pixels, squared), sharpening."""
        return np.exp(-2 * np.pi ** 2 * (q[0] * self.fx ** 2 + q[1] * self.fy ** 2 + 2 * q[2] * self.fx * self.fy)) * (1 + q[3] * (1 - np.exp(-2 * np.pi ** 2 * 1.44 * self.r2))) * self.site

    def fit(self, p, q=None, rounds=14, sharp=True):
        """The blur, the mix of the screen's colours and the slip that make the drawn screen most like camera colour p."""
        y = self.L[:, p].astype(np.float64)
        q = np.array([1.5, 1.5, 0, .6 if sharp else 0.0]) if q is None else np.array(q, float)
        slip = np.zeros(2)
        X = np.stack([np.ones(len(y)), (self.x - self.mx) / 60, (self.y - self.my) / 60], -1)
        mix, var = np.eye(3)[p] * (y.std() / .25), None
        for r in range(rounds):
            T = self.blur(q)
            move = np.exp(-2j * np.pi * (self.fx * slip[0] + self.fy * slip[1]))
            own = np.stack([self.see(F * T * move) for F in self.F], -1)
            A = np.c_[own, X]
            c = np.linalg.lstsq(A, y, rcond=None)[0]
            mix, res = c[:3], y - A @ c
            now = float(np.mean(res ** 2))
            if var is not None and (abs(var - now) < 2e-4 * now) and r > 3 or r == rounds - 1:
                break
            var = now
            G = sum(m * F for m, F in zip(mix, self.F)) * T * move
            k = -2 * np.pi ** 2
            parts = [k * self.fx ** 2 * G, k * self.fy ** 2 * G, 2 * k * self.fx * self.fy * G, -2j * np.pi * self.fx * G, -2j * np.pi * self.fy * G]
            if sharp:
                e = 1 - np.exp(k * 1.44 * self.r2)
                parts.append(G * e / (1 + q[3] * e))
            D = np.c_[A, np.stack([self.see(g) for g in parts], -1)]
            N = D.T @ D
            pr = np.zeros(len(N))
            s = now
            pr[6:9], pr[9:11] = s / 3 ** 2, s / 2 ** 2
            odd = 4 * s / (.35 * (q[0] + q[1])) ** 2                       # held a little to a blur that is as long as wide
            N[6:8, 6:8] += odd * np.array([[1, -1], [-1, 1]]) / 4
            N[8, 8] += odd
            if sharp:
                pr[11] = .02 * N[11, 11] + s / .5 ** 2                     # it can hardly be told from a smaller blur, so it is held near .6
            back = D.T @ res
            back[6:9] -= odd * np.array([(q[0] - q[1]) / 4, (q[1] - q[0]) / 4, q[2]])
            if sharp:
                back[11] -= pr[11] * (q[3] - .6)
            d = np.linalg.solve(N + np.diag(pr + 1e-9 * np.trace(N) / len(N)), back)
            dq = np.clip(d[6:9], -max(1.5, .7 * q[0] + .7 * q[1]), max(1.5, .5 * (q[0] + q[1])))
            q[:3] += dq
            w, V = np.linalg.eigh(np.array([[q[0], q[2]], [q[2], q[1]]]))
            w = np.clip(w, .02, 400)
            S = V @ np.diag(w) @ V.T
            q[:3] = S[0, 0], S[1, 1], S[0, 1]
            slip = np.clip(slip + np.clip(d[9:11], -1, 1), -4, 4)
            if sharp:
                q[3] = np.clip(q[3] + np.clip(d[11], -.4, .4), 0, 2.5)
        return dict(q=q, slip=slip, mix=mix, base=c[3:], pred=A @ c, own=own, res=res, left=float(np.sqrt(np.mean(res ** 2)) / y.std()), white=float(mix.sum()), dark=float(c[3]))


def screens(f):
    """Ways the screen may show the page, given how often the cells and the screen's own pixels repeat (cycles a cell, or None)."""
    if f is None:
        return [('plain', 0, 0, 0), ('lcd', 2.0, 0, 0), ('diamond', 3.0, 0, 0)]
    near = [r for r in MACS if abs(abs(r - round(r)) - f) < .004]
    return [('lcd', r, None, None) for r in (near or [2 - f, 1 + f, 2 + f])]


# Real pixels to a page pixel where a Mac shrinks the page: the panel's pixels over what the setting says.
MACS = {2560 / 1470: 'a 13-inch MacBook Air at 1470 x 956', 2560 / 1710: 'a 13-inch MacBook Air at 1710 x 1107', 2880 / 1710: 'a 15-inch MacBook Air at 1710 x 1112',
        2560 / 1440: 'an older 13-inch MacBook at 1440 x 900', 2560 / 1680: 'an older 13-inch MacBook at 1680 x 1050', 3024 / 1800: 'a 14-inch MacBook Pro at 1800 x 1169',
        3456 / 2056: 'a 16-inch MacBook Pro at 2056 x 1329', 3024 / 1352: 'a 14-inch MacBook Pro at 1352 x 878'}


def pick_screen(light, pl, pal, f, say, where, sharp=True):
    """The way of showing the page that leaves the least over, and puts red and blue where green is, in the sharpest part."""
    R = Region(light, pl, pal, *where, half=8, most=5000)
    tried = []
    R.show(('plain', 0, 0, 0))
    first = [R.fit(p, sharp=sharp) for p in (0, 1, 2)]
    start = [r['q'] + np.array([.5, .3, 0, 0]) for r in first]
    for g in screens(f):
        if g[0] == 'lcd' and g[2] is None:                                 # where the screen's pixels lie against the cells: tried all round
            best = (9,)
            for step, mids in ((1 / 6, (.5, .5)), (1 / 18, None)):
                a0, b0 = mids or best[1:3]
                span = np.arange(-3, 3) * step if mids else np.arange(-2, 3) * step
                for a in a0 + span:
                    for b in b0 + span:
                        R.show(('lcd', g[1], a, b))
                        T = R.blur(np.maximum(start[1] - [1, 1, 0, 0], [.5, .5, -9, 0])) * np.exp(-2j * np.pi * (R.fx * first[1]['slip'][0] + R.fy * first[1]['slip'][1]))
                        A = np.c_[np.stack([R.see(F * T) for F in R.F], -1), np.ones(len(R.x))]
                        y = R.L[:, 1]
                        left = float(np.std(y - A @ np.linalg.lstsq(A, y, rcond=None)[0]) / y.std())
                        if left < best[0]:
                            best = (left, a, b)
            g = ('lcd', g[1], best[1], best[2])
        R.show(g)
        r = [R.fit(p, start[p], sharp=sharp) for p in range(3)] if g[0] != 'plain' else first
        apart = float(np.hypot(*(r[0]['slip'] - r[2]['slip'])))
        tried.append((sum(q['left'] ** 2 for q in r) + .01 * apart ** 2, g, [round(q['left'], 3) for q in r], apart))
        say(f'screen as {g[0]} {g[1]:.3f}: left over {tried[-1][2]}, red and blue {apart:.2f} camera pixels apart')
    return min(tried, key=lambda t: t[0])


# ------------------------------------------------------------------------------------------------ the whole look at one photo

class Look:
    def __init__(self, path, corners=None, log=None):
        self.t0, self.log, self.path = time.time(), log, path
        self.out = dict(photo=os.path.basename(path), file=about_file(path))
        self.codes, self.corners = page_codes(), corners

    def say(self, s):
        if self.log:
            self.log(f'  {time.time() - self.t0:5.1f} s  {s}')

    def run(self):
        global make_diamond
        near = load('near_reader', 'nearer', 'read.py')
        self.base, self.front = near.base, near.front
        import cellcode, talk
        self.cellcode, self.talk = cellcode, talk
        sys.path.append(os.path.join(STILL, 'check2'))
        rd = self.rd = near.Reader(self.path, log=lambda s: self.log and self.log('  ' + s))
        turn = {3: 2, 6: 3, 8: 1}.get(self.out['file']['orientation'], 0)
        if turn and not self.path.lower().endswith(('.heic', '.heif')):    # as a person sees it: a .heic is opened that way already
            rd.v = np.ascontiguousarray(np.rot90(rd.v, turn))
            rd.img = rd.light(rd.v)
        sys.modules.setdefault('shoot', type(sys)('shoot'))                # check2/make.py asks for it, and what is used here doesn't
        import make
        make_diamond = make.diamond
        H, W = rd.v.shape[:2]
        self.out['file']['size'] = [W, H]
        if not self.where():
            return self.out
        self.true_places()
        self.regions()
        self.carried()
        self.bands()
        self.pose()
        return self.out

    # -------------------------------------------------------------------------------------------- 2 and 3
    def where(self):
        rd, base, out = self.rd, self.base, self.out
        H, W = rd.v.shape[:2]
        frames, self.how, name, k = [], None, None, 0
        if self.corners is None:
            frames = base.find_frames(rd.img)
        else:
            c = np.array(self.corners, float).reshape(4, 2)
            for reach in (5, 12):
                s = self.front.sides(rd.img.mean(-1), c, reach)
                if s and s[2] < .3:
                    frames = [s]; break
            frames.append((by_hand(self.corners, W, H, base), 0, 9))
        out['frame_found'] = bool(frames) and self.corners is None
        rungs = [r for r in self.codes if self.codes[r]['side'] == SIDE and r in self.cellcode.RUNGS]
        best = (-1,)
        for frame, m, fit in frames:
            rd.frame = frame
            q, k, r = rd.which(rungs)
            if q > best[0]:
                best = (q, k, r, frame, fit)
            if q > .5:
                break
        pl, seed = None, None
        if best[0] > .25:
            q, k, name, frame, fit = best
            self.how, pl = 'by its frame' if self.corners is None else 'by the corners given', frame.turned(k)
            out['known_cells_agree'] = round(float(q), 3)
        elif self.corners is not None:                                     # good to ten pixels only: try the four ways round against the true cells
            tries = []
            for k in range(4):
                for n in ('p100', 'k100', 'two100', 'four200'):
                    t = frames[-1][0].turned(k)
                    done = grow(rd.v, mean_picture(self.codes[n]), t, base, self.say)[1]
                    tries.append((len(done), k, n, t))
            c, k, name, pl = max(tries, key=lambda t: t[0])
            self.how = 'by the corners given'
            if c < 12:
                pl = None
        if pl is None:
            hint = self.front.where(rd.img)
            got = seek(rd.v, self.codes, self.say)
            if got is None:
                out.update(code=None, found=False, front_says=hint)
                return False
            name, k, A, (a, b, back) = got
            x = back @ [a, b, 1]
            seed, pl = (float(x[0]), float(x[1])), Map(lambda u, v: tuple(np.moveaxis(np.stack([u, v, np.ones_like(u)], -1) @ A.T, -1, 0)))
            self.how = 'by its cells, without its frame'
        self.pic = mean_picture(self.codes[name])
        whole, done = grow(rd.v, self.pic, pl, base, self.say, seed)
        self.say(f'{len(done)} of 225 patches found where the true cells of {name} say')
        out.update(code=name, bytes=self.codes[name]['bytes'], found=whole is not None, found_how=self.how, quarter_turns=int(k), patches_found=len(done), patches=225)
        if whole is None:
            return False
        self.name, self.first = name, (pl if self.how == 'by its frame' else None)
        rd.pl = whole
        c = np.array([[0, 0], [SIDE, 0], [SIDE, SIDE], [0, SIDE]], float)
        x, y = whole.coarse(c[:, 0], c[:, 1])
        out['corners_px'] = np.round(np.stack([x, y], -1)).astype(int).tolist()
        g = np.linspace(0, SIDE, 76)
        gu, gv = [q.ravel() for q in np.meshgrid(g, g)]
        x, y = whole.coarse(gu, gv)
        room = dict(left=x.min(), right=W - 1 - x.max(), top=y.min(), bottom=H - 1 - y.max())
        cut = {k: float(-r) for k, r in room.items() if r < 0}
        out['room_px'] = {k: int(round(float(r))) for k, r in room.items()}
        inside = (x >= 0) & (y >= 0) & (x < W) & (y < H)
        out['cut_off'] = dict(sides=sorted(cut), share_of_cells_outside=round(float(1 - inside.mean()), 3)) if cut else None
        return True

    def tiles(self):
        """The nine parts, named by where they lie in the photo: name -> (middle across, middle down, column, row)."""
        c = np.stack(self.rd.pl.coarse(np.array([SIDE / 2]), np.array([SIDE / 2])))[:, 0]
        names = ['right', 'bottom right', 'bottom', 'bottom left', 'left', 'top left', 'top', 'top right']
        res = {'middle': (SIDE / 2, SIDE / 2, 1, 1)}
        for i in range(3):
            for j in range(3):
                if (i, j) != (1, 1):
                    u, v = [(15, SIDE / 2, SIDE - 15)[q] for q in (j, i)]
                    x, y = [float(q[0]) for q in self.rd.pl.coarse(np.array([u]), np.array([v]))]
                    res[names[int(round(np.degrees(np.arctan2(y - c[1], x - c[0])) / 45)) % 8]] = (u, v, j, i)
        return res

    def true_places(self):
        """The reader's own places (from the known cells), then the true ones; the curve from the numbers in the file to light."""
        rd, base, out = self.rd, self.base, self.out
        self.T = to_light(self.pic)
        H, W = rd.v.shape[:2]
        u, v = base.middles(np.ones((SIDE, SIDE), bool))
        x, y = rd.pl.coarse(u, v)
        self.seen = ((x > 4) & (y > 4) & (x < W - 5) & (y < H - 5)).reshape(SIDE, SIDE)
        mx, my = rd.pl.coarse(np.array([SIDE / 2 - 20, SIDE / 2 + 20]), np.array([SIDE / 2] * 2))
        self.m = float(np.hypot(mx[1] - mx[0], my[1] - my[0]) / 40)
        rd.level_out()
        rd.soften = base.SOFTEN * np.sqrt(max(0.0, (base.REACH * 2 / (base.K - 1) * self.m) ** 2 - 1.3 ** 2))
        rd.img = rd.light(rd.v)
        coarse = self.codes[self.name]['side'] == SIDE
        self.lay = lay = self.cellcode.layout(self.name) if coarse else self.cellcode.layout('p100')
        self.on = ~lay.frame & self.seen
        whole = rd.pl
        if self.first is not None and coarse:                               # as the reader goes about it: Reader.look, up to its first guesses
            rd.pl = self.first
            T0 = np.stack([lay.level[c][lay.known_sym[:, :, c]] for c in range(3)], -1)
            for order, rounds in ((2, 3), (4, 2)):
                rd.settle(lay, T0, lay.known.astype(float), order, rounds, lam=1e-2)
            rd.X = None
            Y = rd.answers(lay, T0, lay.known.astype(float))
            wrong = [float(np.mean(np.abs(Y[:, :, c] - self.T[:, :, c])[lay.data] * (lay.M[c] - 1) > .5)) for c in range(3)]
            out['reader_first_guesses_wrong'] = [round(w, 3) for w in wrong]
            self.theirs = [np.stack(rd.pl(u, v, p)) for p in range(3)]
        else:
            self.theirs = None
        few = self.on * (np.random.default_rng(0).random((SIDE, SIDE)) < 9000 / SIDE ** 2)
        lost = self.theirs is None or np.sqrt(np.mean((self.theirs[1] - np.stack(whole(u, v, 1)))[:, self.on.ravel()] ** 2)) > .25 * self.m
        if lost:
            rd.pl = whole
        rd.settle(lay, self.T, few.astype(float), 4, 3)
        rd.settle(lay, self.T, few.astype(float), 6, 2)
        if self.theirs is not None:
            d = np.mean([np.stack(rd.pl(u, v, p)) - self.theirs[p] for p in range(3)], 0) / self.m
            self.miss = np.hypot(*d).reshape(SIDE, SIDE)
            out['reader_places_off_cells'] = dict(typical=round(float(np.sqrt(np.mean(self.miss[self.on] ** 2))), 3), worst=round(float(np.percentile(self.miss[self.on], 99)), 3))

    def regions(self):
        rd, base, out = self.rd, self.base, self.out
        self.pal = np.pad(self.codes[self.name]['picture'].astype(np.float32) / 255, ((0, 1), (0, 1), (0, 0)), constant_values=1)
        self.names = self.tiles()
        spots = {n: (u, v) for n, (u, v, _, _) in self.names.items()}
        mids = [15, 101, SIDE / 2, SIDE - 101, SIDE - 15]
        more = {f'{a:.0f},{b:.0f}': (a, b) for a in mids for b in mids if (a, b) not in spots.values()}
        # which screen: a repeat in what a plain fit leaves over
        T, on = self.T.reshape(-1, 3), self.on.ravel()
        u, v = base.middles(np.ones((SIDE, SIDE), bool))
        self.curve_and_light(spots)
        X = base.around(rd.img, rd.pl, u, v, reach=1.5, K=9)
        self.Z = self.talk.squeeze(X, on, 110)
        f, far = self.talk.find_phase(T - self.talk.two_halves(self.Z, T, on, 1e-4), self.Z, on)
        self.f = float(f) if far > 3 else None
        self.say(f'a repeat of {f:.4f} cycles a cell stands out {far:.1f} times (3 needed)')
        self.light = self.plain_light()
        score, self.glass, left, apart = pick_screen(self.light, rd.pl, self.pal, self.f, self.say, spots['middle'], rd.processed)
        near = min(MACS, key=lambda r: abs(r - self.glass[1])) if self.f else None
        out['screen'] = dict(repeat_cycles_a_cell=self.f and round(self.f, 4), stands_out=round(float(far), 1), shrinks_the_page=self.f is not None,
                             real_pixels_to_a_page_pixel=round(self.glass[1], 3) if self.f else None, looks_like=MACS[near] if self.f and abs(near - self.glass[1]) < .004 else self.glass[0])
        # the 25 places
        first = [self.one(spots['middle'], p) for p in range(3)]
        sharp = [float(np.median([r['q'][3] for r in first]))] * 3
        wide = float(first[1]['q'][:2].mean())
        self.sharp = [float(np.clip(s, 0, 1.2)) for s in sharp]
        self.fits, self.all = {}, []
        for n, w in {**spots, **more}.items():
            R = Region(self.light, rd.pl, self.pal, *w)
            if R.inside < .6 or len(R.x) < 500:
                continue
            R.show(self.glass)
            r = {p: R.fit(p, [wide + .8, wide + .8, 0, self.sharp[p]], rounds=12, sharp=False) for p in ((1, 0, 2) if n in spots else (1,))}
            self.all.append((n, R, r))
            if n in spots:
                self.fits[n] = (R, r)
        self.say(f'{len(self.all)} places measured, sharpening {np.round(self.sharp, 2).tolist()}')
        out['regions'] = {n: self.tell(n, *self.fits[n]) for n in spots if n in self.fits}
        self.lens_or_hand()

    def one(self, where, p, half=9):
        R = Region(self.light, self.rd.pl, self.pal, *where, half=half)
        R.show(self.glass)
        return R.fit(p, sharp=self.rd.processed)

    def plain_light(self):
        """Light at every camera pixel, evened, not averaged."""
        rd = self.rd
        s, rd.soften = rd.soften, 0
        L = rd.light(rd.v)
        rd.soften = s
        return L

    def curve_and_light(self, spots):
        """The curve from the numbers in the file to light: for each number, the light that the small model says was there."""
        rd = self.rd
        if not rd.processed:
            rd.curve = None
            return
        fine = np.linspace(0, 1, 257)
        for turn in range(2):
            L = self.plain_light()
            now, seen = [], [[] for _ in range(3)]
            for n, w in spots.items():
                R = Region(L, rd.pl, self.pal, *w, half=8, most=4000)
                if R.inside < .6 or len(R.x) < 500:
                    continue
                R.show(('plain', 0, 0, 0))
                for p in range(3):
                    r = R.fit(p, rounds=8)
                    seen[p].append((r['pred'] * rd.even[R.y, R.x, p], rd.v[R.y, R.x, p], r['left']))
            val = []
            for p in range(3):
                light, num = [np.concatenate([s[k] for s in seen[p]]) for k in (0, 1)]
                cuts = np.quantile(light, np.linspace(0, 1, 26))
                k = np.clip(np.searchsorted(cuts, light, side='right') - 1, 0, 24)
                a, b = [np.bincount(k, q, 25) / np.maximum(np.bincount(k, minlength=25), 1) for q in (light, num)]
                b = np.maximum.accumulate(b) + np.arange(25) * 1e-5
                steep = np.clip(np.diff(a) / np.diff(b), 0, 6)             # where the photo hardly rises any more the light can't be told
                a = np.r_[a[0], a[0] + np.cumsum(steep * np.diff(b))]
                a = np.maximum(a, 0)
                lo = np.maximum(a[0] - (b[0] - fine) * steep[:3].mean(), 0) * (fine < b[0])
                hi = (a[-1] + (fine - b[-1]) * np.median(steep[-4:])) * (fine > b[-1])
                val.append(np.where(fine < b[0], np.minimum(lo, a[0] * fine / max(b[0], 1e-3) + 1e-4), np.where(fine > b[-1], hi, np.interp(fine, b, a))))
            rd.curve = (fine, np.maximum.accumulate(np.maximum(np.stack(val), 1e-4), axis=1))
            rd.level_out()
        self.say('tone curve from the true cells')

    def tell(self, n, R, r):
        """What one part's fits say, in numbers a reader of the JSON can use."""
        rd = self.rd
        q = r[1]['q']
        w, V = np.linalg.eigh(np.array([[q[0], q[2]], [q[2], q[1]]]))
        y0, y1, x0, x1 = R.box
        raw = rd.v[y0:y1, x0:x1].reshape(-1, 3)[R.all]
        top = [round(float(np.mean(raw[:, p] >= (.992 if rd.processed else .985))), 4) for p in range(3)]
        noise, flat = {}, []
        for p in range(3):
            pred, res = r[p]['pred'], r[p]['res']
            rel = (pred - r[p]['dark']) / r[p]['white']
            for k, (a, b) in dict(dark=(-1, .2), middle=(.4, .6), bright=(.8, 2)).items():
                on = (rel > a) & (rel < b)
                noise.setdefault(k, []).append(round(float(res[on].std() / r[p]['white']), 4) if on.sum() > 30 and r[p]['white'] > .3 else None)
            # does the photo go on rising up to where the page is brightest?  Where it stops, as a share of white (about .95: it doesn't stop)
            own, y = r[p]['own'][:, p], pred + res
            k = np.argsort(own)
            own, y = [np.array([part.mean() for part in np.array_split(x[k], 25)]) for x in (own, y)]
            y = np.maximum.accumulate(y)
            full = y[0] + .93 * (np.mean(y[-2:]) - y[0])
            flat.append(round(float(np.interp(full, y + np.arange(25) * 1e-9, own / own[-1])), 2))
        # small differences between neighbouring cells against big ones.  Blur and grain treat both alike
        P, Y = np.stack([r[p]['pred'] / r[p]['white'] for p in range(3)], -1), np.stack([(r[p]['pred'] + r[p]['res']) / r[p]['white'] for p in range(3)], -1)
        mid = (np.abs(R.u % 1 - .5) < .35) & (np.abs(R.v % 1 - .5) < .35)
        a, b = (R.v[mid] - R.i0).astype(int), (R.u[mid] - R.j0).astype(int)
        cnt = np.bincount(a * R.n + b, minlength=R.n ** 2)
        d, e = [np.stack([np.bincount(a * R.n + b, z[mid, p], R.n ** 2) for p in range(3)], -1) / np.maximum(cnt, 1)[:, None] for z in (P, Y)]
        d, e, cnt = d.reshape(R.n, R.n, 3), e.reshape(R.n, R.n, 3), cnt.reshape(R.n, R.n)
        pairs = [[np.diff(z, axis=ax).reshape(-1, 3)[(np.minimum(*np.split(np.stack([cnt[1:], cnt[:-1]] if ax == 0 else [cnt[:, 1:], cnt[:, :-1]]), 2)) > 2).ravel()] for ax in (0, 1)] for z in (d, e)]
        d, e = [np.concatenate(z) for z in pairs]
        size = np.linalg.norm(d, axis=1)
        gain = [float((d[on] * e[on]).sum() / (d[on] ** 2).sum()) for on in (size < np.quantile(size, .25), size > np.quantile(size, .75))] if len(d) > 100 else [1, 1]
        small = round(gain[0] / gain[1], 2)
        mixes = np.stack([r[p]['mix'] / r[p]['white'] for p in range(3)])
        return dict(camera_pixels_to_a_cell=round(float(np.sqrt(abs(np.linalg.det(R.J)))), 2), soft_most=round(float(np.sqrt(w[1])), 2), soft_least=round(float(np.sqrt(w[0])), 2),
                    soft_way_degrees=round(float(np.degrees(np.arctan2(V[1, 1], V[0, 1])) % 180)), soft_red_green_blue=[round(float((r[p]['q'][0] * r[p]['q'][1] - r[p]['q'][2] ** 2) ** .25), 2) for p in range(3)],
                    noise_share_of_white=noise, not_explained=[round(r[p]['left'], 3) for p in range(3)], top_of_scale=top, stops_rising_at=flat, small_differences_kept=small,
                    leak=np.round(mixes, 2).tolist() if min(r[p]['white'] for p in range(3)) > .5 and min(flat) > .6 else None, light=np.round(rd.lightness(np.array([R.u0]), np.array([R.v0]))[0] / rd.lightness(np.array([SIDE / 2]), np.array([SIDE / 2]))[0], 2).tolist(),
                    red_blue_apart=round(float(np.hypot(*(r[0]['slip'] - r[2]['slip']))), 2))

    def lens_or_hand(self):
        """Shake smears every part the same way by the same length.  A lens is soft by the distance from its axis, and along or across that line."""
        H, W = self.rd.v.shape[:2]
        A, b, wt = [], [], []
        for n, R, r in self.all:
            q = r[1]['q']
            X, Y = (R.mx - W / 2) / 2000, (R.my - H / 2) / 2000
            r2 = X * X + Y * Y
            iso, w = [1, r2, r2 * r2, X, Y], 1 / (.15 + .15 * (q[0] + q[1]))
            A += [np.array(iso + [X * X, 1, 0]) * w, np.array(iso + [Y * Y, -1, 0]) * w, np.array([0] * 5 + [X * Y, 0, 1]) * w * 1.4]
            b += [q[0] * w, q[1] * w, q[2] * w * 1.4]
        if len(self.all) < 9:
            return
        A, b = np.array(A), np.array(b)
        reg = np.diag([0, .03, .03, .1, .1, .1, 0, 0])
        for _ in range(8):
            left = np.abs(b - A @ np.linalg.lstsq(np.r_[A, reg], np.r_[b, np.zeros(8)], rcond=None)[0]) if len(wt) else np.zeros(len(b))
            wt = 1 / np.maximum(1, left / (1.5 * np.median(left) + 1e-6))
            c = np.linalg.lstsq(np.r_[A * np.sqrt(wt)[:, None], reg], np.r_[b * np.sqrt(wt), np.zeros(8)], rcond=None)[0]
        self.lens = c
        half = np.hypot(c[6], c[7])
        smear = np.sqrt(2 * half)
        f = self.focal()
        at35 = (f * np.tan(np.radians(35)) / 2000) ** 2
        var = lambda r2: c[0] + c[1] * r2 + c[2] * r2 * r2 + c[5] * r2 / 2 - half
        corner = [((R.mx - W / 2) ** 2 + (R.my - H / 2) ** 2) / 4e6 for _, R, _ in self.all]
        self.out['softness'] = dict(lens_middle=round(float(np.sqrt(max(var(0), 0))), 2), lens_at_35_degrees=round(float(np.sqrt(max(var(min(at35, max(corner))), 0))), 2),
                                    lens_at_the_corners=round(float(np.sqrt(max(var(max(corner)), 0))), 2), shake_spread=round(float(smear), 2), shake_length=round(float(smear * np.sqrt(12)), 1),
                                    shake_way_degrees=round(float(np.degrees(.5 * np.arctan2(c[7], c[6])) % 180)), one_side_softer=round(float(np.hypot(c[3], c[4]) * np.sqrt(max(corner)) / max(var(max(corner)), 1)), 2),
                                    sharpening=[round(s, 2) for s in self.sharp])

    def focal(self):
        """The lens's focal length in camera pixels: from the file, or as the 0.5x camera of ../nearer/close.py has it."""
        W, H = self.out['file']['size']
        eq = self.out['file'].get('focal_as_35mm')
        self.focal_from_file = bool(eq)
        return eq / 34.615 * max(W, H) if eq else 1586 * max(W, H) / 4032

    # -------------------------------------------------------------------------------------------- 4 bits
    def carried(self):
        """How many of the bits the photo carries in each of the nine parts, if the reader had learnt from all true cells of the other half:
        judging each cell from the photo alone, and with the true colours of its 24 neighbours known.  The reader can't have the
        second; judging cells together, as it does, it gets somewhere between the two."""
        gray, lay = self.cellcode.gray, self.lay
        if self.codes[self.name]['side'] != SIDE:
            return
        T, on = self.T.reshape(-1, 3), self.on.ravel()
        F = self.talk.with_phase(self.Z, self.f, 60)
        R = 2
        P = np.pad(self.T, ((R, R), (R, R), (0, 0)))
        near = np.stack([P[R + a:R + a + SIDE, R + b:R + b + SIDE, c] for a in range(-R, R + 1) for b in range(-R, R + 1) for c in range(3) if (a, b) != (0, 0)], -1).reshape(SIDE * SIDE, -1).astype(np.float32)
        F = np.concatenate([F, near * 3], 1)
        n1 = F.shape[1] - near.shape[1]
        I, J = np.divmod(np.arange(SIDE * SIDE), SIDE)
        half = np.random.default_rng(1).integers(0, 2, SIDE * SIDE)
        sums, count = np.zeros(2), 0
        each = {}
        for n, (_, _, j, i) in self.names.items():
            mine = (I // 125 == i) & (J // 125 == j) & ~lay.frame.ravel()
            use = np.flatnonzero(mine & on)
            part = float(len(use) / mine.sum())
            got = [0.0, 0.0]
            if len(use) > 3000:
                Y = np.zeros((2, SIDE * SIDE, 3), np.float32)
                for h in (0, 1):
                    l, q = use[half[use] != h], use[half[use] == h]
                    mx, mt = F[l].mean(0), T[l].mean(0)
                    A = F[l] - mx
                    G, B = (A.T @ A).astype(np.float64), (A.T @ (T[l] - mt)).astype(np.float64)
                    for k, w in enumerate((n1, len(G))):
                        g = G[:w, :w] + 2e-3 * np.trace(G) / len(G) * np.eye(w)
                        Y[k, q] = (F[q][:, :w] - mx[:w]) @ np.linalg.solve(g, B[:w]).astype(np.float32) + mt
                for k in (0, 1):
                    got[k] = float(np.mean([share(Y[k, use, c], T[use, c], lay.M[c], gray(lay.b[c])[0]) for c in range(3) for _ in range(lay.b[c])]))
            each[n] = dict(cell_by_cell=round(got[0] * part, 3), neighbours_known=round(got[1] * part, 3), cells_in_the_photo=round(part, 3))
            sums += np.array(got) * part * mine.sum(); count += mine.sum()
        need = lay.rate
        self.out['bits_carried'] = dict(needed=need, cell_by_cell=round(float(sums[0] / count), 3), neighbours_known=round(float(sums[1] / count), 3), parts=each)
        self.say(f'bits carried: {sums[0] / count:.3f} cell by cell, {sums[1] / count:.3f} if the neighbours were known, {need} needed')

    # -------------------------------------------------------------------------------------------- bands, and how the phone was held
    def bands(self):
        """Light that goes up and down along the photo's rows or columns, and the same way in three strips side by side: what is left of
        the light falling off is not the same in the middle strip as in the outer ones."""
        rd, base = self.rd, self.base
        u, v = base.middles(self.on)
        x, y = rd.pl(u, v, 1)
        img = np.stack([ndi.map_coordinates(rd.img[:, :, p], [y, x], order=1) for p in range(3)], -1)
        P = np.pad(self.T, ((1, 1), (1, 1), (0, 0)))
        i, j = np.nonzero(self.on)
        A = np.stack([P[i + 1 + a, j + 1 + b, c] for a in (-1, 0, 1) for b in (-1, 0, 1) for c in range(3)] + [np.ones(len(i))], -1)
        pred = A @ np.linalg.lstsq(A, img, rcond=None)[0]
        res = {}
        for way, at, other in (('across the photo, one above the other', y, x), ('down the photo, side by side', x, y)):
            k, strip = (at // 24).astype(int), np.searchsorted(np.quantile(other, [1 / 3, 2 / 3]), other)
            n, b = k.max() + 1, []
            for h in range(3):
                l = strip == h
                b.append(np.bincount(k[l], (img[l] * pred[l]).sum(1), n) / np.maximum(np.bincount(k[l], (pred[l] ** 2).sum(1), n), 1e-9))
            ok = np.min([np.bincount(k[strip == h], minlength=n) for h in range(3)], 0) > 40
            b = [np.log(np.maximum(q[ok], .1)) for q in b]
            b = [q - ndi.gaussian_filter1d(q, 14) for q in b]
            both = float(min(np.mean(b[0] * b[1]), np.mean(b[1] * b[2]), np.mean(b[0] * b[2])))
            size = 2 * np.sqrt(2 * max(both, 0))
            S = np.abs(np.fft.rfft(b[0] + b[1] + b[2])) ** 2
            S[:2] = 0
            res[way] = dict(size=round(float(size), 4), px_a_band=round(24 * int(ok.sum()) / max(1, int(np.argmax(S)))))
        a, b = res.values()                                                # what is left of the light falling off looks alike both ways; bands don't
        a['sure'], b['sure'] = bool(a['size'] > max(.012, 2 * b['size'])), bool(b['size'] > max(.012, 2 * a['size']))
        self.out['bands'] = res

    def pose(self):
        """Tilt, turn, distance and place, as ../nearer/close.py names them."""
        rd = self.rd
        W, H = self.out['file']['size']
        f = self.focal()
        g = np.linspace(5, SIDE - 5, 12)
        u, v = [q.ravel() for q in np.meshgrid(g, g)]
        x, y = np.mean([np.stack(rd.pl(u, v, p)) for p in range(3)], 0)
        xc, yc, half2 = x - (W - 1) / 2, y - (H - 1) / 2, (W * W + H * H) / 4

        def model(q):
            tx, ty, rot = q[:3]
            Rz = np.array([[np.cos(rot), -np.sin(rot), 0], [np.sin(rot), np.cos(rot), 0], [0, 0, 1]])
            Rx = np.array([[1, 0, 0], [0, np.cos(tx), -np.sin(tx)], [0, np.sin(tx), np.cos(tx)]])
            Ry = np.array([[np.cos(ty), 0, np.sin(ty)], [0, 1, 0], [-np.sin(ty), 0, np.cos(ty)]])
            X = np.stack([u - SIDE / 2, v - SIDE / 2, 0 * u], -1) @ (Ry @ Rx @ Rz).T + np.array([q[3], q[4], q[5] * 300])
            k = 1 + q[6] * (xc * xc + yc * yc) / half2
            return np.concatenate([f * X[:, 0] / X[:, 2] - xc * k, f * X[:, 1] / X[:, 2] - yc * k])
        cx, cy = rd.pl.coarse(np.array([SIDE / 2, SIDE / 2 + 1]), np.array([SIDE / 2] * 2))
        turn = np.arctan2(cy[1] - cy[0], cx[1] - cx[0])
        best = min((least_squares(model, [a, b, turn, (cx[0] - W / 2) / self.m, (cy[0] - H / 2) / self.m, f / self.m / 300, 0], x_scale=[.05, .05, .05, 5, 5, .1, .01], loss='soft_l1', f_scale=2) for a, b in ((.03, .03), (-.03, -.03))), key=lambda s: s.cost)
        q = best.x
        ends = {n: round(float(np.sqrt(abs(np.linalg.det(np.linalg.lstsq(np.array([[-1, 0], [1, 0], [0, -1], [0, 1.]]), np.stack(rd.pl(np.array([a - 1, a + 1, a, a]), np.array([b, b, b - 1, b + 1.]), 1), -1) - np.stack(rd.pl(np.array([a] * 4), np.array([b] * 4), 1), -1), rcond=None)[0])))), 2) for n, (a, b, _, _) in self.names.items()}
        self.out['held'] = dict(camera_pixels_to_a_cell=ends, tilt_degrees=round(float(np.degrees(np.arccos(np.cos(q[0]) * np.cos(q[1])))), 1), tiltx=round(float(np.degrees(q[0])), 1), tilty=round(float(np.degrees(q[1])), 1),
                                rotate=round(float(np.degrees(q[2])), 1), shiftx=round(float(q[3]), 1), shifty=round(float(q[4]), 1), distance_cells=round(float(q[5] * 300)), m=round(f / (float(q[5]) * 300), 2),
                                lens_bend=round(float(q[6]), 4), fits_to_px=round(float(np.sqrt(np.mean(best.fun ** 2))), 2), focal_pixels=round(f), focal_from_the_file=self.focal_from_file)


def share(y, t, M, G):
    """The share of the bits that answers y carry about the levels t (0 to 1, M of them), each level's answers taken as a bell curve."""
    k = np.round(t * (M - 1)).astype(int)
    mu = np.array([y[k == a].mean() for a in range(M)])
    va = np.array([y[k == a].var() for a in range(M)])
    va = .7 * va + .3 * va.mean()
    best = 0
    for wide in (1.0, 1.3):
        d = np.exp(-(y[:, None] - mu) ** 2 / (2 * va * wide) - .5 * np.log(va)) + 1e-9
        total = 0
        for b in range(int(np.log2(M))):
            one = (G >> b) & 1 == 1
            right = np.where(one[k], d[:, one].sum(1), d[:, ~one].sum(1))
            total += 1 + np.mean(np.log2(right / d.sum(1)))
        best = max(best, total / np.log2(M))
    return best


# ------------------------------------------------------------------------------------------------ 5 the verdict

# What pretend photos of p100 have stood and what they have not (all SIMULATED; entries of ../../log.md).
LIMITS = dict(
    needed='0.67 of the bits is the least p100 can be read with (E46). Pretend photos were read with 0.51 at the first look, because the reader then judges cells together (E47).',
    lens='A lens blur of 2.0 in the middle and 3.0 at 35 degrees was read on an exact Mac, 2.5 and 3.5 was not; a Mac at its usual setting was read at 1.6 and 2.6 (E47). With another pretend camera 1.35 and 3.3 at 45 degrees was read, just, and 1.55 and 3.8 was not (E51).',
    shake='A smear of 6.8 camera pixels was read with an ordinary lens blur (E51), and one of 19 with a sharp lens (explain/results.txt). How much more a code stands is not known.',
    blown='With 0.1% of the sensor full the photo was read, with 2.2% full, all in the middle, it was not (E51).',
    noise='Noise of 2.0 to 2.5% where the screen is white was read on a tablet, a phone and an exact Mac, and 1 time in 2 on a Mac at its usual setting (E53). 3.5% was not read on a Mac at its usual setting (E44).',
    near='p100 was read at 5.2 to 6.6 camera pixels to a cell (E46, E51). Nobody has tried it below that. Computed, 3 to a cell still holds enough if everything else is good (nearer/budget.txt).',
    shrink='A Mac at its usual setting carried 0.73 to 0.80 where the others carried 0.80 to 0.91 (E46, E51), and at 1/120 of a second one photo was read 1 time in 2, three together 3 times in 3 (E53).',
    cut='A code with a corner outside the photo cannot be read (E46).')

# Measured by this tool -> what the pretend cameras were set to.  From the pretend photos of results.txt.
def as_set(measured):
    """The blur that ../nearer/close.py was given, for what is measured here: the phone's own processing adds the rest."""
    return float(np.sqrt(max(measured ** 2 * AS_SET[0] - AS_SET[1], 0.0)))


AS_SET = (.80, .40)


def noise_as_set(measured):
    """The noise that ../nearer/close.py was given.  Saving the photo leaves .05 by itself, so noise under about .015 can't be told."""
    return float(np.sqrt(max(measured ** 2 - .05 ** 2, 0)) / 2.35)


OTHERS = dict(p100='nearer/read.py', k100='final/read.py', two100='finer/read.py', four200='finer/read.py')


def verdict(o, read=None):
    """One cause, how sure, and what to change.  Every cause gets a number: 1 is the limit in LIMITS."""
    s, bits, parts = o.get('softness') or {}, o.get('bits_carried') or {}, o.get('regions') or {}
    found, causes = o.get('found'), {}
    if not found:
        hint = o.get('front_says') or {}
        if 'cut off' in hint.get('say', ''):
            sides = hint['say'].replace('cut off at the ', '')
            return dict(read=read, cause='cut off', sure='likely', why=f'No code was found, but something big and dark runs into the photo\'s edge ({sides}).', change=BACK, causes={}, limit=LIMITS['cut'])
        return dict(read=read, cause='no code found', sure='a guess', why='Neither the frame nor the cells of any code on the page were found. The code may not be in the photo, or be far too small, or too blurred.',
                    change='Give the four corners by hand with --corners if you can see the code in the photo. Otherwise take the photo again, with the code filling three quarters of its short side.', causes={}, limit=None)
    m = o['held']['camera_pixels_to_a_cell']['middle'] if o.get('held') else o.get('m', 6)
    if o.get('cut_off'):
        causes['cut off'] = 9.0
    elif min(o['room_px'].values()) < 3 * m:
        causes['cut off'] = 1.1
    causes['too far'] = float(np.clip((4.2 / m) ** 2, 0, 9)) if m < 5 else 0.0
    shrunk = (o.get('screen') or {}).get('shrinks_the_page')
    lens_limit = (1.8, 3.0) if shrunk else (2.25, 3.4)
    if s:
        mid, edge, shake = as_set(s['lens_middle']), as_set(s['lens_at_the_corners']), s['shake_spread']
        scale = 6 / m if m > 3 else 2                                      # what counts is the blur against a cell
        causes['soft everywhere'] = (mid * scale / lens_limit[0]) ** 2
        if causes['soft everywhere'] < 1:
            causes['soft at the edges'] = (edge * scale / (lens_limit[1] + .4)) ** 2
        causes['shake'] = (shake * scale / 6.5) ** 2                     # a spread of 5.6 was read, so the limit is somewhere above it
    if parts:
        stop = {n: min(r['stops_rising_at']) for n, r in parts.items()}
        causes['blown out'] = float((1 - min(stop.values())) / .52)
        o['blown_parts'] = [n for n in parts if stop[n] < .7]
        noise = np.median([r['noise_share_of_white']['middle'][1] for r in parts.values() if r['noise_share_of_white']['middle'][1]] or [0])
        causes['too dark or noisy'] = float(noise / NOISE_LIMIT[1 if shrunk else 0])
        causes["the phone's own processing"] = float(np.clip((1 - np.median([r['small_differences_kept'] for r in parts.values()])) / .2, 0, 5))
    if shrunk:
        causes['the screen shrinks the page'] = 1.0
    causes = {k: round(float(v), 2) for k, v in sorted(causes.items(), key=lambda t: -t[1])}
    first, second = (list(causes) + [None])[0], (list(causes) + [None, None])[1]
    a, b = causes[first], causes.get(second, 0)
    carry = bits.get('cell_by_cell')
    between = (carry + bits['neighbours_known']) / 2 if carry else None    # the reader gets something between the two
    fine = carry is not None and (carry > bits['needed'] + .04 or between > bits['needed'] + .08)
    near = f' What comes nearest to its limit: {first}.' if first and a >= .5 else ''
    why, change = '', ''
    if first != 'cut off' and fine and a < 1.5 and read is not True and not (read is False and shrunk and carry < bits['needed'] + .15):
        if read is None:
            why = f'The photo carries {carry:.2f} of the bits when each cell is judged by itself and {bits["neighbours_known"]:.2f} if its neighbours were known, and {bits["needed"]:.2f} is needed. '
            why += ('Nothing in the photo itself is past a limit. But this screen shrinks the page, which leaves little to spare, so it may be read or not.' if shrunk
                    else 'If the reader fails on it, the fault is more likely the reader\'s than the photo\'s.') + near
            return dict(read=None, cause='none seen', sure='a guess' if shrunk else 'likely', causes=causes, limit=LIMITS['shrink' if shrunk else 'needed'], why=why,
                        change='Take three photos of this screen, or pick the display setting that the page names.' if shrunk else 'Nothing. Keep this photo and look into the reader.')
        return dict(read=False, cause="can't tell", sure='no', causes=causes, limit=LIMITS['needed'],
                    why=f'Learnt from the true cells, the photo carries {carry:.2f} to {bits["neighbours_known"]:.2f} of the bits, {bits["needed"]:.2f} is needed, and yet the reader did not read it. So something may have misled the reader: places, light or colours. Look at reader_places_off_cells in the JSON (a thirtieth of a cell is what it needs).' + near,
                    change='Nothing in the next photo. Keep this one and look into the reader.')
    if a < (.6 if read else 1):
        return dict(read=read, cause='read, nothing wrong' if read else "can't tell", sure='sure' if read else 'no', causes=causes, limit=None,
                    why='' if read else 'Nothing measured here is past what pretend photos have stood.' + near + ' ' + (f'The photo carries {carry:.2f} to {bits["neighbours_known"]:.2f} of the bits.' if carry else ''),
                    change='Nothing.' if read else 'Take three photos and read them together. Send this one for a closer look.')
    say = SAYS[first](o, s, parts)
    short = carry is None or between < bits['needed']
    sure = 'sure' if first == 'cut off' and a > 5 else 'likely' if a >= 1.12 and b < .75 * a and short and first != "the phone's own processing" else 'a guess'       # nothing in the log says how much of that a code stands
    if b >= .75 * a and b >= .9:
        say = (say[0] + f' Close behind: {second}.', say[1])
    return dict(read=read, cause=first, sure=sure, why=say[0], change=say[1], limit=LIMITS.get(WHICH[first]), causes=causes)


NOISE_LIMIT = (.13, .10)                                                 # what this tool measures at the limits above: (exact screens, a Mac that shrinks the page)
WHICH = {'cut off': 'cut', 'too far': 'near', 'soft everywhere': 'lens', 'soft at the edges': 'lens', 'shake': 'shake', 'blown out': 'blown', 'too dark or noisy': 'noise', "the phone's own processing": '', 'the screen shrinks the page': 'shrink'}
BACK = 'Move the phone back a little, or over, until white page shows on all four sides of the code.'


def _cut(o, s, p):
    c = o.get('cut_off')
    if not c:
        side = min(o['room_px'], key=o['room_px'].get)
        return f"The code is whole, but only {o['room_px'][side]} camera pixels of page lie beside it at the {side}, and the reader needs some white there.", BACK
    return f"The code runs out of the photo at the {', '.join(c['sides'])}: {100 * c['share_of_cells_outside']:.0f}% of its cells are not in it.", BACK


SAYS = {
    'cut off': _cut,
    'too far': lambda o, s, p: (f"A cell is only {o['held']['camera_pixels_to_a_cell']['middle']:.1f} camera pixels wide.", 'Go nearer, until the code fills three quarters of the photo\'s short side. Use the 0.5x camera.'),
    'soft everywhere': lambda o, s, p: (f"The whole picture is soft, the middle too: a point spreads by {s['lens_middle']:.1f} camera pixels in the middle and {s['lens_at_the_corners']:.1f} at the corners, much the same in every direction. That is focus, or a dirty lens.",
                                        'Wipe the lens, tap the middle of the code to focus, and wait until it looks sharp before taking the photo.'),
    'soft at the edges': lambda o, s, p: (f"The middle is sharp enough ({s['lens_middle']:.1f} camera pixels) but the corners are not ({s['lens_at_the_corners']:.1f})." + (' One side is softer than the other, as when the phone is tipped.' if s['one_side_softer'] > .3 else ' All corners alike, so it is the lens.'),
                                          'Hold the phone flat to the screen.' if s['one_side_softer'] > .3 else 'Go back a little, so that the code\'s corners lie nearer the middle of the photo.'),
    'shake': lambda o, s, p: (f"Everything is smeared the same way, {s['shake_length']:.0f} camera pixels long at {s['shake_way_degrees']} degrees (0 is across, 90 is down). A lens doesn't do that.", 'Rest the phone or your hands on something, and turn the screen to full brightness so that the photo is open for less time.'),
    'blown out': lambda o, s, p: (f"The brightest cells came out alike, as plain white, in: {', '.join(o.get('blown_parts') or ['the middle'])}. In the worst of them, everything above {100 * min(min(r['stops_rising_at']) for r in p.values()):.0f}% of white looks the same.", 'After tapping to focus, drag the sun beside the focus box down until the middle shows colours, not white.'),
    'too dark or noisy': lambda o, s, p: ('The photo is grainy: what is left over once blur and colours are accounted for is too big.', 'Turn the screen to full brightness, and hold still.'),
    "the phone's own processing": lambda o, s, p: (f"Small differences between neighbouring cells came out weaker than big ones ({np.median([r['small_differences_kept'] for r in p.values()]):.2f} of what they should be). Blur and grain treat both alike, so a program may have smoothed them away.", 'Take a raw photo (ProRAW), or use a camera app that can switch the processing off.'),
    'the screen shrinks the page': lambda o, s, p: (f"The screen has {o['screen']['real_pixels_to_a_page_pixel']} real pixels to a page pixel, so cells are blended into each other before the photo is taken. Looks like {o['screen']['looks_like']}.", 'Pick the display setting that the page names, or take three photos and read them together.')}


# ------------------------------------------------------------------------------------------------ 6 the same photo again, pretended

def again(o):
    """What to give ../nearer/close.py for a pretend photo like this one."""
    h, s = o.get('held'), o.get('softness')
    if not h or not s:
        return None
    screen = {'plain': 'exact', 'lcd': 'exact', 'diamond': 'phone'}.get(o['screen']['looks_like'], 'usual')
    cell = dict(exact=.2268, usual=.1975, phone=.1657)[screen]
    t = o['file'].get('seconds_open') or 1 / 120
    noise = np.median([r['noise_share_of_white']['middle'][1] for r in o['regions'].values() if r['noise_share_of_white']['middle'][1]] or [0])
    set_ = dict(m=h['m'], mid=max(.3, round(as_set(s['lens_middle']), 2)), side=max(.3, round(as_set(s['lens_at_35_degrees']), 2)), tiltx=h['tiltx'], tilty=h['tilty'], rotate=h['rotate'], shiftx=h['shiftx'], shifty=h['shifty'],
                noise=round(max(.012, noise_as_set(noise)), 3), time=round(float(t), 5), speed=round(float(s['shake_spread'] * np.sqrt(2) * cell / (h['m'] * t)), 1) if s['shake_spread'] > .6 else 0.0)
    if o['file']['kind'] != 'raw':
        set_['sharpen'] = round(float(np.mean(s['sharpening'])), 1)
    if (h.get('focal_pixels') or 1586) != 1586 and o['file']['size'][0] >= 4000:
        set_['f'] = h['focal_pixels']
    if o.get('blown_parts'):
        set_['white'] = round(float(1 / min(min(r['stops_rising_at']) for r in o['regions'].values())), 1)
    if o['screen']['shrinks_the_page']:
        set_['rescale'] = round(o['screen']['real_pixels_to_a_page_pixel'] / 2, 4)
    return dict(command=f"python3 nearer/close.py {o['code']} photo.heic truth.bin {screen} wide " + ' '.join(f'{k}={v}' for k, v in set_.items()), settings=set_, screen=screen,
                note='mid, side, noise and speed are worked back from pretend photos (results.txt), so they are rough: a blur to about 0.4, noise to about a half. The screen\'s own size is a guess, because a photo does not show it.')


# ------------------------------------------------------------------------------------------------ words

def words(o):
    f, L = o['file'], []
    P = L.append
    P(f"{o['photo']}")
    opened = f['seconds_open'] and f"open 1/{round(1 / f['seconds_open'])} s"
    P('  The file: ' + ', '.join(str(x) for x in (f['phone'] or 'does not name the phone', f['lens'], opened, f['iso'] and f"ISO {f['iso']}", f.get('size') and f"{f['size'][0]} x {f['size'][1]}", f['kind'], f"{f['file_bytes'] / 1e6:.1f} MB") if x) + '.')
    P({True: '  IT HOLDS A POSITION. Do not commit or push this file. ../../photos/README.md says how to take photos without one.', None: '  Whether it holds a position could not be checked (../../chart/place.py). Do not commit it until it can.',
       False: '  It holds no position that ../../chart/place.py knows how to find.'}[f['holds_a_position']])
    v = o['verdict']
    if o.get('found'):
        P(f"  The code: {o['code']} ({o['bytes']:,} bytes), found {o['found_how']}." + (f" It is read by {OTHERS.get(o['code'], 'read.py')}, not by nearer/read.py." if o['code'] != 'p100' else ''))
        if o.get('held'):
            h = o['held']; c = h['camera_pixels_to_a_cell']
            P(f"  Held: {c['middle']} camera pixels to a cell in the middle, " + ', '.join(f"{c[n]} {n}" for n in ('top left', 'top right', 'bottom left', 'bottom right') if n in c) + f". Tipped by {h['tilt_degrees']} degrees, turned by {h['rotate']}.")
        P(f"  Cut off: {', '.join(o['cut_off']['sides']) if o['cut_off'] else 'no'}. Page beside the code, in camera pixels: " + ', '.join(f'{k} {n}' for k, n in o['room_px'].items()) + '.')
    if o.get('softness'):
        s = o['softness']
        P(f"  How soft (spread of a point, camera pixels): lens {s['lens_middle']} in the middle, {s['lens_at_35_degrees']} at 35 degrees out, {s['lens_at_the_corners']} at the corners. Shake: a smear of {s['shake_length']} at {s['shake_way_degrees']} degrees" + (' (under 3 can\'t be told from none).' if s['shake_length'] < 3 else '.'))
        P('  Part by part, green first look (soft: along and across, camera pixels; grain: share of white at dark, middle, bright; blown: share of pixels at the top of the scale, red green blue; rises to: above this share of white everything looks alike, about .9 is good; light: against the middle; bits: cell by cell, and if the neighbours were known):')
        for n, r in o['regions'].items():
            b = (o.get('bits_carried') or {}).get('parts', {}).get(n)
            g = lambda x: '-' if x is None else f'{x:.2f}'
            P(f"    {n:13s} soft {r['soft_most']:.1f} x {r['soft_least']:.1f}  grain {' '.join(g(r['noise_share_of_white'][k][1]) for k in ('dark', 'middle', 'bright'))}  blown {' '.join(f'{100 * t:.1f}%' for t in r['top_of_scale'])}  rises to {min(r['stops_rising_at']):.2f}  light {r['light'][1]:.2f}" + (f"  bits {b['cell_by_cell']:.2f} to {b['neighbours_known']:.2f}" if b else ''))
        mid = o['regions'].get('middle')
        if mid and mid['leak']:
            P('  Colours leaking in the middle: ' + ', '.join(f"{100 * (1 - mid['leak'][c][c]):.0f}% of what {n} shows is not {n}" for c, n in enumerate(('red', 'green', 'blue'))) + '.')
        sc = o['screen']
        P(f"  The screen: " + (f"shrinks the page. Its pixels repeat against the cells {sc['repeat_cycles_a_cell']} times a cell, which fits {sc['real_pixels_to_a_page_pixel']} real pixels to a page pixel ({sc['looks_like']})." if sc['shrinks_the_page'] else 'no repeat of its pixels against the cells, so it draws the page exactly as far as can be seen.'))
        for way, b in o['bands'].items():
            if b['sure']:
                P(f"  Bands {way}: about {100 * b['size']:.1f}% from dark to bright, one every {b['px_a_band']} camera pixels. The screen flickers.")
        if not any(b['sure'] for b in o['bands'].values()):
            P('  Bands: none that can be told apart from the light falling off (it takes about 1.5%).')
        if o.get('reader_places_off_cells'):
            P(f"  Where the reader first puts the cells, from the known ones alone: off by {o['reader_places_off_cells']['typical']} of a cell, at worst {o['reader_places_off_cells']['worst']} (0.03 is what it needs in the end).")
    if o.get('bits_carried'):
        b = o['bits_carried']
        low = [n for n, q in b['parts'].items() if q['cell_by_cell'] < b['needed']]
        P(f"  Bits carried: {b['cell_by_cell']} judging cell by cell, {b['neighbours_known']} if the neighbours were known; {b['needed']} needed. The reader has come out between the two, or a little under the first." + (f" Under what is needed, cell by cell: {', '.join(low)}." if low and len(low) < 9 else ' Every part is under it, cell by cell.' if low else ' No part is under it.'))
    if v['read']:
        P(f"  VERDICT: read, by ../nearer/read.py. " + (f"What came nearest to spoiling it: {v['cause']} ({v['sure']}). {v['why']}" if v['cause'][:4] != 'read' else 'Nothing wrong with it.'))
    else:
        P(f"  VERDICT: {'not read' if v['read'] is False else 'not tried here (--read tries, for p100)'}. Most likely cause: {v['cause']} ({v['sure']}). {v['why']}")
    P(f"  Next photo: {v['change']}")
    if v.get('limit'):
        P(f"  Why there (simulated): {v['limit']}")
    if o.get('close_py'):
        P(f"  A pretend photo like this one: {o['close_py']['command']}")
    if not o.get('found'):
        P('  If you can see the code in the photo, give its four corners in pixels, going round: --corners x,y,x,y,x,y,x,y (they may lie outside the photo).')
    return '\n'.join(L)


def reads(path, log):
    """What ../nearer/read.py makes of it, in a program of its own.  -> (read or not, the shares of the bits it said it carried)"""
    import re
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, 'out.bin')
        p = subprocess.run([sys.executable, os.path.join(STILL, 'nearer', 'read.py'), path, out], capture_output=True, text=True)
        said = [float(x) for x in re.findall(r'(?:known cells carry|judged together:) ([\d.]+)', p.stdout)]
        if log:
            log(p.stdout[-1500:])
        return os.path.exists(out), said


def main():
    ap = argparse.ArgumentParser(description='Says what a photo of a code on show.html did to it.')
    ap.add_argument('photos', nargs='+')
    ap.add_argument('--json', help='also write everything measured to this file')
    ap.add_argument('--corners', help='x,y,x,y,x,y,x,y: the four corners of the code in the photo, if it is not found by itself (one photo only)')
    ap.add_argument('--read', action='store_true', help='also run nearer/read.py on it, to say whether it is read')
    ap.add_argument('--quiet', action='store_true', help='do not say what is being done')
    a = ap.parse_args()
    corners = [float(x) for x in a.corners.replace(' ', ',').split(',') if x] if a.corners else None
    if corners and (len(corners) != 8 or len(a.photos) > 1):
        sys.exit('--corners wants eight numbers, and one photo')
    log = None if a.quiet else lambda s: print(s, file=sys.stderr, flush=True)
    res = []
    for p in a.photos:
        o = explain(p, corners, log, a.read)
        res.append(o)
        print(words(o) + '\n', flush=True)
        if a.json:
            json.dump(res if len(a.photos) > 1 else o, open(a.json, 'w'), indent=1, default=lambda x: x.item() if hasattr(x, 'item') else str(x))


def explain(path, corners=None, log=None, read=False):
    look = Look(path, corners, log)
    o = look.run()
    told, said = reads(path, log) if read and o.get('code') in (None, 'p100') else (None, None)       # nearer/read.py knows p100 alone
    if said:
        o['reader_said_it_carried'] = said
    o['verdict'], o['close_py'] = verdict(o, told), again(o) if o.get('softness') else None
    o['seconds'] = round(time.time() - look.t0)
    return o


if __name__ == '__main__':
    main()
