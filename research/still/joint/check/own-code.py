#!/usr/bin/env python3
"""Is z100 a code at all, does it hold as many bytes as p100, and does it need as little as is said?  Written for the check: own encoder, own reading of the picture, own decoder.

    python3 own-code.py holds              the picture of random bytes -> levels -> bits -> every sum looked at, one after another.  COMPUTED
    python3 own-code.py needs CODE MUCH FROM TO STEP      the least the made-up hints must carry for the code to come out.  SIMULATED, no photo, no reader
          MUCH 0: the hints never get better.  1: they get better as much as in a photo, by the curve of ../../stronger/trials.py

Taken over from the project: the table of z100 (which bit is in which sum), the shuffling of the bits, and that curve.  Nothing else: the encoder, the decoder (own-code.c, the plain
one: all sums at once, then all bits) and the hints are written here.
"""
import ctypes, hashlib, importlib.util, os, subprocess, sys, tempfile, time
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('cellcode', os.path.join(HERE, '..', '..', 'stronger', 'cellcode.py'))
cellcode = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cellcode)


def edges(name):
    """-> data bits, all bits, sums, and which bit is in which sum: (sum, bit) pairs."""
    lay = cellcode.layout(name)
    k, n = 8 * (lay.nbytes + 32), lay.nbits
    m = n - k
    if name == 'z100':                                                    # from the table alone: bit j of a group sits j steps further than its first bit
        t, Z = lay.code.table, 314
        step, S, B = m // Z, [], []
        for g, places in enumerate(t):
            for j in range(Z):
                b = g * Z + j
                if b < k:
                    S += [(int(p) + step * j) % m for p in places]
                    B += [b] * len(places)
        S, B = np.array(S), np.array(B)
    else:                                                                 # p100: the pairs that ../../../wave/ldpc.py has, without those of its running total
        own = lay.code.var < k
        S, B = np.asarray(lay.code.chk)[own], np.asarray(lay.code.var)[own]
    return lay, k, n, m, S, B


def holds():
    for name in ('p100', 'z100'):
        lay, k, n, m, S, B = edges(name)
        data = os.urandom(lay.nbytes)
        pic = cellcode.make(name, data)
        light = np.where(pic / 255 <= .04045, pic / 255 / 12.92, ((pic / 255 + .055) / 1.055) ** 2.4)
        level = np.rint(light * 7).astype(int)                            # eight levels, evenly spaced in light
        gray = level ^ level >> 1
        cells = np.nonzero(lay.data)
        bits = np.concatenate([np.stack([gray[..., c][cells] >> s & 1 for s in (2, 1, 0)], 1).ravel() for c in range(3)])
        word = bits[lay.perm] ^ lay.scramble
        total = np.zeros(m, int)
        np.add.at(total, S, word[B])
        parity = word[k:]
        total += parity
        total[1:] += parity[:-1]                                          # a parity bit is the running total
        sent = np.packbits(word[:k].astype(np.uint8)).tobytes()
        acc, mine, sums = 0, np.zeros(m, int), np.zeros(m, int)
        np.add.at(sums, S, np.unpackbits(np.frombuffer(hashlib.sha256(data).digest() + data, np.uint8)).astype(int)[B])
        for s in range(m):
            acc ^= int(sums[s]) & 1
            mine[s] = acc
        many = np.bincount(np.bincount(B, minlength=k))
        flip = word.copy()
        flip[int(np.random.default_rng().integers(k))] ^= 1
        t2 = np.zeros(m, int)
        np.add.at(t2, S, flip[B])
        t2 += flip[k:]
        t2[1:] += flip[k:-1]
        print(f'{name}: picture {pic.shape[0]} x {pic.shape[1]}, {len(np.unique(level))} levels, {lay.data.sum()} data cells + {lay.known.sum()} known cells + {lay.frame.sum()} of the frame = {pic.shape[0] * pic.shape[1]}.  '
              f'{n} bits in the cells, {k} of them data = {k // 8} bytes, less 32 of SHA-256 = {k // 8 - 32} bytes; share {k / n:.5f}\n'
              f'  sums that do not come out even, read back from the picture: {(total % 2).sum()} of {m}.   with one data bit turned round: {(t2 % 2).sum()}\n'
              f'  the bytes in the picture are the bytes given: {sent[32:] == data}; their SHA-256 stands before them: {sent[:32] == hashlib.sha256(data).digest()};  my own encoder gives the same parity bits: {(mine == parity).all()}\n'
              f'  sums a data bit is in: ' + ', '.join(f'{q}: {c / k:.3f}' for q, c in enumerate(many) if c) + f'.   pairs that are there twice: {len(S) - len(np.unique(S * n + B))}', flush=True)


