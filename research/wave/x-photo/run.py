"""Experiment "ordinary photo": wave codes through pretend.py, as RAW and as an ordinary photo.  SIMULATION ONLY.

    python3 run.py tables                 design the loadings once -> results/tables.json
    python3 run.py effects BLUR           what each new effect costs, in the reader's soft guesses -> results/parts/
    python3 run.py search SCREEN BLUR     the biggest code that comes back whole (SCREEN: exact or usual) -> results/parts/
                                          stops by itself after about ten minutes; run it again until it says "done"
    python3 run.py report                 -> results/photo.txt, photo.json

Everything is at 3.5 camera pixels to a cell at the middle of the picture, noise 2%, screen unevenness 2%.
"""
import json, os, sys, time
import numpy as np
import shoot
from shoot import trial, wave, sim, pretend, N

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, 'results')
PARTS = os.path.join(RESULTS, 'parts')
M = 3.5
DESIGNS = (1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 6.0)      # loadings are designed for these blurs (on ../../sim/sim.py's camera, 3 dB of safety)
RATES = (0.92, 0.88, 0.84, 0.8, 0.76, 0.72, 0.68, 0.64, 0.6, 0.55, 0.5, 0.45, 0.4, 0.35, 0.3, 0.25, 0.2)
KEEPS = 0.93                                             # the error-correcting code keeps about this much of what the guesses carry (E24)
BUDGET = 600                                             # seconds before a search stops to be run again
TONES = {'plain': lambda ph, a: pretend.decode(a * 255).astype(np.float64),        # the sRGB rule only, as check.load
         'patches': lambda ph, a: ph.tone_patches(a),                              # learnt from the grey patches under the code
         'told': lambda ph, a: shoot.tone_told(a)}                                 # told the phone's curve exactly
START = time.time()


def tables():
    path = os.path.join(RESULTS, 'tables.json')
    if not os.path.exists(path):
        os.makedirs(RESULTS, exist_ok=True)
        out = {}
        for b in DESIGNS:
            t = trial.design(M, b, back_db=3.0)
            out[str(b)] = dict(table=t.tolist(), coded_bits=wave.Plan(N, t).nbits)
            print('designed for blur', b, 'coded bits', out[str(b)]['coded_bits'], flush=True)
        json.dump(out, open(path, 'w'))
    return {float(k): np.array(v['table']) for k, v in json.load(open(path)).items()}


def load(name):
    path = os.path.join(PARTS, name + '.json')
    return json.load(open(path)) if os.path.exists(path) else {}


def save(name, part):
    os.makedirs(PARTS, exist_ok=True)
    json.dump(part, open(os.path.join(PARTS, name + '.json'), 'w'), indent=1)


