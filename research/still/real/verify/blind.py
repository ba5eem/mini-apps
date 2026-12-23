#!/usr/bin/env python3
"""Does ../softness.py with ../match.py give the right blur when the phone's processing is not the one it was built on?
SIMULATION ONLY.

    python3 blind.py folder-for-the-photos shown.jpg out.txt [name name ...]

../match.py was tuned on pretend photos whose colours are filled in the plain way and whose sharpening has a radius of
1.2 pixels.  A real phone does neither for certain.  Here a real picture (one of those shown on a screen in a published
set) is shrunk to a pretend screen of 2.03 camera pixels to a screen pixel and photographed by ../../../chart/pretend.py.
Then the raw photo is developed in other ways: colours filled in plainly or by the edge-following method most converters
use (AHD, from LibRaw), sharpened with a radius of 0.7, 1.2 or 2.5 pixels, saved as HEIC.  The blur may also be that
of a lens out of focus (a disc) and not a Gaussian.  Then the same two scripts are asked what the blur was.
"""
import os, sys
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ('../../../chart', '..'):
    sys.path.insert(0, os.path.join(HERE, p))
import pretend as P, softness as S, grid as G, match as M, calibrate as C
PITCH = 2.03
# name: blur, disc radius (0: Gaussian), how colours are filled in, sharpening, its radius
CASES = {
    'as-built-0.7': (.7, 0, 'plain', .6, 1.2), 'as-built-1.1': (1.1, 0, 'plain', .6, 1.2), 'as-built-1.5': (1.5, 0, 'plain', .6, 1.2),
    'strong-1.1': (1.1, 0, 'plain', 1.5, 1.2), 'fine-1.1': (1.1, 0, 'plain', 1.5, .7), 'wide-1.1': (1.1, 0, 'plain', 1.0, 2.5),
    'ahd-0.7': (.7, 0, 'ahd', .6, 1.2), 'ahd-1.1': (1.1, 0, 'ahd', .6, 1.2), 'ahd-strong-1.1': (1.1, 0, 'ahd', 1.5, 1.2), 'ahd-strong-1.4': (1.4, 0, 'ahd', 1.5, 1.2),
    'disc-1.1': (.6, 1.84, 'plain', .6, 1.2), 'ahd-disc-1.1': (.6, 1.84, 'ahd', 1.2, 1.2),
}


def disc_filter(plane, sig, mode='reflect', r=0.0, extra=0.0):
    out = ndi.gaussian_filter(plane, sig, mode=mode)
    k = int(np.ceil(r)); y, x = np.mgrid[-k:k + 1, -k:k + 1]
    d = np.clip(r + .5 - np.hypot(y, x), 0, 1).astype(np.float32)
    from scipy.signal import fftconvolve
    return fftconvolve(np.pad(out, k, mode='reflect'), d / d.sum(), mode='valid').astype(np.float32)


def develop(raw, out, how, sharpen, radius):
    """Raw photo to HEIC: colours filled in, colour mixing undone, sharpened, tone curve, extra contrast, saved with loss."""
    import tifffile, pillow_heif
    from PIL import Image
    if how == 'ahd':
        import rawpy
        with rawpy.imread(raw) as r:
            rgb = r.postprocess(demosaic_algorithm=rawpy.DemosaicAlgorithm.AHD, gamma=(1, 1), no_auto_bright=True, output_bps=16, use_camera_wb=False,
                                user_wb=[1 / P.SENS[0], 1, 1 / P.SENS[2], 1], output_color=rawpy.ColorSpace.raw, user_flip=0).astype(np.float32)
        rgb /= np.percentile(rgb[::7, ::7], 99.5)
        rgb = np.clip(rgb @ np.linalg.inv(P.XT).T, 0, None) * .9
    else:
        dn = tifffile.imread(raw).astype(np.float32); lin = (dn - P.BLACK) / (P.WHITE - P.BLACK)
        cfa = np.zeros(lin.shape, np.int8); cfa[0::2, 1::2], cfa[1::2, 0::2], cfa[1::2, 1::2] = 1, 1, 2
        rgb = np.empty(lin.shape + (3,), np.float32)
        a, b = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], np.float32), np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], np.float32)
        for c, k in ((0, a), (1, b), (2, a)):
            m = (cfa == c).astype(np.float32)
            rgb[:, :, c] = ndi.convolve(lin * m, k, mode='mirror') / ndi.convolve(m, k, mode='mirror') / P.SENS[c]
        rgb = np.clip(rgb @ np.linalg.inv(P.XT).T, 0, None) / .6 * .9
    for c in range(3):
        rgb[:, :, c] += sharpen * (rgb[:, :, c] - ndi.gaussian_filter(rgb[:, :, c], radius))
    v = P.encode(rgb); v = .5 + .5 * np.tanh(.8 * (2 * v - 1)) / np.tanh(.8)
    pillow_heif.register_heif_opener()
    Image.fromarray((np.clip(v, 0, 1) * 255 + .5).astype(np.uint8)).save(out, quality=92)


