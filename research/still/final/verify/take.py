#!/usr/bin/env python3
"""Pretend photos to test the reader in the folder above with, changed in ways it was not made with.  SIMULATION ONLY.

    python3 take.py near|main|other SCREEN FOLDER TRUTH COUNT ENDING [CHANGE=VALUE ...] [-- words for close.py or pretend.py]

Every code holds 100,146 fresh bytes from the operating system.  They go into the file TRUTH, the photos (0.heic ...) into FOLDER.
near: ../../nearer/close.py, lens wide_careful, held as final/trial.py holds it.  main: ../../check2/make.py with the settings of
../../realcam/trial.py ("camera=typical" and so on), tipped, turned and placed at random as final/trial.py does.  Those files are not
changed; this one stands in for parts of them.  other: ../../other-camera/camera.py, a second pretend close-up camera from another hand (SCREEN is
tablet or laptop, camera=mild or careful, and any of its own settings).  CHANGES:

  kernel=NAME-DOMAIN   how a Mac blends the cells into real pixels.  "mitchell" (Mitchell and Netravali's cubic, a third and a third, widened by
                       the shrinking) and "gauss" (a bell, sigma 0.55 real pixels) are not on the reader's list; linear, cubic, lanczos, area are.
                       It starts at a random place on the pixels
  p3=1                 the screen has wider colours than the page (as Macs, iPhones and iPads do), so the numbers of the page are changed into the
                       screen's own, rounded to 8 bits, before anything is blended
  lop=1.5              one side of the photo is softer: the blur there has this much more (sigma, in camera pixels, added in squares), growing from
                       the middle line to the right edge of the photo (near) or of the code (main)
  shake=0.6            (main) the hand moves by so many camera pixels while the photo is open, as in ../../check2/make.py
  curve=film           another bend of brightness than the tanh of the pretend cameras: a toe and a long shoulder
"""
import importlib.util, inspect, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..', '..')
sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(STILL, 'nearer'), os.path.join(STILL, 'check2'), STILL, os.path.join(STILL, '..', 'chart')]
import cellcode                                        # noqa: E402  (first: the one with k100 in it)
import make, pretend                                   # noqa: E402

P3 = np.array([[.8225, .1774, 0], [.0332, .9669, 0], [.0171, .0724, .9108]])            # light of an sRGB page -> light of a P3 screen
FILM = 'x = 3 * v ** 1.5; v = x * (1 + x / 9) / (1 + x)'


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def screen(change):
    """A stand-in for pretend.py's screen()."""
    base = pretend.screen
    if 'kernel' in change:
        mac = module('mac_screen', os.path.join(STILL, 'mac', 'screen.py'))
        old = mac.weights

        def weights(kernel, n, scale, start=0.0, first=0):
            if kernel not in ('mitchell', 'gauss'):
                with np.errstate(invalid='ignore'):
                    w = old(kernel, n, scale, start, first)
                return np.where(np.isnan(w), np.eye(n)[-1], w)                      # a last pixel that lies wholly beyond the drawing
            at = (np.arange(int(round(n * scale))) + 0.5 + start) / scale - 0.5
            d = np.abs(at[:, None] - np.arange(n)[None]) * scale                    # in real pixels
            if kernel == 'gauss':
                w = np.exp(-d * d / 2 / .55 ** 2)
            else:
                w = np.where(d < 1, 7 * d ** 3 - 12 * d ** 2 + 16 / 3, np.where(d < 2, -7 / 3 * d ** 3 + 12 * d ** 2 - 20 * d + 32 / 3, 0)) / 6
            return w / w.sum(1, keepdims=True)
        mac.weights = weights
        start = np.random.default_rng(int.from_bytes(os.urandom(4), 'big')).uniform(0, 1)
        print(f'  blended by {change["kernel"]}, starting {start:.3f} of a pixel in  (simulation)')
        base = mac.real_screen(f'{change["kernel"]}-{start:.4f}')
    if 'p3' in change:
        plain = base

        def base(rgb, *more, **kw):
            light = cellcode.decode_srgb(np.asarray(rgb) / 255) @ P3.T
            return plain(np.round(255 * cellcode.encode_srgb(light)).astype(np.uint8), *more, **kw)
    return base


