#!/usr/bin/env python3
"""Nonsense, half codes and odd files, given to ../read.py.  SIMULATED pictures; how the reader ends is MEASURED on this computer.

    S=folder python3 nonsense.py [name ...] >> nonsense.txt        folder must hold base/given/0.heic and base/truth, a pretend photo that is read (9014 of ../../recount/), and qr.png, colour.png of ../../../../tools/make-qr.js

Each photo lies alone in a folder of its own, the reader is started there and is given its name.  If it writes bytes they are compared with the true ones: "WRONG" would be the end of it.
"""
import os, re, shutil, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
import pillow_heif
pillow_heif.register_heif_opener()
Image.MAX_IMAGE_PIXELS = None
HERE, S = os.path.dirname(os.path.abspath(__file__)), os.path.abspath(os.environ['S'])
READER = os.path.join(HERE, '..', os.environ.get('READER', 'read.py'))
H, W = 3024, 4032
base = lambda: Image.open(f'{S}/base/given/0.heic').convert('RGB')
r = np.random.default_rng(5)
sys.path += [os.path.join(HERE, '..'), os.path.join(HERE, '..', '..', 'final')]


def corners():
    """Where the code lies in the base photo, left out of the reader's own finding: it is only used to cut and cover."""
    import find
    from cellcode import decode_srgb
    a = np.asarray(base()) / np.float32(255)
    pl, m, _ = find.find(decode_srgb(a))[0]
    P = np.stack(pl.coarse(*find.WANT.T), 1)
    return P, m


def cut(cells):
    """The photo cut off so that the left side of the code loses so many cells (- : so many cells of white are left)."""
    P, m = corners()
    x = int(max(0, max(P[:, 0][np.argsort(P[:, 0])[:2]]) + cells * m))
    return base().crop((x, 0, W, H))


def thumb(at, cells):
    P, m = corners()
    im, d = base(), None
    x, y = dict(corner=P[0], side=(P[0] + P[1]) / 2, middle=P.mean(0))[at]
    d = ImageDraw.Draw(im)
    d.ellipse([x - cells * m, y - cells * m, x + cells * m, y + cells * m], fill=(196, 140, 118))
    return im


