"""Makes pretend photos of a still code from fresh random bytes, with flaws ../../chart/pretend.py leaves out.  SIMULATION ONLY.

    python3 make.py RUNG PHOTO TRUTH [EFFECT=NUMBER ...] [-- pretend.py's own options]
    python3 make.py f a.heic,b.heic,c.heic truth.bin -- --sub 2 ...      several photos of one code on one screen

The bytes and the seed for the noise come from the operating system.  The bytes go into the file TRUTH, which should
lie in another folder than the photo.  pretend.py is not changed; this file stands in for some of its parts.

  the lens (everything keeps the spread, the "second moment", that --blur asks for, unless it says otherwise)
    disc=1          the blur is an evenly lit disc, as a lens out of focus makes, of radius 2 x --blur, not a Gaussian
    disc=0.5        half of the spread (of its square) is a disc and the rest is Gaussian
    red=1.3 green=1 blue=1.6     the blur of the screen's red, green and blue light, times this
    shake=2         the phone also moves this many camera pixels, 30 degrees up, during the photo
    halo=0.1        this share of the light is spread much wider (a Gaussian of 5 x --blur)
  the sensor
    quad=1          photosites of one colour in blocks of 2 x 2, as on the sensors behind a phone's 2x button.  The
                    missing colours are filled in plainly, which blurs a little more
  the phone (ordinary photos)
    clean=1         noise reduction: detail in each 5 x 5 patch is pressed flat by the share of it that the phone would
                    expect to be noise (a local Wiener filter, told the true noise), brightness and colour apart
    chroma=1.5      colour differences are smoothed with this sigma, in camera pixels
    mb=3            the saving quality is chosen so that the file is at most this many million bytes
  the screen
    diamond=1       a phone's OLED: every pixel has green, every other one red, the rest blue, and the screen blends each
                    red or blue with the four pixels round it.  Use --ss 12 with --sub 3
"""
import inspect, os, sys
import numpy as np
from scipy import fft, ndimage as ndi
from scipy.special import j1
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', '..', 'chart')]
import cellcode, pretend, shoot                  # noqa: E402

real_screen = pretend.screen


class Lens:
    """Stands in for scipy.ndimage inside pretend.py; only the lens blur is different."""
    def __init__(self, fx, a):
        self.fx, self.a, self.colour = fx, a, 0

    def __getattr__(self, name):
        return getattr(ndi, name)

    def gaussian_filter(self, x, sig, **kw):
        if kw.get('mode') != 'reflect':
            return ndi.gaussian_filter(x, sig, **kw)
        fx, a = self.fx, self.a
        c, self.colour = self.colour % 3, self.colour + 1
        px = sig / np.sqrt(a.blur ** 2 + 1 / 12)                       # samples to a camera pixel
        b = a.blur * fx.get(('red', 'green', 'blue')[c], 1.0)
        fy, fx_ = np.meshgrid(fft.fftfreq(x.shape[0]) * px, fft.rfftfreq(x.shape[1]) * px, indexing='ij')     # cycles a camera pixel
        f2 = (fy ** 2 + fx_ ** 2).astype(np.float32)
        gauss = lambda s: np.exp(-2 * np.pi ** 2 * s * s * f2)
        d = fx.get('disc', 0.0)
        t = gauss(b * np.sqrt(1 - d))
        if d:
            q = 2 * np.pi * np.sqrt(f2) * 2 * b * np.sqrt(d)
            q[0, 0] = 1e-3
            t = t * (2 * j1(q) / q)
        if 'halo' in fx:
            t = (1 - fx['halo']) * t + fx['halo'] * gauss(5 * b)
        if 'shake' in fx:
            t = t * np.sinc(fx['shake'] * (fx_ * np.cos(np.pi / 6) + fy * np.sin(np.pi / 6)))
        t = (t * gauss(np.sqrt(1 / 12))).astype(np.float32)            # the photosite's own width, as pretend.py has it
        # the picture repeats beyond its edge, which is plain white screen: the same as mirroring it
        return fft.irfft2(fft.rfft2(x) * t, x.shape).astype(np.float32)


