#!/usr/bin/env python3
"""Every trial of this folder as text, for results.txt:   python3 table.py > results.txt"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
LISTS = (('count.jsonl', 'THE COUNT.  The list was written down before anything of it was run (count.jobs)'),
         ('count-three.jsonl', 'THE COUNT, three photos read together for what one photo did not manage: made by the rule at the end of count.jobs (three.py, count-three.jobs)'),
         ('break.jsonl', 'ONE FLAW AT A TIME, one hold for all (break.jobs)'),
         ('break2.jsonl', 'ONE FLAW AT A TIME, further (break2.jobs)'),
         ('big.jsonl', 'ROUGH TRIES OF PHOTOS OF 24 AND 48 MEGAPIXELS (big.jobs)'),
         ('more.jsonl', 'TRIED AFTER THE COUNT (more.jobs)'),
         ('glass.jsonl', 'THE 1x CAMERA AGAIN, THROUGH THE GLASS THAT THE 2x CAMERA HAD (glass.jobs, written after both checks)'),
         ('try.jsonl', 'TRIED FIRST, while trial.py was being written; not counted'))
print("""Every trial, read or not.  All SIMULATED: pretend photos, of fresh random bytes each time, and the reader got nothing but the photo file.  Made by table.py from the .jsonl files.

camera   pro2, plain2: the 2x button (the middle 12 megapixels of the 48-megapixel sensor).  pro1, plain1: the same phone at 1x and 12 megapixels from the same place.
         pro24, plain24: a rough 24-megapixel photo at 1x.  trial.py says what the words under "put in" stand for
first    the share of the known cells' bits that the first look carries (../desk/read.py).  p100 needs 0.668 and k100 0.751; what is missing can be made up for by the slow rounds
then     the same when all the single pixels are first judged, and at its best.  Nothing there: the first look was enough
rounds   slow rounds with the error-correcting code
s        seconds the reader took, on a computer that did other work at the same time
px       camera pixels of that photo to a cell, and from how many mm the photo was taken""")
for name, title in LISTS:
    path = os.path.join(HERE, name)
    if not os.path.exists(path):
        continue
    lines = [json.loads(l) for l in open(path)]
    order = {}
    jobs = path.replace('.jsonl', '.jobs')
    if os.path.exists(jobs):
        for n, l in enumerate(open(jobs)):
            order.setdefault(' '.join(l.split()), n)
    lines.sort(key=lambda d: order.get(' '.join([str(d['seed']), d['rung'], d['screen'], d['camera'], str(d['photos'])] + d['changed']), 1e9))
    print(f'\n{title}: {len(lines)} lines\n')
    print(f'{"seed":>5s} {"code":4s} {"screen":7s} {"camera":7s} {"photos":6s} {"put in":40s} {"read":5s} {"first":>6s}  {"then":>12s} {"rounds":>6s} {"s":>5s}  px, from')
    for d in lines:
        c, first = d['carried'], d.get('first') or []
        made = ' '.join(d['made'])
        m = re.search(r'from (\d+) mm, m ([\d.]+)', made)
        px = float(m[2]) / (2 ** .5 if 'shrink=1' in d['changed'] else 1) if m else 0                   # close.py prints two places, so a shrunk 5.455 may come out as 3.85 or 3.86
        where = f'{px:.2f}, {m[1]} mm' if m else '-'
        print(f"{d['seed']:5d} {d['rung']:4s} {d['screen']:7s} {d['camera']:7s} {d['photos']:<6d} {' '.join(d['changed']) or '-':40s} {d['read'] if not d['stopped'].startswith('by') else '?':5s} {' '.join(f'{x:.3f}' for x in first[-1:]) or '-':>6s}  "
              f"{f'{c[0]:.3f} {max(c):.3f}' if c else '-':>12s} {d['rounds'][0] if d['rounds'] else '-':>6} {d['seconds']:5d}  {where}" + (f"  STOPPED {d['stopped']}" if d['stopped'] else ''))
