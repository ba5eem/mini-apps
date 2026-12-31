"""Second pass of the experiment "ordinary photo": everything in DECODED bytes, in fine steps, confirmed on fresh photos.
SIMULATION ONLY.

run.py (the first pass) measured the cost of each new effect in what the soft guesses carry, and looked for the biggest
code in steps of 5% with two photos each.  E26 in ../../log.md then showed that what the guesses carry does not say
whether a code reads, and that two photos are too few.  So this file runs the error-correcting code for every figure.

    python3 fine.py effects BLUR SEED      the biggest size that decodes from one photo, one new effect at a time
    python3 fine.py design SCREEN BLUR     sound the channel of each case and design a loading for it
    python3 fine.py confirm SCREEN BLUR    pick a size on two photos, then read it from six fresh ones
    python3 fine.py quality BLUR           how hard may the phone squeeze the file?
    python3 fine.py holds BLUR             the confirmed codes with the phone held other ways
    python3 fine.py report                 -> results/fine.txt, fine.json

Every command keeps what it has done in results/fine/ and goes on from there; it stops after about twelve minutes
and says "run again".  SCREEN is
    exact    a cell is one real screen pixel
    usual    a MacBook Air at its usual setting: the page draws each cell as a block of 2 x 2, the Mac shrinks it
    smooth   the same Mac, but the page draws the waves themselves at 2 x 2 pixels a cell, with no blocks
    exact2, smooth2    the same two drawings on exact pixels (effects only)

How "the biggest size that decodes from one photo" is found without a new photo for each size.  The bits on the waves
are a random pattern the reader knows how to undo (the scrambler).  Taking the scrambler to be "whatever turns this
code word into the bits that were shown" makes the same photo a fair trial of any code of any size, so one photo can
be tried with many.  It is used only to compare effects and to pick sizes.  The sizes in the "confirm" table are real
codes: bytes -> picture -> photo -> bytes, checked by SHA-256, on photos that played no part in picking them.
"""
import hashlib, json, os, sys, time
import numpy as np
import shoot
from shoot import trial, wave, sim, pretend, ldpc, N, G, SIDE, STRIP, PATCHES, PATCH_W
import run as first

HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = os.path.join(HERE, 'results', 'fine')
M = 3.5
STEP = 0.005                    # sizes are tried this far apart, as a share of the coded bits
BUDGET = 700
START = time.time()
READINGS = ('raw', 'heic', 'jpg')
FRESH = (11, 12, 13, 14, 15, 16)
PICK = (3, 4)


def load(name):
    path = os.path.join(PARTS, name + '.json')
    return json.load(open(path)) if os.path.exists(path) else {}


def save(name, part):
    os.makedirs(PARTS, exist_ok=True)
    tmp = os.path.join(PARTS, name + '.tmp')
    json.dump(part, open(tmp, 'w'), indent=1)
    os.replace(tmp, os.path.join(PARTS, name + '.json'))


def late():
    if time.time() - START > BUDGET:
        print('run again', flush=True)
        sys.exit(0)


# ---- the two ways to draw the picture -------------------------------------------------------------------------

def smooth_picture(plan, coded, k=2, clip=2.5):
    """The waves themselves, drawn k x k pixels to a cell (wave.picture draws one value to a cell).  Light, with its
    margin: (k SIDE, k SIDE, 3).  At the middle of each cell it has the value wave.picture gives that cell, but for
    the clipping."""
    X = plan.place(coded)
    X = X + np.conj(np.roll(X[::-1, ::-1], (1, 1), (0, 1)))
    n = np.rint(np.fft.fftfreq(N) * N).astype(int)
    ph = np.exp(2j * np.pi * n / N * (0.5 / k - 0.5))              # drawn pixel j sits at (j + 1/2) / k cells, cell i at i + 1/2
    big = np.zeros((k * N, k * N, 3), complex)
    big[np.ix_(n % (k * N), n % (k * N))] = X * ph[:, None, None] * ph[None, :, None]
    s = np.fft.ifft2(big, axes=(0, 1)).real
    s = s / s.std((0, 1))
    mid, sigma = (sim.HI + sim.LO) / 2, (sim.HI - sim.LO) / (2 * clip)
    return np.pad(np.clip(mid + sigma * s, sim.LO, sim.HI), ((G * k, G * k), (G * k, G * k), (0, 0)), mode='wrap')


