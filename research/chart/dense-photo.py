#!/usr/bin/env python3
"""The project's own dense-code reader on this folder's pretend photos.  SIMULATION ONLY.

On 22 December 2026 a real iPhone opened a dense code with 9-bit cells 3 page pixels wide only at the third press,
and did not open one with cells 2 wide (E17 in ../log.md).  This folder's model says such cells carry over 8 of
their 9 bits in an ordinary photo (E18).  So is the model's photo too good, or does the reader lose what the photo
holds?  This makes the four dense codes the phone was shown that day with tools/dense.js (the same sizes, made-up
bytes), photographs each with pretend.py, the pretend camera that check.py was tested on, and reads the photos
with the decoder in tools/dense.js, which Dense.swift in the iPhone app follows step for step.

Part 1: every code, at both display settings, held three ways.  Each photo is read twice.  "As on the day": the
whole photo shrunk to 2,400 pixels on its longer side and, if that does not read, to 1,400, which is what the app
did then (DensePicture.swift at commit 12dc9ac).  "Full size": the photo as it is, which is the most that cutting
the code out before shrinking (the app since commit 50f93c7) could give.

Part 2: the two codes with 9-bit cells again, with more and more blur in the pretend lens, to find how soft the
photo has to be before they stop opening.  Beside each, check.py's reading of the test picture with cells of the
same size, from the same distance, with the same blur: how many bits the 9-bit kind of cell carried there.  That
ties "opened or not" to bits a cell.  The last columns are the test picture with cells one page pixel wide at that
blur, which is the size 100 KB needs.

    python3 dense-photo.py        about ten minutes -> results/dense-photo/dense-photo.txt and .json

Not known, and guessed here: what the MacBook's display was set to (both settings are tried in part 1), how far
away the phone was (17 and 21 cm are tried in part 1), and how big the still was that the app was given
(12 megapixels is assumed).
"""
import json, os, subprocess, sys, tempfile
from multiprocessing import get_context

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RESULTS = os.path.join(HERE, 'results', 'dense-photo')
HELPER = os.path.join(HERE, 'dense-photo.js')
SHRINK = 2560 / 2940                      # a 13-inch MacBook Air at its usual setting: real pixels for each pixel drawn
NEAR = {3: 10.0, 2: 6.75, 1: 3.5}         # camera pixels to a cell from 17 cm at the usual setting, by page pixels to a cell
DAY = (2400, 1400)                        # the longer sides the app shrank its picture to, first and second try
BLUR = 1.5                                # the lens blur of every other pretend photo in this folder, in camera pixels
BLURS = (1.5, 2.5, 3.5, 4.5, 6.0, 8.0)    # part 2
DENSE = 6                                 # where "512 colours, as dense codes" is in the test picture's list of kinds

# What it stood for, bytes, cells across the data square, bits a colour, page pixels to a cell, what the real iPhone
# did.  The sizes are those of the colour page as built at commit 12dc9ac (tools/build-site.js there).  The whole code
# is 8 cells wider than its data square, for the frame.
CODES = [
    ('Orbit Plus, 3 bits a cell', 2556, 109, 1, 3, 'opened at the first press'),
    ('Orbit Plus, 6 bits a cell', 2556, 86, 2, 3, 'opened at the first press'),
    ('Orbit Plus, 9 bits a cell', 2556, 70, 3, 3, 'opened at the third press'),
    ('Plus Arcade, 9 bits a cell', 16751, 171, 3, 2, 'did not open'),
]
SCREENS = [('usual', SHRINK), ('exact', 1.0)]
# how the phone was held: in words, camera pixels against 17 cm, degrees turned, degrees tipped two ways, cells off-centre
HOLDS = [
    ('17 cm, nearly square on', 1.0, 1.5, (4.0, -3.0), (6.0, -4.0)),
    ('17 cm, tipped more', 1.0, -4.0, (-7.0, 6.0), (-9.0, 7.0)),
    ('21 cm, nearly square on', 0.8, 0.5, (2.0, 2.0), (0.0, 0.0)),
]
# pretend.py's arguments for the test picture with cells of each size, at the usual setting
PICTURE = {3: ['--cells', '250', '--sub', '6', '--page', '3'], 2: ['--sub', '4', '--page', '2'], 1: ['--sub', '2']}


def node(*args):
    return json.loads(subprocess.run(['node', HELPER] + [str(a) for a in args], check=True, capture_output=True, text=True).stdout)


