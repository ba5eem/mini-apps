"""Pretend photos of a still code with things added that ../../chart/pretend.py leaves out.  SIMULATION ONLY.

    python3 harsh.py RUNG out.heic SEED [EFFECT=NUMBER ...] [-- pretend.py's own options]

The bytes come from /dev/urandom (not from SEED, which only makes the noise) and are saved as out.truth, so that the
reader's answer can be compared later by another program.  pretend.py is not changed: this file puts itself round its
`screen`, its lens blur and its `write_processed`.  Every effect's size is a guess, not taken from a real phone.

  on the screen
    desk=1         the code sits on a white page on a dark-edged laptop on a grey desk (shoot.py's own desk()), not on endless white
    uneven=0.15    the screen's light falls off smoothly: this much less at one side and at the corners
    window=0.05    a window mirrored in the glass, out of focus: this much of the screen's white added, over a third of it
    scaler=3       with --rescale: the Mac blends drawn pixels with a sharper (cubic) curve, not pretend.py's straight line
  in the lens
    edge=2.0       the blur (camera pixels) grows from --blur at the middle of the picture to this at its corners
    shake=2.0      the phone moves this many camera pixels in a straight line (30 degrees up) while the photo is taken
  in the phone (.heic, .jpg, .png only)
    chroma=1.5     colour differences are smoothed with this sigma, camera pixels, as noise reduction does; brightness is not
    core=0.03      small detail in brightness (up to about this much of the range) is taken for noise and pressed flat
    lumcurve=0.8   the contrast curve is worked out from brightness and applied to all three colours alike, in place of
                   pretend.py's own curve for each colour by itself
    local=0.3      brightness is evened out over areas about 40 pixels wide, this strongly (local tone mapping)
    bright=1.2     the photo comes out this much brighter than pretend.py's, so more of it runs into white
"""
import hashlib, os, sys
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.environ.get('STILL', os.path.join(HERE, '..'))
sys.path[:0] = [STILL, os.path.join(STILL, '..', 'chart')]
import cellcode, pretend, shoot                  # noqa: E402

real_screen = pretend.screen


class Lens:
    """Stands in for scipy.ndimage inside pretend.py; only the lens blur is different."""
    def __init__(self, fx, a):
        self.fx, self.a = fx, a

    def __getattr__(self, name):
        return getattr(ndi, name)

    def map_coordinates(self, x, at, **kw):
        if 'scaler' in self.fx and kw.get('mode') == 'nearest':        # only the re-scaling of the screen asks for this
            return np.clip(ndi.map_coordinates(x, at, order=int(self.fx['scaler']), mode='nearest'), 0, 255)
        return ndi.map_coordinates(x, at, **kw)

    def gaussian_filter(self, x, sig, **kw):
        if kw.get('mode') != 'reflect':
            return ndi.gaussian_filter(x, sig, **kw)
        fx, a = self.fx, self.a
        ss = sig * a.m / np.sqrt(a.blur ** 2 + 1 / 12)                 # samples to a cell
        if 'shake' in fx:
            n = fx['shake'] * ss / a.m
            r = int(np.ceil(n / 2)) + 1
            t = np.linspace(-n / 2, n / 2, 201)
            k = np.zeros((2 * r + 1, 2 * r + 1), np.float32)
            for q in t:
                y, xx = r + q * np.sin(np.pi / 6), r + q * np.cos(np.pi / 6)
                i, j = int(y), int(xx)
                for di, dj, w in ((0, 0, (1 - y + i) * (1 - xx + j)), (1, 0, (y - i) * (1 - xx + j)), (0, 1, (1 - y + i) * (xx - j)), (1, 1, (y - i) * (xx - j))):
                    k[i + di, j + dj] += w
            x = ndi.convolve(x, k / k.sum(), mode='nearest')
        if 'edge' not in fx:
            return ndi.gaussian_filter(x, sig, **kw)
        far = np.sqrt(fx['edge'] ** 2 + 1 / 12) * ss / a.m
        n = x.shape[0]
        q = (np.arange(n) - n / 2) / (375 * ss / 2)
        want = sig ** 2 + (far ** 2 - sig ** 2) * np.clip((q[:, None] ** 2 + q[None] ** 2) / 2, 0, 1)      # variance, middle -> corner
        steps = np.linspace(sig ** 2, far ** 2, 6)
        out, at = np.zeros_like(x), (want - steps[0]) / (steps[1] - steps[0])
        for s, v in enumerate(steps):
            out += ndi.gaussian_filter(x, np.sqrt(v), mode='reflect') * np.clip(1 - np.abs(at - s), 0, 1).astype(np.float32)
        return out