def changed(module_, function, pairs):
    text = inspect.getsource(getattr(module_, function))
    for a, b in pairs:
        assert text.count(a) == 1, a
        text = text.replace(a, b)
    exec(text, module_.__dict__)


def main():
    kind, name, folder, truth, count, ending, rest = *sys.argv[1:5], int(sys.argv[5]), sys.argv[6], sys.argv[7:]
    cut = rest.index('--') if '--' in rest else len(rest)
    change, words = dict(e.split('=') for e in rest[:cut]), rest[cut + 1:]
    photos = ','.join(f'{folder}/{i}.{ending}' for i in range(count))
    if kind == 'other':
        cam = module('other_camera', os.path.join(STILL, 'other-camera', 'camera.py'))
        rng = np.random.default_rng(int.from_bytes(os.urandom(8), 'big'))
        while True:
            s = dict(cam.draw(rng, change.get('camera', 'careful')), screen=name)
            s.update({k: v if k == 'blend' else type(s[k])(float(v)) for k, v in change.items() if k != 'camera'})
            if cam.fits(s):
                break
        data = os.urandom(cellcode.layout('k100').nbytes)
        with open(truth, 'wb') as f:
            f.write(data)
        photo, facts = cam.shoot(cellcode.make('k100', data), s, rng)
        cam.save(photo, photos, s['quality'])
        print(f'  k100 {len(data)} bytes, {facts}, { {k: round(v, 3) if isinstance(v, float) else v for k, v in s.items()} }, file {os.path.getsize(photos)} bytes  (simulation)')
        return
    make.real_screen = screen(change)
    if change.get('curve') == 'film':
        changed(make, 'writer', [('v = 0.5 + 0.5 * np.tanh(a.contrast * (2 * v - 1)) / np.tanh(a.contrast)', FILM)])
    lop = float(change.get('lop', 0))
    if kind == 'near':
        close = module('close', os.path.join(STILL, 'nearer', 'close.py'))
        if lop:
            changed(close, 'camera', [('np.minimum(g, 4) + off ** 2)', f'np.minimum(g, 4) + off ** 2 + np.clip({lop} * x / (SW / 2), 0, None) ** 2)')])
        sys.argv = ['close.py', 'k100', photos, truth, name, 'wide_careful'] + 'hold=10 m=5.9 nits=400 time=.025 speed=5 vary=1'.split() + words
        close.main()
        return
    real, trial = module('real', os.path.join(STILL, 'realcam', 'trial.py')), module('trial', os.path.join(HERE, '..', 'trial.py'))
    said = (real.SCREENS[name] + ' ' + real.CAMERAS[change['camera']]).split()
    fx = [w for w in said if '=' in w]
    said = [w for w in said if '=' not in w]
    fx += [f'shake={change["shake"]}'] if 'shake' in change else []
    if lop:
        fx = [w for w in fx if not w.startswith('edge=')]

        class Lens(make.Lens):
            def gaussian_filter(self, x, sig, **kw):
                if kw.get('mode') != 'reflect':
                    return super().gaussian_filter(x, sig, **kw)
                a, no, near = self.a, self.colour, self.a.blur
                px = sig / np.sqrt(near ** 2 + 1 / 12)
                over = np.clip((np.arange(x.shape[1]) - x.shape[1] / 2) / (375 / 2 * a.m * px), 0, 1).astype(np.float32) ** 2       # 0 up to the middle, 1 at the right side
                out = np.zeros_like(x)
                for k in range(4):
                    a.blur, self.colour = np.sqrt(near ** 2 + lop ** 2 * k / 3), no
                    out += super().gaussian_filter(x, px * np.sqrt(a.blur ** 2 + 1 / 12), **kw) * np.clip(1 - np.abs(over * 3 - k), 0, 1)
                a.blur = near
                return out
        make.Lens = Lens
    trial.make(['k100', photos, truth] + fx + ['--'] + said + trial.held() + words)


if __name__ == '__main__':
    main()
