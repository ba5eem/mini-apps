"""Would bigger cells, or a picture made smoother on purpose, carry more through a soft photo?  COMPUTED.

    python3 shapes.py       -> results/shapes.txt

The formula of ../../sim/ceiling.py (how much a blurred, noisy picture carries when the blur is known), by colour, with this
folder's pretend camera: a photosite is a box one camera pixel wide, half of them see green and a quarter each red and blue,
the noise is that of a middling grey, and the screen's unevenness is noise that is blurred with the picture.  Colour mixing,
the photo's processing and saving are left out, so read it for the order, not for the sizes.

  cells of w     square cells w page pixels wide, any brightness from black to white, all as likely.  A low estimate (the
                 power is counted at 0.70, what a flat spread is worth against a bell-shaped one).
  smoothed       cells of 1 whose power has been moved to the waves that pay (as much power in all, which no real precoder
                 manages, because the screen has only so much range).  So this is the most a precoder could give.
"""
import os
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
FLAT = 12 / (2 * np.pi * np.e)
GAIN, SHARE = np.array([1.6, 1.0, 1.5]), np.array([.25, .5, .25])
VAR = 0.92 ** 2 / 12


def carried(m, blur, noise, w, uneven=0.02, sub=2, smooth=False):
    """Bits for each page pixel's area, for the three colours."""
    n = 64
    f = (np.arange(n) + 0.5) / n - 0.5                          # cycles a cell
    fx, fy = np.meshgrid(f, f)
    total = 0
    s = np.sqrt(blur ** 2 + 1 / 12) / m                         # page pixels
    for c in range(3):
        S = np.zeros((n, n))
        U = np.zeros((n, n))
        for a in range(-3, 4):
            for b in range(-3, 4):
                gx, gy = (fx + a) / w, (fy + b) / w             # cycles a page pixel
                T = np.exp(-4 * np.pi ** 2 * s ** 2 * (gx ** 2 + gy ** 2))
                S += VAR * w ** 2 * (np.sinc(gx * w) * np.sinc(gy * w)) ** 2 * T        # power density of the picture, blurred
                U += (0.55 * uneven / sub) ** 2 * T             # and of the unevenness, one draw for each screen pixel
        N = (GAIN[c] * noise) ** 2 * 0.55 / (SHARE[c] * m ** 2)
        r = S / (N + U)
        if smooth:
            q = np.sort((1 / r).ravel())                        # the water rises until as much power is spent
            want = q.size
            lo, hi = 0, q[-1] + want
            for _ in range(80):
                level = (lo + hi) / 2
                lo, hi = (lo, level) if np.clip(level - q, 0, None).sum() > want else (level, hi)
            total += 0.5 * np.log2(1 + FLAT * np.clip(level * r - 1, 0, None)).mean() / w ** 2
        else:
            total += 0.5 * np.log2(1 + FLAT * r).mean() / w ** 2
    return total


if __name__ == '__main__':
    with open(os.path.join(H, 'results', 'shapes.txt'), 'w') as out:
        def say(*a):
            print(*a)
            print(*a, file=out)
        say('COMPUTED.  Bits for each page pixel, all three colours together, and against cells of 1.\n')
        for name, m, blur, noise in (('1x, blur 1.0', 3.3, 1.0, .02), ('1x, blur 2.5', 3.3, 2.5, .02), ('1x, blur 3.5', 3.3, 3.5, .02), ('2x, blur 3.5', 6.6, 3.5, .04), ('2x, blur 5.0', 6.6, 5.0, .04)):
            one = carried(m, blur, noise, 1)
            row = [f'cells of {w}: {carried(m, blur, noise, w):.2f} ({100 * carried(m, blur, noise, w) / one - 100:+.0f}%)' for w in (1, 1.5, 2, 3)]
            sm = carried(m, blur, noise, 1, smooth=True)
            say(f'{name:<14}' + '   '.join(row) + f'   smoothed: {sm:.2f} ({100 * sm / one - 100:+.0f}%)')