class Smooth(shoot.Photo):
    """A photo of a picture drawn 2 x 2 pixels to a cell, handed to pretend.py pixel by pixel.  Same place, same size."""

    def __init__(self, numbers, blur, rescale, seed, extra=()):
        super().__init__(numbers, blur, 'exact', seed=seed, m=M / 2, extra=['--shift', '12', '-8', '--rescale', str(rescale)] + list(extra))
        self.m = M

    def at(self, img, u, v):
        return super().at(img, np.asarray(u) * 2, np.asarray(v) * 2)


def coded_bits(plan, data):
    body = np.unpackbits(np.frombuffer(hashlib.sha256(data).digest() + data, np.uint8))
    return ldpc.Code(len(body), plan.nbits).encode(body)


def make(table, nbytes, seed):
    """(plan, bytes, coded bits, what wave.picture takes)."""
    plan = wave.Plan(N, table)
    data = np.random.default_rng(seed).integers(0, 256, nbytes, dtype=np.uint8).tobytes()
    coded = coded_bits(plan, data)
    scr = np.random.default_rng(plan.scramble_seed).integers(0, 2, plan.nbits).astype(np.uint8)
    return plan, data, coded, coded ^ scr


def photograph(plan, shown, screen, blur, seed, extra=()):
    if screen.startswith('smooth'):
        numbers = page2(smooth_picture(plan, shown))
        extra = list(extra)
        if '--shift' in extra:                                     # shifts are in cells; here a "cell" is half as big
            i = extra.index('--shift')
            extra[i + 1:i + 3] = [str(2 * float(x)) for x in extra[i + 1:i + 3]]
        return Smooth(numbers, blur, shoot.SHRINK if screen == 'smooth' else 1.0, seed, extra)
    return shoot.Photo(shoot.page(wave.picture(plan, shown, sim.LO, sim.HI, 2.5, G)), blur, screen, seed=seed, m=M, extra=extra)


def page2(pic):
    """shoot.page for a picture drawn 2 x 2 to a cell: the same strip of greys, twice the pixels."""
    strip = np.full((2 * STRIP, 2 * SIDE, 3), 255, np.uint8)
    for k, g in enumerate(shoot.GREYS):
        strip[:, 2 * k * PATCH_W:2 * (k + 1) * PATCH_W] = g
    return np.concatenate([shoot.to_page(pic), strip])


def cells(ph, reading):
    if reading == 'raw':
        return ph.cells(ph.raw())
    im, _ = ph.processed('.' + reading)
    return ph.cells(ph.tone_patches(im))


# ---- how big a code would this photo have returned? -----------------------------------------------------------

def size(plan, rate):
    return int(plan.nbits * rate / 8) - 32


def most(y, plan, coded):
    """The biggest size, in steps of STEP, that the error-correcting code brings back from this photo."""
    g = shoot.guesses(y, plan) * (1 - 2.0 * coded)                 # > 0 where a guess leans the right way
    share = float(1 - np.mean(np.log2(1 + np.exp(-g.astype(np.float64)))))
    rng = np.random.default_rng(5)

    def reads(i):
        k = 8 * (size(plan, i * STEP) + 32)
        code = ldpc.Code(k, plan.nbits)
        d = rng.integers(0, 2, k).astype(np.uint8)
        out, ok, _ = code.decode(g * (1 - 2.0 * code.encode(d)), 80)
        return bool(ok and (out == d).all())

    i = int(share * first.KEEPS / STEP)
    if reads(i):
        while (i + 1) * STEP < 0.97 and reads(i + 1):
            i += 1
    else:
        i -= 1
        while i * STEP > 0.08 and not reads(i):
            i -= 1 if i * STEP > share - 0.15 else 4               # far below what it should be: hurry
    if i * STEP <= 0.08:
        return dict(bytes=0, rate=0.0, share=share)
    return dict(bytes=size(plan, i * STEP), rate=round(i * STEP, 4), share=share)


# ---- 1. what each effect costs --------------------------------------------------------------------------------

