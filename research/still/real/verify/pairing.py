#!/usr/bin/env python3
"""Do neighbouring pixels come in pairs in a photo?  A sign that the phone filled in missing colours wrongly.

    python3 -I pairing.py photo.jpg [...]

The mean step between the two pixels of a pair, over the mean step from one pair to the next, in brightness: across the
picture and down it.  1.00 means no pairs, and a pretend photo from ../../../chart/pretend.py should give that.  Under
1 means patterns two camera pixels wide that were not in the shown picture.
"""
import os, sys
import numpy as np
from PIL import Image
for f in sys.argv[1:]:
    im = Image.open(f); im.draft('YCbCr', im.size); y = np.asarray(im.convert('YCbCr'))[:, :, 0].astype(float)
    dx, dy = abs(np.diff(y, axis=1)), abs(np.diff(y, axis=0))
    print(f'{os.path.basename(f):<44} across {dx[:, 0::2].mean() / dx[:, 1::2].mean():.2f}  down {dy[0::2].mean() / dy[1::2].mean():.2f}')
