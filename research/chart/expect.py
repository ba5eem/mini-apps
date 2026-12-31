#!/usr/bin/env python3
"""What the model expects of the first real photos, written down before they are taken.  SIMULATION ONLY.

The first photos (../photos/README.md, rows 1 to 3) will be of a 13-inch MacBook Air: at its usual display
setting, which re-scales what a page draws, and at the setting that doesn't; with cells 1, 2 and 3 page pixels
wide; saved as the phone saves them (HEIC) and as RAW.  This makes a pretend photo of each with pretend.py and
reads it with check.py, so that when the real photos come there is a figure to hold them against that was not
chosen afterwards.

How many camera pixels a cell gets depends on how close the phone is held, which nobody knows yet, so each case
is made at a few distances.  An iPhone's main camera (26 mm in 35 mm terms, 4,032 x 3,024 pixels) sees a strip
about as wide as its distance across the short side of the photo.  So at 1x, from 15 to 20 cm, a cell one page
pixel wide gets about 3 to 4 camera pixels at the usual setting (the picture is 74 mm wide) and 3.4 to 4.6 at the
exact one (85 mm).  At 2x it gets twice that, if the phone's 2x is as sharp as its 1x, which the model takes on
trust.  The two bigger pictures are 148 mm wide and have to be photographed from about 17 cm to fit: about 7
camera pixels to a cell 2 page pixels wide, and 10 to one 3 wide.

The last two rows are not photos anyone will take.  They are the same two pretend photos of the bigger cells,
shrunk as the iPhone app's dense reader shrank its picture on the day a real phone tried dense codes (E17 in
../log.md): the whole photo made 2,400 pixels on its longer side (DensePicture.swift at commits aea72de and
12dc9ac).  They say what that reader had to work with, if the still it was given was a 12-megapixel photo taken
from about 17 cm.  Neither is known.

    python3 expect.py        about ten minutes -> results/v2/expect.txt and .json

The model is the one in pretend.py.  It has been too kind before (../sim/README.md), it guesses how a Mac blends
pixels when it re-scales, and its "ordinary photo" is a plain sharpen, tone curve and HEIC save, not what an
iPhone really does.  The real photos have the last word.
"""
import json, os, subprocess, sys, tempfile
from multiprocessing import get_context

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
# Results are kept by the version of the test picture they were made with, so a new version never overwrites them.
RESULTS = os.path.join(HERE, 'results', 'v2')
SHRINK = 2560 / 2940                      # a 13-inch MacBook Air at its usual setting: real pixels for each pixel drawn

APP = 2400                                # the longer side of the picture the app's dense reader worked on, 22 December 2026
THREE = ['--cells', '250', '--sub', '6', '--page', '3', '--rescale', f'{SHRINK:.4f}']
TWO = ['--sub', '4', '--page', '2', '--rescale', f'{SHRINK:.4f}']

# row of ../photos/README.md, in words, pretend.py's arguments for the picture, camera pixels to a cell to try,
# and the longer side to shrink the ordinary photo to before it is read (0: don't)
ROWS = [
    ('1', 'usual setting, cells 1 page pixel wide', ['--sub', '2', '--rescale', f'{SHRINK:.4f}'], (3.0, 3.5, 4.0, 6.0, 7.0), 0),
    ('2', 'usual setting, 250 cells 3 page pixels wide', THREE, (10.0,), 0),
    ('2', 'usual setting, cells 2 page pixels wide', TWO, (6.75,), 0),
    ('3', 'exact setting, cells 1 page pixel wide', ['--sub', '2'], (3.5, 4.0, 4.5, 7.0), 0),
    ('app', f'cells 3 wide, shrunk to {APP:,} as the app did', THREE, (10.0,), APP),
    ('app', f'cells 2 wide, shrunk to {APP:,} as the app did', TWO, (6.75,), APP),
]
KINDS = (('64', (1, 2, 3)), ('512', (4, 5, 6)), ('4,096', (7, 8, 9)))      # where each number of colours is in the picture's list
DENSE = 6                                                                  # "512 colours, as dense codes": a dense code's 9-bit cell


def one(job):
    row, words, args, m, end, shrink, folder = job
    import check
    path = os.path.join(folder, f"{row}-{words.replace(' ', '-').replace(',', '')}-{m}.{end}")
    subprocess.run([sys.executable, os.path.join(HERE, 'pretend.py'), path, '--m', str(m)] + args + (['--contrast', '0.8'] if end == 'heic' else []),
                   check=True, stdout=subprocess.DEVNULL)
    if shrink:                            # the app: CILanczosScaleTransform on the whole photo, then read
        from PIL import Image
        import pillow_heif
        pillow_heif.register_heif_opener()
        im = Image.open(path).convert('RGB')
        k = shrink / max(im.size)
        path = path[:-len(end)] + 'shrunk.png'
        im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS).save(path)
    return row, words, m, end, check.check(path, os.path.join(folder, 'out'), say=lambda *a: None, picture=False)