def code(job):
    """A pretend ordinary photo of one dense code, read by the decoder in tools/dense.js."""
    _, c, s, h, blur, folder = job
    import numpy as np
    from PIL import Image
    import pillow_heif
    import pretend
    pillow_heif.register_heif_opener()
    name, length, n, bits, page, _ = CODES[c]
    tag = f'{c}-{s}-{h}-{blur}'
    cells_file = os.path.join(folder, f'code-{tag}')
    made = node('encode', n, bits, length, 100 + c, cells_file)
    T = made['T']
    cells = np.frombuffer(open(cells_file, 'rb').read(), np.uint8).reshape(T, T, 3)
    m = NEAR[page] * SCREENS[s][1] / SHRINK * HOLDS[h][1]     # at the exact setting a cell is bigger on the glass
    photo = os.path.join(folder, f'photo-{tag}.heic')
    # An ordinary photo as pretend.py makes it: sharpened, extra contrast, colour at half sharpness, HEIC.
    args = pretend.arguments().parse_args([photo, '--sub', str(2 * page), '--page', str(page), '--rescale', f'{SCREENS[s][1]:.4f}', '--m', f'{m:.4f}', '--blur', str(blur),
                                           '--contrast', '0.8', '--rotate', str(HOLDS[h][2]), '--tilt', *map(str, HOLDS[h][3]), '--shift', *map(str, HOLDS[h][4]),
                                           '--seed', str(1000 + 100 * c + 10 * s + h)])
    pretend.pretend(args, rgb=cells)
    im = Image.open(photo).convert('RGB')

    def read(side):
        k = side / max(im.size) if side else 1
        small = im if k >= 1 else im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)   # the app: CILanczosScaleTransform
        raw = photo + f'.{side}.rgb'
        open(raw, 'wb').write(small.tobytes())
        got = node('decode', raw, small.width, small.height, cells_file)
        os.remove(raw)
        return dict(got, side=max(small.size), pixels_to_a_cell=m * min(k, 1))

    day = [read(DAY[0])]
    if not day[0]['read']:
        day.append(read(DAY[1]))
    full = read(0)
    os.remove(photo)
    return dict(what='code', code=name, bytes=length, data_cells_across=n, cells_across_with_frame=T, bits_a_cell=3 * bits, page_pixels_to_a_cell=page, spare=made['spare'],
                rate=made['rate'], real_iphone=CODES[c][5], screen=SCREENS[s][0], held=HOLDS[h][0], blur=blur, camera_pixels_to_a_cell=m, as_on_the_day=day, full_size=full,
                simulation=True)


def picture(job):
    """A pretend ordinary photo of the test picture at the usual setting, read by check.py."""
    _, page, blur, folder = job
    import check
    photo = os.path.join(folder, f'picture-{page}-{blur}.heic')
    subprocess.run([sys.executable, os.path.join(HERE, 'pretend.py'), photo, '--rescale', f'{SHRINK:.4f}', '--m', str(NEAR[page]), '--blur', str(blur), '--contrast', '0.8']
                   + PICTURE[page], check=True, stdout=subprocess.DEVNULL)
    found = check.check(photo, os.path.join(folder, 'out'), say=lambda *a: None, picture=False)
    os.remove(photo)
    if 'failed' in found:
        return dict(what='picture', page_pixels_to_a_cell=page, blur=blur, failed=found['failed'], simulation=True)
    k, h, f = found['carried']['kinds'], found['headline']['half'], found['headline']['few']
    return dict(what='picture', page_pixels_to_a_cell=page, blur=blur, camera_pixels_to_a_cell=NEAR[page], simulation=True,
                nine_bit_cell=dict(half=k[DENSE]['half']['bits_per_cell'], few=k[DENSE]['few']['bits_per_cell']),
                best=dict(half=h['bits_per_cell'], few=f['bits_per_cell'], kilobytes_half=h['kilobytes']['375x375'], kilobytes_few=f['kilobytes']['375x375']),
                blur_found=found['sharpness'].get('blur_camera_pixels') if isinstance(found.get('sharpness'), dict) else None)


def one(job):
    return code(job) if job[0] == 'code' else picture(job)


