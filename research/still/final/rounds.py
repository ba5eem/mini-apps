"""The rounds between pixels.py, which judges the cells, and the error-correcting code, which makes the guesses better.

  plain     the code lies over the whole picture: ask it, tell every cell what it said, judge every cell again.
  quick     the same code with the first guesses alone, no cell judged again.  From very near that is often enough, and it takes seconds.
  chained   the code comes out group by group from one end (../coding/chaincode.py).  Only the groups that are being worked on are
            judged again.  ../coding/chaintalk.py needed other fits for cells whose neighbours are known than for the rest.  Here that comes
            by itself: a cell that is known is simply less unsure.
"""
import os, sys
import numpy as np
from scipy.special import logsumexp
import chaincode, glass, pixels, read
from cellcode import SIDE, gray
from pixels import N

LOOKS = 5                                                  # at most so many looks at all the pixels before the code is asked
WARM, PATCH = 15, 62                                       # at most so many quick looks at a patch this big (half its side)
MORE = 5                                                   # and at least so many again when nothing moves


def zero(lay, c, sym):
    """level numbers -> their bits, 1 for 0 and -1 for 1"""
    return 1 - 2.0 * ((gray(lay.b[c])[0][sym][:, None] >> np.arange(lay.b[c] - 1, -1, -1)) & 1)


class Bits:
    """Between cells and the coded bits."""

    def __init__(self, lay, seed=6):
        self.lay, self.known, self.data = lay, np.flatnonzero(lay.known.ravel()), lay.data.ravel()
        sym = lay.known_sym.reshape(-1, 3)[self.known]
        self.zero = [zero(lay, c, sym[:, c]) for c in range(3)]
        self.rng = np.random.default_rng(seed)
        self.like = None

    def to_code(self, cells):
        l = np.concatenate([x[self.data].ravel() for x in cells])
        return (l[self.lay.perm] * (1 - 2.0 * self.lay.scramble)).astype(np.float32)

    def from_code(self, add):
        """What the code adds, by cell.  The known cells are not in the code.  They are given what cells like them were given: as strong
        a hint as some data cell got (of the same group, if there are groups), and right as often as a hint that strong should be."""
        lay, out, at, k = self.lay, [], 0, self.known
        L = np.empty(lay.nbits)
        L[lay.perm] = np.clip(add, -read.CLIP, read.CLIP) * (1 - 2.0 * lay.scramble)
        if self.like is None:
            like = self.rng.integers(0, lay.nd, len(k))
        else:
            first, count, who = self.like
            like = who[first + (self.rng.random(len(k)) * count).astype(int)]
        for c, b in enumerate(lay.b):
            x, d = np.zeros((N, b)), L[at:at + lay.nd * b].reshape(lay.nd, b)
            at += lay.nd * b
            x[self.data] = d
            size = np.abs(d[like])
            x[k] = size * np.where(self.rng.random(size.shape) < 1 / (1 + np.exp(-size)), self.zero[c], -self.zero[c])
            out.append(x)
        return out

    def score(self, cells, who=None):
        """The share of the known cells' bits that the guesses carry."""
        ok = slice(None) if who is None else who[self.known]
        l = np.concatenate([(x[self.known][ok] * z[ok]).ravel() for x, z in zip(cells, self.zero)])
        return 1 - np.mean(np.logaddexp(0, -l)) / np.log(2)


def carried(add):
    """How much of a bit hints this strong carry, if they are right as often as they should be."""
    a = np.minimum(np.abs(add), 40.0)
    p = 1 / (1 + np.exp(-a))
    return 1 - (p * np.logaddexp(0, -a) + (1 - p) * np.logaddexp(0, a)) / np.log(2)