def shown(name, tip=.12, size=2300):
    """A code of the tools, on a white page, seen a little slanted."""
    q = Image.open(f'{S}/{name}').convert('RGB')
    q = q.resize((size, size), Image.NEAREST)
    im = Image.new('RGB', (W, H), (250, 250, 250))
    im.paste(q, ((W - size) // 2, (H - size) // 2))
    k = tip / W
    im = im.transform((W, H), Image.PERSPECTIVE, (1, .03, -60, -.02, 1.02, 0, k * .3, k * .2), Image.BICUBIC, fillcolor=(250, 250, 250))
    a = np.asarray(im).astype(float)
    a = np.stack([ndi.gaussian_filter(a[:, :, c], 1.3) for c in range(3)], -1) + r.normal(0, 3, a.shape)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def two():
    b = base().resize((W // 2, H // 2), Image.LANCZOS)
    im = Image.new('RGB', (W, H // 2), (240, 240, 240))
    im.paste(b, (0, 0)), im.paste(b.rotate(180), (W // 2, 0))
    return im


def shuffled():
    """The code with its cells' places changed by lot in blocks of 5 x 5 cells: four fine sides and a wrong inside."""
    im = np.asarray(base()).copy()
    P, m = corners()
    x0, y0 = P.min(0) + 12 * m
    n, b = 60, int(5.7 * m)
    q = [(int(y0 + i * b), int(x0 + j * b)) for i in range(n) for j in range(n)]
    to = r.permutation(len(q))
    old = im.copy()
    for (y, x), k in zip(q, to):
        im[y:y + b, x:x + b] = old[q[k][0]:q[k][0] + b, q[k][1]:q[k][1] + b]
    return Image.fromarray(im)


def spoilt(share):
    """This share of the code's cells, in patches of 8 x 8 camera pixels, painted in colours by lot."""
    im = np.asarray(base()).copy()
    P, m = corners()
    (x0, y0), (x1, y1) = P.min(0) + 5 * m, P.max(0) - 5 * m
    for y in range(int(y0), int(y1), 8):
        for x in range(int(x0), int(x1), 8):
            if r.random() < share:
                im[y:y + 8, x:x + 8] = r.integers(20, 250, 3)
    return Image.fromarray(im)


def soft(s):
    a = np.asarray(base()).astype(np.float32)
    return Image.fromarray(np.stack([ndi.gaussian_filter(a[:, :, c], s) for c in range(3)], -1).clip(0, 255).astype(np.uint8))


def wavy_tiles():
    """77 dark patches with uneven rims, no two alike: what the finding has to try, again and again."""
    yy, xx = np.mgrid[0:H, 0:W]
    a = np.full((H, W), 235, np.uint8)
    for i in range(7):
        for j in range(11):
            cx, cy, w = 190 + j * 364, 210 + i * 430, r.uniform(150, 168)
            sl = np.s_[max(0, cy - 230):cy + 230, max(0, cx - 200):cx + 200]
            y, x = yy[sl] - cy, xx[sl] - cx
            e = 6 * np.sin(x / r.uniform(9, 25) + r.uniform(0, 6)), 6 * np.sin(y / r.uniform(9, 25) + r.uniform(0, 6))
            q = (np.abs(x + e[1] + r.uniform(-.1, .1) * y) < w) & (np.abs(y + e[0] + r.uniform(-.1, .1) * x) < w * 1.05)
            a[sl][q] = r.integers(10, 120)
    return Image.fromarray(a).convert('RGB')


def dng(what):
    """A raw file whose own numbers make no sense."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('raw_camera', os.path.join(HERE, '..', '..', 'raw', 'camera.py'))
    cam = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cam)
    a = np.asarray(base().convert('L')).astype(np.uint16) * 12 + 528
    if what == 'dark':
        a[:] = 528
    if what == 'full':
        a[:] = 4095
    p = f'{S}/n.dng'
    cam.write_dng(p, a, 0)
    if what == 'white is black':                                       # white level = black level: every number becomes endless, or none at all
        import tifffile
        with tifffile.TiffFile(p, mode='r+b') as t:
            t.pages[0].tags[50717].overwrite(528)
    return open(p, 'rb').read()


def big():
    return base().resize((2 * W, 2 * H), Image.BICUBIC)


R = Image.ROTATE_90, Image.ROTATE_180, Image.ROTATE_270
WHAT = {
    'as it is': base, 'a quarter turn': lambda: base().transpose(R[0]), 'half a turn': lambda: base().transpose(R[1]), 'three quarter turns': lambda: base().transpose(R[2]),
    'turned by 33 degrees': lambda: base().rotate(33, Image.BICUBIC, expand=True, fillcolor=(225, 225, 225)),
    'mirrored': lambda: base().transpose(Image.FLIP_LEFT_RIGHT),
    'cut, 1 cell of white left': lambda: cut(-1), 'cut, 3 cells lost': lambda: cut(3), 'cut, 60 cells lost': lambda: cut(60), 'cut in half': lambda: cut(188),
    'thumb on a corner, 25 cells': lambda: thumb('corner', 25), 'thumb on a side, 40 cells': lambda: thumb('side', 40), 'thumb in the middle, 25 cells': lambda: thumb('middle', 25),
    'an ordinary QR code': lambda: shown('qr.png'), 'a colour code of the tools': lambda: shown('colour.png'),
    'two codes in one photo': two, 'the inside shuffled': shuffled, '1 cell in 3 painted over': lambda: spoilt(.33), 'far out of focus': lambda: soft(5),
    '77 uneven patches': wavy_tiles, 'black': lambda: Image.new('RGB', (W, H)), 'one pixel': lambda: Image.new('RGB', (1, 1), (200, 200, 200)), '3 x 4000 pixels': lambda: Image.new('RGB', (4000, 3), (200, 200, 200)),
    '.dng, white level = black level': lambda: dng('white is black'), '.dng, all dark': lambda: dng('dark'), '.dng, all full': lambda: dng('full'), '48 megapixels': big}
SETS = {'the photo and a black one': ('as it is', 'black'), 'the photo and one of a QR code': ('as it is', 'an ordinary QR code'), 'the photo and the .dng of endless numbers': ('as it is', '.dng, white level = black level'),
        'the photo and a text': ('as it is', None)}


def write(name, d, k):
    if name is None:
        open(f'{d}/{k}.jpg', 'w').write('no picture\n')
        return f'{k}.jpg'
    made = WHAT[name]()
    p = f'{k}.dng' if isinstance(made, bytes) else f'{k}.png'
    open(f'{d}/{p}', 'wb').write(made) if isinstance(made, bytes) else made.save(f'{d}/{p}', compress_level=1)
    return p


def main(names):
    truth = open(f'{S}/base/truth', 'rb').read()
    for name in names or [*WHAT, *SETS]:
        d, out = f'{S}/one', f'{S}/one.bin'
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        os.path.exists(out) and os.remove(out)
        files = [write(n, d, k) for k, n in enumerate(SETS.get(name, (name,)))]
        env = dict(PATH=os.environ['PATH'], OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1')
        t = time.time()
        with open(f'{S}/one.said', 'w') as f:
            p = subprocess.Popen([sys.executable, READER, *files, out], cwd=d, stdout=f, stderr=f, env=env)
            _, status, used = os.wait4(p.pid, 0)
        code, t = os.waitstatus_to_exitcode(status), time.time() - t
        said = open(f'{S}/one.said').read()
        got = open(out, 'rb').read() if os.path.exists(out) else None
        end = 'read' if got == truth else 'no bytes' if got is None else 'WRONG BYTES'
        why = (re.findall(r"'why': ['\"](.*?)['\"][,}]", said) or [''])[-1]
        last = said.strip().splitlines()[-1][-110:] if said.strip() else ''
        quiet = np.diff([0.] + [float(q) for q in re.findall(r'^\s*([\d.]+) s  ', said, re.M)] + [t]).max()
        print(f'{name:42s} {end:11s} {t:5.0f} s  {used.ru_maxrss // 1024:5d} MB  exit {code}  find.py {"asked" if "looking for bent sides" in said else "not asked"}, longest silence {quiet:.0f} s | {why[:120]} | {last}', flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
