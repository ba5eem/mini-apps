"""What ordinary monitors and TVs do wrong, put into the pretend screen.  Used by trial.py.  SIMULATION ONLY.

The sizes and where they come from are in sources.txt, part 5: some were published by others, some are computed from such numbers, some are GUESSES.  Every name is off (0)
unless it is given.  "Numbers" are what the page writes for a colour (0 to 255), "light" is what leaves the screen (0 to 1), a "real pixel" is one the screen really has.

  the way from the computer to the panel, on the numbers, in this order
    zoom=1.25     a cell is 1.25 real pixels wide, drawn hard: every real pixel shows the cell that its middle lies in (Windows at 125%).  soft=1.25 the same, blended
    chroma=2      colour is sent for every second pixel only, the mean of the two (4:2:2).  chroma=4: for every four, two by two (4:2:0).  Brightness is sent whole
    cut=1         black and white are cut off: 16 becomes 0 and 235 becomes 255
    sharp=.2      the screen draws edges too strong: number + .2 x (number - its blur, 1 2 1 both ways)
    over=1.03     the TV enlarges the picture by 3% and cuts off its edge (overscan).  Blended.  The cells grow with it
    up=2          a 4K TV draws every pixel it is sent as 2 x 2, blended.  repeat=2: the same, plainly repeated
    frc=1         the panel has 64 steps and flips between two of them; a photo catches one picture of the flipping, another one in each photo.  .5: half as much
  the panel, on the light
    gamma=.25     the darker colours get lighter where the screen is seen slanted: light to the power (2.2 - x) / 2.2, x being .25 at 26 degrees and growing with the angle (VA)
    tn=.2         the same along the height only: darker towards the top, lighter towards the bottom (TN)
    pairs=.3      blue pixels lie as on a chessboard, one 1.3 times as bright, the next .7.  pairsall=1: all colours, one as bright as it can be, the next so that the mean is right
    matt=.035     the rough surface makes every colour of every real pixel a little lighter or darker, by chance, and otherwise in each photo (sparkle).  On top of uneven=
    slow=.05      the light behind the panel is uneven: a smooth factor over the whole code, so much from its mean at the worst place
    rows=.005     rows of real pixels are a little lighter or darker, whole rows
    dim=.2        the light follows the picture: a smooth factor over some centimetres
  the shape of a real pixel
    bgr=1         blue on the left, red on the right
    halves=1      each stripe is in two parts, a third and two thirds of its height; the big one only lights above a quarter of the light (some VA panels)
    haze=.05      light leaves the rough surface beside its pixel: a bell curve, sigma in cells.  share=.25: only for this share of the light
  the light behind the panel
    hz=200 lit=.3 goes on and off so many times a second and is on for this share of the time, so that the photo has bands
"""
import numpy as np
from scipy import ndimage as ndi

NAMES = dict.fromkeys('zoom soft chroma cut sharp over up repeat frc gamma tn pairs pairsall matt slow rows dim bgr halves haze hz'.split(), 0.0) | dict(share=1.0, lit=.3)
# Words that stand for several.  cheap: the likely sizes for a cheap monitor, and it is taken to be a VA one.  bad: the bad sizes.  tvpc: a TV whose input is set to PC.
# tv: the same as it comes out of the shop.  own: a 4K TV's own browser, which draws 1920 x 1080 and enlarges it.
WORDS = dict(cheap='matt=.035 haze=.05 frc=.5 gamma=.1 slow=.05 rows=.005'.split(),
             bad='matt=.07 haze=.2 share=.25 frc=1 gamma=.25 slow=.1 rows=.02 nits=100 hz=200 lit=.3'.split(),
             tvpc='bgr=1 pairs=.3 gamma=.1 slow=.05 rows=.005'.split(),
             tv='bgr=1 pairs=.3 gamma=.1 slow=.05 rows=.005 chroma=2 sharp=.2 over=1.03'.split())
MARGIN = 16                                                             # cells of white drawn round the code, as ../../chart/pretend.py has it
YCC = np.array([[.2126, .7152, .0722], [-.2126 / 1.8556, -.7152 / 1.8556, .5], [.5, -.7152 / 1.5748, -.0722 / 1.5748]])         # BT.709


def blend(n, by):
    """Each new pixel takes a straight-line mix of the two old ones nearest its middle, each way."""
    at = [(np.arange(int(round(k * by))) + .5) / by - .5 for k in n.shape[:2]]
    at = np.meshgrid(*at, indexing='ij')
    return np.stack([ndi.map_coordinates(n[:, :, c], at, order=1, mode='nearest') for c in range(3)], -1)


