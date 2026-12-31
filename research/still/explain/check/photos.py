#!/usr/bin/env python3
"""Pretend photos to try to mislead ../explain.py with.  SIMULATION ONLY.  The true fault of each is written here, before the tool is run on it.

    python3 photos.py FOLDER NAME        makes FOLDER/NAME.heic (or .jpg) and FOLDER/NAME.truth.json.  One to two minutes each
    python3 photos.py list               the names and the true faults

"close" is ../../nearer/close.py, "other" is ../../other-camera/camera.py.  The bytes are the page's own (from ../../show.html), but for other-bytes.
"""
import base64, io, json, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..', '..')
HAND = dict(nits=420, time=1 / 80, speed=5, m=6.1, mid=1.0, side=1.6, tiltx=-4.0, tilty=3.5, rotate=-3.0, shiftx=-3.0, shifty=2.5)

# name -> (which camera, screen, settings, what is really wrong)
PHOTOS = {
    'none': ('close', 'tablet', {}, 'nothing'),
    'soft-and-dark': ('close', 'exact', dict(mid=2.6, side=3.2, nits=70, time=1 / 200), 'two: soft everywhere, and too dark'),
    'smudge': ('close', 'tablet', dict(smudge=.35), 'greasy finger marks on the screen: in patches 35 to 70% of the light is spread over 15 cells'),
    'lamp': ('close', 'tablet', dict(lamp=1.5), 'a lamp mirrored in the screen: a round patch 90 cells wide, up and right of the middle, 1.5 times as bright as white'),
    'finger': ('close', 'tablet', dict(finger=50), 'a finger over the top right corner, 50 cells wide'),
    'chat': ('close', 'tablet', dict(chat=1600), 'nothing wrong with the shot; a chat app made it 1600 pixels wide and saved it as a JPEG again'),
    'low-quality': ('close', 'tablet', dict(jpeg=25), 'nothing wrong with the shot; saved again as a JPEG at quality 25, same size'),
    'four200': ('close', 'tablet', dict(rung='four200'), 'nothing; it is another code on the page, four200'),
    'other-bytes': ('close', 'tablet', dict(rung='other bytes'), 'nothing; a p100 code whose bytes are not the page\'s'),
    'quarter-soft-edges': ('other', 'tablet', dict(blur=1.2, blur_corner=5.0, quarter=1), 'soft at the edges (lens 1.2 in the middle, 5.0 at 45 degrees), photo turned a quarter'),
    'blown-and-shaken': ('other', 'tablet', dict(peak=3.2, shake=60.0), 'two: blown out in the middle, and shaken'),
    'half-dark': ('other', 'tablet', dict(nits=150, open=1 / 300, quarter=2), 'too dark: about 180 electrons for white (noise .075), photo turned a half'),
    'other-none': ('other', 'laptop', dict(shake=3.0, blur=1.1, blur_corner=2.6), 'nothing but a laptop at its usual setting, held well'),
    'ladder-m': ('other', 'tablet', dict(rung='m', shake=3.0), 'nothing; it is another code on the page, m of the ladder'),
    'not-a-code': ('none', '', {}, 'no code: a photo of a screen with six phone screenshots of tiny apps'),
}


def page_picture(rung):
    if rung == 'other bytes':
        sys.path.insert(0, os.path.join(STILL, 'nearer'))
        import cellcode
        return cellcode.make('p100', np.random.default_rng(2027).integers(0, 256, 100128, dtype=np.uint8).tobytes())
    s = open(os.path.join(STILL, 'show.html')).read()
    for c in json.JSONDecoder().raw_decode(s[s.index('const CODES = ') + 14:])[0]:
        if c['rung'] == rung:
            return np.asarray(Image.open(io.BytesIO(base64.b64decode(c['png'].split(',')[1]))).convert('RGB'))


