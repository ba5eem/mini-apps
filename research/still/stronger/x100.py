"""The new size: x100, as many bytes, cells and levels as p100, and a stronger error-correcting code (lightcode.py).  A part of cellcode.py and read.py."""
import importlib.util, os
HERE = os.path.dirname(os.path.abspath(__file__))
NAME = 'x100'
SIZE = dict(M=(8, 8, 8), every=32, rate=0.6677)                             # 100,128 bytes, as p100
MIX = {2: .291, 3: .485, 5: .046, 6: .108, 30: .053, 80: .016}              # share of the data bits that sit in so many sums, from mix.py
GROUP = 314                                                                 # bits in a group; 1,270 x 314 sums


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def add(names):
    """names: vars() of ../final/cellcode.py as it is loaded.  Puts x100 in.  No other size changes, not by a pixel.  x100 has known cells of its own, like every size (they are drawn
    from the size's name), so a reader can tell which one it looks at."""
    if NAME in names['RUNGS']:
        return
    light, plain = load('lightcode'), names['Layout']

    class Layout(plain):
        @property
        def code(self):
            if self.name == NAME and self._code is None:
                self._code = light.Light(8 * (self.nbytes + 32), self.nbits, MIX, GROUP)
            return plain.code.fget(self)
    Layout.__module__, Layout.__qualname__ = plain.__module__, plain.__qualname__            # so that it can be put on disk and taken back
    names['Layout'] = Layout
    names['RUNGS'][NAME] = SIZE