if __name__ == '__main__':
    import check
    if not RESULTS.endswith(f'v{check.VERSION}'):
        sys.exit(f'check.py reads version {check.VERSION} of the test picture: change RESULTS so that the old results are kept.')
    jobs = [(row, words, args, m, end, shrink) for row, words, args, ms, shrink in ROWS for m in ms for end in (('heic',) if shrink else ('heic', 'dng'))]
    with tempfile.TemporaryDirectory() as tmp, get_context('spawn').Pool(4) as pool:
        got = pool.map(one, [j + (tmp,) for j in jobs])
    lines = ['What the model expects of the first real photos.  SIMULATION ONLY, written before any real photo was taken.', '',
             'Pretend photos of a 13-inch MacBook Air, read by check.py.  "usual": the Mac shrinks what the page drew to 0.8707',
             'of its size, blending pixels (how is a guess).  "exact": every pixel the page drew is one real pixel.  HEIC: a plain',
             "version of a phone's processing (sharpened, extra contrast, colour kept at half sharpness, lossy).  RAW: what the",
             'sensor saw.  Bits a cell are the best of the three ways of spacing the levels, for the reader that learnt from half',
             'the cells; "few" is the reader told 6% of them.  "9-bit" is the kind of cell a dense code uses at 9 bits a cell (512',
             'colours, evenly spaced in the number a page writes).  KB is for a picture 375 x 375 page pixels made of such cells.',
             f'Rows "app": the ordinary photo of row 2 shrunk to {APP:,} pixels on its longer side before it was read, as the iPhone',
             "app's dense reader shrank its picture on 22 December 2026.  The pixels to a cell are then those of the shrunken picture.", '',
             f"{'row':5s}{'screen and cells':45s}{'saved':6s}{'camera px':>10s}{'':3s}{'64':>6s}{'512':>7s}{'4,096':>7s}{'9-bit':>7s}{'best':>8s}{'KB':>6s}{'':3s}{'few':>6s}{'KB':>6s}{'':3s}{'9-bit, few':>10s}",
             f"{'':56s}{'to a cell':>10s}"]
    record = []
    for row, words, m, end, found in got:
        saved = 'HEIC' if end == 'heic' else 'RAW'
        if 'failed' in found:
            lines.append(f"{row:5s}{words:45s}{saved:6s}{m:10.2f}   FAILED: {found['failed']}")
            record.append(dict(row=row, picture=words, saved=saved, camera_pixels_to_a_cell=m, simulation=True, failed=found['failed']))
            continue
        k, h, f = found['carried']['kinds'], found['headline']['half'], found['headline']['few']
        best = lambda who, which: max(k[i][who]['bits_per_cell'] for i in which)
        lines.append(f"{row:5s}{words:45s}{saved:6s}{found['geometry']['camera_pixels_to_a_cell']['middle']:10.2f}{'':3s}"
                     + ''.join(f"{best('half', which):{w}.2f}" for (name, which), w in zip(KINDS, (6, 7, 7))) + f"{k[DENSE]['half']['bits_per_cell']:7.2f}"
                     + f"{h['bits_per_cell']:8.2f}{h['kilobytes']['375x375']:6.0f}{'':3s}{f['bits_per_cell']:6.2f}{f['kilobytes']['375x375']:6.0f}{'':3s}{k[DENSE]['few']['bits_per_cell']:10.2f}"
                     + ('' if found['picture']['share_in_photo'] == 1 else f"   (only {found['picture']['share_in_photo']:.0%} of the picture was in the photo)"))
        record.append(dict(row=row, picture=words, saved=saved, shrunk_to=APP if row == 'app' else None,
                           camera_pixels_to_a_cell=found['geometry']['camera_pixels_to_a_cell']['middle'], simulation=True,
                           best=dict(half=h, few=f), kinds=[dict(name=e['name'], half=e['half']['bits_per_cell'], few=e['few']['bits_per_cell']) for e in k], in_words=found['in_words']))
    lines += ['', '100 KB in a 375 x 375 picture needs 7.27 bits a cell with cells 1 page pixel wide.  With cells 2 wide it would',
              'need 29, and with cells 3 wide 65, and no cell here can carry more than 12.']
    print('\n'.join(lines))
    os.makedirs(RESULTS, exist_ok=True)
    open(os.path.join(RESULTS, 'expect.txt'), 'w').write('\n'.join(lines) + '\n')
    json.dump(record, open(os.path.join(RESULTS, 'expect.json'), 'w'), indent=1)
