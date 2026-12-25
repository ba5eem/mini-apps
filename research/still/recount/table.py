#!/usr/bin/env python3
"""python3 table.py > results.txt      every line of the .jsonl files here, read or not"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
print('''SIMULATED, every number here: pretend photos and pretend screens.  The reader got nothing but the photo files.  Made by table.py from the .jsonl files.

camera   close: 0.5x from 5 cm.  main15: 1x from 15 cm.  Both are ../zoom/check/near.py with every flaw of the count, held by hand, 1/120 s
colour   how far the pretend phone smooths the colour differences, in pixels of the photo.  1.5 is the middle of real photos, 2.2 about where the softest tenth begins (../realcolour/)
first    the share of the known cells' bits that the first look carries, the best of the photos, and that of red, green and blue.  p100 needs 0.668, k100 0.751; slow rounds can make up for some
best     the best number the reader said while it worked, some of them for a patch of the picture only, so more than the code needs does not mean read
s        seconds the reader took, on a computer that did other work at the same time.   px: camera pixels to a cell, and from how many mm''')
for name, title in (('count', 'THE COUNT (count.jobs, written before any line of it was run)'), ('limit', 'TRIALS with LIMIT=4, chosen among the photos of the count that were not read (limit.jobs).  No count'),
                    ('fresh', 'THE SECOND COUNT (fresh.jobs, written before any line of it was run)')):
    path = os.path.join(HERE, name + '.jsonl')
    if not os.path.exists(path):
        continue
    L = [json.loads(l) for l in open(path)]
    L = [d for d in L if not d['stopped'].startswith('by')]
    L.sort(key=lambda d: (d['camera'], d['rung'], d['photos'], d['changed'], ['exact', 'tablet', 'usual', 'phone', 'desk24'].index(d['screen']), d['seed'], d['limit']))
    print(f"\n{title}: {len(L)} lines, {sum(d['read'] == 'yes' for d in L)} read, {sum(d['read'] == 'WRONG' for d in L)} wrong bytes\n")
    print(f"{'seed':5s} {'code':4s} {'screen':7s} {'camera':7s} photos {'put in':11s} {'limit':5s} {'read':5s} {'first':6s} {'red  green blue':17s} {'best':5s} rounds {'s':>5s}  px, from")
    for d in L:
        i = d['first'].index(max(d['first'])) if d['first'] else 0
        c = ' '.join(f'{x:.2f}' for x in d['colours'][i]) if d['colours'] else ''
        m = d['made'][0]
        put = ' '.join(x for x in d['changed'] if not x.startswith('near-')) or 'colour=1.5'
        print(f"{d['seed']:5d} {d['rung']:4s} {d['screen']:7s} {d['camera']:7s} {d['photos']:6d} {put:11s} {d['limit'] or '5.2':5s} {d['read']:5s} {max(d['first'] or [0]):.3f}  {c:17s} {max(d['carried'] or [0]):.3f} {(d['rounds'] or [0])[-1]:6d} {d['seconds']:5d}  {m['pixels_a_cell']}, {m['mm']:.0f} mm")
