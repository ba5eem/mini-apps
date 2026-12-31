#!/usr/bin/env python3
"""The pretend close-up camera of ../close.py with things put in that it leaves out, and whole reads with them.  SIMULATION ONLY.

    python3 harsh.py photo SEED PHOTO TRUTH RUNG SCREEN CAMERA [name=value ...]        one photo
    python3 harsh.py trial OUT.jsonl SEED RUNG SCREEN CAMERA [name=value ...]          a photo and a whole read by ../read.py

reader=deeper (a folder here) reads with that reader instead.  The same SEED gives the same bytes, the same hold, hand, light and noise, so that two lines with one SEED differ only in what was
put in.  ../close.py is not changed: a few lines of its text are replaced when it is loaded.  New names, all off unless given:
  red=1.2 blue=1.4   the blur of red and blue light, times this ("careful" in ../../realcam/trial.py has these two; ../close.py's has not)
  nr=1               noise reduction as in ../../check2/make.py (clean=1, also part of that "careful"), told the true noise place by place:
                     here the noise at the photo's sides is several times that in the middle, and make.py measures it at one place only
  glare=.03          light that the lens and the glass scatter over the whole photo: this share of the photo's mean light, everywhere
  wave=4             what is left of the lens's bend after the phone has straightened the photo: so many camera pixels, in and out again
                     from the middle to the corner (a "moustache"), on top of ../close.py's plain bend
  local=.4           the phone lifts dark parts of the photo by another tone curve than bright parts (its "local tone mapping"): the numbers in the
                     file to the power of 1 where the photo is brightest, falling towards 1 - .4 where it is dark.  ../close.py has one curve for all
  site=.7            the photosite's side in micrometres.  ../close.py has 1.4 for every camera, also for the middle of a 48 MP photo, which has 0.7
"""
import json, os, re, subprocess, sys, tempfile, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
NEAR = os.path.join(HERE, '..')


def load(seed):
    """close.py with its lines changed, and its chance taken from SEED."""
    text = open(os.path.join(NEAR, 'close.py')).read()
    for old, new in (
        ("quad=0, wide=4032", "quad=0, red=1.0, blue=1.0, nr=0.0, glare=0.0, wave=0.0, local=0.0, wide=4032"),
        ("k = 1 + bend * r2\n", "k = 1 + bend * r2\n        if a['wave']:\n            q_ = np.sqrt(r2) + 1e-6\n            k = k + a['wave'] * np.sin(2 * np.pi * q_) / (q_ * half)\n"),
        ("    raw *= lens\n", "    raw *= lens\n    if a['glare']:\n        for p in range(3):\n            raw[cfa == p] += a['glare'] * raw[cfa == p].mean()\n"),
        ("soft = blurs(b)\n", "soft = np.stack([blurs(b * w_)[:, :, c_] for c_, w_ in enumerate((a['red'], 1.0, a['blue']))], -1)\n"),
        ("        make.writer(fx)(photo, dn, cfa, args)\n", "        (cleaned(a, lens) if a['nr'] or a['local'] else make.writer(fx))(photo, dn, cfa, args)\n"),
    ):
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    chance = np.random.default_rng(seed)

    class Os:                                                               # os, but for its chance
        def __getattr__(self, k):
            return getattr(os, k)

        @staticmethod
        def urandom(n):
            return chance.bytes(n)
    D = dict(__name__='close_harsh', __file__=os.path.join(NEAR, 'close.py'))
    exec(compile(text, 'close.py, changed', 'exec'), D)
    D['os'], D['cleaned'] = Os(), lambda a, lens: cleaned(D, a, lens)
    return D


