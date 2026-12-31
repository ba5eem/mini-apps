#!/usr/bin/env python3
"""How far the map is from the true places after each step, with and without the fairer votes of ../maps.py.  For trying things out, on pretend photos only.

    python3 maps_try.py PHOTO PLACES.npz [plain] [net] [settle]          plain: ../../reader/ as it is; net, settle: with that vote

TURN: quarters the photo was turned by.  Only the lines that say "off" use the true places: green, in cells, root mean square and worst, a constant shift left out."""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, *path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


photo, truth, what = sys.argv[1], np.load(sys.argv[2]), sys.argv[3:]
m = load('one_reader', '..', '..', 'reader', 'read.py')
maps = load('maps', '..', 'maps.py')
places, turn = m.places, int(os.environ.get('TURN', 0))
q = (np.arange(25) + .5) * 15
V, U = (z.ravel() for z in np.meshgrid(q, q, indexing='ij'))


def off(pl):
    x, y = pl(U, V, 1)
    x, y = x - pl.centre[0], y - pl.centre[1]
    for _ in range(turn):
        x, y = -y, x
    x, y = x + 4031 / 2, y + 3023 / 2
    d = np.stack([ndi.map_coordinates(truth[k], [y / 8, (x - 1) / 8], order=3, mode='nearest') - z for k, z in (('U', U), ('V', V))])
    d -= np.median(d, 1, keepdims=True)
    o = np.hypot(*d)
    return f'off {np.sqrt((o ** 2).mean()):.4f} worst {o.max():.3f}'


class Known(maps.Known if what != ['plain'] else places.Known):
    def follow_net(self, pl, rounds=4):
        print('      before the net:', off(pl))
        new = super().follow_net(pl, rounds) if 'net' in what or what == ['plain'] else places.Known.follow_net(self, pl, rounds)
        print('      after the net: ', off(new), flush=True)
        return new


class Reader(m.Reader):
    def settle(self, lay, T, sure, order, rounds, lam=1e-3):
        old = self.pl.copy()
        r = super().settle(lay, T, sure, order, rounds, lam)
        print('      settled:', off(old), '->', off(self.pl), flush=True)
        if what != ['plain'] and not self.known.settled(old, self.pl, T, sure) and 'settle' in what:
            self.pl = old
        return r


places.Known = Known
rd = Reader(photo, log=lambda s: print(s, flush=True))
rd.look()
