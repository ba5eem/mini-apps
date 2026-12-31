"""The camera half of tools/dense-sim.js: takes a perfect picture of a code and gives back a pretend phone photo.

It began as the photo() of tools/color-sim.py with its fixed numbers turned into settings, so that the dense code
and the colour code can be put through exactly the same thing. It differs from that one in one way that matters:
everything a lens and a sensor do (the screen's colours mixing, the picture being made smaller, tilted and
blurred, one side being dimmer) is done to light, and the picture is only turned back into numbers at the end,
as a real camera does. color-sim.py does all of that to the numbers themselves. The first dense codes were tuned
against a camera like that, read well in it, and then read badly on a real phone: blurring numbers is kinder to
dark colours than blurring light is. It is run by dense-sim.js, which sends one JSON request a line and gets one
JSON line back.

    {"png": path, "out": path, "seed": 1, "ppc": 3, "blur": 1, ...}   -> writes raw RGB bytes to out, replies {"w":..,"h":..}
    {"baseline": true, "seed": 1, "ppc": 3, ...}                      -> replies {"ok": true/false}: did today's full
                                                                       colour code (three QR codes) read in such a photo
"""
import io, json, os, random, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
# A camera looking at a screen: each of its colours picks up a little of its neighbours. (As in color-sim.py.)
SCREEN = np.array([[.80, .14, .03], [.12, .78, .12], [.03, .14, .80]])

def warp(to, size):
    rows = []
    for (x, y), (u, v) in zip(to, [(0, 0), (size, 0), (size, size), (0, size)]):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
    return np.linalg.solve(np.array(rows, float), np.array([0, 0, size, 0, size, size, 0, size], float))

# Numbers to light and back: the sRGB curve, which screens and cameras both use.
def to_light(v): return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
def to_numbers(l): l = np.clip(l, 0, 1); return np.where(l <= .0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - .055)

def blurred(a, sigma):
    """A Gaussian blur of a float picture, along rows and then columns."""
    if sigma <= 0: return a
    r = max(1, int(3 * sigma + .5)); k = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    for axis in (0, 1):
        p = np.pad(a, [(r, r) if i == axis else (0, 0) for i in range(a.ndim)], mode='edge'); n = a.shape[axis]
        a = sum(k[i] * np.take(p, range(i, i + n), axis=axis) for i in range(2 * r + 1))
    return a

shown = {}
def photo(light, width, s, rng):
    """light: the perfect picture as numbers, 0 to 1, with its white margin. width: how many photo pixels it is across."""
    key = (s.get('which', 'colour'), s.get('mix', 1))
    if key not in shown:                       # the same picture is photographed many times: work out how it looks once
        mix = np.eye(3) + s.get('mix', 1) * (SCREEN - np.eye(3))
        # A screen's black is not quite black and its white not quite full: numbers 0.04 and 0.94, as light.
        black, white = to_light(np.array([.04, .94]))
        shown.clear(); shown[key] = (light, (black + (white - black) * np.clip(to_light(light) @ mix.T, 0, 1)).astype(np.float32))
    # From here to the mosaic everything is light, held as floats, one colour at a time.
    channels = [Image.fromarray(shown[key][1][:, :, c], 'F').resize((width, width), Image.LANCZOS) for c in range(3)]
    room = int(width * 1.5); edge = (room - width) / 2; tilt = s.get('tilt', .04); nudge = lambda: rng.uniform(-tilt, tilt) * width
    corners = [(edge + nudge(), edge + nudge()), (edge + width + nudge(), edge + nudge()), (edge + width + nudge(), edge + width + nudge()), (edge + nudge(), edge + width + nudge())]
    how = warp(corners, width); desk = to_light(np.array([200, 200, 196]) / 255)
    turn = rng.uniform(-s.get('turn', 8), s.get('turn', 8))
    inside = Image.new('L', (width, width), 255).transform((room, room), Image.PERSPECTIVE, how, Image.BICUBIC)
    layers = []
    for c in range(3):
        out = Image.new('F', (room, room), float(desk[c]))
        out.paste(channels[c].transform((room, room), Image.PERSPECTIVE, how, Image.BICUBIC), (0, 0), inside)
        layers.append(np.asarray(out.rotate(turn, Image.BICUBIC, fillcolor=float(desk[c]))))
    v = blurred(np.clip(np.stack(layers, -1).astype(float), 0, 1), s.get('blur', 1))
    dim = s.get('dim', [.7, .9])               # how much darker one side looks, as numbers: so that much to the power 2.2 as light
    v = v * np.linspace(1, rng.uniform(dim[0], dim[1]), room)[None, :, None] ** 2.2
    if s.get('mosaic'):                        # a sensor sees one colour per pixel and guesses the other two from neighbours
        v = mosaic(v)
    # Now the camera turns light into numbers. Grain is added as it looks in the picture.
    v = np.clip(to_numbers(v) + np.random.default_rng(rng.randrange(1 << 30)).normal(0, s.get('noise', .025), v.shape), 0, 1)
    gamma = s.get('gamma', 0)                  # the camera's tone curve, somewhere between 1/(1+gamma) and 1+gamma
    if gamma: v = v ** ((1 + gamma) ** rng.uniform(-1, 1))
    file = io.BytesIO()
    Image.fromarray((v * 255).astype(np.uint8)).save(file, 'JPEG', quality=s.get('quality', 95), subsampling=s.get('subsampling', 0))
    return np.asarray(Image.open(file).convert('RGB'))