def make_screen(fx):
    def screen(*args, **kw):
        fine, margin, ss = real_screen(*args, **kw)
        n = fine.shape[0]
        q = ((np.arange(n) - n / 2) / (375 * ss / 2)).astype(np.float32)
        y, x = q[:, None], q[None]
        if 'uneven' in fx:                                             # up to 1 at the darkest corner of the picture
            fine *= (1 - fx['uneven'] * (0.5 * (x + 1) / 2 + 0.5 * (x * x + y * y) / 2))[:, :, None]
        if 'window' in fx:
            up = lambda t: 1 / (1 + np.exp(-t / 0.05))                 # the edge of the window is about 20 cells soft
            fine += (fx['window'] * 0.95 * up(x + 0.2) * up(0.5 - x) * up(y + 0.7) * up(0.3 - y) * (1 - 0.8 * up((x - 0.15) * 1.0) * up(0.2 - x)))[:, :, None]
        return fine, margin, ss
    return screen


def write_processed(fx):
    def write(path, dn, cfa, args):
        from PIL import Image
        P, B, W = pretend, pretend.BLACK, pretend.WHITE
        lin = (dn.astype(np.float32) - B) / (W - B)
        rgb = np.empty(lin.shape + (3,), np.float32)
        kRB, kG = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], np.float32), np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], np.float32)
        for c, k in ((0, kRB), (1, kG), (2, kRB)):
            m = (cfa == c).astype(np.float32)
            rgb[:, :, c] = ndi.convolve(lin * m, k, mode='mirror') / ndi.convolve(m, k, mode='mirror') / P.SENS[c]
        rgb = np.clip(rgb @ np.linalg.inv(P.XT).T.astype(np.float32), 0, None) / args.white * 0.9 * fx.get('bright', 1.0)
        L = np.array([0.2126, 0.7152, 0.0722], np.float32)
        if 'chroma' in fx or 'core' in fx:                             # noise reduction, on numbers bent like sRGB
            v = P.encode(rgb).astype(np.float32)
            Y = v @ L
            D = v - Y[:, :, None]
            if 'chroma' in fx:
                D = np.stack([ndi.gaussian_filter(D[:, :, c], fx['chroma']) for c in range(3)], -1)
            if 'core' in fx:
                low = ndi.gaussian_filter(Y, 1.2)
                d = Y - low
                Y = low + d * (1 - np.exp(-(d / fx['core']) ** 2))
            rgb = cellcode.decode_srgb(Y[:, :, None] + D).astype(np.float32)
        if 'local' in fx:
            Y = ndi.gaussian_filter(rgb @ L, 40) + 1e-3
            rgb = rgb * ((Y / Y.mean()) ** -fx['local'])[:, :, None]
        if args.sharpen:
            for c in range(3):
                rgb[:, :, c] += args.sharpen * (rgb[:, :, c] - ndi.gaussian_filter(rgb[:, :, c], 1.2))
        v = P.encode(rgb)
        bend = lambda t, k: 0.5 + 0.5 * np.tanh(k * (2 * t - 1)) / np.tanh(k)
        if 'lumcurve' in fx:
            Y = np.clip(v @ L, 1e-3, None)
            v = v * (np.clip(bend(Y, fx['lumcurve']), 0, None) / Y)[:, :, None]
        elif args.contrast:
            v = bend(v, args.contrast)
        img = Image.fromarray((np.clip(v, 0, 1) * 255 + 0.5).astype(np.uint8))
        if path.lower().endswith('.heic'):
            import pillow_heif
            pillow_heif.register_heif_opener()
        img.save(path, **({} if path.endswith('.png') else dict(quality=args.quality)))
        print('  burnt out to 255:', [round(float((np.asarray(img)[1000:2000, 1500:2500, c] == 255).mean()), 3) for c in range(3)])
    return write


if __name__ == '__main__':
    rung, out, seed, rest = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    cut = rest.index('--') if '--' in rest else len(rest)
    fx, opts = {k: float(v) for k, v in (e.split('=') for e in rest[:cut])}, rest[cut + 1:]
    data = os.urandom(cellcode.layout(rung).nbytes)
    open(os.path.splitext(out)[0] + '.truth', 'wb').write(data)
    a = pretend.arguments().parse_args([out, '--seed', seed] + opts)
    pretend.screen, pretend.ndi, pretend.write_processed = make_screen(fx), Lens(fx, a), write_processed(fx)
    code = cellcode.make(rung, data)
    pretend.pretend(a, rgb=shoot.desk(code) if 'desk' in fx else code)
    print(f'{rung} {len(data)} bytes, {fx}, {" ".join(opts)}, file {os.path.getsize(out)} bytes, truth {hashlib.sha256(data).hexdigest()[:16]}  (simulation)')