if __name__ == '__main__':
    from PIL import Image
    folder, shown, log = sys.argv[1:4]
    os.makedirs(folder, exist_ok=True)
    full = np.asarray(Image.open(shown).convert('RGB'))
    h, w = int(1512 * 1.02), int(2016 * 1.02); y, x = (full.shape[0] - h) // 2, (full.shape[1] - w) // 2
    full = full[max(0, y):max(0, y) + h, max(0, x):max(0, x) + w]
    # Shrunk to the screen's pixels in light, each the average of what it covers (done on a picture 4 times as fine).
    H, W = int(full.shape[0] / PITCH), int(full.shape[1] / PITCH)
    lum = P.decode(full.astype(np.float32))
    fine = np.repeat(np.repeat(lum, 4, 0), 4, 1)
    at = lambda n, m: np.minimum((np.arange(n + 1) * m / n).round().astype(int), m)
    r = np.add.reduceat(np.add.reduceat(fine, at(H, fine.shape[0])[:-1], 0), at(W, fine.shape[1])[:-1], 1)
    r /= (np.diff(at(H, fine.shape[0]))[:, None] * np.diff(at(W, fine.shape[1]))[None])[..., None]
    rgb = (P.encode(r) * 255).round().astype(np.uint8)
    k = full.shape[1] / W
    out = open(log, 'a')
    say = lambda s: (print(s, flush=True), out.write(s + '\n'), out.flush())
    say(f'SIMULATED.  Shown picture: {os.path.basename(shown)}.  One photo each.  True blur (for a disc, the Gaussian of the same spread) against what the scripts say.')
    say(f"{'case':<16} true | total sigma | shrunk: blur sharpening | sharp: blur sharpening | detail only, 0.6: shrunk, sharp | detail only, 1.2: shrunk, sharp | grid strength | H .10 .15 .20 .25")
    plain = lambda H, p, n, s: min(((np.minimum(1 / .05, 1 / (.05 + .1 * np.clip((M.F * p - .5) / .1, 0, None))) ** 2 * (np.interp(M.F, M.MID, H) / np.interp(M.F[0], M.MID, H) - M.detail(b, s, p, n)) ** 2).mean(), b) for b in np.arange(.2, 4.01, .05))[1]
    for name in sys.argv[4:] or CASES:
        blur, disc, how, sharpen, radius = CASES[name]
        raw = os.path.join(folder, f'b{blur}-d{disc}.dng')
        a = P.arguments().parse_args([raw, '--sub', '1', '--ss', '6', '--m', str(PITCH), '--blur', str(blur), '--sensor', '2016', '1512', '--bend', '-0.006', '--seed', '7'])
        if not os.path.exists(raw):
            keep = P.ndi
            if disc:
                class Own:
                    def __getattr__(self, q): return getattr(keep, q)
                    def gaussian_filter(self, plane, sig, mode='reflect'): return disc_filter(plane, sig, mode, r=disc * 6 / PITCH)
                P.ndi = Own()
            P.pretend(a, rgb)
            P.ndi = keep
        photo = os.path.join(folder, name + '.heic')
        develop(raw, photo, how, sharpen, radius)
        z = S.zone(S.measure(photo, C.laid(full, a, k), step=160), 0, 1.01)
        g = G.look(photo); st = float(np.median(g[:, 2])) if len(g) > 2 else None
        if not z: say(f'{name:<16} no tile usable'); continue
        one, two = M.match(z['H'], PITCH, st, 2), M.match(z['H'], PITCH, st, 1)
        true = np.hypot(blur, disc / 2)
        q = lambda f: np.interp(f, S.MID, z['H'])
        say(f"{name:<16} {true:.2f} | {z['sigma']:.2f} | {one[0]:.2f} {one[1]:.1f} | {two[0]:.2f} {two[1]:.1f} | {plain(z['H'], PITCH, 2, .6):.2f} {plain(z['H'], PITCH, 1, .6):.2f} | {plain(z['H'], PITCH, 2, 1.2):.2f} {plain(z['H'], PITCH, 1, 1.2):.2f} | " + (f'{st:.3f}' if st else '-') + ' | ' + ' '.join(f'{q(f):.2f}' for f in (.1, .15, .2, .25)))
