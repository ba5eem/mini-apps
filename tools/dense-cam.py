"""A pretend phone photo of a code on a screen, built from what physically happens, not from a blur and some noise.

  python3 tools/dense-cam.py '{"png": "code.png", "out": "photo.rgb", ...}'   -> prints {"w":..,"h":..,"cell":..}

A slower and closer look than dense-sim-photo.py, kept for looking into a miss on a real phone. It is what showed
that a reader has to work in light, as the /color/ page tells. Nothing on the site uses it. `node tools/dense-cam.js` photographs dense codes with it and reads them.

The screen: the picture is drawn `px` CSS pixels to one of its own pixels, on a display with `dpr` panel pixels to a
CSS pixel (2 is a Retina panel at its natural size; 1.74 is a MacBook Air at its default "looks like" size, where
macOS draws at 2 and shrinks the result). Each panel pixel is three stripes, red, green and blue, that give off
light in proportion to the sRGB curve. Light reflected off the glass is added on top (`glare`, as a share of white;
`shade`, how much of it the phone's own shadow takes away in the middle).

The camera: `zoom` sensor pixels to a panel pixel, a lens that blurs (`blur`, in sensor pixels; `blur_to` for a
phone held at a slant, sharp along one edge and soft along the other, or with `blur_v` sharp in the middle and
soft at both sides), a sensor with one colour filter over each pixel (so colour is rebuilt from neighbours, which
is where moire comes from), noise, an exposure (`expose`: 1 puts white at the top of the range, more clips it),
colours made stronger as a phone makes them (`vivid`), a hand that moves (`motion`, in sensor pixels), the sRGB
curve with some extra contrast (`contrast`), sharpening (`sharpen`), and a JPEG with colour kept at half size.

The picture that comes out is square, raw red, green and blue bytes, with the code turned and tilted a little
(`turn` in degrees, `tilt` as a share of its side) and `desk` showing round the screen.
"""
import io, json, sys, random
import numpy as np
from PIL import Image

def eotf(v): return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
def oetf(l): l = np.clip(l, 0, 1); return np.where(l <= .0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - .055)

def blur1(a, kernel, axis):
    r = len(kernel) // 2; pad = [(0, 0)] * a.ndim; pad[axis] = (r, r); p = np.pad(a, pad, mode='edge'); out = np.zeros_like(a)
    for i, k in enumerate(kernel):
        sl = [slice(None)] * a.ndim; sl[axis] = slice(i, i + a.shape[axis]); out += k * p[tuple(sl)]
    return out
def gauss(sigma):
    r = max(1, int(np.ceil(sigma * 3))); x = np.arange(-r, r + 1); k = np.exp(-x * x / (2 * sigma * sigma)); return k / k.sum()
def box(width):
    r = int(np.ceil(width / 2)); x = np.arange(-r, r + 1); k = np.clip(width / 2 + .5 - np.abs(x), 0, 1); return k / k.sum()
def blur(a, sigma=0, width=0):
    for axis in (0, 1):
        if sigma > 0: a = blur1(a, gauss(sigma), axis)
        if width > 1: a = blur1(a, box(width), axis)
    return a
def resize(a, factor):
    """Shrink by `factor` (< 1) the way a GPU does when it has to: each new pixel is a weighted mean of the old ones it covers."""
    def one(a, axis):
        n = a.shape[axis]; m = int(round(n * factor)); c = (np.arange(m) + .5) / factor - .5; w = 1 / factor
        lo = np.floor(c - w).astype(int); out = np.zeros(a.shape[:axis] + (m,) + a.shape[axis + 1:], a.dtype); tot = np.zeros(m)
        for d in range(int(np.ceil(2 * w)) + 2):
            i = lo + d; k = np.clip(1 - np.abs(i - c) / w, 0, None); tot += k
            shape = [1] * a.ndim; shape[axis] = m; out += np.take(a, np.clip(i, 0, n - 1), axis=axis) * k.reshape(shape)
        shape = [1] * a.ndim; shape[axis] = m; return out / tot.reshape(shape)
    return one(one(a, 0), 1)
def at(a, x, y):
    """a[y, x] between pixels."""
    h, w = a.shape[:2]; x = np.clip(x, 0, w - 1.001); y = np.clip(y, 0, h - 1.001); xi = x.astype(int); yi = y.astype(int); fx = x - xi; fy = y - yi
    if a.ndim == 3: fx = fx[..., None]; fy = fy[..., None]
    return (a[yi, xi] * (1 - fx) + a[yi, xi + 1] * fx) * (1 - fy) + (a[yi + 1, xi] * (1 - fx) + a[yi + 1, xi + 1] * fx) * fy
