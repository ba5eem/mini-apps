"""Makes one or more pretend photos of a still code from fresh random bytes.  SIMULATION ONLY.

    python3 photo.py CODE_FOLDER RUNG a.heic[,b.heic,...] TRUTH [EFFECT=NUMBER ...] [-- pretend.py's own options]

CODE_FOLDER holds the cellcode.py to draw with (.. or ../coding).  The bytes and every seed come from the operating system.
TRUTH gets the bytes; it should lie in another folder than the photos.  The effects are those of ../check/harsh.py, and:

    pose=1         the phone is held differently every time: turned up to 4 degrees, tipped up to 5, up to 10 cells off
                   centre, up to 2% nearer or further.  Without it every photo has pretend.py's one and only pose
    disc=1         the blur is an evenly lit disc of the same spread (radius 2 x --blur), not a Gaussian (as ../check2/make.py)
    edge=2 with ex=0.6 ey=-0.4     the blur grows from --blur at a place off the middle (0: middle, 1: side of the picture)
                   to edge at the corner furthest from it, with the square of the distance
    edge=2 with power=1 or 4       it grows with that power of the distance instead of the square
    lean=2         the blur grows evenly from --blur at the left side to this at the right side, as with a phone held aslant
"""
import os, sys
import numpy as np
from scipy import fft, ndimage as ndi
from scipy.special import j1
HERE = os.path.dirname(os.path.abspath(__file__))
code_folder = os.path.abspath(sys.argv[1])
os.environ['STILL'] = code_folder
sys.path[:0] = [code_folder, os.path.join(HERE, '..', '..', 'chart'), os.path.join(HERE, '..', 'check')]
import cellcode, harsh, pretend, shoot             # noqa: E402
assert os.path.dirname(os.path.abspath(cellcode.__file__)) == code_folder, cellcode.__file__
real_screen = pretend.screen
MINE = {'pose', 'disc', 'ex', 'ey', 'power', 'lean'}


class Lens(harsh.Lens):
    def gaussian_filter(self, x, sig, **kw):
        fx, a = self.fx, self.a
        if kw.get('mode') != 'reflect' or not (set(fx) & {'disc', 'ex', 'ey', 'power', 'lean'}):
            return super().gaussian_filter(x, sig, **kw)
        px = sig / np.sqrt(a.blur ** 2 + 1 / 12)                    # samples to a camera pixel
        ss, n = px * a.m, x.shape[0]                                # samples to a cell
        if 'disc' in fx:
            assert not set(fx) & {'edge', 'lean', 'shake'}
            fy, fx_ = np.meshgrid(fft.fftfreq(x.shape[0]) * px, fft.rfftfreq(x.shape[1]) * px, indexing='ij')
            f2 = fy ** 2 + fx_ ** 2
            q = 2 * np.pi * np.sqrt(f2) * 2 * a.blur
            q[0, 0] = 1e-3
            t = 2 * j1(q) / q * np.exp(-2 * np.pi ** 2 / 12 * f2)
            return fft.irfft2(fft.rfft2(x) * t.astype(np.float32), x.shape).astype(np.float32)
        q = (np.arange(n) - n / 2) / (375 * ss / 2)                 # -1 to 1 over the code
        near = sig ** 2
        if 'lean' in fx:
            far = (fx['lean'] ** 2 + 1 / 12) * px ** 2
            share = np.broadcast_to(np.clip((q[None] + 1) / 2, 0, 1), (n, n))
        else:
            far = (fx['edge'] ** 2 + 1 / 12) * px ** 2
            ex, ey = fx.get('ex', 0), fx.get('ey', 0)
            r2 = ((q[:, None] - ey) ** 2 + (q[None] - ex) ** 2) / ((1 + abs(ex)) ** 2 + (1 + abs(ey)) ** 2)
            share = np.clip(r2, 0, 1) ** (fx.get('power', 2) / 2)
        steps = np.linspace(near, far, 6)
        at, out = share * 5, np.zeros_like(x)
        for s, v in enumerate(steps):
            out += ndi.gaussian_filter(x, np.sqrt(v), mode='reflect') * np.clip(1 - np.abs(at - s), 0, 1).astype(np.float32)
        return out


def main():
    rung, photos, truth, rest = sys.argv[2], sys.argv[3].split(','), sys.argv[4], sys.argv[5:]
    cut = rest.index('--') if '--' in rest else len(rest)
    fx, opts = {k: float(v) for k, v in (e.split('=') for e in rest[:cut])}, rest[cut + 1:]
    assert set(fx) <= MINE | {'edge', 'desk', 'uneven', 'window', 'scaler', 'shake', 'chroma', 'core', 'lumcurve', 'local', 'bright'}, fx
    fresh = lambda: int.from_bytes(os.urandom(4), 'big')
    data = os.urandom(cellcode.layout(rung).nbytes)
    with open(truth, 'wb') as f:
        f.write(data)
    code = cellcode.make(rung, data)
    glass = fresh()                                                  # one screen for all photos of this code
    screen = harsh.make_screen(fx) if set(fx) & {'uneven', 'window'} else real_screen
    harsh.real_screen = lambda rgb, per, sub, uneven, _, *more, **kw: real_screen(rgb, per, sub, uneven, np.random.default_rng(glass), *more, **kw)
    pretend.screen = screen if screen is not real_screen else harsh.real_screen
    for n, photo in enumerate(photos):
        a = pretend.arguments().parse_args([photo, '--seed', str(fresh())] + opts)
        hand = np.random.default_rng(fresh())
        if 'pose' in fx:
            a.rotate, a.tilt, a.shift = hand.uniform(-4, 4), list(hand.uniform(-5, 5, 2)), list(hand.uniform(-10, 10, 2))
            a.m *= hand.uniform(0.98, 1.02)
        elif n:                                                      # the hand has moved since the last one
            a.tilt = [t + d for t, d in zip(a.tilt, hand.normal(0, 0.7, 2))]
            a.rotate += hand.normal(0, 0.7)
            a.m *= 1 + hand.normal(0, 0.01)
        pretend.ndi = Lens(fx, a) if set(fx) & {'disc', 'edge', 'lean', 'shake', 'scaler'} else ndi
        if set(fx) & {'chroma', 'core', 'lumcurve', 'local', 'bright'} and not photo.endswith('.dng'):
            pretend.write_processed = harsh.write_processed(fx)
        pretend.pretend(a, rgb=shoot.desk(code) if 'desk' in fx else code)
        os.remove(os.path.splitext(photo)[0] + '.json')
        print(f'  {rung} {len(data)} bytes, seed {a.seed}, turned {a.rotate:.2f}, tipped {np.round(a.tilt, 2).tolist()}, off centre '
              f'{np.round(a.shift, 1).tolist()}, m {a.m:.3f}, file {os.path.getsize(photo)} bytes  (simulation)')


if __name__ == '__main__':
    main()