def diamond(rgb, per, sub, uneven, rng, rescale=1.0, margin=16):
    """pretend.py's screen() for an OLED phone."""
    assert per == 4 and rescale == 1, 'use --ss 12 with --sub 3'
    H, W, _ = rgb.shape
    drawn = np.full((H + 2 * margin, W + 2 * margin, 3), 255, np.float32)
    drawn[margin:-margin, margin:-margin] = rgb
    light = np.repeat(np.repeat(pretend.LO + (pretend.HI - pretend.LO) * pretend.decode(drawn), sub, 0), sub, 1).astype(np.float32)
    k = np.array([[0, .125, 0], [.125, .5, .125], [0, .125, 0]], np.float32)
    for c in (0, 2):
        light[:, :, c] = ndi.convolve(light[:, :, c], k, mode='nearest')
    light *= 1 + rng.normal(0, uneven, light.shape).astype(np.float32)
    n, m = light.shape[:2]
    i, j = np.mgrid[0:n, 0:m]
    fine = np.zeros((n * per, m * per, 3), np.float32)
    for y in (0, 1):
        for x in (0, 1):
            fine[y::per, x::per, 1] = light[:, :, 1] * 4
            for c, odd in ((0, 0), (2, 1)):
                fine[2 + y::per, 2 + x::per, c] = light[:, :, c] * ((i + j) % 2 == odd) * 8
    return fine, margin, per * sub


def tent(n):
    t = np.concatenate([np.arange(1, n + 1), np.arange(n - 1, 0, -1)]).astype(np.float32)
    return np.outer(t, t)


def clean(v, noise, size=5):
    """A local Wiener filter.  v: one plane; noise: the variance the phone expects, place by place."""
    mean = ndi.uniform_filter(v, size)
    var = np.maximum(ndi.uniform_filter(v * v, size) - mean * mean, 1e-9)
    return mean + (v - mean) * np.clip(1 - noise / var, 0, 1)