def conv(a, k):
    r = k.shape[0] // 2; p = np.pad(a, r, mode='reflect'); out = np.zeros_like(a)
    for i in range(k.shape[0]):
        for j in range(k.shape[1]):
            if k[i, j]: out += k[i, j] * p[i:i + a.shape[0], j:j + a.shape[1]]
    return out

# What each of the camera's colours picks up of the screen's three. (As in color-sim.py.)
MIX = np.array([[.80, .14, .03], [.12, .78, .12], [.03, .14, .80]])

def photo(s):
    rng = random.Random(s.get('seed', 1)); nrng = np.random.default_rng(s.get('seed', 1))
    px, dpr, zoom = s.get('px', 3), s.get('dpr', 2), s.get('zoom', 1.8)
    code = np.asarray(Image.open(s['png']).convert('RGB'), np.float32) / 255       # one pixel to a cell, with its white margin
    page = s.get('page', 30)                                                     # white page round it, in CSS pixels
    css = np.ones((code.shape[0] * px + 2 * page, code.shape[1] * px + 2 * page, 3), np.float32)
    css[page:page + code.shape[0] * px, page:page + code.shape[1] * px] = np.repeat(np.repeat(code, px, 0), px, 1)
    back = np.repeat(np.repeat(css, 2, 0), 2, 1)                                 # macOS draws at two pixels to a CSS pixel...
    panel = back if abs(dpr - 2) < 1e-6 else np.clip(resize(back, dpr / 2), 0, 1)   # ...and shrinks that to the panel if it has to
    light = eotf(panel) * (1 - s.get('black', .001)) + s.get('black', .001)
    ph, pw = light.shape[:2]
    # Three stripes to a panel pixel, and a dark gap under each.
    S = 3; sup = np.zeros((ph * S, pw * S, 3), np.float32)
    if s.get('stripes', True):
        rows = np.zeros(S); rows[:2] = S / 2
        for c in range(3):
            sup[:, c::S, c] = np.repeat(light[:, :, c], S, 0) * S * np.tile(rows, ph)[:, None]
    else:
        sup[:] = np.repeat(np.repeat(light, S, 0), S, 1)
    # Light off the glass: the room, less in the middle where the phone is in the way.
    glare, shade = s.get('glare', 0), s.get('shade', 0)
    if glare:
        yy, xx = np.mgrid[0:ph * S, 0:pw * S].astype(np.float32); cx, cy = pw * S * s.get('shade_x', .5), ph * S * s.get('shade_y', .5)
        w, h, soft = pw * S * s.get('shade_w', .22), ph * S * s.get('shade_h', .45), pw * S * .02
        inside = 1 / (1 + np.exp((np.abs(xx - cx) - w) / soft)) / (1 + np.exp((np.abs(yy - cy) - h) / soft))
        sup += (glare * (1 - shade * inside) * (1 + s.get('glare_tilt', 0) * (xx / (pw * S) - .5)))[..., None]
    sup = sup @ MIX.T.astype(np.float32) if s.get('mix', True) else sup
    # The lens and the size of a sensor pixel, both in stripes.
    per = S / zoom
    if s.get('blur_to'):
        # A phone held at a slant: sharp along one edge of the screen and soft along the other. Four blurs, blended across.
        lo, hi = s.get('blur', .7), s['blur_to']; steps = [lo + (hi - lo) * i / 3 for i in range(4)]
        if s.get('blur_v'):               # or sharp in the middle and soft at both sides
            ramp = np.abs(np.linspace(-1, 1, pw * S, dtype=np.float32)) * 3
        else:
            ramp = np.linspace(0, 3, pw * S, dtype=np.float32)
        out = np.zeros_like(sup)
        for i, sg in enumerate(steps):
            wgt = np.clip(1 - np.abs(ramp - i), 0, 1)
            if wgt.max() > 0: out += blur(sup, sigma=sg * per, width=per) * wgt[None, :, None]
        sup = out
    else:
        sup = blur(sup, sigma=s.get('blur', .7) * per, width=per)
    # Where each sensor pixel looks: a little tilt and turn.
    side = int(max(ph, pw) * zoom); room = int(side * 1.25); edge = (room - side) / 2; tilt = s.get('tilt', .03) * side; n = lambda: rng.uniform(-tilt, tilt)
    to = [(edge + n(), edge + n()), (edge + pw * zoom + n(), edge + n()), (edge + pw * zoom + n(), edge + ph * zoom + n()), (edge + n(), edge + ph * zoom + n())]
    ang = np.deg2rad(rng.uniform(-s.get('turn', 4), s.get('turn', 4))); c0 = room / 2
    to = [(c0 + (x - c0) * np.cos(ang) - (y - c0) * np.sin(ang), c0 + (x - c0) * np.sin(ang) + (y - c0) * np.cos(ang)) for x, y in to]
    frm = [(0, 0), (pw * S, 0), (pw * S, ph * S), (0, ph * S)]; rowsA = []
    for (x, y), (u, v) in zip(to, frm): rowsA += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
    H = np.linalg.solve(np.array(rowsA, float), np.array([c for p in frm for c in p], float))
    yy, xx = np.mgrid[0:room, 0:room].astype(np.float64) + .5; d = H[6] * xx + H[7] * yy + 1
    u = (H[0] * xx + H[1] * yy + H[2]) / d - .5; v = (H[3] * xx + H[4] * yy + H[5]) / d - .5
    seen = at(sup, u, v); outside = (u < 0) | (v < 0) | (u > pw * S - 1) | (v > ph * S - 1); seen[outside] = s.get('desk', .25)
    seen = seen * s.get('expose', .85)
    # One colour to a sensor pixel (red, green / green, blue), noise, and colour rebuilt from the neighbours.
    if s.get('bayer', True):
        raw = np.zeros((room, room), np.float32); raw[0::2, 0::2] = seen[0::2, 0::2, 0]; raw[0::2, 1::2] = seen[0::2, 1::2, 1]; raw[1::2, 0::2] = seen[1::2, 0::2, 1]; raw[1::2, 1::2] = seen[1::2, 1::2, 2]
        raw = raw + nrng.normal(0, 1, raw.shape) * np.sqrt(s.get('shot', .0001) * np.clip(raw, 0, None) + s.get('read', .002) ** 2)
        raw = np.clip(raw, 0, 1).astype(np.float32)
        R = np.zeros_like(raw); G = np.zeros_like(raw); B = np.zeros_like(raw)
        R[0::2, 0::2] = raw[0::2, 0::2]; G[0::2, 1::2] = raw[0::2, 1::2]; G[1::2, 0::2] = raw[1::2, 0::2]; B[1::2, 1::2] = raw[1::2, 1::2]
        kRB = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], np.float32) / 4; kG = np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], np.float32) / 4
        lin = np.stack([conv(R, kRB), conv(G, kG), conv(B, kRB)], -1)
    else:
        lin = np.clip(seen + nrng.normal(0, 1, seen.shape) * np.sqrt(s.get('shot', .0001) * np.clip(seen, 0, None) + s.get('read', .002) ** 2), 0, 1)
    # A phone makes colours stronger than they were. What that pushes below nothing or above full is lost.
    vivid = s.get('vivid', 0)
    if vivid:
        grey = lin @ np.array([.2126, .7152, .0722], np.float32); lin = grey[..., None] + (1 + vivid) * (lin - grey[..., None])
        if s.get('wide', False):          # kept in a wider colour space (Display P3), where those colours still fit
            P3 = np.array([[.8225, .1774, 0], [.0332, .9669, 0], [.0171, .0724, .9108]], np.float32); lin = lin @ P3.T
    motion = s.get('motion', 0)
    if motion > 1: lin = blur1(lin, box(motion), 1)
    out = oetf(lin); k = s.get('contrast', .2); out = (1 - k) * out + k * (3 * out ** 2 - 2 * out ** 3)
    amount = s.get('sharpen', .5)
    if amount: luma = out @ np.array([.299, .587, .114], np.float32); out = out + (amount * (luma - blur(luma, sigma=1.0)))[..., None]
    img = Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)); buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=s.get('quality', 92), subsampling=s.get('subsampling', 2)); img = Image.open(buf).convert('RGB')
    open(s['out'], 'wb').write(img.tobytes())
    if s.get('look'): img.save(s['look'])
    return {'w': room, 'h': room, 'cell': px * dpr * zoom}

if __name__ == '__main__':
    print(json.dumps(photo(json.loads(sys.argv[1]))))
