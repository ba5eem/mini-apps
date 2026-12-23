"""MEASURED from what real iPhones wrote in close-up photos that others have published (../nearer/edges.jsonl): the time and the ISO each chose, by how bright the scene was.

    python3 exposure.py > results/exposure.txt

"Brightness" is what photographers call EV at ISO 100: one more is twice as much light.  A screen of 400 nits that shows a still code, seen from 5 cm, is at about 9 to 10
(COMPUTED: the code's light is half of white, the photo's edges are darker, and an even grey of L nits is at log2(8 L)).
"""
import json, os
from collections import Counter, defaultdict
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
print(__doc__.split('\n\n')[0])
boxes = defaultdict(list)
for l in open(os.path.join(HERE, '..', 'nearer', 'edges.jsonl')):
    r = json.loads(l)
    if r.get('iso') and r.get('exposure') and r['focal'] < 2.6 and r['kind'] == 'processed':          # the ultra-wide camera, ordinary photos
        stop = 1.8 if r['focal'] < 2 else 2.2
        boxes[int(np.floor(np.log2(stop ** 2 / r['exposure'] / (r['iso'] / 100))))].append(r)
print(f'\n{sum(map(len, boxes.values()))} photos, {dict(Counter(r["model"] for b in boxes.values() for r in b))}\n')
for ev in sorted(boxes):
    b = boxes[ev]
    t = np.array([1 / r['exposure'] for r in b])
    print(f'brightness {ev:2d} to {ev + 1:2d}: {len(b):3d} photos, 1/{np.median(t):.0f} s in the middle, from 1/{t.min():.0f} to 1/{t.max():.0f}, ISO {min(r["iso"] for r in b)} to {max(r["iso"] for r in b)}')