def effects(blur):
    """One code (designed for this blur, four fifths data), photographed with one new thing added at a time.  For each,
    how much the reader's soft guesses carry.  No error correction is run here: this is a measure, not a decode."""
    T = tables()
    plan, data, coded, pic = shoot.make(T[blur], int(wave.Plan(N, T[blur]).nbits * 0.8 / 8) - 32, 1)
    numbers = shoot.page(pic)
    rows = []

    def add(what, y):
        c = shoot.carried(y, plan, coded)
        rows.append(dict(what=what, share=c['share'], kb=c['kb']))
        print(f"blur {blur}  {what:74s} {c['kb']:6.1f} KB in the guesses", flush=True)

    add("the camera of ../trial.py (sim.py), exact light", trial.photograph(pic, M, blur, 0.02, 0.02, 101))
    add("the camera of ../trial.py (sim.py), drawn as numbers 0 to 255", trial.photograph(shoot.to_light(shoot.to_page(pic)), M, blur, 0.02, 0.02, 101))
    ph = shoot.Photo(numbers, blur, 'exact', seed=101, m=M, extra=shoot.FLAT)
    add("pretend.py RAW, square on, a plain lens", ph.cells(ph.raw(), flatten=False))
    ph.clean()
    ph = shoot.Photo(numbers, blur, 'exact', seed=101, m=M)
    raw = ph.raw()
    add("pretend.py RAW, tipped, lens bends and darkens (its defaults); corners left dark", ph.cells(raw, flatten=False))
    add("pretend.py RAW, its defaults; dark corners taken out  [= case (a)]", ph.cells(raw))
    im, size = ph.processed('.png', sharpen=0.0, contrast=0.0)
    add("ordinary photo, no sharpening, no extra contrast, saved without loss (PNG), sRGB rule undone", ph.cells(TONES['plain'](ph, im)))
    im, size = ph.processed('.png', contrast=0.0)
    add("  + sharpening 0.6", ph.cells(TONES['plain'](ph, im)))
    im, size = ph.processed('.png')
    add("  + contrast 0.8, curve told to the reader", ph.cells(TONES['told'](ph, im)))
    add("  + contrast 0.8, curve learnt from the grey patches", ph.cells(TONES['patches'](ph, im)))
    add("  + contrast 0.8, curve not undone (sRGB rule only)", ph.cells(TONES['plain'](ph, im)))
    for ext in ('.heic', '.jpg'):
        im, size = ph.processed(ext)
        for tone in ('told', 'patches', 'plain'):
            add(f"  saved as {ext} quality 92 ({size / 1e6:.1f} MB), curve {tone}" + ("  [= case (b)]" if tone == 'patches' else ''), ph.cells(TONES[tone](ph, im)))
    ph.clean()
    for screen, words in (('exact2', 'cells drawn 2 x 2 on exact pixels'), ('usual', 'cells drawn 2 x 2, the Mac shrinks to 0.8707  [= case (c)]')):
        ph = shoot.Photo(numbers, blur, screen, seed=101, m=M)
        add(f"pretend.py RAW, {words}", ph.cells(ph.raw()))
        if screen == 'usual':
            for ext in ('.heic', '.jpg'):
                im, size = ph.processed(ext)
                add(f"  the same, saved as {ext} ({size / 1e6:.1f} MB), curve learnt from the patches", ph.cells(TONES['patches'](ph, im)))
        ph.clean()
    save(f'effects-{blur}', dict(blur=blur, m=M, coded_bits=plan.nbits, designed_for=blur, rows=rows, simulation=True))


def cells_for(ph, reading):
    if reading == 'raw':
        return ph.cells(ph.raw())
    im, size = ph.processed('.' + reading)
    return ph.cells(TONES['patches'](ph, im))