def writer(fx):
    def write(path, dn, cfa, a):
        from PIL import Image
        P = pretend
        lin = (dn.astype(np.float32) - P.BLACK) / (P.WHITE - P.BLACK)
        rgb = np.empty(lin.shape + (3,), np.float32)
        kernels = (tent(4), tent(3), tent(4)) if 'quad' in fx else (tent(2), np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], np.float32), tent(2))
        for c, k in enumerate(kernels):
            m = (cfa == c).astype(np.float32)
            rgb[:, :, c] = ndi.convolve(lin * m, k, mode='mirror') / ndi.convolve(m, k, mode='mirror') / P.SENS[c]
        rgb = np.clip(rgb @ np.linalg.inv(P.XT).T.astype(np.float32), 0, None) / a.white * 0.9
        if 'clean' in fx or 'chroma' in fx:
            L = np.array([0.2126, 0.7152, 0.0722], np.float32)
            v = P.encode(rgb).astype(np.float32)
            Y = v @ L
            D = v - Y[:, :, None]
            if 'clean' in fx:
                # How much of a patch's variance is noise: measured by the phone on a plain white part of this same photo.
                flat = np.s_[a.sensor[1] // 2 - 200:a.sensor[1] // 2 + 200, 150:450]
                lo = lambda p: float(np.var((p - ndi.uniform_filter(p, 5))[flat]))
                Y = clean(Y, fx['clean'] * lo(Y))
                D = np.stack([clean(D[:, :, c], fx['clean'] * lo(D[:, :, c])) for c in range(3)], -1)
            if 'chroma' in fx:
                D = np.stack([ndi.gaussian_filter(D[:, :, c], fx['chroma']) for c in range(3)], -1)
            rgb = cellcode.decode_srgb(Y[:, :, None] + D).astype(np.float32)
        if a.sharpen:
            for c in range(3):
                rgb[:, :, c] += a.sharpen * (rgb[:, :, c] - ndi.gaussian_filter(rgb[:, :, c], 1.2))
        v = P.encode(rgb)
        if a.contrast:
            v = 0.5 + 0.5 * np.tanh(a.contrast * (2 * v - 1)) / np.tanh(a.contrast)
        img = Image.fromarray((np.clip(v, 0, 1) * 255 + 0.5).astype(np.uint8))
        import pillow_heif
        pillow_heif.register_heif_opener()
        q, tried = a.quality, []
        if 'mb' in fx:
            lo, hi = 5, 92
            while lo < hi:                                             # the best quality that fits
                q = (lo + hi + 1) // 2
                img.save(path, quality=q)
                tried.append((q, os.path.getsize(path)))
                lo, hi = (q, hi) if tried[-1][1] <= fx['mb'] * 1e6 else (lo, q - 1)
            q = lo
        img.save(path, quality=q)
        print(f'  saved at quality {q}, {os.path.getsize(path) / 1e6:.2f} million bytes')
    return write


def camera(fx):
    """pretend.pretend, with the sensor's colours in blocks of 2 x 2 if asked for: one line of its text is replaced."""
    if 'quad' not in fx:
        return pretend.pretend
    text = inspect.getsource(pretend.pretend)
    line = 'cfa[0::2, 0::2], cfa[0::2, 1::2], cfa[1::2, 0::2], cfa[1::2, 1::2] = 0, 1, 1, 2'
    assert text.count(line) == 1
    exec(text.replace(line, 'yy, xx = np.mgrid[0:SH, 0:SW] // 2 % 2; cfa[:] = yy + xx; del yy, xx'), pretend.__dict__)
    return pretend.__dict__['pretend']


def main():
    rung, photos, truth, rest = sys.argv[1], sys.argv[2].split(','), sys.argv[3], sys.argv[4:]
    cut = rest.index('--') if '--' in rest else len(rest)
    fx, opts = {k: float(v) for k, v in (e.split('=') for e in rest[:cut])}, rest[cut + 1:]
    known = {'disc', 'red', 'green', 'blue', 'shake', 'halo', 'quad', 'clean', 'chroma', 'mb', 'diamond'}
    assert set(fx) <= known, set(fx) - known
    onphone = '--phone' in opts
    opts = [o for o in opts if o != '--phone']
    fresh = lambda: int.from_bytes(os.urandom(4), 'big')
    data = os.urandom(cellcode.layout(rung).nbytes)
    with open(truth, 'wb') as f:
        f.write(data)
    code = cellcode.make(rung, data)
    if onphone:
        code = shoot.phone(code)
    glass = fresh()                                                    # one screen for all photos of this code
    base = diamond if 'diamond' in fx else real_screen
    pretend.screen = lambda rgb, per, sub, uneven, _, *more, **kw: base(rgb, per, sub, uneven, np.random.default_rng(glass), *more, **kw)
    take = camera(fx)
    for n, photo in enumerate(photos):
        a = pretend.arguments().parse_args([photo, '--seed', str(fresh())] + opts)
        if n:                                                          # the hand has moved since the last one
            hand = np.random.default_rng(fresh())
            a.tilt = [t + d for t, d in zip(a.tilt, hand.normal(0, 0.7, 2))]
            a.shift = [t + d for t, d in zip(a.shift, hand.normal(0, 3, 2))]
            a.rotate += hand.normal(0, 0.7)
            a.m *= 1 + hand.normal(0, 0.01)
        if fx:
            pretend.ndi = Lens(fx, a) if set(fx) & {'disc', 'red', 'green', 'blue', 'shake', 'halo'} else ndi
            if not photo.endswith('.dng'):
                pretend.write_processed = writer(fx)
        facts = take(a, rgb=code)
        os.remove(os.path.splitext(photo)[0] + '.json')                # pretend.py's note of what it pretended
        print(f"  {rung} {len(data)} bytes, seed {a.seed}, turned {a.rotate:.2f}, tipped {np.round(a.tilt, 2).tolist()}, m {a.m:.3f}, "
              f"clipped {facts['clipped']:.4f}, file {os.path.getsize(photo)} bytes  (simulation)")


if __name__ == '__main__':
    main()
