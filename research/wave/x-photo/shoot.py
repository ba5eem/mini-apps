"""A wave code as a web page would draw it, photographed by ../../chart/pretend.py, and read back.  SIMULATION ONLY.

What is new here against ../trial.py, which used the bare camera of ../../sim/sim.py:

  drawing     the picture is turned into the whole numbers 0 to 255 a page writes; the screen shows
              light = LO + (HI - LO) * decode(number), as pretend.py does
  the lens    the phone is tipped and turned, the lens bends lines, puts the colours in slightly different places
              and darkens the corners (pretend.py's defaults)
  the photo   either the raw sensor numbers (.dng) or an ordinary photo (.heic, .jpg, .png): colours filled in and
              unmixed, sharpened, the phone's tone curve with extra contrast, 8 bits, saved with loss
  the screen  either exact pixels, or a MacBook Air at its usual setting, which shrinks what the page drew to 0.8707

The reader is TOLD where every cell lands (geometry.py runs pretend.py's camera backwards).  It is not told the
tone curve unless asked: under the code the picture carries a strip of sixteen grey patches, 12 cells tall, and the
reader learns the curve from them, which is check.py's idea.  It is not told how dark the corners are either: it
fits a smooth surface to the brightness of the code itself, which is mid grey everywhere on average.
"""
import os, sys, hashlib
import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
for p in ('..', os.path.join('..', '..', 'sim'), os.path.join('..', '..', 'chart')):
    sys.path.insert(0, os.path.join(HERE, p))
import pretend, wave, ldpc, trial, sim          # noqa: E402
import geometry                                 # noqa: E402

SIDE, G, N = trial.SIDE, trial.G, trial.N       # 375 cells across, a margin of 6, 363 cells of waves
STRIP, PATCHES = 12, 16                         # the grey patches under the code: rows, and how many
GREYS = np.round(np.linspace(0, 255, PATCHES)).astype(np.uint8)
PATCH_W = SIDE // PATCHES
SHRINK = 0.8707                                 # a 13-inch MacBook Air at its usual setting (2560 / 2940)
SCREENS = {'exact': [], 'exact2': ['--sub', '2'], 'usual': ['--sub', '2', '--rescale', str(SHRINK)]}
FLAT = ['--tilt', '0', '0', '--shift', '0', '0', '--bend', '0', '--fringe', '0', '--corners', '0']    # no lens effects (still turned 1.5 degrees)
CONTRAST = 0.8


def to_page(light):
    """Light on the screen (LO = black, HI = white) -> the numbers 0 to 255 a page writes."""
    return np.round(255 * pretend.encode((light - pretend.LO) / (pretend.HI - pretend.LO))).astype(np.uint8)


def to_light(numbers):
    return pretend.LO + (pretend.HI - pretend.LO) * pretend.decode(numbers)


def page(pic):
    """The whole picture as the page draws it: the code (SIDE x SIDE) and the strip of grey patches under it."""
    strip = np.full((STRIP, SIDE, 3), 255, np.uint8)
    for k, g in enumerate(GREYS):
        strip[:, k * PATCH_W:(k + 1) * PATCH_W] = g
    return np.concatenate([to_page(pic), strip])


def make(table, nbytes, seed):
    """A code: (plan, the bytes, the coded bits as placed, the picture in light)."""
    plan = wave.Plan(N, table)
    data = np.random.default_rng(seed).integers(0, 256, nbytes, dtype=np.uint8).tobytes()
    pic, k = wave.encode(data, plan, sim.LO, sim.HI, 2.5, G)
    body = np.unpackbits(np.frombuffer(hashlib.sha256(data).digest() + data, np.uint8))
    coded = ldpc.Code(len(body), plan.nbits).encode(body)
    return plan, data, coded, pic


def demosaic(lin):
    """Fill in the colours of a raw photo the plain way (as sim.demosaic): RGGB."""
    masks = np.zeros(lin.shape + (3,), bool)
    masks[0::2, 0::2, 0] = masks[0::2, 1::2, 1] = masks[1::2, 0::2, 1] = masks[1::2, 1::2, 2] = True
    return sim.demosaic(lin, masks)


def tone_told(c):
    """Undo pretend.write_processed's curve exactly: the extra contrast, then the sRGB rule.  c: 0 to 1."""
    k = CONTRAST
    v = 0.5 + np.arctanh(np.clip((2 * c - 1) * np.tanh(k), -0.999999, 0.999999)) / (2 * k)
    return pretend.decode(v * 255)