def carried(l):
    a = np.minimum(np.abs(l), 40)
    p = 1 / (1 + np.exp(-a))
    return float(1 - (p * np.logaddexp(0, -a) + (1 - p) * np.logaddexp(0, a)).mean() / np.log(2))


X = np.random.default_rng(11).normal(size=300000)
share = lambda s: 1 - np.logaddexp(0, -(s * s / 2 + s * X)).mean() / np.log(2)
GRID = np.linspace(.05, 12, 600)
CARRY = np.array([share(s) for s in GRID])
TOLD, MORE = np.array([0, .25, .5, .75, .9, 1]), np.array([0, .051, .098, .132, .138, .142])      # as in ../../stronger/trials.py


def needs(name, much, lo, hi, step):
    own = tempfile.mkdtemp()
    subprocess.run(['cc', '-Ofast', '-march=native', '-shared', '-fPIC', os.path.join(HERE, 'own-code.c'), '-o', own + '/o.so', '-lm'], check=True)
    lib = ctypes.CDLL(own + '/o.so')
    subprocess.run(['rm', '-r', own])
    f, i, g = (np.ctypeslib.ndpointer(t, flags='C') for t in (np.float32, np.int32, np.int64))
    lib.pass_ = lib['pass']
    lib.pass_.argtypes, lib.pass_.restype = [ctypes.c_long] * 3 + [g, i, f, f, f, f, f], ctypes.c_long
    lay, k, n, m, S, B = edges(name)
    S, B = np.concatenate([S, np.arange(m), np.arange(1, m)]), np.concatenate([B, k + np.arange(m), k + np.arange(m - 1)])
    o = np.argsort(S, kind='stable')
    start, bit = np.r_[0, np.cumsum(np.bincount(S, minlength=m))].astype(np.int64), B[o].astype(np.int32)
    noise = np.random.default_rng(12).normal(size=n).astype(np.float32)   # the word of all noughts, which is a code word of every such code
    at = lo
    while at < hi + 1e-9:
        say, add, buf, t, was = np.zeros(len(bit), np.float32), np.zeros(n, np.float32), np.empty(len(bit), np.float32), time.time(), []
        rest = np.empty(len(bit), np.float32)
        for r in range(1, 101):
            told = carried(add[::4]) if r > 1 else 0.
            s = float(np.interp(at + much * np.interp(told, TOLD, MORE), CARRY, GRID))
            llr = (s * s / 2 + s * noise).astype(np.float32)
            for _ in range(100):
                bad = lib.pass_(m, n, len(bit), start, bit, llr, say, add, buf, rest)
                if not bad:
                    break
            was.append(told)
            if not bad or r > 8 and (told < was[-7] + .0005 or not much):
                break
        wrong = int((llr[:k] + add[:k] < 0).sum())
        print(f'{name}, hints carry {at:.4f} at the start, much {much:g}: {"comes out" if not bad and not wrong else "does not"}  ({r} rounds of 100 passes, told {was[-1]:.3f}, {wrong} data bits wrong, {time.time() - t:.0f} s)', flush=True)
        if not bad and not wrong:
            return
        at += step


if __name__ == '__main__':
    holds() if sys.argv[1] == 'holds' else needs(sys.argv[2], *map(float, sys.argv[3:7]))
