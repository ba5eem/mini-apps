#!/usr/bin/env python3
"""Every whole trial of this folder, a line each -> results.txt.  python3 table.py"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
SAY = dict([('old', 'x100, the first design, on holds of old seeds (old.jobs)'), ('more', 'x100, more holds (more.jobs)'), ('two', 'two photos in place of one, x100 and p100 (two.jobs)'),
            ('limit', 'x100 with LIMIT=4 (limit.jobs).  Stopped after one line, when x100 was given up for z100'),
            ('known', 'y100, fewer known cells (known.jobs).  Stopped after two lines of six: it had lost already'), ('results/first-z100', 'z100, before the reader looked at the pixels only when there was news'),
            ('new', 'z100, the design that was kept, with the reader as it is now (new.jobs)')])
out = ['SIMULATED.  Old seeds, picked for being hard or for being read before: for finding out, no count.  Every line that was run to its end is here.',
       'first: share of the bits the known cells carry at the first look.  best: the most they carried later.  rounds: between the reader and the code.']
for f, what in SAY.items():
    if not os.path.exists(f'{HERE}/{f}.jsonl'):
        continue
    out += ['', what, '', ' seed  size  screen  camera  photos  put in      read  first   best  rounds     s']
    for l in open(f'{HERE}/{f}.jsonl'):
        x = json.loads(l)
        r = x['rounds'][-1] if x['rounds'] else 0
        late = x['carried'][-r - 1:] or x['first'] or [0]
        out.append(f"{x['seed']:5d}  {x['rung']}  {x['screen']:7s} {x['camera']:7s} {x['photos']}       {' '.join(x['changed'][1:]) or 'colour=1.5':10s}  {x['read']:4s}  {max(x['first'] or [0]):.3f}  {max(late):.3f}  {r:4d}  {x['seconds']:5d}"
                   + (f"  {x['stopped']}" if x['stopped'] else ''))
open(f'{HERE}/results.txt', 'w').write('\n'.join(out) + '\n')
