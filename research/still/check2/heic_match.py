"""What `--quality` in ../../chart/pretend.py saves as coarsely as a real iPhone does?  MEASURED on real HEIC photos.

    python3 -I heic_match.py THIS_FOLDER photo.heic [more]

Takes the three busiest tiles (512 x 512) of each photo, saves the same decoded tile again with the encoder pretend.py uses,
at several qualities, and finds the quality whose file is as big as the phone's own.  A tile that has been saved once is a
little easier to save again, so the answer is a little too high.
"""
import io, sys
sys.path.insert(0, sys.argv[1])
import numpy as np
from PIL import Image
import pillow_heif
from heic_step import look
pillow_heif.register_heif_opener()
Q = (76, 70, 64, 58, 52, 46, 40)
for p in sys.argv[2:]:
    each, size, model = look(p, sizes_only=True)
    if len(each) != -(-size[0] // 512) * -(-size[1] // 512):
        print(f'{model:<18} other tiles than 512 x 512, left out')
        continue
    a = np.asarray(Image.open(p).convert('RGB'))
    if a.shape[1] != size[0]:                      # shown upright, saved lying down: a quarter turn, one way or the other
        way = [np.rot90(a, k) for k in (1, 3)]
        # the tiles that cost most should be the ones with most in them
        detail = lambda im: [np.abs(np.diff(im[y * 512:y * 512 + 512, x * 512:x * 512 + 512, 1].astype(int), axis=0)).mean() if im[y * 512:y * 512 + 512, x * 512:x * 512 + 512].size else 0
                             for y in range(-(-size[1] // 512)) for x in range(-(-size[0] // 512))]
        a = max(way, key=lambda im: np.corrcoef(detail(im), each)[0, 1])
    across, same = -(-size[0] // 512), []
    for t in np.argsort(each)[::-1]:
        y, x = divmod(int(t), across)
        if (y + 1) * 512 > size[1] or (x + 1) * 512 > size[0]:
            continue
        tile, got = Image.fromarray(np.ascontiguousarray(a[y * 512:y * 512 + 512, x * 512:x * 512 + 512])), []
        for q in Q:
            f = io.BytesIO()
            tile.save(f, format='HEIF', quality=q)
            got.append(f.tell())
        same.append(float(np.interp(-each[t], -np.array(got), Q)))
        if len(same) == 3:
            break
    print(f'{model:<18} busiest tiles as big as at quality {", ".join(f"{q:.0f}" for q in same)}', flush=True)
