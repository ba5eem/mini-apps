"""Can the reader accept wrong bytes?  Uses Reader.finish on made-up guesses.  (computed; no photo)"""
import os, sys, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np, read, cellcode
lay = cellcode.layout('f'); code = lay.code
data = os.urandom(lay.nbytes)
rd = read.Reader.__new__(read.Reader); rd.log = None; rd.t0 = 0
def go(name, c):
    l = (1 - 2.0 * c.astype(np.float32)) * 6
    out, p, _ = read.Reader.finish(rd, lay, None, l, 0)
    print(f'{name:<70} passes {p:2d} ->', None if out is None else ('right bytes' if out == data else 'WRONG BYTES'))
good = lay.coded(data)
go('the true code word', good)
bad = bytearray(data); bad[5000] ^= 1
w = code.encode(np.unpackbits(np.frombuffer(hashlib.sha256(data).digest() + bytes(bad), np.uint8)))
print('one payload bit changed, old hash: coded bits that differ', int((w != good).sum()))
go('  every check holds, one payload bit wrong', w)
go('all zeros (a valid code word)', np.zeros(lay.nbits, np.uint8))
c = good.copy(); c[np.random.default_rng(1).choice(lay.nbits, 20000, False)] ^= 1
go('the true code word with 20,000 coded bits turned round', c)