def effects(blur, seed):
    """One code (the loading ../trial.py designs for this blur), one new thing at a time, two photos (SEED 1 and 2)."""
    name = f'effects-{blur}-{seed}'
    part = load(name) or dict(blur=blur, seed=seed, m=M, rows={}, simulation=True)
    rows = part['rows']
    T = first.tables()[blur]
    plan, data, coded, shown = make(T, size(wave.Plan(N, T), 0.8), seed)
    part['coded_bits'] = plan.nbits
    pic = wave.picture(plan, shown, sim.LO, sim.HI, 2.5, G)
    s = 100 + seed

    def add(what, get):
        if what in rows: return
        late()
        rows[what] = most(get(), plan, coded)
        save(name, part)
        print(f"blur {blur} photo {seed}  {what:64s} {rows[what]['bytes']:7d} bytes ({rows[what]['rate']:.3f} data)  [{time.time() - START:.0f} s]", flush=True)

    have = {}

    def photo(screen, extra=()):                                   # the last photo is kept, so rows that share one do not retake it
        key = (screen, tuple(extra))
        if key not in have:
            for p in have.values(): p.clean()
            have.clear()
            have[key] = photograph(plan, shown, screen, blur, s, extra)
        return have[key]

    def saved(screen, ext, tone, **kw):
        ph = photo(screen)
        im, n = ph.processed(ext, **kw)
        part.setdefault('file_bytes', {})[screen + ext] = n
        return ph.cells(first.TONES[tone](ph, im))

    add('sim.py camera, exact light', lambda: trial.photograph(pic, M, blur, 0.02, 0.02, s))
    add('sim.py camera, 8-bit numbers', lambda: trial.photograph(shoot.to_light(shoot.to_page(pic)), M, blur, 0.02, 0.02, s))
    add('RAW, plain lens, square on', lambda: (lambda p: p.cells(p.raw(), flatten=False))(photo('exact', shoot.FLAT)))
    add('RAW, tipped, lens bends and darkens, left dark', lambda: (lambda p: p.cells(p.raw(), flatten=False))(photo('exact')))
    add('RAW (a)', lambda: cells(photo('exact'), 'raw'))
    add('PNG, no sharpening or contrast', lambda: saved('exact', '.png', 'plain', sharpen=0.0, contrast=0.0))
    add('PNG, sharpened 0.6', lambda: saved('exact', '.png', 'plain', contrast=0.0))
    add('PNG, sharpened, contrast 0.8, curve told', lambda: saved('exact', '.png', 'told'))
    add('PNG, sharpened, contrast 0.8, curve from patches', lambda: saved('exact', '.png', 'patches'))
    add('PNG, sharpened, contrast 0.8, curve left in', lambda: saved('exact', '.png', 'plain'))
    add('HEIC 92 (b)', lambda: saved('exact', '.heic', 'patches'))
    add('HEIC 92, left dark', lambda: (lambda p: p.cells(p.tone_patches(p.processed('.heic')[0]), flatten=False))(photo('exact')))
    add('JPG 92 (b)', lambda: saved('exact', '.jpg', 'patches'))
    add('RAW, cells 2 x 2 real pixels, exact', lambda: cells(photo('exact2'), 'raw'))
    add('RAW, Mac usual (c)', lambda: cells(photo('usual'), 'raw'))
    add('HEIC 92, Mac usual (c)', lambda: cells(photo('usual'), 'heic'))
    add('JPG 92, Mac usual (c)', lambda: cells(photo('usual'), 'jpg'))
    add('RAW, waves drawn smoothly, exact 2 x 2', lambda: cells(photo('smooth2'), 'raw'))
    add('RAW, waves drawn smoothly, Mac usual', lambda: cells(photo('smooth'), 'raw'))
    add('HEIC 92, waves drawn smoothly, Mac usual', lambda: cells(photo('smooth'), 'heic'))
    add('JPG 92, waves drawn smoothly, Mac usual', lambda: cells(photo('smooth'), 'jpg'))
    for p in have.values(): p.clean()
    part['done'] = True
    save(name, part)
    print('done', flush=True)


# ---- 2. a loading for each case, and the biggest code confirmed on six fresh photos ----------------------------

def loading_from(H, Rn, sigma, back_db=3.0, r0=0.8):
    """trial.design's rule, on a channel that was sounded with a full-size photo."""
    f = np.fft.fftfreq(N)
    fr = np.hypot(*np.meshgrid(f, f, indexing='ij'))
    nb = int(0.75 * wave.Plan.BINS) + 1
    bins = np.minimum((fr * wave.Plan.BINS).astype(int), nb - 1)
    A = np.einsum('abki,abk,abkj->abij', H.conj(), 1 / Rn, H).real
    count = np.maximum(1, np.bincount(bins.ravel(), None, nb))
    table, part = np.zeros((nb, 3), int), 0.3
    for _ in range(8):
        P = sigma ** 2 * N ** 4 / (part * N * N)
        C = np.linalg.inv(np.eye(3)[None, None] + P * A)
        e = np.clip(np.einsum('abii->abi', C), 1e-12, 1 - 1e-12)
        cap = 0.5 * np.log2(1 + (1 - e) / e * 10 ** (-back_db / 10))
        for c in range(3):
            table[:, c] = np.clip(np.floor(np.bincount(bins.ravel(), cap[:, :, c].ravel(), nb) / count / r0 + 0.5), 0, wave.MAXB)
        table[0] = 0
        part = max((table[bins] > 0).mean(), 1e-3)
    return table


