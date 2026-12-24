#!/usr/bin/env python3
"""Fresh pretend photos to attack ../read.py with.  SIMULATION ONLY.

    python3 take.py KIND SEED SIZE SCREEN COUNT ENDING FOLDER TRUTH PLACES [name=value ...]

The same words as ../../reader/check/take.py, which does the work, and more:

  KIND mixed      two photos of one code: the first from about 5 cm (the 0.5x camera), the second from 20 cm (the main camera, "careful")
  softside=.8     only one side is out of focus: the blur grows from nothing more at the code's left edge to (1 + .8) times as much at its right edge
  darkside=.6     a shadow, or a screen seen from one side: the light falls from all of it at the code's left edge to (1 - .6) of it at its right
                  edge, before it reaches the sensor, so the noise there is that of a darker screen.  The phone does not put it right
  spot=.3         a lamp mirrored in the screen: in one round place, some 100 cells wide, off the middle, up to .3 of a white page's light is added
  cover=35        (put in while count.jobs was running) something dark lies on the screen: a round place, 35 cells to every side of its middle, that shows nothing

A line of ../../nearer/close.py is changed for them as it is loaded; no file is.
"""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.abspath(os.path.join(HERE, '..', '..'))
MINE = ('softside', 'darkside', 'spot', 'cover')
MARK, LIGHT = '    PLACES(U, V)\n', "    n, unit = a['noise'], pretend.SENS[cfa]\n"


def module(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STILL, *path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def sided(own, U, V, light, B, W, H):
    a = np.clip(U / W, 0, 1)
    if own.get('softside'):
        B *= 1 + own['softside'] * a
    if own.get('darkside'):
        light *= (1 - own['darkside'] * a)[..., None]


def lamp(own, raw, U, V, cfa, lens, W, H, white):
    if own.get('spot'):
        b = np.hypot(U - .7 * W, V - .35 * H) / 40
        raw += own['spot'] * np.exp(-b * b / 2) * white[cfa] * lens
    if own.get('cover'):
        raw[np.hypot(U - .3 * W, V - .7 * H) < own['cover']] *= .02


def main():
    kind, seed, size, screen, count, ending, folder, truth, places, *more = sys.argv[1:]
    own = {k: float(v) for k, v in (e.split('=') for e in more) if k in MINE}
    more = [e for e in more if e.split('=')[0] not in MINE]
    sys.path.insert(0, os.path.join(STILL, 'nearer', 'verify'))
    import harsh
    whole, data = harsh.load, []

    def load(seed):
        opened = harsh.open

        def again(path, *a, **k):
            import io
            t = opened(path, *a, **k).read()
            assert t.count(MARK) == t.count(LIGHT) == 1
            return io.StringIO(t.replace(MARK, MARK + '    SIDED(U, V, light, B, W, H)\n').replace(LIGHT, "    LAMP(raw, U, V, cfa, lens, W, H, pretend.HI * np.asarray(pretend.SENS))\n" + LIGHT))
        harsh.open = again
        D = whole(seed)
        D['SIDED'], D['LAMP'] = lambda *a: sided(own, *a), lambda *a: lamp(own, *a)
        if data:                                                        # the same bytes as the other photo shows
            chance = D['os']

            class Os:
                def __getattr__(self, k):
                    return getattr(os, k)

                @staticmethod
                def urandom(n):
                    return data[0] if n == len(data[0]) else chance.urandom(n)
            D['os'] = Os()
        return D
    harsh.load = load
    take = module('take_before', 'reader', 'check', 'take.py')
    if kind != 'mixed':
        sys.argv = [sys.argv[0], kind, seed, size, screen, count, ending, folder, truth, places] + more
        return take.main()
    real = os.urandom
    take.far(int(seed), size, screen, 'careful', [f'{folder}/1.{ending}'], truth, [])
    os.urandom = real
    data.append(open(truth, 'rb').read())
    take.close(int(seed), size, screen, [f'{folder}/0.{ending}'], truth, places, more, None)
    assert open(truth, 'rb').read() == data[0]


if __name__ == '__main__':
    main()
