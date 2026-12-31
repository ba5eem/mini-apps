#!/usr/bin/env python3
"""How far a phone may be tipped before a corner of the code leaves the photo, or lies out of focus.  COMPUTED from the geometry of close.py.

    python3 tips.py            prints the table in tips.txt

For each camera, distance and tilt: 4000 ways to hold the phone (the direction of the tilt at random, the code turned by up to 5 degrees
and off the middle by up to 5 cells, 1.3% of its width).  "inside": in how many the whole code and 3 cells of page round it are in the photo.
"most blur": the blur at the code's corner that comes from the tilt alone, in camera pixels, the middle one of the 4000.
"""
import numpy as np
SIDE = 375


def corners(f, m, tx, ty, rot, sx, sy, margin=0.0, bend=0.0, wide=4032, high=3024):
    """Where the code's four corners land, in camera pixels from the middle of the photo, and how far off the focus they are (share of the distance)."""
    rot, tx, ty = np.deg2rad([rot, tx, ty])
    Rz = np.array([[np.cos(rot), -np.sin(rot), 0], [np.sin(rot), np.cos(rot), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(tx), -np.sin(tx)], [0, np.sin(tx), np.cos(tx)]])
    Ry = np.array([[np.cos(ty), 0, np.sin(ty)], [0, 1, 0], [-np.sin(ty), 0, np.cos(ty)]])
    h = SIDE / 2 + margin
    P = np.array([[-h, -h, 0], [h, -h, 0], [h, h, 0], [-h, h, 0]]) @ (Ry @ Rx @ Rz).T + np.array([sx, sy, f / m])
    x, y = f * P[:, 0] / P[:, 2], f * P[:, 1] / P[:, 2]
    s = 1.0
    for _ in range(8):                                                      # the photo's place r solves  r (1 + bend r r) = straight place
        s = 1 / (1 + bend * ((x * s) ** 2 + (y * s) ** 2) / (np.hypot(wide, high) / 2) ** 2)
    return x * s, y * s, P[:, 2] / (f / m)


def holding(rng, tilt, turn=5.0, off=5.0):
    """One way to hold the phone: tilted by `tilt` degrees in a direction at random."""
    a = rng.uniform(0, 2 * np.pi)
    return dict(tx=tilt * np.cos(a), ty=tilt * np.sin(a), rot=rng.uniform(-turn, turn), sx=rng.uniform(-off, off), sy=rng.uniform(-off, off))


def main():
    print('COMPUTED (tips.py).  Share of ways to hold the phone in which the whole code is in the photo; and the blur from the tilt at its corners.')
    print('camera                        m   mm to a usual Mac |   tilt 0       5       8      10      12      15 degrees')
    rng = np.random.default_rng(1)
    for name, f, open_, ms in (('close-up, whole photo', 1586, 1.01, (6.6, 6.0, 5.6, 5.2, 4.8, 4.4)), ('close-up, middle (48 MP)', 2797, 1.01, (7.2, 6.6, 6.0, 5.4, 5.0)),
                               ('main camera', 2797, 3.82, (6.0, 5.2, 4.6, 3.7, 2.8))):
        for m in ms:
            row = []
            for tilt in (0, 5, 8, 10, 12, 15):
                inside, off = 0, []
                for _ in range(4000):
                    q = holding(rng, tilt)
                    x, y, z = corners(f, m, margin=3, **q)
                    inside += (np.abs(x).max() < 2016) & (np.abs(y).max() < 1512)
                    off.append(np.abs(1 / z - 1).max())
                dist = f / m * .1975
                row.append(f'{inside / 40:3.0f}% {np.median(off) * open_ / 2 * f / dist / 2:3.1f}')
            print(f'{name:26s} {m:4.1f}   {f / m * .1975:4.0f}             | ' + '  '.join(row))


if __name__ == '__main__':
    main()