def by_close(out, screen, more):
    sys.path.insert(0, os.path.join(STILL, 'nearer'))
    import close
    more = dict(more)
    rung, chat, jpeg, lamp, finger, smudge = [more.pop(k, d) for k, d in (('rung', 'p100'), ('chat', 0), ('jpeg', 0), ('lamp', 0), ('finger', 0), ('smudge', 0))]
    s, a = close.settings(screen, 'wide', [f'{k}={v}' for k, v in dict(HAND, **more).items()])
    s['sub'] = int(s['sub'])
    code = page_picture(rung)
    if len(code) == 750:                                                       # half as wide cells, one drawn pixel each
        s.update(sub=1, cell=s['cell'] / 2)
        a.update(m=a['m'] / 2, shiftx=a['shiftx'] * 2, shifty=a['shifty'] * 2)
    if smudge:
        sys.path.insert(0, os.path.join(STILL, 'rough'))
        import rough
        rough.MINE['smudge'] = smudge
        code = rough.page(code, screen)
    plain, H, W = close.camera, 3024, 4032

    def camera(*args):
        dn, cfa, lens, B = plain(*args)
        x = dn.astype(np.float32) - close.pretend.BLACK
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        if lamp:                                                               # light on top of the screen's: `lamp` times what white gives in the middle
            r = np.hypot(xx - (W / 2 + 75 * a['m']), yy - (H / 2 - 75 * a['m'])) / (45 * a['m'])
            white = np.array([np.percentile(x[cfa == p], 99.5) for p in range(3)])[cfa]
            x += lamp * white * np.clip(1.4 - r, 0, 1)
        if finger:                                                             # a dark, plain, soft-edged thing in front of the corner
            c = (W / 2 + 187 * a['m'], H / 2 - 187 * a['m'])
            r = np.hypot(xx - c[0], yy - c[1]) / (finger * a['m'])
            k = np.clip((1.05 - r) / .1, 0, 1)
            skin = np.array([.10, .06, .045], np.float32)[cfa] * np.percentile(x, 99)
            x = x * (1 - k) + skin * k
        return np.clip(np.round(x + close.pretend.BLACK), 0, close.pretend.WHITE).astype(np.uint16), cfa, lens, B
    if lamp or finger:
        close.camera = camera
    seed = int.from_bytes(os.urandom(4), 'big')
    first = out + '.first.heic' if chat or jpeg else out
    mid, corner = close.shoot(first, close.page(code, screen), s, a, np.random.default_rng(seed), seed + 1)
    if chat or jpeg:
        import pillow_heif
        pillow_heif.register_heif_opener()
        img = Image.open(first).convert('RGB')
        if chat:
            img = img.resize((chat, chat * 3 // 4), Image.LANCZOS)
        img.save(out, 'JPEG', quality=jpeg or 70, subsampling=2)
        os.remove(first)
    move, t = close.hand(a, s, np.random.default_rng(seed)), a['readout'] / 2 + a['time'] / 2 + (np.arange(9) - 4) / 9 * a['time']
    w, V = np.linalg.eigh(np.cov((np.stack(move(t), -1) * a['m']).T, bias=True))
    return dict({k: a[k] for k in ('m', 'mid', 'side', 'tiltx', 'tilty', 'rotate', 'shiftx', 'shifty', 'nits', 'time', 'speed', 'white')},
                noise=close.noise_of(a['nits'], a['time'], a['stop'], a['site']), smear_spread=float(np.sqrt(max(w[1], 0))), smear_way=float(np.degrees(np.arctan2(V[1, 1], V[0, 1])) % 180))


def by_other(out, screen, more):
    sys.path.insert(0, os.path.join(STILL, 'other-camera'))
    import camera
    more = dict(more)
    code = page_picture(more.pop('rung', 'p100'))
    rng = np.random.default_rng(int.from_bytes(os.urandom(4), 'big'))
    s = dict(camera.draw(rng, 'middle'), **more)
    s['screen'] = screen
    photo, notes = camera.shoot(code, s, rng)
    camera.save(photo, out, s['quality'])
    m = notes['pixels_a_cell']
    return dict(m=m, mid=s['blur'], at_45_degrees=s['blur_corner'], tip=s['tip'], turn=s['turn'] + 90 * s['quarter'], peak=s['peak'], noise=notes['white_electrons'] ** -.5, sensor_full=notes['clipped'],
                smear_spread=s['shake'] * s['open'] * camera.FOCAL / s['mm'] / 12 ** .5, smear_way=s['shake_way'] % 180, open=s['open'], nits=s['nits'])


def no_code(out):
    folder = os.path.join(STILL, '..', '..', 'apps', 'previews')
    names = sorted(n for n in os.listdir(folder) if n.endswith('.jpg'))[:300:50]
    big = Image.new('RGB', (4032, 3024), (244, 244, 240))
    for i, n in enumerate(names):
        p = Image.open(os.path.join(folder, n)).convert('RGB')
        p.thumbnail((1000, 1350))
        big.paste(p.resize((620, int(620 * p.height / p.width))).crop((0, 0, 620, 1340)), (420 + (i % 3) * 1080, 120 + (i // 3) * 1440))
    big = big.rotate(4, Image.BICUBIC, fillcolor=(30, 30, 32))
    x = np.asarray(big).astype(np.float32)
    x = np.stack([ndi.gaussian_filter(x[:, :, c], 1.5) for c in range(3)], -1)
    yy, xx = np.mgrid[-1:1:3024j, -1:1:4032j]
    x = x * (1 - .35 * (xx * xx + yy * yy))[..., None] + np.random.default_rng(5).normal(0, 3, x.shape)
    import pillow_heif
    pillow_heif.register_heif_opener()
    Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).save(out, quality=60)
    return {}


if __name__ == '__main__':
    if sys.argv[1] == 'list':
        for n, p in PHOTOS.items():
            print(f'{n:20s} {p[0]:6s} {p[1]:8s} {p[3]}')
        sys.exit()
    folder, name = sys.argv[1:]
    which, screen, more, wrong = PHOTOS[name]
    out = os.path.join(folder, name + ('.jpg' if 'chat' in more or 'jpeg' in more else '.heic'))
    set_ = no_code(out) if which == 'none' else (by_close if which == 'close' else by_other)(out, screen, more)
    json.dump(dict(name=name, camera=which, screen=screen, true_fault=wrong, set=set_), open(os.path.join(folder, name + '.truth.json'), 'w'), indent=1, default=float)
    print(name, os.path.getsize(out), 'bytes (simulated):', wrong, flush=True)
