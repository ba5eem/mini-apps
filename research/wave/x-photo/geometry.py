"""Where each cell of the picture lands in a pretend photo: the camera of ../../chart/pretend.py, run backwards.

pretend.py goes from a photosite to the place on the screen it looks at.  A reader needs the other direction: from a
cell on the screen to a place in the photo.  This file does that with pretend.py's own numbers, so the reader in
this folder is TOLD the geometry exactly and does not have to find the picture.  SIMULATION ONLY.

    python3 geometry.py      a check: forwards (copied from pretend.py) then backwards gives the same place
"""
import numpy as np


def camera(args, W, H):
    """The camera of pretend.pretend, from the same arguments (copied from there line for line)."""
    SH, SW = (args.sensor[1], args.sensor[0])
    f = 2900.0 * SW / 4032 if SW >= SH else 2900.0 * SH / 4032
    dist = f / args.m
    rot, tx, ty = np.deg2rad(args.rotate), np.deg2rad(args.tilt[0]), np.deg2rad(args.tilt[1])
    Rz = np.array([[np.cos(rot), -np.sin(rot), 0], [np.sin(rot), np.cos(rot), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(tx), -np.sin(tx)], [0, np.sin(tx), np.cos(tx)]])
    Ry = np.array([[np.cos(ty), 0, np.sin(ty)], [0, 1, 0], [-np.sin(ty), 0, np.cos(ty)]])
    R = Ry @ Rx @ Rz
    return dict(SH=SH, SW=SW, f=f, eu=R[:, 0], ev=R[:, 1], normal=R[:, 2], P0=np.array([args.shift[0], args.shift[1], dist]),
                half=np.hypot(SW, SH) / 2, bend=args.bend, fringe=args.fringe, corners=args.corners, W=W, H=H)


def to_screen(cam, xs, ys, p):
    """pretend.py's direction: photosite (column xs, row ys) of colour p -> the place (u, v) on the screen, in cells."""
    s = 1 + cam['fringe'] * (p - 1)
    xp, yp = (xs - (cam['SW'] - 1) / 2) * s, (ys - (cam['SH'] - 1) / 2) * s
    r2 = (xp ** 2 + yp ** 2) / cam['half'] ** 2
    d = np.stack([xp * (1 + cam['bend'] * r2), yp * (1 + cam['bend'] * r2), np.full_like(xp, cam['f'])], -1)
    X = d * ((cam['P0'] @ cam['normal']) / (d @ cam['normal']))[:, None] - cam['P0']
    return X @ cam['eu'] + cam['W'] / 2, X @ cam['ev'] + cam['H'] / 2


def to_photo(cam, u, v, p):
    """The reader's direction: the place (u, v) on the screen, in cells -> (column, row) in the photo, for colour p.
    Also how much darker the lens makes that place (1 in the middle of the photo)."""
    u, v = np.asarray(u, float), np.asarray(v, float)
    Q = cam['P0'] + (u - cam['W'] / 2)[..., None] * cam['eu'] + (v - cam['H'] / 2)[..., None] * cam['ev']     # the point, seen from the lens
    xd, yd = cam['f'] * Q[..., 0] / Q[..., 2], cam['f'] * Q[..., 1] / Q[..., 2]                                # where a straight lens would put it
    rd = np.hypot(xd, yd)
    rp = rd.copy()
    for _ in range(30):                                                                                       # undo the bend: rd = rp (1 + bend rp^2 / half^2)
        g = rp * (1 + cam['bend'] * rp ** 2 / cam['half'] ** 2) - rd
        rp = rp - g / (1 + 3 * cam['bend'] * rp ** 2 / cam['half'] ** 2)
    k = np.where(rd > 0, rp / np.maximum(rd, 1e-12), 1.0)
    s = 1 + cam['fringe'] * (p - 1)
    xp, yp = xd * k, yd * k
    dark = 1 - cam['corners'] * (xp ** 2 + yp ** 2) / cam['half'] ** 2
    return xp / s + (cam['SW'] - 1) / 2, yp / s + (cam['SH'] - 1) / 2, dark


if __name__ == '__main__':
    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'chart'))
    import pretend
    args = pretend.arguments().parse_args(['x.dng', '--m', '3.5'])
    cam = camera(args, 375, 375)
    rng = np.random.default_rng(1)
    worst = 0
    for p in range(3):
        xs, ys = rng.uniform(0, cam['SW'] - 1, 20000), rng.uniform(0, cam['SH'] - 1, 20000)
        u, v = to_screen(cam, xs, ys, p)
        x2, y2, _ = to_photo(cam, u, v, p)
        worst = max(worst, float(np.abs(x2 - xs).max()), float(np.abs(y2 - ys).max()))
    print(f'forwards as pretend.py does it, then backwards: the furthest any of 60,000 places came back from where it started is {worst:.2e} camera pixels (computed)')
    c = to_photo(cam, np.array([0.0, 375, 0, 375, 187.5]), np.array([0.0, 0, 375, 375, 187.5]), 1)
    print('corners and middle of a 375-cell picture land at (column, row):', [(round(float(a), 1), round(float(b), 1)) for a, b in zip(c[0], c[1])])
    print('the lens darkens them to', [round(float(d), 3) for d in c[2]])
