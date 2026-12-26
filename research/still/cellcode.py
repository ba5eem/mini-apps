"""A still code made of plain colour cells: bytes -> a picture 375 page pixels wide.  An experiment.

    python3 cellcode.py RUNG out.png [file]     draw one code (random bytes if no file is given)
    python3 cellcode.py list                    the sizes there are

  the picture   375 x 375 cells, one page pixel each.  Two rings of black cells outside, for the reader to find.
                Every cell inside shows one of M levels of red, of green and of blue, evenly spaced in light.
                One cell in `every` is known to the reader beforehand; those cells teach it the camera.
  the bytes     SHA-256 and the bytes go through an error-correcting code (../wave/ldpc.py), are shuffled over the
                cells, and are laid on the levels so that neighbouring levels differ in one bit.
  the rung      a code comes in a few fixed sizes ("rungs").  Each has its own known cells, so the reader can tell
                from the photo which one it is looking at and is not told the size.  The bytes of a rung are always
                the same number; a real format would also carry the true length.
"""
import hashlib, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'wave'))
import ldpc                                     # noqa: E402

SIDE, FRAME = 375, 2
LO, HI = 0.03, 0.95                             # darkest and brightest a screen gets, as everywhere in this folder

# name: levels of red, green, blue; one known cell in; share of the coded bits that is data
RUNGS = {
    'a': dict(M=(2, 2, 2), every=16, rate=0.50),
    'b': dict(M=(2, 4, 2), every=16, rate=0.60),
    'c': dict(M=(4, 4, 4), every=16, rate=0.60),
    'd': dict(M=(4, 4, 4), every=16, rate=0.80),
    'e': dict(M=(4, 8, 8), every=16, rate=0.72),
    'f': dict(M=(8, 8, 8), every=16, rate=0.70),
    'g': dict(M=(8, 8, 8), every=16, rate=0.76),
    'h': dict(M=(8, 16, 16), every=16, rate=0.66),
    'i': dict(M=(8, 16, 16), every=16, rate=0.74),          # these three were added later, so the letters are out of order
    'm': dict(M=(4, 4, 4), every=16, rate=0.70),
    'n': dict(M=(4, 8, 8), every=16, rate=0.66),
}


def encode_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)


def decode_srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def gray(b):
    """level -> its bits (as a number), and back.  Neighbouring levels differ in one bit."""
    lev = np.arange(1 << b)
    g = lev ^ (lev >> 1)
    back = np.empty_like(g)
    back[g] = lev
    return g, back


class Layout:
    def __init__(self, M, every, rate, name=''):
        self.name, self.M, self.every, self.rate = name, tuple(M), every, rate
        self.b = [int(np.log2(m)) for m in M]
        i, j = np.mgrid[0:SIDE, 0:SIDE]
        self.frame = (i < FRAME) | (j < FRAME) | (i >= SIDE - FRAME) | (j >= SIDE - FRAME)
        self.known = ~self.frame & ((5 * i + j) % every == 0)
        self.data = ~self.frame & ~self.known
        self.nd = int(self.data.sum())
        self.nbits = self.nd * sum(self.b)
        self.nbytes = int(self.nbits * rate / 8) - 32
        seed = int.from_bytes(hashlib.sha256(f'{name} {self.M} {every} {rate}'.encode()).digest()[:4], 'big')
        rng = np.random.default_rng(seed)
        self.known_sym = np.stack([rng.integers(0, m, (SIDE, SIDE)) for m in self.M], -1)
        self.perm = rng.permutation(self.nbits)
        self.scramble = rng.integers(0, 2, self.nbits).astype(np.uint8)
        self.level = [np.arange(m) / (m - 1) for m in self.M]          # 0 = black, 1 = white, in light
        self._code = None

    @property
    def code(self):
        if self._code is None:
            self._code = ldpc.Code(8 * (self.nbytes + 32), self.nbits)
        return self._code

    def coded(self, data):
        assert len(data) == self.nbytes
        return self.code.encode(np.unpackbits(np.frombuffer(hashlib.sha256(data).digest() + data, np.uint8)))

    def symbols(self, coded):
        """coded bits -> the level number of every cell (SIDE, SIDE, 3)"""
        bits = np.empty(self.nbits, np.uint8)
        bits[self.perm] = coded ^ self.scramble
        sym, at = self.known_sym.copy(), 0
        for c, b in enumerate(self.b):
            chunk = bits[at:at + self.nd * b].reshape(self.nd, b)
            at += chunk.size
            sym[:, :, c][self.data] = gray(b)[1][(chunk.astype(np.int64) * (1 << np.arange(b - 1, -1, -1))).sum(1)]
        sym[self.frame] = 0
        return sym

    def picture(self, sym):
        """level numbers -> the numbers 0 to 255 a page writes"""
        light = np.stack([self.level[c][sym[:, :, c]] for c in range(3)], -1)
        return np.round(255 * encode_srgb(light)).astype(np.uint8)


def layout(rung):
    return Layout(name=rung, **RUNGS[rung])


def make(rung, data):
    lay = layout(rung)
    return lay.picture(lay.symbols(lay.coded(data)))


if __name__ == '__main__':
    if sys.argv[1] == 'list':
        for r in RUNGS:
            lay = layout(r)
            print(f'{r}: levels {lay.M}, {lay.nbytes} bytes, {100 * lay.rate:.0f}% of the coded bits are data')
        sys.exit()
    from PIL import Image
    rung, out = sys.argv[1:3]
    lay = layout(rung)
    if len(sys.argv) > 3:
        data = open(sys.argv[3], 'rb').read()
        if len(data) > lay.nbytes:
            sys.exit(f'{len(data)} bytes do not fit: rung {rung} holds {lay.nbytes}')
        data = data + bytes(lay.nbytes - len(data))
    else:
        data = np.random.default_rng(1).integers(0, 256, lay.nbytes, dtype=np.uint8).tobytes()
    Image.fromarray(lay.picture(lay.symbols(lay.coded(data)))).save(out)
    print(f'{out}: {SIDE} x {SIDE} pixels, {lay.nbytes} bytes, SHA-256 {hashlib.sha256(data).hexdigest()[:16]}...')
