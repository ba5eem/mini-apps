"""The camera half of tools/dense-sim.js: takes a perfect picture of a code and gives back a pretend phone photo.

It is the photo() of tools/color-sim.py with its fixed numbers turned into settings, so that the dense code and
the colour code can be put through exactly the same thing. With the "medium" settings in dense-sim.js it is that
function unchanged. It is run by dense-sim.js, which sends one JSON request a line and gets one JSON line back.

    {"png": path, "out": path, "seed": 1, "ppc": 3, "blur": 1, ...}   -> writes raw RGB bytes to out, replies {"w":..,"h":..}
    {"baseline": true, "seed": 1, "ppc": 3, ...}                      -> replies {"ok": true/false}: did today's full
                                                                       colour code (three QR codes) read in such a photo
"""
import io, json, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
# A camera looking at a screen: each of its colours picks up a little of its neighbours. (As in color-sim.py.)
SCREEN = np.array([[.80, .14, .03], [.12, .78, .12], [.03, .14, .80]])

def warp(to, size):
    rows = []
    for (x, y), (u, v) in zip(to, [(0, 0), (size, 0), (size, size), (0, size)]):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
    return np.linalg.solve(np.array(rows, float), np.array([0, 0, size, 0, size, size, 0, size], float))

def to_light(v): return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
def to_pixel(v): return np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)

def bow(v, k):
    """What a lens does to straight lines: each place is seen from 1 + k r^2 times as far from the middle, r being 1 at the middle of an edge."""
    h, w = v.shape[:2]; y, x = np.mgrid[0:h, 0:w]; x = (x - w / 2) / (w / 2); y = (y - h / 2) / (h / 2); f = 1 + k * (x * x + y * y)
    x = np.clip((x * f + 1) * w / 2, 0, w - 1.001); y = np.clip((y * f + 1) * h / 2, 0, h - 1.001)
    i = x.astype(int); j = y.astype(int); a = (x - i)[..., None]; b = (y - j)[..., None]
    return (v[j, i] * (1 - a) + v[j, i + 1] * a) * (1 - b) + (v[j + 1, i] * (1 - a) + v[j + 1, i + 1] * a) * b

def soften(v, sigma):
    r = int(sigma * 4) + 1; k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * sigma * sigma)); k /= k.sum()
    for axis in (0, 1):
        pad = [(0, 0)] * 3; pad[axis] = (r, r); p = np.pad(v, pad, mode='edge')
        v = sum(k[i] * (p[i:i + v.shape[0]] if axis == 0 else p[:, i:i + v.shape[1]]) for i in range(2 * r + 1))
    return v

shown = {}
def photo(light, width, s, rng):
    """light: the perfect picture, 0 to 1, with its white margin. width: how many photo pixels it is across."""
    key = (s.get('which', 'colour'), s.get('mix', 1))
    if key not in shown:                       # the same picture is photographed many times: work out how it looks once
        mix = np.eye(3) + s.get('mix', 1) * (SCREEN - np.eye(3))
        shown.clear(); shown[key] = (light, Image.fromarray(((.04 + .90 * np.clip(light @ mix.T, 0, 1)) * 255).astype(np.uint8)))
    flat = shown[key][1].resize((width, width), Image.LANCZOS)
    room = int(width * 1.5); edge = (room - width) / 2; tilt = s.get('tilt', .04); nudge = lambda: rng.uniform(-tilt, tilt) * width
    corners = [(edge + nudge(), edge + nudge()), (edge + width + nudge(), edge + nudge()), (edge + width + nudge(), edge + width + nudge()), (edge + nudge(), edge + width + nudge())]
    how = warp(corners, width); desk = (200, 200, 196)
    out = Image.new('RGB', (room, room), desk)
    out.paste(flat.transform((room, room), Image.PERSPECTIVE, how, Image.BICUBIC), (0, 0), Image.new('L', (width, width), 255).transform((room, room), Image.PERSPECTIVE, how, Image.BICUBIC))
    turn = s.get('turn', 8)
    out = out.rotate(rng.uniform(-turn, turn), Image.BICUBIC, fillcolor=desk)
    if s.get('light'):                         # as in a real camera: everything the lens and the glass do happens to light, not to pixel values
        v = to_light(np.asarray(out).astype(float) / 255)
        if s.get('bow'): v = bow(v, s['bow'])
        v = soften(v, s.get('blur', 1))
        haze = s.get('haze', 0)                # light from the room on the screen's glass, strongest on one side: it turns black grey
        v = to_pixel(np.clip(v * (1 - haze) + haze * np.linspace(1, .5, room)[None, :, None], 0, 1))
    else:
        if s.get('bow'): out = Image.fromarray(bow(np.asarray(out).astype(float), s['bow']).round().astype(np.uint8))
        v = np.asarray(out.filter(ImageFilter.GaussianBlur(s.get('blur', 1)))).astype(float) / 255
    dim = s.get('dim', [.7, .9])
    v = v * np.linspace(1, rng.uniform(dim[0], dim[1]), room)[None, :, None]
    v = np.clip(v + np.random.default_rng(rng.randrange(1 << 30)).normal(0, s.get('noise', .025), v.shape), 0, 1)
    gamma = s.get('gamma', 0)                  # the camera's tone curve, somewhere between 1/(1+gamma) and 1+gamma
    if gamma: v = v ** ((1 + gamma) ** rng.uniform(-1, 1))
    if s.get('mosaic'):                        # a sensor sees one colour per pixel and guesses the other two from neighbours
        v = mosaic(v)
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