def small_ones(lay, shots):
    """The patch in the middle where the first looks are made: which cells, and the photos' pixels there."""
    near = lambda r: (np.maximum(np.abs(pixels.I - SIDE // 2), np.abs(pixels.J - SIDE // 2)) <= r)
    return near(PATCH), [s.middle(pixels.AT[near(PATCH - 1)]) for s in shots]


def trial(lay, small, src, patch, x, v, p, like=None):
    """One look at the patch -> the share of the known cells' bits that come back.  How much of the photo is left over would be a finer
    measure, but with poor guesses it is misled (results/rules-usual15-careful.txt)."""
    jt = pixels.Joint(lay, small, x, v, p, src, hold=1, only=patch)
    jt.like = like
    jt.look(most=30000)
    for _ in range(2):
        jt.judge()
        jt.tune()
        jt.pass_on()
    return Bits(lay).score(jt.out(), jt.held)


def which_screen(lay, shots, x, v, p, readers, T, say):
    """Does the screen draw the page exactly, or does it blend the cells into real pixels of another size (glass.py)?  Every grid and
    rule that may be the screen's is tried on the patch, and the known cells choose.  -> what pixels.py is to look at"""
    often, far = 0, 0
    for rd in readers:
        if far < 3:                                                 # not clear enough yet
            often, far = max((often, far), glass.repeat(rd, T), key=lambda t: t[1])
    say(f'a repeat of {often:.4f} cycles a cell stands out {far:.1f} times')
    if far < 1.8:
        return pixels.Cells()
    patch, small = small_ones(lay, shots[:1])
    ask = lambda src: trial(lay, small, src, patch, x, v, p)
    cells, look, said = ask(pixels.Cells()), glass.Look(readers, p, lay), {}
    for g in glass.search(readers, p, lay, often, say)[:2]:
        g = glass.finer(look, g, 0.05, 0.0002, 2)
        said[g] = ask(pixels.Screen(g))
    best = max(said, key=said.get)
    light = best.but(rule=('linear', 'light'))
    said[light] = ask(pixels.Screen(light))
    best = max(said, key=said.get)
    for k in glass.KERNELS[1:]:
        g = best.but(rule=(k, best.rule[1]))
        said[g] = ask(pixels.Screen(g))
    best = max(said, key=said.get)
    say(f'the known cells say: cells {cells:.3f}; ' + '; '.join(f'{g.s:.4f}, {" of ".join(g.rule)} {q:.3f}' for g, q in sorted(said.items(), key=lambda t: -t[1])))
    return pixels.Screen(best) if said[best] > cells + 0.005 else pixels.Cells()


def sharper(jt, small, patch, readers, say):
    """The grid and the rule once more, now that the guesses are better."""
    look, now = glass.Look(readers, jt.p, jt.lay), jt.src.grid
    now = glass.finer(look, now, 0.02, 0.0001, 2)
    said = {g: trial(jt.lay, small[:1], pixels.Screen(g), patch, jt.x, jt.v, jt.p, jt.like) for g in [now.but(rule=(k, now.rule[1])) for k in glass.KERNELS]}
    best = max(said, key=said.get)
    say(f'the screen: {best}; ' + ', '.join(f'{g.rule[0]} {q:.3f}' for g, q in said.items()))
    return pixels.Screen(best)


def begin(lay, shots, x, v, p, say, readers, T, spy=None):
    """The first looks, before the code is asked.  First many quick ones at a patch in the middle: weights learnt from poor guesses are
    poor, and get better a little at a time."""
    bt = Bits(lay)
    src = which_screen(lay, shots, x, v, p, readers, T, say)
    patch, small = small_ones(lay, shots)
    jt = pixels.Joint(lay, small, x, v, p, src, only=patch)
    was = 0
    for look in range(WARM):
        jt.look(1.0 if look < 1 else 1.5)
        for _ in range(2):
            jt.judge()
            jt.tune()
            jt.pass_on()
        jt.together()
        if look % 3 == 2:
            now = bt.score(jt.out(), jt.held)
            say(f'patch, look {look + 1}: carried {now:.3f}, left over {np.mean(jt.off):.4f}; {jt.say()}')
            if look > 3 and now < was + 0.006 or now > lay.rate + 0.12:   # nothing much gained by the last three, or plenty
                break
            was = now
        if src.grid and look == 2:
            src, old = sharper(jt, small, patch, readers, say), jt
            jt = pixels.Joint(lay, small, old.x, old.v, old.p, src, only=patch)
            jt.like = old.like
    was, best = jt, bt.score(jt.out(), jt.held)
    for s, q in zip(shots, small):
        s.begin(q)
    for rd in readers:                                              # not looked at any more, and big
        rd.img = None

    def full(jt, look, learn=True, eager=1.0):
        jt.look(eager, learn)
        for _ in range(3 if look == 0 else 2):
            jt.judge()
            jt.tune()
            jt.pass_on()
        jt.together()
        cells = jt.out()
        now = bt.score(cells, jt.held)
        say(f'carried: {now:.4f} (rate {lay.rate}) after look {look + 1}; {jt.say()}' + (f' | {spy(cells)}' if spy else ''))
        return cells, now

    def fresh():
        jt = pixels.Joint(lay, shots, was.x, was.v, was.p, src)
        jt.like = was.like
        return jt
    # The weights from the middle are tried on the whole picture.  Where the corners are much softer they are worse than weights learnt
    # from the first guesses.
    jt = fresh()
    cells, now = full(jt, 0, learn=False)
    if now < best - 0.08:
        jt = fresh()
        cells, now = full(jt, 0)
    for look in range(1, LOOKS):
        was = now
        if was > lay.rate + 0.04:                                   # plenty
            break
        cells, now = full(jt, look, eager=1.0 if look < 2 else 1.5)
        if now < was + 0.006 or now > lay.rate + 0.015:
            break
    return jt, bt, cells


def plain(lay, shots, x, v, p, say, whole, readers, T, rounds=60, spy=None):
    """-> the bytes or None, how often the code went over its sums, rounds"""
    jt, bt, cells = begin(lay, shots, x, v, p, say, readers, T, spy)
    dec, was = read.Correct(lay.code), []
    for r in range(1, rounds + 1):
        llr = bt.to_code(cells)
        bits, good, add = dec.run(llr, 25)
        data = whole(bits, good)
        told = float(np.mean(carried(add)))
        was.append(told)
        say(f'round {r}: the code tells {told:.3f}')
        if data is not None or (r > 5 and max(was[-3:]) < max(was[:-3]) + 0.005):          # done, or getting nowhere
            return data, dec.passes, r
        jt.give(bt.from_code(add))
        jt.pass_on()
        if r % 3 == 2:
            jt.together()
            jt.look(1.0)
        jt.judge()
        jt.tune()
        cells = jt.out()
        say(f'carried: {bt.score(cells, jt.held):.4f} (rate {lay.rate}) in round {r}; {jt.say()}' + (f' | {spy(cells)}' if spy else ''))
    return None, dec.passes, rounds


def stirred(stir, L):
    """The groups of cells to work on -> the groups of sums they are in."""
    groups = np.zeros(L + 2, bool)
    for t in range(3):
        groups[t:t + L] |= stir
    return groups


def by_group(dec):
    """How much the code tells each group."""
    return np.array([np.mean(np.concatenate([carried(dec.add[a:b]) for a, b in parts])) for parts in dec.code.parts])


def quick(lay, llr, whole):
    dec, told, stir, r = chaincode.Decoder(lay.code), np.zeros(lay.L), np.ones(lay.L, bool), 0
    while stir.any() and r < 60:
        r += 1
        dec.run(llr, 6, stirred(stir, lay.L))
        now = by_group(dec)
        stir = (now < 0.9995) & (np.convolve(np.abs(now - told) > 1e-3, [1, 1, 1], 'same') > 0)
        told = now
    bits, odd = dec.holds(llr)
    return whole(bits[:lay.code.k].astype(np.uint8), not odd.any()), int(dec.work)


def chained(lay, shots, x, v, p, say, whole, readers, T, limit=300, spy=None):
    jt, bt, cells = begin(lay, shots, x, v, p, say, readers, T, spy)
    code, L = lay.code, lay.L
    group = np.full(N, -1)
    group[lay.chain_cells] = np.repeat(np.arange(L), np.diff(lay.chain_at))
    i, j = np.nonzero(lay.known)                                # a known cell goes with the group of a data cell beside it
    g = group.reshape(SIDE, SIDE).copy()
    for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        now = group[i * SIDE + j]
        group[i * SIDE + j] = np.where(now < 0, g[np.clip(i + a, 0, SIDE - 1), np.clip(j + b, 0, SIDE - 1)], now)
    no = np.full(N, -1)
    no[bt.data] = np.arange(lay.nd)
    first = lay.chain_at[np.maximum(group[bt.known], 0)]
    bt.like = first, lay.chain_at[np.maximum(group[bt.known], 0) + 1] - first, no[lay.chain_cells]
    dec, told, judged, best, since = chaincode.Decoder(code), np.zeros(L), np.zeros(L), 0.0, 0
    llr, change, looked, gained, more, r = bt.to_code(cells), np.ones(L), 0.0, 0.0, 0, 0
    for r in range(1, limit + 1):
        finished = told > 0.9995
        stir = np.ones(L, bool) if r <= 3 or r % 20 == 0 or since == 0 and change.max() == 0 else ~finished & (np.convolve(change > 1e-4, [1, 1, 1], 'same') > 0)
        dec.run(llr, 6, stirred(stir, L))
        now = by_group(dec)
        change, told = np.abs(now - told), now
        finished = told > 0.9995
        if finished.all() or r % 20 == 0 or told.mean() > 0.99:
            bits, odd = dec.holds(llr)
            data = whole(bits[:code.k].astype(np.uint8), not odd.any() or None)
            for _ in range(6 if finished.all() else 0):             # every group is done, and yet something is wrong: once more over them all
                if data is not None:
                    break
                dec.run(llr, 10, np.ones(L + 2, bool))
                bits, odd = dec.holds(llr)
                data = whole(bits[:code.k].astype(np.uint8), not odd.any())
            if data is not None or finished.all():
                return data, int(dec.work), r
        since = 0 if told.mean() > best + 2e-4 else since + 1
        best = max(best, told.mean())
        if r % 5 == 0:
            say(f'round {r}: {finished.sum()} of {L} groups finished, the code tells {told.mean():.3f}, ' + ' '.join(f'{100 * x:.0f}' for x in told))
        again = ~finished & (told > judged + 0.004) & (told > 0.01)
        stuck = since > 5 or not again.any()
        if stuck and more >= MORE and told.mean() < gained + 0.01:      # looking again brings no more
            break
        near = np.convolve(again, np.ones(5), 'same') > 0
        jt.give(bt.from_code(dec.add))
        jt.pass_on()
        if stuck or told.mean() > looked + 0.18:                 # more is known by now, so the weights are worth learning again
            if stuck:
                more, gained = more + 1, told.mean()
            looked, near, since = told.mean(), np.ones(L, bool), 0
            jt.together()
            jt.look(1.5 if stuck else 1.0)
        who = near[np.maximum(group, 0)] & (group >= 0)
        jt.judge(None if near.all() else who)
        jt.tune()
        new = jt.out()
        for c in range(3):
            cells[c][who] = new[c][who]
        judged[near] = told[near]
        llr = bt.to_code(cells)
        if spy and r % 5 == 0:
            say(jt.say(), spy(cells))
    return None, int(dec.work), r
