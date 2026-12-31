#!/usr/bin/env python3
"""Which pairs are fetched.  python3 draw.py UHDM-INDEX DCID-NAMES > draw.txt     The index is what ../realcolour/waves/get.py writes: the names in the zip.  The other: the data set's file names, a line each."""
import random, sys
r = random.Random(20261226)
files = [l.strip() for l in open(sys.argv[2])]
for k in (1, 2, 3):
    names = sorted(f[len('test/'):-len('_m.jpg')] for f in files if f.startswith(f'test/iphone_{k}/') and f.endswith('_m.jpg'))
    print('dcid', *[n.replace('/', '_') for n in r.sample(names, 12)])
names = sorted(l.split('\t')[0] for l in open(sys.argv[1]))
names = [n for n in names if n.startswith('train/train/') and n.endswith('_moire.jpg') and '_mi' not in n]
print('uhdm', *[n[len('train/train/'):-len('_moire.jpg')].replace('/', '_') for n in r.sample(names, 24)])
