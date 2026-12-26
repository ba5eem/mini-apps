"""Troubles a real photo of a real screen can have that ../nearer/close.py leaves out.  SIMULATION ONLY.

    python3 rough.py RUNG PHOTO[,PHOTO ...] TRUTH SCREEN CAMERA [name=value ...]      as ../nearer/close.py, with these besides:

  hz=240 dip=.1 deep=1   the screen goes dark by `deep` for the share `dip` of every cycle, `hz` times a second.  A phone reads its rows one after
                         another, so some rows see one dark moment more than others, and the photo gets bands.  Needs time=
  specks=300             specks of dust, half a cell to two cells wide, that take away most of the light
  smudge=.1              finger marks: this share of the light, in patches, is spread out over about 15 cells
  local=.3               the phone evens out bright and dark parts by itself (what Apple calls Smart HDR): a power of the light round about
  steps=6                the screen shows only 2^steps levels of each colour (cheap panels), rounded
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', os.environ.get('CAMERA_OF', 'nearer')))
import numpy as np
from scipy import ndimage as ndi
import close
MINE = dict(hz=0.0, dip=.1, deep=1.0, specks=0, smudge=0.0, local=0.0, steps=0)
plain, plain_page = close.camera, close.page


def bands(a, rows, rng):
    """How much of the light each row gets, 1 on average."""
    t = np.arange(rows) / rows * a['readout'] + rng.uniform(0, 1)
    whole = lambda x: (np.floor(x * a['hz']) * a['dip'] + np.minimum(x * a['hz'] % 1, a['dip'])) / a['hz']     # time in the dark up to x
    lit = 1 - a['deep'] * (whole(t + a['time']) - whole(t)) / a['time']
    return lit / lit.mean()


def page(code, screen, *more):
    rng, out = np.random.default_rng(int.from_bytes(os.urandom(4), 'big')), code.astype(np.float32) / 255
    if MINE['steps']:
        n = 2 ** int(MINE['steps']) - 1
        out = np.round(out * n) / n
    lin = out ** 2.2
    H, W = lin.shape[:2]
    if MINE['smudge']:
        where = ndi.gaussian_filter(rng.normal(size=(H, W)), W / 12)
        where = MINE['smudge'] * np.clip(where / where.std(), 0, 2)[..., None]
        lin = lin * (1 - where) + where * np.stack([ndi.gaussian_filter(lin[:, :, c], 15 * W / 375, mode='nearest') for c in range(3)], -1)
    if MINE['specks']:
        yy, xx = np.mgrid[-4:5, -4:5]
        for _ in range(int(MINE['specks'])):
            r, y, x = rng.uniform(.25, 1) * W / 375, *rng.integers(8, H - 8, 2)
            fy, fx = rng.uniform(-.5, .5, 2)
            lin[y - 4:y + 5, x - 4:x + 5] *= (1 - .85 * np.clip(r + .5 - np.hypot(yy - fy, xx - fx), 0, 1))[..., None]
    return plain_page(np.round(np.clip(lin, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), screen, *more)


def camera(code, s, a, rng, glass_rng):
    dn, cfa, lens, B = plain(code, s, a, rng, glass_rng)
    lit = dn.astype(np.float32) - close.pretend.BLACK
    if MINE['hz']:
        g = bands(dict(MINE, readout=a['readout'], time=a['time']), len(lit), rng)
        print(f'  bands: {100 * (g.max() - g.min()):.1f}% from the darkest row to the brightest')
        lit *= g[:, None]
    if MINE['local']:
        L = ndi.gaussian_filter(lit / lens, 120)
        lit *= (L / L.mean() + .1) ** -MINE['local']
    return np.clip(np.round(lit + close.pretend.BLACK), 0, close.pretend.WHITE).astype(np.uint16), cfa, lens, B


if __name__ == '__main__':
    for e in sys.argv[6:]:
        k, v = e.split('=')
        if k in MINE:
            MINE[k] = float(v)
            sys.argv.remove(e)
    print('  besides:', {k: v for k, v in MINE.items() if v}, '(simulation)')
    close.camera, close.page = camera, page
    close.main()