def design(screen, blur):
    """Show every wave at once with 2 steps each way, all of it known, photograph it the way of each case, and give
    each ring of fineness the steps it can carry there.  This is a design step: the reader is not told any of it but
    the loading, which every wave code's reader is given."""
    import waves
    from scipy import ndimage as ndi
    name = f'design-{screen}-{blur}'
    part = load(name)
    if part.get('done'):
        print('done'); return
    nb = int(0.75 * wave.Plan.BINS) + 1
    ones = np.ones((nb, 3), int); ones[0] = 0
    plan = wave.Plan(N, ones)
    shown = np.random.default_rng(77).integers(0, 2, plan.nbits).astype(np.uint8)
    X = plan.place(shown)
    X = X + np.conj(np.roll(X[::-1, ::-1], (1, 1), (0, 1)))
    s = np.fft.ifft2(X, axes=(0, 1)).real
    sigma = (sim.HI - sim.LO) / 5.0
    Xs = X * sigma / s.std((0, 1))
    used = plan.used.any(-1)
    full = used | np.roll(used[::-1, ::-1], (1, 1), (0, 1))        # both of each mirror pair, so that the fitted pattern is real
    ph = photograph(plan, shown, screen, blur, 700)
    part = dict(screen=screen, blur=blur, m=M, simulation=True, tables={})
    for r in READINGS:
        y = cells(ph, r)
        Y = np.fft.fft2(y - y.mean((0, 1)), axes=(0, 1))
        H = waves.learn(Y, Xs, full)
        left = np.abs(Y - np.einsum('abij,abj->abi', H, Xs)) ** 2
        w = ndi.uniform_filter(full.astype(float), 9, mode='wrap')
        Rn = np.stack([ndi.uniform_filter(left[:, :, i] * full, 9, mode='wrap') / np.maximum(w, 1e-9) for i in range(3)], -1)
        t = loading_from(H, np.maximum(Rn, 1e-12), sigma)
        part['tables'][r] = t.tolist()
        print(f"{screen} blur {blur} {r}: loading of {wave.Plan(N, t).nbits} coded bits  [{time.time() - START:.0f} s]", flush=True)
    ph.clean()
    part['done'] = True
    save(name, part)
    print('done', flush=True)


def tables_for(screen, blur, reading):
    return {'own': np.array(load(f'design-{screen}-{blur}')['tables'][reading]), 'sim': first.tables()[blur]}


def confirm(screen, blur, readings=READINGS):
    name = f'confirm-{screen}-{blur}'
    part = load(name) or dict(screen=screen, blur=blur, m=M, picks={}, trials={}, found={}, simulation=True)
    for r in readings:
        both = tables_for(screen, blur, r)
        # pick: the biggest size each loading gives on two photos; the better loading by its worse photo
        for kind, T in both.items():
            for s in PICK:
                key = f'{r}/{kind}/{s}'
                if key not in part['picks']:
                    late()
                    plan, data, coded, shown = make(T, size(wave.Plan(N, T), 0.7), s)
                    ph = photograph(plan, shown, screen, blur, 300 + s)
                    part['picks'][key] = dict(most(cells(ph, r), plan, coded), coded_bits=plan.nbits)
                    ph.clean()
                    save(name, part)
                    print(f"{screen} blur {blur} {key}: up to {part['picks'][key]['bytes']} bytes ({part['picks'][key]['rate']:.3f} data)  [{time.time() - START:.0f} s]", flush=True)
        low = {kind: min(part['picks'][f'{r}/{kind}/{s}']['bytes'] for s in PICK) for kind in both}
        kind = max(low, key=low.get)
        T, plan = both[kind], wave.Plan(N, both[kind])
        rate = min(part['picks'][f'{r}/{kind}/{s}']['rate'] for s in PICK) - 0.01
        # confirm: real codes on six fresh photos, a little smaller until all six come back whole
        while rate > 0.08:
            nbytes = size(plan, rate)
            for s in FRESH:
                key = f'{r}/{kind}/{rate:.3f}/{s}'
                if key not in part['trials']:
                    late()
                    _, data, coded, shown = make(T, nbytes, s)
                    ph = photograph(plan, shown, screen, blur, 500 + s)
                    out = shoot.read(cells(ph, r), plan, data)
                    ph.clean()
                    part['trials'][key] = dict(out, bytes=nbytes)
                    save(name, part)
                    print(f"{screen} blur {blur} {key}: {nbytes} bytes whole {out['whole']}, {out['passes']} passes  [{time.time() - START:.0f} s]", flush=True)
            got = sum(part['trials'][f'{r}/{kind}/{rate:.3f}/{s}']['whole'] for s in FRESH)
            if got == len(FRESH):
                part['found'][r] = dict(loading=kind, rate=round(rate, 4), bytes=nbytes, coded_bits=plan.nbits, whole=got, of=len(FRESH))
                break
            short = part.setdefault('fell_short', {}).setdefault(r, [])
            if not any(x['bytes'] == nbytes for x in short):
                short.append(dict(bytes=nbytes, whole=got, of=len(FRESH)))
            save(name, part)
            rate -= 0.01
        save(name, part)
    part['done'] = True
    save(name, part)
    print('done', flush=True)


