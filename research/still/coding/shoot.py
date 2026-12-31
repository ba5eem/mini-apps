"""A copy of ../shoot.py, for the sizes in this folder.  Draws a still code and takes a pretend photo of it with ../../chart/pretend.py.  SIMULATION ONLY.

    python3 shoot.py RUNG out.heic SEED [pretend.py's own options: --m 3.3 --blur 1.0 --sub 2 ...]
    --desk     ours: a white page on a laptop with a black edge, on a grey desk
    --phone    ours: the code on another phone's screen (use --sub 3), with 7 page pixels of white beside it

Also a function, shoot(), for the trials.  What a photo's bytes were is worked out again from the seed, so the
reader never needs to be told.
"""
import os, sys
import numpy as np
import cellcode
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'chart'))
import pretend                                  # noqa: E402


def data_for(rung, seed):
    return np.random.default_rng([seed, 77]).integers(0, 256, cellcode.layout(rung).nbytes, dtype=np.uint8).tobytes()


def desk(code):
    """The code as it would really be seen: on a white page, on a laptop whose edge is black, on a mid-grey desk."""
    a = np.full((375 + 2 * 130, 375 + 2 * 130, 3), 110, np.uint8)
    a[40:-40, 25:-25] = 12
    a[62:-62, 47:-47] = 255
    a[75:78, 150:400] = 60                     # a line of text on the page
    a[130:-130, 130:-130] = code
    return a


def phone(code, wide=390):
    """The code on another phone's screen: 390 page pixels wide, so only 7 of white beside it, then the phone's black edge."""
    a = np.full((375 + 2 * 130, wide + 2 * 130, 3), 110, np.uint8)
    a[:, 118:-118] = 8
    a[:, 130:-130] = 255
    a[130:505, 137:512] = code
    a[545:549, 137:420] = 106                   # the line of small print under it
    return a


def shoot(rung, out, seed, options=(), another=0):
    """another: 1, 2, ... for more photos of the same code, each held a little differently and with its own noise."""
    options = list(options)
    code = cellcode.make(rung, data_for(rung, seed))
    if '--desk' in options:                    # ours, not pretend.py's
        options.remove('--desk')
        code = desk(code)
    if '--phone' in options:
        options.remove('--phone')
        code = phone(code)
    args = pretend.arguments().parse_args([out, '--seed', str(seed)] + [str(o) for o in options])
    if another:
        rng = np.random.default_rng([seed, another, 5])
        args.seed = int(rng.integers(1000, 10 ** 6))
        args.tilt = [t + d for t, d in zip(args.tilt, rng.normal(0, 0.7, len(args.tilt)))]       # degrees; a hand is never still
        args.rotate += rng.normal(0, 0.7)
        args.m *= 1 + rng.normal(0, 0.01)
        # The same screen in every photo: its uneven pixels are drawn from the first photo's seed, not from this one's.
        drawn = pretend.screen
        pretend.screen = lambda rgb, per, sub, uneven, _, *rest, **kw: drawn(rgb, per, sub, uneven, np.random.default_rng(seed), *rest, **kw)
        try:
            return pretend.pretend(args, rgb=code)
        finally:
            pretend.screen = drawn
    return pretend.pretend(args, rgb=code)


if __name__ == '__main__':
    print(shoot(sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:]))