def search(screen, blur):
    """For RAW, HEIC and JPG: probe a few loadings, take the one whose guesses carry most, then make and read real
    codes at smaller and smaller sizes until two with different bytes and noise both come back whole."""
    T = tables()
    name = f'search-{screen}-{blur}'
    part = load(name) or dict(screen=screen, blur=blur, m=M, probes={}, trials={}, simulation=True)
    readings = ('raw', 'heic', 'jpg')
    out_of_time = lambda: time.time() - START > BUDGET

    def probe(d):
        """One photo of a code with loading d: what each reading's guesses carry."""
        key = str(d)
        if key not in part['probes']:
            plan, data, coded, pic = shoot.make(T[d], int(wave.Plan(N, T[d]).nbits * 0.6 / 8) - 32, 1)
            ph = shoot.Photo(shoot.page(pic), blur, screen, seed=900, m=M)
            part['probes'][key] = {r: shoot.carried(cells_for(ph, r), plan, coded) for r in readings}
            part['probes'][key]['coded_bits'] = plan.nbits
            ph.clean()
            save(name, part)
            print(f"{screen} blur {blur}: loading designed for blur {d}: " + ', '.join(f"{r} {part['probes'][key][r]['kb']:.1f} KB" for r in readings), flush=True)
        return part['probes'][key]

    def attempt(d, rate, seed, reading):
        key = f'{d}/{rate}/{seed}/{reading}'
        if key not in part['trials']:
            nbytes = int(wave.Plan(N, T[d]).nbits * rate / 8) - 32
            plan, data, coded, pic = shoot.make(T[d], nbytes, seed)
            ph = shoot.Photo(shoot.page(pic), blur, screen, seed=100 + seed, m=M)
            r = shoot.read(cells_for(ph, reading), plan, data, coded)
            ph.clean()
            part['trials'][key] = dict(r, bytes=nbytes)
            save(name, part)
            print(f"{screen} blur {blur} {reading}: loading {d}, {nbytes} bytes (code {rate:.2f} data), bytes and noise no. {seed}: whole {r['whole']}, {r['passes']} passes  [{time.time() - START:.0f} s]", flush=True)
        return part['trials'][key]['whole']

    def both(d, rate, reading):
        return attempt(d, rate, 1, reading) and attempt(d, rate, 2, reading)

    # the loadings to probe: designed for this blur and the softer ones, until the carried KB stops rising for every reading
    ds = [d for d in DESIGNS if d >= blur]
    best = {}
    for i, d in enumerate(ds):
        if out_of_time(): return False
        p = probe(d)
        for r in readings:
            if r not in best or p[r]['kb'] > best[r][1]:
                best[r] = (d, p[r]['kb'], p[r]['share'], i)
        if i >= 1 and all(best[r][3] < i for r in readings):
            break
    part['chosen'] = {r: dict(designed_for=best[r][0], guesses_kb=best[r][1]) for r in readings}
    for r in readings:
        d, _, share, _ = best[r]
        want = share * KEEPS
        i = max([k for k, rate in enumerate(RATES) if rate > want] or [0])          # the first size the guesses say is just too big
        while True:                                                                 # down until both come back whole
            if out_of_time(): return False
            if both(d, RATES[i], r): break
            i += 1
            if i == len(RATES): break
        while i > 0 and i < len(RATES):                                             # and make sure the next size up was tried
            if out_of_time(): return False
            if both(d, RATES[i - 1], r): i -= 1
            else: break
        part.setdefault('found', {})[r] = None if i == len(RATES) else dict(designed_for=d, rate=RATES[i], bytes=part['trials'][f'{d}/{RATES[i]}/1/{r}']['bytes'])
        save(name, part)
    part['done'] = True
    save(name, part)
    return True