def cleaned(D, a, lens):
    """make.py's writer with noise reduction, the noise worked out for each place (the photo once more with as much noise again)."""
    P, make = D['pretend'], D['make']

    def write(path, dn, cfa, args):
        from PIL import Image
        n = D['noise_of'](a['nits'], a['time'], a['stop'], a['site']) if a['nits'] else a['noise']

        def rgb_of(d):
            lin = (d.astype(np.float32) - P.BLACK) / (P.WHITE - P.BLACK)
            rgb = np.empty(lin.shape + (3,), np.float32)
            kernels = (make.tent(4), make.tent(3), make.tent(4)) if a['quad'] else (make.tent(2), np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], np.float32), make.tent(2))
            for c, k in enumerate(kernels):
                m = (cfa == c).astype(np.float32)
                rgb[:, :, c] = ndi.convolve(lin * m, k, mode='mirror') / ndi.convolve(m, k, mode='mirror') / P.SENS[c]
            return P.encode(np.clip(rgb @ np.linalg.inv(P.XT).T.astype(np.float32), 0, None) / args.white * 0.9).astype(np.float32)
        unit = P.SENS[cfa] * a['white'] / (P.HI * P.SENS[1])
        sig = np.clip((dn - P.BLACK) / (P.WHITE - P.BLACK) * lens, 0, None) / unit                      # the light as it fell on the sensor
        s = P.NOISE_GAIN[cfa] * unit * np.sqrt((.2 * n) ** 2 + (n * n - (.2 * n) ** 2) * sig) / lens
        again = dn + np.random.default_rng(1).normal(0, 1, dn.shape) * s * (P.WHITE - P.BLACK)
        L = np.array([0.2126, 0.7152, 0.0722], np.float32)
        v, w = rgb_of(dn), rgb_of(again)
        Y, Y2 = v @ L, w @ L
        C, C2 = v - Y[:, :, None], w - Y2[:, :, None]
        var = lambda p, q: a['nr'] * ndi.uniform_filter((p - q - ndi.uniform_filter(p - q, 5)) ** 2, 41)
        Y1 = make.clean(Y, var(Y, Y2))
        C1 = np.stack([make.clean(C[:, :, c], var(C[:, :, c], C2[:, :, c])) for c in range(3)], -1)
        rgb = D['cellcode'].decode_srgb(Y1[:, :, None] + C1).astype(np.float32)
        for c in range(3):
            rgb[:, :, c] += args.sharpen * (rgb[:, :, c] - ndi.gaussian_filter(rgb[:, :, c], 1.2))
        out = P.encode(rgb)
        out = 0.5 + 0.5 * np.tanh(args.contrast * (2 * out - 1)) / np.tanh(args.contrast)
        if a['local']:
            near = ndi.zoom(ndi.gaussian_filter(np.clip(out, 0, 1).mean(-1)[::8, ::8], 20), 8, order=1)[:out.shape[0], :out.shape[1]]      # how bright it is round each place
            near = np.pad(near, [(0, out.shape[0] - near.shape[0]), (0, out.shape[1] - near.shape[1])], 'edge')
            out = np.clip(out, 1e-4, 1) ** (1 - a['local'] * (1 - near / near.max()))[..., None]
        import pillow_heif
        pillow_heif.register_heif_opener()
        Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path, quality=args.quality)
    return write


def main():
    if sys.argv[1] == 'photo':
        seed, photo, truth, rung, screen, cam, more = int(sys.argv[2]), *sys.argv[3:8], sys.argv[8:]
        D = load(seed)
        sys.argv = ['close.py', rung, photo, truth, screen, cam] + more
        D['main']()
        return
    results, seed, rung, screen, cam, more = *sys.argv[2:7], sys.argv[7:]
    reader = [e[7:] for e in more if e.startswith('reader=')]
    more = [e for e in more if not e.startswith('reader=')]
    where = os.path.join(HERE, reader[0]) if reader else NEAR
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')
    with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
        r = subprocess.run([sys.executable, __file__, 'photo', seed, f'{d}/p.heic', f'{d}/truth', rung, screen, cam] + more, capture_output=True, text=True, env=env)
        if r.returncode:
            sys.exit(r.stderr[-1500:])
        t, trouble = time.time(), ''
        with open(f'{d}/said', 'w') as f:
            try:
                subprocess.run([sys.executable, '-u', f'{NEAR}/say.py', where, f'{d}/p.heic', f'{d}/out'], stdout=f, stderr=f, env=env, timeout=float(os.environ.get('LIMIT', 480)))
            except subprocess.TimeoutExpired:
                trouble = 'stopped for time'
        said = open(f'{d}/said').read()
        same = os.path.exists(f'{d}/out') and open(f'{d}/out', 'rb').read() == open(f'{d}/truth', 'rb').read()
        carried = [float(x) for x in re.findall(r'(?:carried:|known cells carry|judged together:) ([\d.]+)', said)]
        line = dict(seed=int(seed), rung=rung, screen=screen, camera=cam, reader=reader[0] if reader else 'nearer', changed=more, read='yes' if same else 'WRONG' if os.path.exists(f'{d}/out') else 'no', carried=[carried[0], max(carried)] if carried else None,
                    rounds=len(carried), light=re.findall(r'darkest part has (\[.*?\]) of', said)[-1:], wrong=re.findall(r'(?:first guesses|again): known cells wrong (\[.*?\])', said)[-1:],
                    seconds=round(time.time() - t), trouble=trouble or ('' if same or carried else said[-200:]), made=[l.strip() for l in r.stdout.splitlines() if 'simulation' in l])
        open(results, 'a').write(json.dumps(line) + '\n')
        print(json.dumps(line), flush=True)


if __name__ == '__main__':
    main()
