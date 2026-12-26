#!/usr/bin/env python3
"""Bare raw photos from the SECOND pretend camera (../../other-camera/camera.py), which was written from scratch by somebody who had not read the first one.  SIMULATION ONLY.

    python3 second.py SEED SIZE SCREEN second raw LENS PHOTO[,PHOTO ...] TRUTH [name=value ...]
    SCREEN: tablet, laptop (a Mac at its usual setting).   LENS: mild, careful (its own words; the settings are drawn by its own draw()).   name=value: its own settings

Its screen, its lens, its blur, coma and halo, its hand and its colour mixing are used as they are.  Its phone step (develop) is left out: the numbers of its sensor go straight into the file.
Put in, because a raw photo has them and that camera had been told of an ordinary one:
  the bend that a 15 Pro writes into its raw files (published), the dark corners it writes down (published), black at 528, the lowest ISO (32) in place of a gain that always fills the range,
  noise by the rule measured on five iPhones: 1623 electrons a square micrometre and lux second (computed from it) in place of 2600, and green's noise 1.2 times that, for neighbouring greens are alike.
"""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..', '..')


def load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STILL, *path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


C = load('second_camera', 'other-camera', 'camera.py')
cells = load('second_cells', 'nearer', 'cellcode.py') if os.path.exists(os.path.join(STILL, 'nearer', 'cellcode.py')) else load('second_cells', 'cellcode.py')
write_dng = None
HALF = np.hypot(C.W, C.H) / 2 / C.FOCAL                                                 # the photo's corner, in focal lengths
DARK = [3.3654, 4.7727, 11.3054, -27.3820, 14.3737]                                     # ../falloff.txt, 0.5x
plain = C.Seat


class Seat(plain):
    def straight(self, x, y):
        q = (((x - C.W / 2) / C.FOCAL) ** 2 + ((y - C.H / 2) / C.FOCAL) ** 2) / HALF ** 2
        a, b = plain.straight(self, x, y)
        k = 1 - .115 * q + .67 * np.minimum(q, .5) ** 2
        return a * k, b * k

    def corners(self, half):
        out = []
        for cx, cy in ((-half, -half), (half, -half), (half, half), (-half, half)):
            v = self.R.T @ np.array([cx - self.at[0], cy - self.at[1], self.high])
            want = np.array([v[0] / v[2], v[1] / v[2]])
            at = want * C.FOCAL + [C.W / 2, C.H / 2]
            for _ in range(60):
                at = at + (want - np.array(self.straight(*at))) * C.FOCAL * .8
            out.append(at)
        return np.array(out)


def shading(r):
    q = (r / HALF) ** 2
    return 1 / (1 + sum(k * q ** (i + 1) for i, k in enumerate(DARK)))


C.Seat, C.shading = Seat, shading


def sense(light, s, rng):
    cfa = np.zeros((C.H, C.W), np.int8); cfa[0::2, 1::2] = 1; cfa[1::2, 0::2] = 1; cfa[1::2, 1::2] = 2
    lux = np.pi * s['nits'] * .85 / (4 * s['fnumber'] ** 2)
    white, full = 1623 * s['photosite'] ** 2 * lux * s['open'], 3955 * s['photosite'] ** 2
    e = np.zeros((C.H, C.W), np.float32)
    for c in range(3):
        m = cfa == c
        e[m] = light[m] @ C.SEES[c].astype(np.float32)
    e *= white * (1 + s['uneven'] * rng.standard_normal((C.H, C.W), dtype=np.float32))
    got = rng.poisson(np.maximum(e, 0)).astype(np.float32)
    got = np.where(cfa == 1, e + 1.2 * (got - e), got) + s['read'] * rng.standard_normal((C.H, C.W), dtype=np.float32)
    return np.clip(np.round(528 + got / full * (4095 - 528)), 0, 4095).astype(np.uint16), white / full, white


def main():
    seed, size, screen, way, form, kind, photos, truth, *more = sys.argv[1:]
    assert way == 'second' and form == 'raw' and size == 'p100'
    rng = np.random.default_rng(int(seed))
    while True:
        s = C.draw(rng, kind)
        s['screen'] = screen
        for e in more:
            k, v = e.split('=')
            s[k] = type(s[k])(float(v))
        if C.fits(s):
            break
    data = rng.bytes(cells.layout(size).nbytes)
    open(truth, 'wb').write(data)
    code = cells.make(size, data)
    first = {}
    text = open(os.path.join(HERE, '..', 'camera.py')).read()                            # its write_dng alone: the file as an iPhone lays it out
    exec(compile(text[text.index('def write_dng'):text.index('def shoot')], 'camera.py, write_dng', 'exec'), dict(np=np), first)
    for n, photo in enumerate(photos.split(',')):
        b = dict(s)
        if n:                                                                           # the hand has moved since the last one
            for k, by in dict(tip=.7, turn=.7, off_x=12, off_y=12, mm=.5).items():
                b[k] += rng.normal(0, by)
            b['shake_way'] = rng.uniform(0, 360)
        light, shade, seat = C.seen(code, b)
        at = seat.corners(C.half_mm(b))
        dn, fills, white = sense(light, b, rng)
        first['write_dng'](photo, dn, 0, tuple(C.SEES.sum(1)))
        cell = np.linalg.norm(at - np.roll(at, 1, 0), axis=1).mean() / 375
        print(f"  second raw {kind}: a page of {b['nits']:.0f} nits, white fills {fills:.2f} of the range, {white:.0f} electrons, {cell:.2f} pixels a cell, blur {b['blur']:.2f} and {b['blur_corner']:.2f}, "
              f"tip {b['tip']:.1f}, open {b['open']:.4f} s, hand {b['shake']:.1f} mm a second, corners {np.round(at).astype(int).tolist()} (simulation)", flush=True)


if __name__ == '__main__':
    main()
