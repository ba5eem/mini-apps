"""Tests colour codes against pretend phone photos, and writes what it finds to tools/site/color-tests.json
for the website's colour page. It is research, not part of `npm test`.

    pip install zxing-cpp pillow numpy
    python3 tools/color-sim.py

Each pretend photo tilts and turns the code, blurs it by one pixel, dims one side, adds grain and saves it as
a JPEG. A code passes at a size when at least 9 photos in 10 read back to exactly the text that went in.
The reading is done by ZXing, an ordinary QR reader that knows nothing about colour: it is handed the red,
green and blue of the photo as three grey pictures, which is also what the iPhone reader does.
"""
import io, json, os, random, subprocess, sys
import numpy as np, zxingcpp
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
PHOTOS = 20
# The codes to test, made by the same tools the website uses.
CODES = json.loads(subprocess.run(['node', '-e', r"""
const { pack, size, LIMIT, COLOR_LIMIT } = require('./pack'), color = require('./color'), QR = require('qrcode'), fs = require('fs');
const bw = text => { const m = QR.create(text, { errorCorrectionLevel: 'L' }).modules; return { n: m.size, codes: [Array.from(m.data)], texts: [text], bytes: size(text) }; };
const col = text => { const c = color.layers(text); return { n: c.n, codes: c.codes.map(d => Array.from(d)), texts: c.texts, bytes: size(text) }; };
// Made-up text that fills a code to the last character. Always the same, so the test can be run again.
let seed = 7; const ABC = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ$*+-';
const fill = bytes => 'miniapp:' + Array.from({ length: bytes / 2 * 3 }, () => ABC[(seed = seed * 1103515245 + 12345 >>> 0) % 40]).join('');
// The app in the middle of the library by size.
const all = JSON.parse(fs.readFileSync('../apps/catalog.json', 'utf8')).map(a => pack(fs.readFileSync('../apps/' + a.file, 'utf8'))).sort((a, b) => a.length - b.length);
const middle = all[all.length >> 1], a = col(fill(COLOR_LIMIT)), b = col(fill(COLOR_LIMIT));
console.log(JSON.stringify({ app_bw: bw(middle), app_color: col(middle), full_bw: bw(fill(LIMIT)), full_color: col(fill(COLOR_LIMIT)),
  full_six: { n: a.n, codes: [...a.codes, ...b.codes], texts: [...a.texts, ...b.texts], bytes: COLOR_LIMIT * 2 } }));
"""], cwd=HERE, capture_output=True, text=True, check=True).stdout)

def read(grey):
    return [found.text for found in zxingcpp.read_barcodes(Image.fromarray(grey), formats=zxingcpp.BarcodeFormat.QRCode)]

def inked(code, px=8, margin=4):
    """How much cyan, magenta and yellow ink each pixel has, from 0 to 1, as red-, green- and blue-taking layers."""
    n = code['n']; layers = [np.array(c, dtype=float).reshape(n, n) for c in code['codes']]
    if len(layers) == 1: ink = np.stack([layers[0]] * 3, -1)                      # black is all three inks
    elif len(layers) == 3: ink = np.stack([layers[1], layers[0], layers[2]], -1)  # magenta first, then cyan, then yellow
    else: ink = np.stack([(2 * layers[1] + layers[4]) / 3, (2 * layers[0] + layers[3]) / 3, (2 * layers[2] + layers[5]) / 3], -1)  # two codes share an ink at four strengths
    return np.kron(np.pad(ink, ((margin, margin), (margin, margin), (0, 0))), np.ones((px, px, 1)))

# A camera looking at a screen: each of its colours picks up a little of its neighbours.
SCREEN = np.array([[.80, .14, .03], [.12, .78, .12], [.03, .14, .80]])
# Printed inks are not pure. This is roughly how much red, green and blue each one lets through.
INKS = np.array([[.10, .60, .85], [.88, .15, .45], [.95, .90, .10]])
# Knowing the inks, the mixing can be undone: the logarithm of the light is a sum of the three inks.
UNMIX = np.linalg.inv(np.log(INKS.T)) * np.log(.1)

def seen(ink, on):
    if on == 'screen': return .04 + .90 * np.clip((1 - ink) @ SCREEN.T, 0, 1)
    light = np.full_like(ink, .92)
    for i in range(3): light = light * INKS[i][None, None, :] ** ink[:, :, i:i + 1]
    return light

def warp(to, size):
    rows = []
    for (x, y), (u, v) in zip(to, [(0, 0), (size, 0), (size, size), (0, size)]):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
    return np.linalg.solve(np.array(rows, float), np.array([0, 0, size, 0, size, size, 0, size], float))

