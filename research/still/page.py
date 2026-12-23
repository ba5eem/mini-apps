"""Puts one code of each size into show.src.html -> show.html, a page with nothing else to load.

    python3 page.py

The bytes in each code are made from seed 1 (shoot.data_for), so anyone can check what a photo should give.
"""
import base64, io, json, os
from PIL import Image
import cellcode, shoot
HERE = os.path.dirname(os.path.abspath(__file__))
codes = []
for r in sorted(cellcode.RUNGS, key=lambda r: cellcode.layout(r).nbytes):
    b = io.BytesIO()
    Image.fromarray(cellcode.make(r, shoot.data_for(r, 1))).save(b, 'PNG', optimize=True)
    codes.append(dict(rung=r, bytes=cellcode.layout(r).nbytes, png='data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()))
src = open(os.path.join(HERE, 'show.src.html')).read()
assert src.count('/*CODES*/[]') == 1
out = src.replace('/*CODES*/[]', json.dumps(codes))
open(os.path.join(HERE, 'show.html'), 'w').write(out)
print(f'show.html: {len(codes)} codes, {len(out)} bytes')
