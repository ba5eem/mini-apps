#!/usr/bin/env python3
"""The count (results/counts.jsonl, made by count.sh) as a table.  SIMULATION ONLY.      python3 table.py > results/table.md"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
SCREENS = dict(exact='Mac, exact', usual='Mac, usual setting', tablet='tablet', phone='phone')
CAMERAS = ('typical', 'careful', 'typical_raw', 'careful_raw')
boxes = {}
for l in open(os.path.join(HERE, 'results', 'counts.jsonl')):
    r = json.loads(l)
    if not r['more'] and r['size'] == 'k100':
        boxes.setdefault((r['screen'], r['camera'], r['photos']), []).append(r)
row = lambda cells: '| ' + ' | '.join(str(c) for c in cells) + ' |'


def box(*key):
    q = boxes.get(key, [])
    return f"{sum(r['verdict'] == 'read' for r in q)} of {len(q)}" if q else '–'


n = sum(map(len, boxes.values()))
print(f'''# 100,146 bytes from fresh pretend photos

**Simulated.** No real photo was read. Made by `table.py` from `counts.jsonl`: {n} trials, each a new code of random bytes and new photos, read from the files alone and compared byte by byte. Eight earlier trials are not in it: they came before two faults were mended, four of them were not read, and they are in `counts-before-mend.jsonl`. A box says how many were read of how many were tried; "–" was not tried. One trial is one trial, not a rate.

## The close-up camera, 4 to 6 cm away, one ordinary photo

"Careful" lens, held by hand: tilt, turn, place, light and movement drawn at random.
''')
print(row(SCREENS.values()))
print(row(['---'] * 4))
print(row(box(s, 'close', 1) for s in SCREENS))
print('''
## The main camera, 20 cm away

Tilt, turn and place drawn at random. "Photos" is how many were read together.
''')
print(row(['Screen', 'Photos', 'typical', 'careful', 'typical, raw', 'careful, raw']))
print(row(['---'] * 6))
for s, name in SCREENS.items():
    for k in (1, 3):
        print(row([name, k] + [box(s, c, k) for c in CAMERAS]))
print('''
## Every trial

"Carried" is the share of the known cells' bits that the guesses carried when all pixels were first judged, and at best. The code's rate is 0.751. Somewhat less can still be read, because the parts of the code that are finished help to judge the cells near them. A dash there: the first guesses were enough. The seconds are from a computer that did other work at the same time.
''')
print(row(['Screen', 'Camera', 'Photos', 'Read', 'Carried', 'Seconds']))
print(row(['---'] * 6))
for s in SCREENS:
    for c in ('close',) + CAMERAS:
        for k in (1, 3):
            for r in boxes.get((s, c, k), []):
                print(row([SCREENS[s], c.replace('_', ', '), k, dict(read='yes').get(r['verdict'], r['verdict'].replace('not read', 'no')),
                           '{:.2f}, {:.2f}'.format(*r['carried']) if r['carried'] else '–', r['seconds']]))
