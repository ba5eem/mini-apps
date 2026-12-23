"""A cell code that really decodes: bytes -> a picture of cells -> (a pretend photo) -> bytes.  SIMULATION ONLY.

The fair rival to the wave code of ../wave.py.  Every figure for cells in ../../sim is an estimate from mutual
information; this is a whole code that returns its bytes or does not.

  making   bytes + SHA-256 -> error-correcting code (../ldpc.py, the same one the wave code uses) -> the coded
           bits shuffled -> each cell, one screen pixel wide, shows one of M levels of red, of green and of blue
           (M may differ by colour: 2, 4, 8 or 16; every level used equally often; neighbouring levels differ in
           one bit).  A border two cells wide and one cell in `every` inside it are known to the reader.
  reading  the linear reader of ../../sim/sim375.py: for each cell, the photo sampled on a K x K grid round it,
           and one straight-line fit per colour from those samples to the level shown, learnt on the known cells.
           The fit's answer is turned into a soft guess at every bit (how likely each level is, from the spread of
           the answers on the known cells), the shuffle is undone, the error-correcting code runs, and the bytes
           are accepted only if their SHA-256 matches.

How the bits ride on the levels: bit-interleaved coded modulation (one code over all the bits of all the colours,
shuffled, Gray-labelled levels), not multi-level coding (a separate code for each bit of a level).  `sound()`
prints what that choice costs: the bits a level carries taken whole, beside the sum of its bits taken one by one.

Like ../wave.py, the reader is told where the cells are, and the photo is a raw sensor photo.
"""
import hashlib, os, sys
import numpy as np
from scipy import ndimage as ndi
from scipy.special import logsumexp
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'sim'))
import sim, ldpc

SIDE = 375          # the picture is this many cells (screen pixels) each way, the same as a wave code with its margin
BORDER = 2          # known cells all round
CLIP = 10.0         # the reader is never surer of a bit than this, as in ../wave.py


def gray(b):
    """For b bits: level -> bit pattern (as a number) so that neighbouring levels differ in one bit, and back."""
    lev = np.arange(1 << b)
    g = lev ^ (lev >> 1)
    back = np.empty_like(g)
    back[g] = lev
    return g, back


class Layout:
    """Which cells are known, what the known ones show, and how many coded bits the rest hold."""

    def __init__(self, M=(8, 8, 8), gamma=(1.0, 1.0, 1.0), every=16, seed=21):
        self.M, self.gamma, self.every = tuple(int(x) for x in M), tuple(float(g) for g in gamma), every
        self.b = [int(np.log2(m)) for m in self.M]
        assert all(1 << b == m for b, m in zip(self.b, self.M))
        i, j = np.mgrid[0:SIDE, 0:SIDE]
        inside = (i >= BORDER) & (j >= BORDER) & (i < SIDE - BORDER) & (j < SIDE - BORDER)
        self.known = ~inside | ((5 * i + j) % every == 0)          # a slanted lattice, so no row or column is favoured
        self.data = ~self.known
        self.nd = int(self.data.sum())
        self.nbits = self.nd * sum(self.b)
        rng = np.random.default_rng(seed)
        self.known_sym = np.stack([rng.integers(0, m, (SIDE, SIDE)) for m in self.M], -1)
        self.perm = rng.permutation(self.nbits)                    # the shuffle of the coded bits
        self.scr = rng.integers(0, 2, self.nbits).astype(np.uint8)
        # the light of each level, 0 = the darkest the screen shows, 1 = the brightest
        self.levels = [sim.LO + (sim.HI - sim.LO) * (np.arange(m) / (m - 1)) ** g for m, g in zip(self.M, self.gamma)]

    def symbols(self, coded):
        """Coded bits -> the level number every cell shows, (SIDE, SIDE, 3)."""
        bits = np.empty(self.nbits, np.uint8)
        bits[self.perm] = coded ^ self.scr
        sym = self.known_sym.copy()
        at = 0
        for c, b in enumerate(self.b):
            chunk = bits[at:at + self.nd * b].reshape(self.nd, b)
            at += chunk.size
            pattern = (chunk.astype(np.int64) * (1 << np.arange(b - 1, -1, -1))).sum(1)
            sym[:, :, c][self.data] = gray(b)[1][pattern]
        return sym

    def picture(self, sym):
        return np.stack([self.levels[c][sym[:, :, c]] for c in range(3)], -1)


def photograph(pic, m, blur, noise, uneven, seed):
    """The same pretend photo as ../trial.py photograph(): same screen, camera, noise and random numbers.  That
    one hands back the wave reader's cell averages; this one hands back the photo itself."""
    rng = np.random.default_rng(seed)
    shown = pic * (1 + rng.normal(0, uneven, pic.shape)) if uneven else pic
    raw, masks, geo = sim.photo(shown, m, blur, noise, rng)
    return sim.demosaic(raw, masks), geo


