"""What a phone's picture pipeline does to colour, done to a pretend photo: the picture is kept as brightness and two
colour differences (of the numbers, not of light), and the colour differences are kept at lower sharpness.

  python3 chroma.py in.rgb out.rgb mode [width height]
  mode: 420 (colour at half size, averaged down, smoothed up), 420n (the same, blocks left as blocks),
        q (a quarter size), b<sigma> (colour blurred by a Gaussian of that many pixels), 709 before any of them: BT.709 weights
"""
import sys, numpy as np
from PIL import Image
src, out, mode = sys.argv[1], sys.argv[2], sys.argv[3]
w, h = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (3024, 4032)
rgb = np.frombuffer(open(src, 'rb').read(), np.uint8).reshape(h, w, 3).astype(np.float32)
kr, kb = (.2126, .0722) if mode.startswith('709') else (.299, .114)
mode = mode.replace('709', '')
kg = 1 - kr - kb
y = kr * rgb[..., 0] + kg * rgb[..., 1] + kb * rgb[..., 2]
cb, cr = (rgb[..., 2] - y) / (2 * (1 - kb)), (rgb[..., 0] - y) / (2 * (1 - kr))
def blur(c, sigma):
    r = max(1, int(3 * sigma + .5)); k = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    for axis in (0, 1):
        p = np.pad(c, [(r, r) if a == axis else (0, 0) for a in (0, 1)], mode='edge'); c = np.zeros_like(c)
        for i, wgt in enumerate(k):
            c += wgt * (p[i:i + c.shape[0]] if axis == 0 else p[:, i:i + c.shape[1]])
    return c
def soft(c):
    if mode in ('420', 'q', '420n'):
        f = 4 if mode == 'q' else 2
        small = Image.fromarray(c).resize((w // f, h // f), Image.BOX)
        return np.asarray(small.resize((w, h), Image.NEAREST if mode == '420n' else Image.BILINEAR), np.float32)
    if mode.startswith('b'): return blur(c, float(mode[1:]))
    return c
cb, cr = soft(cb), soft(cr)
r = y + 2 * (1 - kr) * cr; b = y + 2 * (1 - kb) * cb; g = (y - kr * r - kb * b) / kg
open(out, 'wb').write(np.clip(np.stack([r, g, b], -1) + .5, 0, 255).astype(np.uint8).tobytes())
