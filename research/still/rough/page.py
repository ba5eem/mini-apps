"""Pretend close-ups of the test page itself: what a browser drew, screen edge, white and caption and all.  SIMULATION ONLY.

    node shots.js FOLDER && python3 page.py FOLDER tablet|laptop|phone PHOTO SCREEN CAMERA [name=value ...]

laptop goes with SCREEN exact or usual.  The numbers are those of ../finer/close.py.  The bytes in the picture are those of ../page.py (seed 1).
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'finer'))
import numpy as np
from PIL import Image
import close
folder, device, photo, screen, camera = sys.argv[1:6]
at = json.load(open(f'{folder}/shots.json'))[device]
img = np.asarray(Image.open(f'{folder}/{device}.png').convert('RGB'))
k, side = at['scale'], round(at['side'])
half = (260 * k, 250 * k)                                                # across, down: as much of the page as is drawn; white beyond it
cx, cy = round(at['x']) + side // 2, round(at['y']) + side // 2
seen = np.full((2 * half[1], 2 * half[0], 3), 8, np.uint8)               # beyond the edge of the screen it is dark
y0, x0 = max(0, cy - half[1]), max(0, cx - half[0])
part = img[y0:cy + half[1], x0:cx + half[0]]
seen[y0 - cy + half[1]:, x0 - cx + half[0]:][:part.shape[0], :part.shape[1]] = part
s, a = close.settings(screen, camera, sys.argv[6:])
assert s['px'] == side, (s['px'], side)
fresh = lambda: int.from_bytes(os.urandom(4), 'big')
seed = fresh()
mid, corner = close.shoot(photo, seen, s, a, np.random.default_rng(seed), fresh())
print(f"  the page on a {device}, {screen}, {camera}, seed {seed}: from {a['f'] / a['m'] * s['cell']:.0f} mm, m {a['m'] * k:.2f}, tilt {a['tiltx']:.1f} {a['tilty']:.1f}, turn {a['rotate']:.1f}, "
      f"off {a['shiftx'] / k:.1f} {a['shifty'] / k:.1f}, file {os.path.getsize(photo)} bytes  (simulation)")
