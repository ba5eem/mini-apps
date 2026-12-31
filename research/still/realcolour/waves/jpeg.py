"""Reads a JPEG that keeps colour at half size as finely as the file allows.

An ordinary reader spreads the half-size colour out with a small tent, which softens it again (at 0.15 cycles a pixel to 0.71, at 0.20 to 0.53), and it takes each rounded number at its face
value.  Here
  1. the colour planes are taken at their own half size (the decoder gives them so when asked for half the picture),
  2. each rounded number of the shown picture may be replaced by the middle of what it probably stood for ("centroid"): small numbers were more often rounded up than down.  Without it a
     least-squares fit on the shown picture comes out too weak where its colour detail is as faint as the rounding,
  3. the planes are spread out with a fifth-order spline, which leaves everything up to about 0.2 cycles a pixel as it was.
What stays: the file's own averaging of 2 x 2 colour pixels.  The shown file and the photo's file have it alike, so it falls out of a comparison of the two.
"""
import numpy as np
from PIL import Image
from scipy import fft, ndimage as ndi
Image.MAX_IMAGE_PIXELS = None


def blocks(a):
    H, W = a.shape
    h, w = -(-H // 8) * 8, -(-W // 8) * 8
    a = np.pad(a, ((0, h - H), (0, w - W)), mode='edge')
    return a.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3)


def unblocks(b, H, W):
    h, _, w, _ = b.shape[0], 8, b.shape[1], 8
    return b.transpose(0, 2, 1, 3).reshape(h * 8, w * 8)[:H, :W]


def centroid(plane, table):
    """plane: 8-bit numbers of one plane.  table: its 8 x 8 rounding steps."""
    H, W = plane.shape
    q = np.round(fft.dctn(blocks(plane.astype(np.float32) - 128), axes=(2, 3), norm='ortho') / table).astype(np.int32)
    out = q.astype(np.float32)
    n = np.abs(q) > 0
    n[..., 0, 0] = False
    busy = n.sum((2, 3))
    for u in range(8):
        for v in range(8):
            if u == v == 0:
                continue
            k = np.abs(q[..., u, v])
            others = busy - (k > 0)
            for lo, hi in ((0, 1), (1, 4), (4, 10), (10, 20), (20, 64)):
                me = (others >= lo) & (others < hi)
                n, some = me.sum(), (k[me] >= 1).sum()
                if not some:
                    continue
                L = max(-2 * np.log((some + .5) / (n + 1)), .02)               # numbers spread like e^-|x|: so many of them pass the first half step
                two = (k[me] >= 2).sum()
                if some > 200:                                                 # and so many of those the next: where the two disagree, the steeper fall
                    L = max(L, -np.log((two + .5) / (some + 1)))
                move = 1 / L - 1 / np.expm1(L) - .5                            # where the middle of a cell lies, from its centre, in steps
                m = me & (k > 0)
                out[..., u, v][m] += move * np.sign(q[..., u, v][m])
    return unblocks(fft.idctn(out * table, axes=(2, 3), norm='ortho'), H, W) + 128


def light(path, shown=False):
    """-> linear light, float32, H x W x 3.  shown=True: with step 2."""
    def fresh():
        if hasattr(path, 'seek'):
            path.seek(0)
        return Image.open(path)
    im = fresh()
    W, H = im.size
    tab = im.quantization
    half = im.layer[0][1] == 2 and im.layer[1][1] == 1
    im.draft('YCbCr', im.size)
    assert im.mode == 'YCbCr'
    full = np.asarray(im)
    Y = full[..., 0].astype(np.float32)
    if half:
        im = fresh(); im.draft('YCbCr', (W // 2, H // 2))
        c = np.asarray(im)
        assert abs(c.shape[0] - H / 2) < 1 and abs(c.shape[1] - W / 2) < 1, c.shape
        planes = [c[..., 1].astype(np.float32), c[..., 2].astype(np.float32)]
    else:
        planes = [full[..., 1].astype(np.float32), full[..., 2].astype(np.float32)]
    del full
    if shown:
        T = [np.array(tab[k], np.float32).reshape(8, 8) for k in (0, 1)]
        Y = centroid(Y, T[0])
        planes = [centroid(p, T[1]) for p in planes]
    if half:
        yy = ((np.arange(H) + .5) / 2 - .5)
        xx = ((np.arange(W) + .5) / 2 - .5)
        out = []
        for p in planes:
            s = ndi.spline_filter(np.pad(p, 6, mode='edge'), order=5, output=np.float32, mode='mirror')
            out.append(spread(s, yy + 6, xx + 6))
        planes = out
    cb, cr = planes[0] - 128, planes[1] - 128
    rgb = np.stack([Y + 1.402 * cr, Y - .344136 * cb - .714136 * cr, Y + 1.772 * cb], -1)
    v = np.clip(rgb, 0, 255, out=rgb) / 255
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4).astype(np.float32)


def planes(path):
    """The two colour planes as the file holds them, half size, and their rounding steps."""
    if hasattr(path, 'seek'):
        path.seek(0)
    im = Image.open(path)
    W, H = im.size
    t = np.array(im.quantization[1], np.float32).reshape(8, 8)
    assert im.layer[0][1] == 2 and im.layer[1][1] == 1
    im.draft('YCbCr', (W // 2, H // 2))
    c = np.asarray(im)
    return [c[..., 1].copy(), c[..., 2].copy()], t


def weights(t):
    """Fifth-order spline weights for six neighbours at places t (0 to 1 past the third)."""
    k = np.arange(-2, 4)
    x = np.abs(t[:, None] - k)
    w = np.where(x < 1, 66 - 60 * x ** 2 + 30 * x ** 4 - 10 * x ** 5,
                 np.where(x < 2, 51 + 75 * x - 210 * x ** 2 + 150 * x ** 3 - 45 * x ** 4 + 5 * x ** 5, np.where(x < 3, (3 - x) ** 5, 0)))
    return (w / 120).astype(np.float32)


def spread(s, yy, xx):
    for axis, at in ((0, yy), (1, xx)):
        i = np.floor(at).astype(int); w = weights(at - i)
        out = 0
        for j, k in enumerate(range(-2, 4)):
            idx = np.clip(i + k, 0, s.shape[axis] - 1)
            out = out + np.take(s, idx, axis=axis) * (w[:, j][:, None] if axis == 0 else w[:, j][None, :])
        s = out
    return s