def sent(n, sub, F):
    """The page's cells as numbers -> the panel's real pixels as numbers, and how many of those there are to a cell."""
    s = float(sub)
    if F['zoom']:
        s = F['zoom']
        i, j = (np.minimum(((np.arange(int(round(k * s))) + .5) / s).astype(int), k - 1) for k in n.shape[:2])
        n = n[i][:, j]
    else:
        n = np.repeat(np.repeat(n, sub, 0), sub, 1)
        if F['soft']:
            n, s = np.round(blend(n, F['soft'])), s * F['soft']
    if F['chroma']:
        y = n @ YCC.T.astype(np.float32)
        a, b = 1 if F['chroma'] == 2 else 2, 2
        c = y[:n.shape[0] // a * a, :n.shape[1] // b * b, 1:]
        c = c.reshape(c.shape[0] // a, a, c.shape[1] // b, b, 2).mean((1, 3))
        y[:c.shape[0] * a, :c.shape[1] * b, 1:] = np.repeat(np.repeat(c, a, 0), b, 1)
        n = np.clip(np.round(y @ np.linalg.inv(YCC).T), 0, 255)
    if F['cut']:
        n = np.clip(np.round((n - 16) * 255 / 219), 0, 255)
    if F['sharp']:
        soft = ndi.convolve1d(ndi.convolve1d(n, [.25, .5, .25], 0, mode='nearest'), [.25, .5, .25], 1, mode='nearest')
        n = np.clip(np.round(n + F['sharp'] * (n - soft)), 0, 255)
    by = (F['up'] or 1) * (F['over'] or 1)
    if by != 1:
        n, s = np.round(blend(n, by)), s * by
    if F['repeat']:
        k = int(F['repeat'])
        n, s = np.repeat(np.repeat(n, k, 0), k, 1), s * k
    return n.astype(np.float32), s


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])


def flipped(n, rng):
    """Numbers as a panel of 64 steps shows them in one picture of its cycle: a multiple of 4, rounded up for a share of the pixels that makes the mean right."""
    H, W = n.shape[:2]
    y, x = rng.integers(0, 4, 2)
    t = (BAYER[(np.arange(H) + y)[:, None] % 4, (np.arange(W) + x) % 4][:, :, None] + .5) / 16
    return np.minimum(4 * np.floor(n / 4 + t), 255)                       # so white flips too, by 3: harder than a real panel, which has a step for white


def slant(shape, s, a, H, W):
    """For each real pixel: the angle it is seen at, and how much of that is up (-) or down (+), radians.  The same sums as in ../nearer/close.py."""
    rot, tx, ty = np.deg2rad([a['rotate'], a['tiltx'], a['tilty']])
    Rz = np.array([[np.cos(rot), -np.sin(rot), 0], [np.sin(rot), np.cos(rot), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(tx), -np.sin(tx)], [0, np.sin(tx), np.cos(tx)]])
    Ry = np.array([[np.cos(ty), 0, np.sin(ty)], [0, 1, 0], [-np.sin(ty), 0, np.cos(ty)]])
    R = Ry @ Rx @ Rz
    P0 = np.array([a['shiftx'], a['shifty'], a['f'] / a['m']])
    v, u = ((np.arange(k) + .5) / s - MARGIN - n / 2 for k, n in zip(shape, (H, W)))
    X = v[:, None, None] * R[:, 1] + u[None, :, None] * R[:, 0] + P0
    d = np.linalg.norm(X, axis=-1)
    return np.arccos(np.clip(X @ R[:, 2] / d, -1, 1)).astype(np.float32), np.arcsin(np.clip(X @ R[:, 1] / d, -1, 1)).astype(np.float32)


def smooth(shape, cells, s, rng):
    """A smooth random field, 1 at its worst place."""
    n = [int(k / s / cells) + 4 for k in shape]
    f = ndi.zoom(rng.normal(size=n), [k / (q - 3) for k, q in zip(shape, n)], order=3)[:shape[0], :shape[1]]
    f -= f.mean()
    return (f / np.abs(f).max()).astype(np.float32)[:, :, None]


