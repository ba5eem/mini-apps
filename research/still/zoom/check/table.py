#!/usr/bin/env python3
"""python3 table.py > results.txt      every whole read in the .jsonl files here, read or not"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
print('''Every whole read of this check, read or not.  All SIMULATED: pretend photos, and the reader got nothing but the photo file.  Made by table.py from the .jsonl files.

camera   pro2: the 2x button.  close: 0.5x from 5 cm.  main15: 1x from 15 cm.  "maker": made by ../trial.py, all others by camera.py here
put in   the lens (camera.py, near.py) and what was changed.  All the count's flaws are in every line
first    the share of the known cells' bits that the first look carries, and then that of red, green and blue.  p100 needs 0.668, k100 0.751; slow rounds can make up for what is missing
best     the best number the reader said while it worked, some of them for one patch of the picture only, so more than the code needs does not mean read.  Nothing there: the first look was enough
s        seconds the reader took, on a computer that did other work at the same time
px       camera pixels of that photo to a cell, and from how many mm it was taken''')
NAMES = (('count', 'THE COUNT.  Written down before any line of it was run (count.jobs)'), ('more', 'THE SECOND LIST: where it stops, and why (more.jobs, written before it was run)'),
         ('third', 'THE THIRD LIST: the MacBook at its exact setting (third.jobs, written before it was run)'), ('fourth', 'THE FOURTH LIST: the close-up (fourth.jobs, written before it was run)'), ('dev', 'MADE TO LOOK AT, before the count; not counted'))
for name, title in NAMES:
    path = os.path.join(HERE, name + '.jsonl')
    if not os.path.exists(path):
        continue
    L = [json.loads(l) for l in open(path)]
    ok = [d for d in L if not d['stopped'].startswith('by')]
    print(f"\n{title}: {len(ok)} lines, {sum(d['read'] == 'yes' for d in ok)} read, {sum(d['read'] == 'WRONG' for d in ok)} wrong bytes\n")
    print(f"{'seed':>5s} {'code':4s} {'screen':7s} {'camera':7s} photos {'put in':46s} {'read':5s} {'first':6s} {'red  green blue':18s} {'best':6s} {'rounds':6s} {'s':>5s}  px, from")
    for d in L:
        maker = d.get('by') is None
        m = d['made'][0] if d['made'] and not maker else None
        if maker and d['made']:
            t = ' '.join(d['made'])
            px, mm = re.search(r'\bm ([\d.]+)', t), re.search(r'from (\d+) mm', t)
            where = f"{px[1] if px else '?'}, {mm[1] if mm else '?'} mm"
        else:
            where = f"{m['pixels_a_cell']}, {m['mm']:.0f} mm" if m else ''
        col = d.get('colours') or [json.loads(x) for l in d['said'] for x in re.findall(r'red, green, blue (\[.*?\])', l)] if maker else d.get('colours')
        first = f"{max(d['first']):.3f}" if d['first'] else '-'
        best = f"{max(d['carried']):.3f}" if d['carried'] else '-'
        print(f"{d['seed']:5d} {d['rung']:4s} {d['screen']:7s} {d['camera']:7s} {d['photos']:^6d} {(('maker: ' if maker else '') + ' '.join(d['changed'])):46s} {d['read']:5s} {first:6s} "
              f"{' '.join(f'{x:.2f}' for x in col[0]) if col else '-':18s} {best:6s} {d['rounds'][-1] if d['rounds'] else '-':>6} {d['seconds']:5d}  {where}{'   ' + d['stopped'] if d['stopped'] else ''}")