# ---- 3. the file's quality, and other ways to hold the phone ---------------------------------------------------

QUALITIES = [('.heic', q) for q in (92, 80, 70, 60, 50, 40)] + [('.jpg', q) for q in (97, 92, 85, 75, 60)]


def quality(blur, screen='exact'):
    """The biggest size from one photo as the file is squeezed harder.  Also the file's size, to set beside a phone's."""
    name = f'quality-{screen}-{blur}'
    part = load(name) or dict(blur=blur, screen=screen, m=M, rows={}, simulation=True)
    T = first.tables()[blur]
    plan, data, coded, shown = make(T, size(wave.Plan(N, T), 0.7), 5)
    ph = None
    for ext, q in QUALITIES:
        key = f'{ext}/{q}'
        if key in part['rows']: continue
        late()
        ph = ph or photograph(plan, shown, screen, blur, 305)
        ph.args.quality = q
        im, n = ph.processed(ext)
        part['rows'][key] = dict(most(ph.cells(ph.tone_patches(im)), plan, coded), file_bytes=n)
        save(name, part)
        print(f"{screen} blur {blur} {key}: file {n / 1e6:.2f} MB, up to {part['rows'][key]['bytes']} bytes  [{time.time() - START:.0f} s]", flush=True)
    if ph: ph.clean()
    part['done'] = True
    save(name, part)
    print('done', flush=True)


HOLDS = [('tipped more', ['--rotate', '-4', '--tilt', '-7', '6', '--shift', '-9', '7']),
         ('tipped a lot', ['--rotate', '3', '--tilt', '12', '-10', '--shift', '0', '0']),
         ('near a corner of the photo', ['--rotate', '1.5', '--tilt', '4', '-3', '--shift', '300', '180'])]


def holds(blur):
    """The codes confirm found, read with the phone held other ways.  Three fresh photos each."""
    name = f'holds-{blur}'
    part = load(name) or dict(blur=blur, m=M, trials={}, simulation=True)
    for screen in ('exact', 'smooth'):
        found = load(f'confirm-{screen}-{blur}').get('found', {})
        for r in ('raw', 'heic'):
            f = found.get(r)
            if not f: continue
            T = tables_for(screen, blur, r)[f['loading']]
            for i, (words, extra) in enumerate(HOLDS):
                for s in (21, 22, 23):
                    key = f'{screen}/{r}/{words}/{s}'
                    if key in part['trials']: continue
                    late()
                    plan, data, coded, shown = make(T, f['bytes'], s)
                    ph = photograph(plan, shown, screen, blur, 600 + s, extra)
                    y = cells(ph, r)
                    out = shoot.read(y, plan, data)
                    out['up_to'] = most(y, plan, coded)['bytes']
                    ph.clean()
                    part['trials'][key] = dict(out, bytes=f['bytes'])
                    save(name, part)
                    print(f"{key} blur {blur}: {f['bytes']} bytes whole {out['whole']}; up to {out['up_to']}  [{time.time() - START:.0f} s]", flush=True)
    part['done'] = True
    save(name, part)
    print('done', flush=True)


if __name__ == '__main__':
    cmd, a = sys.argv[1], sys.argv[2:]
    if cmd == 'effects': effects(float(a[0]), int(a[1]))
    elif cmd == 'design': design(a[0], float(a[1]))
    elif cmd == 'confirm': confirm(a[0], float(a[1]))
    elif cmd == 'quality': quality(float(a[0]), *a[1:])
    elif cmd == 'holds': holds(float(a[0]))
    elif cmd == 'report':
        import report
        report.main()
