#!/usr/bin/env python3
"""The few figures that matter, from survey.jsonl:  python3 summary.py > summary.txt

"as --blur" takes the photosite's own width away, as pretend.py counts it: sqrt(total^2 - 1/12).  Only for raw and
ProRAW: in an ordinary photo the phone has sharpened the edges again, so its edges don't tell how soft the lens was.
"""
import json
import numpy as np

R = [r for r in map(json.loads, open(__file__.rsplit('/', 1)[0] + '/survey.jsonl' if '/' in __file__ else 'survey.jsonl')) if r['edges'] >= 8]
b = lambda w: np.sqrt(np.maximum(np.square(w) - 1 / 12, 0))
print('MEASURED from real photos.  Sharpest tenth of the edges in each photo, main camera only, as --blur, sorted.\n')
for name, pick in (('raw, 12 megapixels, 1x', lambda r: r['kind'] == 'raw' and r['mm35'] in (26, 28)), ('ProRAW, 48 megapixels (pixels as fine as at 2x)', lambda r: r['kind'] == 'proraw')):
    v = sorted((round(float(b(r['plain'][0])), 2), r['model'][7:]) for r in R if pick(r)); print(name, len(v), 'photos, middle', round(float(np.median([x[0] for x in v])), 2)); print('   ', ', '.join(f'{a} ({m})' for a, m in v))
print('\nOrdinary photos, 14 Pro tray, sharpest tenth of the edges, 25% to 75% rise, in pixels, photosite included:')
for z in ('1x', '2x'):
    print('   ', z, sorted(round(r['width'][0], 2) for r in R if r['group'].startswith('14 Pro tray') and r['group'].endswith(z)))
