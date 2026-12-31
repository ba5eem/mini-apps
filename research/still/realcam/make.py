"""../check2/make.py with one more flaw, used the same way:

    edge=1.35       the blur in the code's corners, in camera pixels, growing from --blur in the middle with the square of the distance
"""
import copy, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'check2'))
import importlib.util                                             # noqa: E402
spec = importlib.util.spec_from_file_location('check2_make', os.path.join(HERE, '..', 'check2', 'make.py'))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
EDGE, Plain = {}, base.Lens


class Lens(Plain):
    def gaussian_filter(self, x, sig, **kw):
        if kw.get('mode') != 'reflect' or not EDGE:
            return super().gaussian_filter(x, sig, **kw)
        a, colour = self.a, self.colour
        px = sig / np.sqrt(a.blur ** 2 + 1 / 12)                       # samples to a camera pixel
        half = px * a.m * 375 / 2                                       # the code, from its middle to its side (it lies in the middle)
        down, across = [(np.arange(n) - (n - 1) / 2) / half for n in x.shape]
        far = np.clip((down[:, None] ** 2 + across[None] ** 2) / 2, 0, 1)
        steps = np.linspace(a.blur ** 2, EDGE['edge'] ** 2, 5)
        at, out = (far * (steps[-1] - steps[0])) / (steps[1] - steps[0]), np.zeros_like(x)
        for s, v in enumerate(steps):
            self.a, self.colour = copy.copy(a), colour
            self.a.blur = float(np.sqrt(v))
            out += super().gaussian_filter(x, px * np.sqrt(v + 1 / 12), **kw) * np.clip(1 - np.abs(at - s), 0, 1).astype(np.float32)
        self.a, self.colour = a, colour + 1
        return out


base.Lens = Lens
if __name__ == '__main__':
    for w in sys.argv[:]:
        if w.startswith('edge='):
            EDGE['edge'] = float(w[5:])
            sys.argv.remove(w)
    base.main()