def read(rgb, geo, lay, reach=1.5, K=9, m=None):
    """The linear reader, learnt on the known cells.  Returns the soft guess at every coded bit (> 0: more likely 0)
    and, for each colour, the fit's answer for every cell."""
    if m is not None:
        box = max(1, int(round(m / 3)))                            # as sim375.py: average the photosites in a sample
        if box > 1:
            rgb = np.stack([ndi.uniform_filter(rgb[:, :, c], box, mode='nearest') for c in range(3)], -1)
    ci, cj = np.mgrid[0:SIDE, 0:SIDE]
    X = sim.features(rgb, geo, cj.ravel() + 0.5, ci.ravel() + 0.5, reach=reach, K=K).astype(np.float32)
    kn, da = lay.known.ravel(), lay.data.ravel()
    n, p = int(kn.sum()), X.shape[1] + 1
    llr = np.empty(lay.nbits, np.float32)
    at, answers = 0, []
    Xk = X[kn].astype(np.float64)
    for c, b in enumerate(lay.b):
        M, levels = lay.M[c], lay.levels[c]
        s_k = lay.known_sym[:, :, c].ravel()[kn]
        pred = sim.fit(Xk, levels[s_k])
        yk, yd = pred(Xk), pred(X[da].astype(np.float64))
        answers.append(yd)
        # where each level's answers sit and how far they spread, from the known cells.  The spread on cells the fit
        # was learnt from is a little too small; (n + p) / (n - p) puts that right.
        mu = np.array([yk[s_k == k].mean() for k in range(M)])
        var = np.array([yk[s_k == k].var() for k in range(M)]) * (n + p) / (n - p) + 1e-12
        ll = -(yd[:, None] - mu[None, :]) ** 2 / (2 * var[None, :]) - 0.5 * np.log(var[None, :])
        g = gray(b)[0]
        for i in range(b):
            one = (g >> (b - 1 - i)) & 1 == 1
            llr[at + i:at + lay.nd * b:b] = logsumexp(ll[:, ~one], axis=1) - logsumexp(ll[:, one], axis=1)
        at += lay.nd * b
    llr = llr[lay.perm] * (1 - 2.0 * lay.scr)
    return np.clip(llr, -CLIP, CLIP), answers


def encode(data: bytes, lay):
    body = np.unpackbits(np.frombuffer(hashlib.sha256(data).digest() + data, np.uint8))
    coded = ldpc.Code(len(body), lay.nbits).encode(body)
    return lay.picture(lay.symbols(coded)), coded


def decode(llr, lay, nbytes, iters=80):
    code = ldpc.Code(8 * (nbytes + 32), lay.nbits)
    bits, ok, it = code.decode(llr, iters)
    raw = np.packbits(bits).tobytes()
    data = raw[32:]
    good = ok and hashlib.sha256(data).digest() == raw[:32]
    return (data if good else None), dict(parity=bool(ok), passes=it)


def carried(llr, coded):
    """What the soft guesses really carry, as a share of a bit each, given the bits that were sent."""
    return float(1 - np.mean(np.log2(1 + np.exp(-np.clip(llr * (1 - 2.0 * coded), -50, 50)))))


def sound(M, gamma, m, blur, noise=0.02, uneven=0.02, seed=1, reach=1.5, K=9, every=16):
    """No error-correcting code: random bits on the cells, one photo, and what the reader's soft guesses carry.
    Returns bits a data cell for each colour, taken bit by bit (what this code can use) and level by level (what
    multi-level coding could use)."""
    lay = Layout(M, gamma, every)
    coded = np.random.default_rng(seed).integers(0, 2, lay.nbits).astype(np.uint8)
    sym = lay.symbols(coded)
    rgb, geo = photograph(lay.picture(sym), m, blur, noise, uneven, seed + 100)
    llr, answers = read(rgb, geo, lay, reach, K, m)
    back = np.empty(lay.nbits, np.float32)
    back[lay.perm] = llr * (1 - 2.0 * lay.scr)                      # in the order the cells hold them
    sent = np.empty(lay.nbits, np.uint8)
    sent[lay.perm] = coded ^ lay.scr
    out = dict(M=list(lay.M), gamma=list(lay.gamma), reach=reach, K=K, every=every, data_cells=lay.nd, by_bit=[], by_level=[])
    at = 0
    for c, b in enumerate(lay.b):
        sl = slice(at, at + lay.nd * b)
        at += lay.nd * b
        out['by_bit'].append(b * carried(back[sl], sent[sl]))
        s = sym[:, :, c][lay.data]
        half = np.arange(lay.nd) % 2 == 0
        out['by_level'].append(float(sim.info(answers[c][half], s[half], answers[c][~half], s[~half], lay.M[c])[0]))
    out['bits_cell'] = float(sum(out['by_bit']))
    out['bytes_in_guesses'] = int(lay.nd * out['bits_cell'] / 8)
    return out


def trial(lay, nbytes, m, blur, noise=0.02, uneven=0.02, seed=1, reach=1.5, K=9):
    """Make a code holding `nbytes` random bytes, photograph it, read it.  True if the bytes came back whole."""
    data = np.random.default_rng(seed).integers(0, 256, nbytes, dtype=np.uint8).tobytes()
    pic, coded = encode(data, lay)
    rgb, geo = photograph(pic, m, blur, noise, uneven, seed + 100)
    llr, _ = read(rgb, geo, lay, reach, K, m)
    out, facts = decode(llr, lay, nbytes)
    facts['carried'] = carried(llr, coded)
    return out == data, facts


if __name__ == '__main__':
    # one quick case: python3 cells.py 8 3.5 1.5
    import json, time
    M, m, blur = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
    t0 = time.time()
    s = sound((M, M, M), (1.0,) * 3, m, blur)
    print(json.dumps(s), f'{time.time() - t0:.0f} s')
    lay = Layout((M, M, M))
    for share in (0.93, 0.85):
        nbytes = int(s['bytes_in_guesses'] * share) - 32
        t0 = time.time()
        ok, f = trial(lay, nbytes, m, blur, reach=1.5)
        print(f"{nbytes} bytes (code is {8 * (nbytes + 32) / lay.nbits:.2f} data): whole {ok}, passes {f['passes']}, each guess carried {f['carried']:.3f}, {time.time() - t0:.0f} s")