class Photo:
    """One pretend photo of one page, kept as the raw sensor numbers, with readers for each way of saving it."""

    def __init__(self, numbers, blur, screen='exact', seed=1, m=3.5, extra=(), folder=None):
        self.folder = folder or os.environ.get('XPHOTO_TMP', '/tmp')
        self.stem = os.path.join(self.folder, f'xphoto-{os.getpid()}')
        argv = [self.stem + '.dng', '--m', str(m), '--blur', str(blur), '--seed', str(seed), '--contrast', str(CONTRAST)] + SCREENS[screen] + list(extra)
        self.args = pretend.arguments().parse_args(argv)
        self.facts = pretend.pretend(self.args, rgb=numbers)
        import tifffile
        self.dn = tifffile.imread(self.stem + '.dng')                 # read back from the file, as a reader would
        self.m = m
        H, W = numbers.shape[:2]
        self.cam = geometry.camera(self.args, W, H)
        cx, cy, _ = geometry.to_photo(self.cam, np.array([0.0, W, 0, W]), np.array([0.0, 0, H, H]), 1)
        pad = 16
        self.x0, self.y0 = max(0, int(cx.min()) - pad) // 2 * 2, max(0, int(cy.min()) - pad) // 2 * 2      # even, to keep the colour pattern
        self.x1, self.y1 = min(self.cam['SW'], int(cx.max()) + pad), min(self.cam['SH'], int(cy.max()) + pad)

    def crop(self, a):
        return a[self.y0:self.y1, self.x0:self.x1]

    def raw(self):
        lin = (self.crop(self.dn).astype(np.float64) - pretend.BLACK) / (pretend.WHITE - pretend.BLACK)
        return demosaic(lin)

    def processed(self, ext, sharpen=None, contrast=None):
        """Save an ordinary photo with pretend.write_processed and open it again: numbers 0 to 1, curve still in."""
        from PIL import Image
        import copy
        args = copy.copy(self.args)
        if sharpen is not None: args.sharpen = sharpen
        if contrast is not None: args.contrast = contrast
        path = self.stem + ext
        cfa = np.zeros(self.dn.shape, np.int8)
        cfa[0::2, 1::2], cfa[1::2, 0::2], cfa[1::2, 1::2] = 1, 1, 2
        pretend.write_processed(path, self.dn, cfa, args)
        size = os.path.getsize(path)
        im = np.asarray(Image.open(path).convert('RGB'))
        os.remove(path)
        return self.crop(im).astype(np.float64) / 255, size

    def at(self, img, u, v):
        """img (a crop, three colours) at places (u, v) on the screen, each colour where the lens put it."""
        out = []
        for p in range(3):
            x, y, _ = geometry.to_photo(self.cam, u, v, p)
            out.append(ndi.map_coordinates(img[:, :, p], np.stack([y - self.y0, x - self.x0]), order=1, mode='nearest'))
        return np.stack(out, -1)

    def tone_patches(self, img):
        """Learn the tone curve from the grey patches and undo it (the idea of check.straighten_tones)."""
        seen = []
        for k in range(PATCHES):
            v, u = np.mgrid[0:3 * (STRIP - 6), 0:3 * (PATCH_W - 6)]
            seen.append(self.at(img, k * PATCH_W + 3 + (u + 0.5) / 3, SIDE + 3 + (v + 0.5) / 3).mean((0, 1)))
        seen, shown = np.array(seen), to_light(GREYS)
        out = np.empty_like(img)
        for c in range(3):
            x = np.maximum.accumulate(seen[:, c]) + np.arange(PATCHES) * 1e-7
            low, high = (shown[1] - shown[0]) / (x[1] - x[0]), (shown[-1] - shown[-2]) / (x[-1] - x[-2])
            a = img[:, :, c]
            out[:, :, c] = np.where(a < x[0], shown[0] + (a - x[0]) * min(low, 4.0), np.where(a > x[-1], shown[-1] + (a - x[-1]) * min(high, 4.0), np.interp(a, x, shown)))
        return out

    def cells(self, img, flatten=True):
        """What the camera saw of each of the N x N cells inside the margin: the photo averaged over about a cell
        and looked up where each cell's middle landed (as ../../sim/waves.cells_seen, with the real geometry)."""
        box = max(1, int(round(self.m)))
        sm = np.stack([ndi.uniform_filter(img[:, :, c], box, mode='nearest') for c in range(3)], -1)
        ci, cj = np.mgrid[0:N, 0:N]
        y = self.at(sm, cj + G + 0.5, ci + G + 0.5)
        return flat(y) if flatten else y

    def clean(self):
        for ext in ('.dng', '.json'):
            if os.path.exists(self.stem + ext):
                os.remove(self.stem + ext)


def flat(y):
    """Take out a smooth change of brightness across the code (dark corners): fit a surface of the second degree to
    each colour and divide by it.  The code is mid grey everywhere on average, so the surface is the lens."""
    n = y.shape[0]
    a, b = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing='ij')
    A = np.stack([np.ones_like(a), a, b, a * a, a * b, b * b], -1).reshape(-1, 6)
    out = np.empty_like(y)
    for c in range(3):
        s = (A @ np.linalg.lstsq(A, y[:, :, c].ravel(), rcond=None)[0]).reshape(n, n)
        out[:, :, c] = y[:, :, c] / s * s.mean()
    return out


def guesses(y, plan):
    """The reader of ../wave.py up to its soft guesses (copied from wave.decode, which goes on to the code)."""
    Y = np.fft.fft2(y - y.mean((0, 1)), axes=(0, 1))
    H, noise = wave.learn(plan, Y)
    Z, nv = wave.estimate(plan, Y, H, noise)
    llr = plan.soft(Z, nv)
    scr = np.random.default_rng(plan.scramble_seed).integers(0, 2, plan.nbits)
    return np.clip(llr * (1 - 2.0 * scr), -10, 10)


def carried(y, plan, coded):
    """How much of a bit each soft guess really carries (the coded bits being known here), and that in KB."""
    llr = guesses(y, plan) * (1 - 2.0 * coded)
    share = float(1 - np.mean(np.log2(1 + np.exp(-llr.astype(np.float64)))))
    return dict(share=share, kb=plan.nbits * share / 8000)


def read(y, plan, data, coded=None):
    """The whole reader: True only if the bytes came back and passed their SHA-256."""
    out, facts = wave.decode(y, plan, len(data))
    r = dict(whole=bool(out == data), passes=int(facts['passes']))
    if coded is not None:
        llr = facts['llr'].astype(np.float64) * (1 - 2.0 * coded)
        r['share'] = float(1 - np.mean(np.log2(1 + np.exp(-llr))))
    return r