def photo(code, width, on, sharp_colour, rng):
    """A pretend photo with the code `width` pixels across. Video keeps colour at half the sharpness of a still."""
    flat = Image.fromarray((seen(inked(code), on) * 255).astype(np.uint8)).resize((width, width), Image.LANCZOS)
    room = int(width * 1.5); edge = (room - width) / 2; nudge = lambda: rng.uniform(-.04, .04) * width
    corners = [(edge + nudge(), edge + nudge()), (edge + width + nudge(), edge + nudge()), (edge + width + nudge(), edge + width + nudge()), (edge + nudge(), edge + width + nudge())]
    how = warp(corners, width); desk = (200, 200, 196)
    out = Image.new('RGB', (room, room), desk)
    out.paste(flat.transform((room, room), Image.PERSPECTIVE, how, Image.BICUBIC), (0, 0), Image.new('L', (width, width), 255).transform((room, room), Image.PERSPECTIVE, how, Image.BICUBIC))
    out = out.rotate(rng.uniform(-8, 8), Image.BICUBIC, fillcolor=desk).filter(ImageFilter.GaussianBlur(1))
    light = np.asarray(out).astype(float) / 255 * np.linspace(1, rng.uniform(.7, .9), room)[None, :, None]
    light = np.clip(light + np.random.default_rng(rng.randrange(1 << 30)).normal(0, .025, light.shape), 0, 1)
    file = io.BytesIO()
    Image.fromarray((light * 255).astype(np.uint8)).save(file, 'JPEG', quality=95 if sharp_colour else 85, subsampling=0 if sharp_colour else 2)
    return np.asarray(Image.open(file).convert('RGB'))

def reads(code, picture, unmix=False):
    if unmix:
        picture = (np.clip(np.exp(np.log(np.clip(picture / 255, 1 / 255, 1)) @ UNMIX.T), 0, 1) * 255).astype(np.uint8)
    if len(code['codes']) == 1:
        return code['texts'][0] in read((picture @ [.299, .587, .114]).astype(np.uint8))
    texts = []
    for light in range(3):
        if len(code['codes']) == 3: texts += read(np.ascontiguousarray(picture[:, :, light]))
        else:
            # Four strengths of ink: the stronger code is "more than half", the weaker is "an odd step".
            v = picture[:, :, light].astype(float); low, high = np.percentile(v, 2), np.percentile(v, 98)
            step = np.round(np.clip((v - low) / (high - low), 0, 1) * 3).astype(int)
            texts += read(((step >= 2) * 255).astype(np.uint8)) + read(((step % 2 == 1) * 255).astype(np.uint8))
    return all(t in texts for t in code['texts'])

def smallest(name, widths, on='screen', sharp_colour=True, unmix=False, photos=PHOTOS):
    """The smallest width, in pixels of photo, at which at least 9 in 10 photos read. None if no width did."""
    code, rng = CODES[name], random.Random(name + on)
    for width in widths:
        passed = sum(reads(code, photo(code, width, on, sharp_colour, rng), unmix) for _ in range(photos))
        print(f'  {name} {on} {"still" if sharp_colour else "video"}{" unmixed" if unmix else ""} {width}px: {passed}/{photos}', flush=True)
        if passed >= photos * .9: return width
    return None

app, full = range(200, 521, 40), range(400, 1001, 50)
six = CODES['full_six']; perfect = ((1 - inked(six)) * 255).astype(np.uint8)
results = {
    'photos': PHOTOS,
    'app': {
        'bytes': CODES['app_bw']['bytes'], 'bw_squares': CODES['app_bw']['n'], 'color_squares': CODES['app_color']['n'],
        'bw': smallest('app_bw', app), 'color': smallest('app_color', app), 'color_video': smallest('app_color', app, sharp_colour=False),
        'print': smallest('app_color', app, on='print'), 'print_unmixed': smallest('app_color', app, on='print', unmix=True),
    },
    'full': {
        'bw_bytes': CODES['full_bw']['bytes'], 'color_bytes': CODES['full_color']['bytes'], 'squares': CODES['full_color']['n'],
        'bw': smallest('full_bw', full, photos=10), 'color': smallest('full_color', full, photos=10),
        'color_video': smallest('full_color', full, sharp_colour=False, photos=10), 'print_unmixed': smallest('full_color', full, on='print', unmix=True, photos=10),
    },
    'six': {
        'bytes': six['bytes'], 'perfect': reads(six, perfect),
        'blurred': reads(six, np.asarray(Image.fromarray(perfect).filter(ImageFilter.GaussianBlur(2)))),   # a quarter of a square
        'camera_colours': reads(six, (seen(inked(six), 'screen') * 255).astype(np.uint8)),
    },
}
json.dump(results, open(os.path.join(HERE, 'site', 'color-tests.json'), 'w'), indent=2)
print(json.dumps(results, indent=2))