def mosaic(v):
    """Keeps one colour per pixel in the usual RGGB pattern and fills in the rest by averaging the nearest that have it."""
    h, w, _ = v.shape; out = np.zeros_like(v)
    have = np.zeros((h, w, 3)); have[0::2, 0::2, 0] = 1; have[0::2, 1::2, 1] = 1; have[1::2, 0::2, 1] = 1; have[1::2, 1::2, 2] = 1
    def box(a):
        p = np.pad(a, 1, mode='reflect'); k = [.25, .5, .25]
        return sum(k[i] * k[j] * p[i:i + h, j:j + w] for i in range(3) for j in range(3))
    for c in range(3):
        out[:, :, c] = box(v[:, :, c] * have[:, :, c]) / box(have[:, :, c])
    return out

pictures = {}
def picture(path, which):
    if (path, which) not in pictures:   # the file is written over with each new code; `which` says when
        pictures.clear(); pictures[(path, which)] = np.asarray(Image.open(path).convert('RGB')).astype(float) / 255
    return pictures[(path, which)]

colour = None
def baseline(s, rng):
    """Today's colour code, full (three version-40 QR codes), photographed the same way and read by ZXing as in color-sim.py."""
    global colour
    import zxingcpp
    if colour is None:
        made = json.loads(subprocess.run(['node', '-e', r"""
const { COLOR_LIMIT, size } = require('./pack'), color = require('./color');
let seed = 7; const ABC = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ$*+-';
const text = 'miniapp:' + Array.from({ length: COLOR_LIMIT / 2 * 3 }, () => ABC[(seed = seed * 1103515245 + 12345 >>> 0) % 40]).join('');
const c = color.layers(text); console.log(JSON.stringify({ n: c.n, codes: c.codes.map(d => Array.from(d)), texts: c.texts, bytes: size(text) }));
"""], cwd=HERE, capture_output=True, text=True, check=True).stdout)
        n = made['n']; layers = [np.array(c, dtype=float).reshape(n, n) for c in made['codes']]
        ink = np.stack([layers[1], layers[0], layers[2]], -1)
        colour = (1 - np.kron(np.pad(ink, ((4, 4), (4, 4), (0, 0))), np.ones((8, 8, 1))), made['texts'], n + 8)
    light, texts, cells = colour
    shot = photo(light, round(s['ppc'] * cells), s, rng)
    found = []
    for c in range(3):
        found += [f.text for f in zxingcpp.read_barcodes(Image.fromarray(np.ascontiguousarray(shot[:, :, c])), formats=zxingcpp.BarcodeFormat.QRCode)]
    return all(t in found for t in texts)

for line in sys.stdin:
    s = json.loads(line); rng = random.Random(s['seed'])
    if s.get('baseline'):
        print(json.dumps({'ok': bool(baseline(s, rng))}), flush=True); continue
    light = picture(s['png'], s.get('which'))
    shot = photo(light, round(s['ppc'] * light.shape[0] / s['scale']), s, rng)
    open(s['out'], 'wb').write(np.ascontiguousarray(shot).tobytes())
    print(json.dumps({'w': shot.shape[1], 'h': shot.shape[0]}), flush=True)
