#!/usr/bin/env python3
"""The trials of trial.py as a table.  SIMULATION ONLY.      python3 table.py results.jsonl [NOTE] [> results.txt]      NOTE: only the trials with that note"""
import json, re, sys
print('SIMULATION ONLY.  Pretend close-up photos (close.py), one line a trial, every one of them, read by a reader that was given the photo alone.')
print('carried: the share of the known cells\' bits that the guesses carry when first judged, and at best; the last number is what the code needs.')
print('light: the darkest part of the code against the brightest, red green blue, as the reader found it.\n')
rate = dict(a=.5, b=.6, c=.6, d=.8, e=.72, f=.7, g=.76, h=.66, i=.74, m=.7, n=.66, k100=.7513, q100=.7513, c100=.6677, p100=.6677, r100=.6677, s100=.601)
for l in open(sys.argv[1]):
    r = json.loads(l)
    if len(sys.argv) > 2 and r.get('note') != sys.argv[2]:
        continue
    at = re.search(r'from (\d+) mm, m ([\d.]+), code\'s corner at (\d+) degrees, blur ([\d.]+) in the middle, ([\d.]+)', r['made'][0]).groups()
    held = re.search(r'noise ([\d.]+), tilt ([-\d.]+) ([-\d.]+), turn ([-\d.]+), off ([-\d.]+) ([-\d.]+), (?:hand ([\d.]+) mm/s, )?smear ([\d.]+) px', r['made'][0])
    kb = re.search(r'file (\d+)', r['made'][0])[1]
    c = f"{r['carried'][0]:.2f} {r['carried'][1]:.2f}" if r['carried'] else '-'
    print(f"{r['screen']:6s} {r['camera']:13s} {r['kind']:4s} {'x%d ' % r['photos'] if r['photos'] > 1 else ''}{r['rung']:4s} {r['bytes']:7,d} bytes  {r['read'].upper() if r['read'] != 'no' else 'not read':8s} carried {c} (needs {rate[r['rung']]:.2f})  "
          f"{at[0]:>3s} mm away, m {at[1]}, corner {at[2]} deg, blur {at[3]} to {at[4]}, light {(r['light'] or ['?'])[0]}, {int(kb) / 1e6:.1f} MB, {r['seconds']} s"
          + (f", noise {float(held[1]) * 100:.1f}%, tipped {(float(held[2]) ** 2 + float(held[3]) ** 2) ** .5:.0f} deg, turned {held[4]}, off {held[5]} {held[6]} cells, smear {held[8]} px" if held else '')
          + (f"  reader {r['reader']}" if r['reader'] != 'nearer' else '') + (f"  {r['changed']}" if r['changed'] else ''))
