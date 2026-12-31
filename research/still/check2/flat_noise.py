"""How grainy is flat, bright light in a finished photo?  The spread left in 32 x 32 patches once the slow changes are taken away,
in the file's own numbers (0 to 255).  For real photos and pretend ones alike.

    python3 -I flat_noise.py photo.heic [more]
"""
import os, re, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import pillow_heif
pillow_heif.register_heif_opener()
for p in sys.argv[1:]:
    m = re.search(rb'(iPhone [ -~]{1,14})\0', open(p, 'rb').read())
    a = np.asarray(Image.open(p).convert('RGB')).astype(np.float32)
    n, H, W = 32, a.shape[0] // 32, a.shape[1] // 32
    patches = lambda x: x[:H * n, :W * n].reshape(H, n, W, n, 3)
    sd, level = patches(a - ndi.uniform_filter(a, (5, 5, 1))).std((1, 3)), patches(a).mean((1, 3))
    bright = (level[..., 1] > 100) & (level[..., 1] < 235)
    print(f"{m[1].decode() if m else 'pretend.py':<18} flattest 1 in 100 bright patches: red {np.percentile(sd[bright][:, 0], 1):.2f}, "
          f"green {np.percentile(sd[bright][:, 1], 1):.2f}, blue {np.percentile(sd[bright][:, 2], 1):.2f}")