if __name__ == '__main__':
    jobs = [('code', c, s, h, BLUR) for c in range(len(CODES)) for s in range(len(SCREENS)) for h in range(len(HOLDS))]
    jobs += [('code', c, 0, 0, b) for c in (2, 3) for b in BLURS if b != BLUR]
    jobs += [('picture', page, b) for page in (3, 2, 1) for b in BLURS]
    with tempfile.TemporaryDirectory() as tmp, get_context('spawn').Pool(4) as pool:
        got = pool.map(one, [j + (tmp,) for j in jobs])
    codes, pictures = [g for g in got if g['what'] == 'code'], {(g['page_pixels_to_a_cell'], g['blur']): g for g in got if g['what'] == 'picture'}
    pc = lambda r: f"{100 * r['raw'][0]:5.1f}%" if r['raw'] else '     -'
    said = lambda r: 'read' if r['read'] else 'WRONG BYTES' if r['wrong'] else 'not read'
    how = lambda d: said(d) + (f" at {d['side']:,}" if d['read'] else '')
    lines = ["The project's own dense-code reader on this folder's pretend photos.  SIMULATION ONLY.", '',
             'Dense codes of the four sizes a real iPhone was shown on 22 December 2026 (E17), made with tools/dense.js from made-up',
             'bytes, photographed by pretend.py as an ordinary photo of a 13-inch MacBook Air (12 megapixels, HEIC, sharpened, extra',
             'contrast, colour at half sharpness) and read by the decoder in tools/dense.js, which Dense.swift follows step for step.',
             '"as on the day": the whole photo shrunk to 2,400 pixels on its longer side, then to 1,400 if that did not read, as the',
             'app did then.  "full size": the photo as it is.  "wrong before mending": the share of the code\'s bits the reader had',
             'wrong before error correction, at its first pass.  "pixels": to a cell, in the picture the reader was given.', '',
             f'PART 1.  Lens blur {BLUR} camera pixels, as in every other pretend photo in this folder.', '']
    for c, (name, length, n, bits, page, phone) in enumerate(CODES):
        mine = [g for g in codes if g['code'] == name and g['blur'] == BLUR]
        lines += [f"{name}: {length:,} bytes, {n + 8} cells across with its frame, cells {page} page pixels wide, {mine[0]['spare']:.1%} of it spare.  The real iPhone: {phone}.",
                  f"   {'screen':8s}{'phone held':26s}{'as on the day':>15s}{'pixels':>8s}{'wrong before':>14s}{'':4s}{'full size':>15s}{'pixels':>8s}{'wrong before':>14s}",
                  f"   {'':34s}{'':>15s}{'':>8s}{'mending':>14s}{'':4s}{'':>15s}{'':>8s}{'mending':>14s}"]
        for g in mine:
            d, f = g['as_on_the_day'][-1], g['full_size']
            lines.append(f"   {g['screen']:8s}{g['held']:26s}{how(d):>15s}{d['pixels_to_a_cell']:8.1f}{pc(g['as_on_the_day'][0]):>14s}{'':4s}{said(f):>15s}{f['pixels_to_a_cell']:8.1f}{pc(f):>14s}")
        lines.append(f"   read in {sum(g['as_on_the_day'][-1]['read'] for g in mine)} of {len(mine)} as on the day, {sum(g['full_size']['read'] for g in mine)} of {len(mine)} at full size")
        lines.append('')
    lines += ['PART 2.  More blur.  The usual display setting, 17 cm, nearly square on.  Codes read as on the day.  "9-bit cell": what',
              'check.py says the 9-bit kind of cell carried in the test picture with cells of the same size, from the same distance,',
              'with the same blur (bits a cell: reader told half the cells / reader told 6%).  A code with half of it spare asks each',
              'cell for 4.5 bits of app, and one with 43.8% spare for 5.06.  The last columns: the test picture with cells 1 page',
              'pixel wide at 3.5 camera pixels to a cell, the best kind of cell, and the KB that makes in 375 x 375 page pixels.', '',
              f"   {'blur':>5s}{'':3s}{'Orbit Plus, 9 bits, cells 3 wide':40s}{'':3s}{'Plus Arcade, 9 bits, cells 2 wide':40s}{'':3s}{'cells 1 page pixel wide':28s}",
              f"   {'':>5s}{'':3s}{'code':15s}{'wrong':>8s}{'9-bit cell':>15s}{'':5s}{'code':15s}{'wrong':>8s}{'9-bit cell':>15s}{'':5s}{'best bits':>10s}{'KB':>5s}{'few':>8s}{'KB':>5s}"]
    for b in BLURS:
        row = f"   {b:5.1f}{'':3s}"
        for c in (2, 3):
            g = [x for x in codes if x['code'] == CODES[c][0] and x['blur'] == b and x['screen'] == 'usual' and x['held'] == HOLDS[0][0]][0]
            p = pictures[(CODES[c][4], b)]
            cell = 'failed' if 'failed' in p else f"{p['nine_bit_cell']['half']:.2f} / {p['nine_bit_cell']['few']:.2f}"
            row += f"{how(g['as_on_the_day'][-1]):15s}{pc(g['as_on_the_day'][0]):>8s}{cell:>15s}{'':5s}"
        p = pictures[(1, b)]
        row += 'failed' if 'failed' in p else f"{p['best']['half']:10.2f}{p['best']['kilobytes_half']:5.0f}{p['best']['few']:8.2f}{p['best']['kilobytes_few']:5.0f}"
        lines.append(row)
    wrong = sum(r['wrong'] for g in codes for r in g['as_on_the_day'] + [g['full_size']])
    lines += ['', f"Readings that gave the wrong bytes without saying so: {wrong}."]
    print('\n'.join(lines))
    os.makedirs(RESULTS, exist_ok=True)
    open(os.path.join(RESULTS, 'dense-photo.txt'), 'w').write('\n'.join(lines) + '\n')
    json.dump(got, open(os.path.join(RESULTS, 'dense-photo.json'), 'w'), indent=1)