def report():
    was = {1.5: (88761, 89072), 2.5: (54530, 56189), 3.5: (36173, 36203)}       # ../results/trial.txt at 3.5 camera pixels: 3 dB of safety, and the best
    L = ['Wave codes through research/chart/pretend.py: drawn as the numbers a page writes, photographed as RAW and as an ordinary photo.',
         'SIMULATION ONLY.  No real photo is in this.  3.5 camera pixels to a cell at the middle, noise 2%, screen unevenness 2%.',
         'The picture is 375 cells wide (the code, with its margin of 6) and 387 tall (a strip of sixteen grey patches under it).',
         "The reader is TOLD where each cell lands in the photo (pretend.py's camera run backwards, geometry.py).  It is not told the",
         'tone curve (it learns it from the grey patches) or how dark the corners are (it fits a smooth surface to the code).', '',
         'PART 1.  THE BIGGEST CODE THAT CAME BACK WHOLE (simulated; real codes, bytes checked by SHA-256)', '',
         'For each case a few loadings are probed with one photo each and the most promising is used.  Then codes are made and read',
         'at smaller and smaller sizes (about 5% apart) until two, with different bytes and different noise, both come back whole.',
         '"was": ../results/trial.txt, the same code on the bare camera of sim.py with exact light (3 dB design / best of its two).',
         '(a) RAW .dng   (b) ordinary photo: sharpening 0.6, contrast 0.8, quality 92   (c) the Mac shrinks what the page drew to 0.8707.', '',
         f"{'screen':28s} {'blur':>4} {'photo':>6} | {'loading for blur':>16} {'code is data':>12} {'bytes':>7} {'whole':>5} | {'next size up':>22} | {'was':>15} {'of was':>7}"]
    summary = []
    for screen, words in (('exact', 'exact pixels, cell = 1 px'), ('usual', '(c) Mac usual, cell 2x2 px')):
        for blur in (1.5, 2.5, 3.5):
            part = load(f'search-{screen}-{blur}')
            if not part.get('done'):
                L.append(f"{words:28s} {blur:4.1f}   (not finished)")
                continue
            for r, tag in (('raw', '(a)'), ('heic', '(b)'), ('jpg', '(b)')):
                f = part['found'][r]
                if f is None:
                    L.append(f"{words:28s} {blur:4.1f} {r:>6} | nothing came back whole down to a code that is {RATES[-1]} data")
                    summary.append(dict(screen=screen, blur=blur, photo=r, bytes=0))
                    continue
                d, rate = f['designed_for'], f['rate']
                i = RATES.index(rate)
                up = ''
                if i > 0:
                    ups = [part['trials'].get(f'{d}/{RATES[i - 1]}/{s}/{r}') for s in (1, 2)]
                    ups = [u for u in ups if u]
                    up = f"{ups[0]['bytes']} bytes: {sum(u['whole'] for u in ups)}/{len(ups)}" if ups else 'not tried'
                L.append(f"{words:28s} {blur:4.1f} {r:>6} | {d:16.1f} {rate:12.2f} {f['bytes']:7d} {'2/2':>5} | {up:>22} | {was[blur][0]:>7}/{was[blur][1]:<7} {f['bytes'] / was[blur][1]:7.0%}")
                summary.append(dict(screen=screen, blur=blur, photo=r, designed_for=d, rate=rate, bytes=f['bytes'], next_size_up=up, was=was[blur], share_of_was=f['bytes'] / was[blur][1],
                                    probes=part['probes'], simulation=True))
        L.append('')
    L += ['"2/2": both codes came back whole.  "next size up": how many of the codes tried at the next size came back (when the first',
          'did not, the second was not made).', '',
          'PART 2.  WHAT EACH NEW EFFECT COSTS (simulated; a measure of the soft guesses, not a decode)', '',
          'One code for each blur, designed for that blur, photographed once with one thing added at a time.  The figure is how much',
          "the reader's soft guesses carry, in KB: coded bits x the share of a bit each guess really holds.  A code that decodes can be",
          f"about {KEEPS} of that (E24).  One photo each, so differences under about 0.3 KB mean nothing.", '']
    eff = {}
    for blur in (1.5, 2.5, 3.5):
        part = load(f'effects-{blur}')
        if not part:
            L.append(f'blur {blur}: not run')
            continue
        eff[blur] = part
        base = part['rows'][0]['kb']
        L.append(f"Blur {blur}: {part['coded_bits']} coded bits.")
        L.append(f"   {'':96s} {'KB':>6} {'of the first row':>17}")
        for row in part['rows']:
            L.append(f"   {row['what']:96s} {row['kb']:6.1f} {row['kb'] / base:17.1%}")
        L.append('')
    text = '\n'.join(L)
    print(text)
    open(os.path.join(RESULTS, 'photo.txt'), 'w').write(text + '\n')
    json.dump(dict(simulation=True, m=M, biggest_whole=summary, effects=eff), open(os.path.join(RESULTS, 'photo.json'), 'w'), indent=1)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'tables':
        tables()
    elif cmd == 'effects':
        effects(float(sys.argv[2]))
    elif cmd == 'search':
        print('done' if search(sys.argv[2], float(sys.argv[3])) else 'out of time: run again to go on', flush=True)
    elif cmd == 'report':
        report()
