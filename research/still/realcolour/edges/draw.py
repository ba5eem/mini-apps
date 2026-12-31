#!/usr/bin/env python3
"""Draws the photos at random.  The seed, 20261225, was written here before any photo of this work was fetched.

    python3 draw.py uhdm-list.txt dcid-list.txt > results/draw.txt

The lists: `fetch.py ZIP-ADDRESS` of ../../real/ for UHDM (size ... name), and "size path" lines for DCID's test folders, as the server gives them.
iPhone parts only: UHDM's train folders without "mi" in the name, DCID's test/iphone_1, _2, _3.  Every photo that ../../real/ measured, first set or check, is left out.
The order is the order in which photos are used: the first 20 of each, then on down the list if there is too little colour in them.
"""
import json, os, random, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.path.join(HERE, '..', '..', 'real')
old = set()
for f in ('results/softness-dcid.jsonl', 'results/softness-uhdm.jsonl', 'verify/softness-again.jsonl'):
    for l in open(os.path.join(REAL, f)):
        old.add(re.sub(r'^.*?((iphone_\d|pair_\d+)_\d{4}).*$', r'\1', json.loads(l)['photo']))
uhdm = sorted(m[1] + '_' + m[2] for l in open(sys.argv[1]) if (m := re.search(r'train/train/(pair_\d+)/(\d{4})_moire\.jpg', l)))
dcid = sorted(m[1] + '_' + m[2] for l in open(sys.argv[2]) if (m := re.search(r'test/(iphone_\d)/(\d{4})_m\.jpg', l)))
r = random.Random(20261225)
print(f'# seed 20261225; {len(old)} photos used before are left out; DCID has {len(dcid)}, UHDM {len(uhdm)}')
for name, L in (('dcid', dcid), ('uhdm', uhdm)):
    L = [x for x in L if x not in old]
    r.shuffle(L)
    print(name, *L[:120])
