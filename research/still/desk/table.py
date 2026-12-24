#!/usr/bin/env python3
"""Every trial of this folder as text, for results.txt:   python3 table.py > results.txt"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
LISTS = (('count.jsonl', 'THE COUNT.  The list was written down before anything of it was run (count.jobs)'),
         ('break.jsonl', 'ONE FLAW AT A TIME, one hold for all (break.jobs)'),
         ('break2.jsonl', 'THE SAME HOLD, bigger and smaller (break2.jobs)'),
         ('break3.jsonl', 'THE SAME HOLD, the rest (break3.jobs)'),
         ('far.jsonl', 'FROM FARTHER AWAY, HELD LOOSELY, AND THREE PHOTOS (far.jobs)'),
         ('near.jsonl', 'THE CLOSE-UP FROM 5 CM, for comparison: the photos of ../worst/count-b.jobs and count-e.jobs made again (near.jobs)'),
         ('more.jsonl', 'THE MENDED READER (mended/), tried after the count (more.jobs)'),
         ('more2.jsonl', 'THE MENDED READER, single flaws (more2.jobs)'),
         ('tries.jsonl', 'THE MENDED READER WHILE IT WAS BEING WRITTEN; not counted'),
         ('try.jsonl', 'TRIED FIRST, while trial.py was being mended; not counted'),
         ('scout.jsonl', 'THE SCOUTS, with trial.py as it was at first: light of 250 nits, cells of .2767 mm, main15 with an opening of 3.3 mm; not counted'))
print("""Every trial, read or not.  All SIMULATED: pretend photos, of fresh random bytes each time, and the reader got nothing but the photo file.  Made by table.py from the .jsonl files.

first    the share of the known cells' bits that the first look carries (read.py).  p100 needs 0.668; what is missing can be made up for by the slow rounds
then     the same when all the single pixels are first judged, and at its best.  Nothing there: the first look was enough
rounds   slow rounds with the error-correcting code
s        seconds the reader took, on a computer that did other work at the same time
px       camera pixels to a cell, and from how many mm the photo was taken""")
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
    lines.sort(key=lambda d: order.get(' '.join([str(d['seed']), d['rung'], d['screen'], d.get('camera', d['reader']), str(d['photos'])] + d['changed']), 1e9))
    print(f'\n{title}: {len(lines)} lines\n')
    print(f'{"seed":>5s}  {"screen":10s} {"camera":8s} {"photos":6s} {"put in":34s} {"read":5s} {"first":>6s}  {"then":>12s} {"rounds":>6s} {"s":>5s}  px, from')
    for d in lines:
        c, first = d['carried'], d.get('first') or []
        if name == 'near.jsonl':                                          # ../worst/trial.py puts all in one row; the first is that of the first look
            first, c = c[:1], c[1:]
        m = re.search(r'from (\d+) mm, m ([\d.]+)', ' '.join(d['made']))
        rounds = d.get('rounds') or [int(x) for x in re.findall(r"'rounds': (\d+)", ' '.join(d['said']))]
        print(f"{d['seed']:5d}  {d['screen']:10s} {d.get('camera', '5 cm'):8s} {d['photos']:<6d} {' '.join(d['changed']) or '-':34s} {d['read'] if not d['stopped'].startswith('by') else '?':5s} {' '.join(f'{x:.3f}' for x in first[-1:]) or '-':>6s}  "
              f"{f'{c[0]:.3f} {max(c):.3f}' if c else '-':>12s} {rounds[0] if rounds else '-':>6} {d['seconds']:5d}  {m[2]}, {m[1]} mm" + (f"  STOPPED {d['stopped']}" if d['stopped'] else ''))
