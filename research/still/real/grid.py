#!/usr/bin/env python3
"""Looks for the screen's own pixels in a photo of a screen, and says how soft the photo can be at most.

    python3 -I grid.py photo.jpg [...]

A screen is a grid of pixels, dark between them, each pixel three stripes.  If the photo shows that grid, its
pitch p (camera pixels to a screen pixel) and how strong it is (the size of the wave, as a share of the local
brightness) say directly how much the camera kept at 1/p cycles a pixel.  The screen itself cannot make a wave
stronger than about 1.7 times the mean across the stripes, and 0.25 to 0.5 down them, so
    sigma <= sqrt(ln(1.7 / strength) / 2) / (pi f)       f = 1 / p,
which is an upper bound, for a Gaussian blur of everything together (lens, focus, photosite, sharpening).
Only grids coarser than two camera pixels show as they are.  A slightly finer one shows folded back to nearly the same
place (a grid at 0.51 cycles a pixel looks like one at 0.49), which hardly changes the bound.  The bound is for a
Gaussian: a lens a little out of focus can let some very fine detail through while it dulls coarser detail, so
softness.py's answer is the one for the coarser detail a code is made of.
The green channel is used, with the sRGB curve undone.
"""
import sys
import numpy as np
T = 256
WIN = np.outer(np.hanning(T), np.hanning(T))
FY, FX = np.meshgrid(np.fft.fftfreq(T), np.fft.rfftfreq(T), indexing='ij')
FR = np.hypot(FX, FY)


def green(path):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    if path.lower().endswith(('.heic', '.heif')):
        import pillow_heif
        pillow_heif.register_heif_opener()
    v = np.asarray(Image.open(path).convert('RGB'))[:, :, 1].astype(np.float32) / 255
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def peaks(tile, low=0.18, n=6):
    """The strongest waves finer than `low` cycles a pixel: (strength as a share of the mean, fy, fx, height over the noise)."""
    m = tile.mean()
    A = np.abs(np.fft.rfft2((tile - m) * WIN)) * 2 / WIN.sum() / m
    B = np.where(FR > low, A, 0)
    out = []
    ring = lambda f: np.median(A[(np.abs(FR - f) < .02)])
    for _ in range(n):
        k = np.unravel_index(B.argmax(), B.shape)
        a = B[k]
        # the wave's strength, from the energy of the peak and its neighbours (the window spreads it)
        ys = [(k[0] + d) % T for d in range(-2, 3)]
        xs = [x for x in range(k[1] - 2, k[1] + 3) if 0 <= x < A.shape[1]]
        e = np.sqrt((A[np.ix_(ys, xs)] ** 2).sum() / 2.25)            # 2.25 = energy spread of a Hann window, two ways
        out.append((float(e), float(FY[k]), float(FX[k]), float(a / (ring(FR[k]) + 1e-9))))
        B[np.ix_([(k[0] + d) % T for d in range(-4, 5)], [x for x in range(k[1] - 4, k[1] + 5) if 0 <= x < A.shape[1]])] = 0
    return out


def look(path, step=256):
    G = green(path)
    H, W = G.shape
    half = np.hypot(H, W) / 2
    rows = []
    for y in range(0, H - T + 1, step):
        for x in range(0, W - T + 1, step):
            t = G[y:y + T, x:x + T]
            if t.mean() < 0.10 or np.mean(t > 0.97) > 0.02:
                continue
            P = [q for q in peaks(t) if q[3] > 12]
            # the grid: two waves of nearly the same length, at right angles
            best = None
            for i in range(len(P)):
                for j in range(i + 1, len(P)):
                    a, b = P[i], P[j]
                    fa, fb = np.hypot(*a[1:3]), np.hypot(*b[1:3])
                    cos = abs(a[1] * b[1] + a[2] * b[2]) / (fa * fb)
                    if abs(fa - fb) < 0.03 * max(fa, fb) + .004 and cos < 0.08:
                        s = a[0] + b[0]
                        if best is None or s > best[0]:
                            best = (s, a, b, (fa + fb) / 2)
            if best:
                _, a, b, f = best
                ax, dn = (a, b) if abs(a[2]) > abs(a[1]) else (b, a)
                rows.append((np.hypot(y + T / 2 - H / 2, x + T / 2 - W / 2) / half, f, ax[0], dn[0], t.mean()))
    return np.array(rows)


def bound(strength, f, most=1.7):
    return np.sqrt(np.log(most / strength) / 2) / (np.pi * f)


if __name__ == '__main__':
    for path in sys.argv[1:]:
        r = look(path)
        name = path.split('/')[-1]
        if len(r) < 3:
            print(f'{name:<40} no screen grid seen directly ({len(r)} tiles)', flush=True); continue
        f = np.median(r[:, 1])
        r = r[np.abs(r[:, 1] - f) < 0.12 * f]
        out = f'{name:<40} {len(r):3d} tiles, pitch {1 / f:.2f} px ({f:.3f} c/px), strength across {np.median(r[:, 2]):.3f} (best tenth {np.percentile(r[:, 2], 90):.3f}) down {np.median(r[:, 3]):.3f} | sigma at most: '
        for n, a, b in (('middle', 0, .4), ('corner', .65, 1.1)):
            z = r[(r[:, 0] >= a) & (r[:, 0] < b)]
            out += f'{n} {bound(np.median(z[:, 2]), np.median(z[:, 1])):.2f} ' if len(z) else f'{n} - '
        print(out, flush=True)