def screen(code, sub, uneven, glass_rng, F, a, rng, pretend):
    """As ../../chart/pretend.py's screen(), with the flaws F.  a: how the phone is held.  rng: the chance of this one photo; glass_rng: that of this screen."""
    H, W = code.shape[:2]
    n = np.full((H + 2 * MARGIN, W + 2 * MARGIN, 3), 255, np.float32)
    n[MARGIN:-MARGIN, MARGIN:-MARGIN] = code
    n, s = sent(n, sub, F)
    if F['frc']:
        n = n + F['frc'] * (flipped(n, rng) - n)
    L = pretend.decode(n).astype(np.float32)
    x = 0
    if F['gamma'] or F['tn']:
        off, up = slant(L.shape[:2], s, a, H, W)
        x = (F['gamma'] * off + F['tn'] * up) / np.deg2rad(26)
        L = L ** ((2.2 - x) / 2.2)[:, :, None]
        del off, up
    odd = (np.add.outer(np.arange(L.shape[0]), np.arange(L.shape[1])) % 2 == 1)
    if F['pairs']:
        L[:, :, 2] *= np.where(odd, 1 + F['pairs'], 1 - F['pairs'])
    if F['pairsall']:
        high = np.minimum(1, 2 * L)
        L += F['pairsall'] * (np.where(odd[:, :, None], high, 2 * L - high) - L)
    gain = 1 + glass_rng.normal(0, uneven, L.shape).astype(np.float32) if uneven else 1.0
    if F['matt']:
        gain = gain * (1 + rng.normal(0, F['matt'], L.shape).astype(np.float32))
    if F['rows']:
        gain = gain * (1 + glass_rng.normal(0, F['rows'], (len(L), 1, 1)).astype(np.float32))
    for name, cells in (('slow', 200), ('dim', 80)):
        if F[name]:
            gain = gain * (1 + F[name] * smooth(L.shape[:2], cells, s, glass_rng))
    per = 12 if s < 1.2 else 9 if s < 1.4 else 6                          # samples to a real pixel, so that a cell has 9 to 15, as in the other pretend screens
    stripe = np.zeros((2, per, per, 3), np.float32)                       # the small part of each stripe and the big one, or all of it in the first
    tall, wide = per * 8 // 9, max(1, per * 2 // 9)
    for k in range(3):
        at = np.s_[k * per // 3:k * per // 3 + wide]
        c = 2 - k if F['bgr'] else k
        cut = round(tall / 3) if F['halves'] else tall
        stripe[0, :cut, at, c], stripe[1, cut:tall, at, c] = 1, 1
    dark, bright = pretend.LO, pretend.HI - pretend.LO
    if F['halves']:
        low = np.where(L < .25, 3 * L, .75 + (L - .25) / 3)
        parts = [low, 1.5 * (L - low / 3)]
    else:
        parts, stripe = [L], stripe[:1]
    fine = 0
    for q, (part, m) in enumerate(zip(parts, stripe)):
        m = m / m[:, :, 0].mean() * (1 if len(parts) == 1 else (1 / 3, 2 / 3)[q])
        light = (dark + bright * part) * gain
        big = np.repeat(np.repeat(light, per, 0), per, 1).astype(np.float32)
        rep = big.shape[0] // per, big.shape[1] // per
        if F['halves']:                                                   # the small part on top in odd rows, at the bottom in even ones
            top, low_ = np.tile(m, (1, rep[1], 1)), np.tile(np.concatenate([m[:tall][::-1], m[tall:]]), (1, rep[1], 1))
            big *= np.tile(np.concatenate([low_, top]), (rep[0] // 2 + 1, 1, 1))[:big.shape[0]]
        else:
            big *= np.tile(m, rep + (1,))
        fine = fine + big
        del big
    if F['haze']:
        for c in range(3):
            fine[:, :, c] += F['share'] * (ndi.gaussian_filter(fine[:, :, c], F['haze'] * per * s, truncate=3) - fine[:, :, c])
    return fine.astype(np.float32), MARGIN, per * s


def bands(F, a, rows, rng):
    """How much of the light each row of the photo gets, 1 on average, when the light behind the panel goes on and off.  As in ../rough/rough.py."""
    t = np.arange(rows) / rows * a['readout'] + rng.uniform(0, 1)
    on = lambda x: (np.floor(x * F['hz']) * F['lit'] + np.minimum(x * F['hz'] % 1, F['lit'])) / F['hz']
    lit = on(t + a['time']) - on(t)
    return (lit / lit.mean()).astype(np.float32)
