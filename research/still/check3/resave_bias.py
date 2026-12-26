"""Does ../check2/heic_match.py find the quality a photo was saved at?  SIMULATED photos, 512 x 512 tiles from the middle of the code.

    python3 resave_bias.py photo.png|photo.heic ...

../check2 judged how coarsely a phone saves by saving the phone's own, already saved, tile again and finding the quality that gives a
file of the same size.  Here the quality of the first save is known, so the method can be checked: each tile is saved at a known
quality, opened, and put through the same steps.
"""
import io, sys
import numpy as np
from PIL import Image
import pillow_heif
pillow_heif.register_heif_opener()
Q = (92, 84, 76, 70, 64, 58, 52, 46, 40)


def save(im, q):
    f = io.BytesIO()
    im.save(f, format='HEIF', quality=q)
    return f


for p in sys.argv[1:]:
    a = np.asarray(Image.open(p).convert('RGB'))
    h, w = a.shape[:2]
    for name, y, x in (('code', h // 2 - 256, w // 2 - 256), ('white beside it', h // 2 - 256, 60)):
        tile = Image.fromarray(np.ascontiguousarray(a[y:y + 512, x:x + 512]))
        for true in (80, 70, 60, 50, 40):
            once = save(tile, true)
            again = Image.open(io.BytesIO(once.getvalue())).convert('RGB')
            sizes = [save(again, q).tell() for q in Q]
            off = np.abs(np.asarray(again).astype(float) - np.asarray(tile)).mean()
            print(f'{name:<16} saved at quality {true}: {once.tell():7d} bytes, changed the numbers by {off:.2f} of 255 on average; found by the method: {np.interp(-once.tell(), -np.array(sizes), Q):.0f}', flush=True)
