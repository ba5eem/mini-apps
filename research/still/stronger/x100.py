"""The new size z100: as many bytes, cells and levels as p100, and a stronger error-correcting code (lightcode.py).  A part of cellcode.py and read.py.
Two that came before it stay here, so that their trials can be run again: x100, whose mix was too much made for single photos, and y100, with fewer known cells (README.md)."""
import importlib.util, os
HERE = os.path.dirname(os.path.abspath(__file__))
NAME = 'z100'
FIRST = {2: .291, 3: .485, 5: .046, 6: .108, 30: .053, 80: .016}            # share of the data bits that sit in so many sums, from mix.py
MIX = {2: .316, 3: .530, 6: .040, 8: .059, 22: .034, 80: .021}              # g1 in designs.json: also for photos whose guesses get better fast
SIZES = {                                                                   # what the size is; the mix; bits in a group (the number of sums must be a multiple of it)
    NAME: (dict(M=(8, 8, 8), every=32, rate=0.6677), MIX, 314),             # 100,128 bytes, as p100
    'x100': (dict(M=(8, 8, 8), every=32, rate=0.6677), FIRST, 314),
    'y100': (dict(M=(8, 8, 8), every=72, rate=0.655943), FIRST, 305),       # as many bytes, but one cell in 72 known beforehand, not one in 32
}


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def add(names):
    """names: vars() of ../final/cellcode.py as it is loaded.  Puts the sizes in.  No other size changes, not by a pixel.  Each has known cells of its own, like every size (they are
    drawn from the size's name), so a reader can tell which one it looks at."""
    if NAME in names['RUNGS']:
        return
    light, plain = load('lightcode'), names['Layout']

    class Layout(plain):
        @property
        def code(self):
            if self.name in SIZES and self._code is None:
                self._code = light.Light(8 * (self.nbytes + 32), self.nbits, *SIZES[self.name][1:])
            return plain.code.fget(self)
    Layout.__module__, Layout.__qualname__ = plain.__module__, plain.__qualname__            # so that it can be put on disk and taken back
    names['Layout'] = Layout
    names['RUNGS'].update({name: size for name, (size, _, _) in SIZES.items()})
