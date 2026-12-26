#!/usr/bin/env python3
"""Tests check.py before any real photo exists.  SIMULATION ONLY.

It makes pretend photos of the test picture with pretend.py, where everything is known (how big, how blurred, what
the lens and sensor do), runs check.py on each as if it were a real photo, and compares:

  - what check.py says each kind of cell carried, with the same screen and camera simulated directly by
    research/sim/sim375.py, which never makes a photo and so needs none of check.py's finding and straightening;
  - what check.py says about the photo (size, blur, colour, bands, blown-out white) with what was pretended.

It also checks that check.py refuses things that are not photos of the picture, copes with a corner mark it
cannot read and with a picture that runs off the photo's edge, and notices a file that says where it was taken.

    python3 selftest.py              all cases, about a quarter of an hour on four cores -> results/v2/selftest.txt and .json
    python3 selftest.py raw jpg      only the named cases (nothing is written to results/)
    python3 selftest.py --keep DIR   keep the pretend photos and check.py's files in DIR

This shows the measuring tool measures what it should on photos made by a model.  It says nothing about what a
real screen and a real camera will do: that is what the tool is for.
"""
import argparse, json, os, shutil, struct, subprocess, sys, tempfile, time
from multiprocessing import get_context

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'sim'))
# Levels and how they are spaced, in the picture's order after "8 colours": a curve (1: evenly in light; 1.6:
# dark-weighted) or 'screen' (evenly in the number a page writes, as dense codes do).
KINDS = [(M, spaced) for M in (4, 8, 16) for spaced in (1.0, 1.6, 'screen')]
# Results are kept by the version of the test picture they were made with, so a new version never overwrites them.
RESULTS = os.path.join(HERE, 'results', 'v2')
HEADS = ['64', '64 dw', '64 dc', '512', '512 dw', '512 dc', '4,096', '4,096 dw', '4,096 dc']
AGREE = 0.2                                                                # bits a cell check.py may differ from the direct simulation

# name, the file to make, pretend.py's arguments, (camera pixels to a cell, blur) for the direct simulation, in words
CASES = [
    dict(name='raw', file='raw.dng', args=[], sim=(5.5, 1.5), words='RAW, 5.5 camera pixels to a cell'),
    dict(name='close', file='close.dng', args=['--m', '7', '--shift', '0', '0', '--tilt', '1', '1'], sim=(7.0, 1.5), words='RAW, 7 camera pixels to a cell'),
    dict(name='cut', file='cut.dng', args=['--m', '8'], sim=(8.0, 1.5), words='RAW, too close: a corner of the picture is cut off'),
    dict(name='tall', file='tall.dng', args=['--tall', '--m', '4.4', '--rotate', '91.5'], sim=(4.4, 1.5), words='RAW, tall picture, phone turned, 4.4 pixels to a cell'),
    dict(name='far', file='far.dng', args=['--m', '3.4'], sim=(3.4, 1.5), words='RAW, 3.4 camera pixels to a cell'),
    dict(name='farther', file='farther.dng', args=['--m', '2.9'], sim=(2.9, 1.5), words='RAW, 2.9 camera pixels to a cell'),
    dict(name='fine', file='fine.dng', args=['--cells', '750', '--m', '2.75'], sim=(2.75, 1.5), words='RAW, 750 cells across, 2.75 pixels to a cell'),
    dict(name='blurred', file='blurred.dng', args=['--blur', '3'], sim=(5.5, 3.0), words='RAW, out of focus (blur 3)'),
    dict(name='double', file='double.dng', args=['--sub', '2'], sim=None, words='RAW, each cell 2 x 2 real screen pixels'),
    dict(name='big', file='big.dng', args=['--sub', '4', '--page', '2', '--m', '7'], sim=None, words='RAW, cells 2 page pixels wide, 7 camera pixels to a cell'),
    dict(name='bigger', file='bigger.dng', args=['--cells', '250', '--sub', '6', '--page', '3', '--m', '10'], sim=None, words='RAW, 250 cells 3 page pixels wide, 10 pixels to a cell'),
    dict(name='exact', file='exact.dng', args=['--sub', '2', '--m', '4.6'], sim=None, words='RAW, a Mac at its exact setting, 4.6 pixels to a cell'),
    dict(name='mac', file='mac.dng', args=['--sub', '2', '--rescale', '0.8707', '--m', '4'], sim=None, words='RAW, that Mac at its usual setting, which re-scales'),
    dict(name='bands', file='bands.dng', args=['--bands', '0.05'], sim=(5.5, 1.5), words='RAW, flicker bands of 5%'),
    dict(name='bright', file='bright.dng', args=['--white', '1.08'], sim=None, words='RAW, white blown out'),
    dict(name='jpg', file='jpg.jpg', args=['--contrast', '0.8'], sim=None, words='ordinary photo (JPEG), sharpened, extra contrast'),
    dict(name='heic', file='heic.heic', args=['--contrast', '0.8'], sim=None, words='ordinary photo (HEIC), sharpened, extra contrast'),
    dict(name='png', file='png.png', args=['--sharpen', '0'], sim=None, words='ordinary photo saved without loss'),
]
WIDE = max(len(c['words']) for c in CASES) + 3


def photo(job):
    """Make one pretend photo and check it.  Returns what was pretended and what check.py found."""
    case, folder = job
    import check
    path = os.path.join(folder, case['file'])
    subprocess.run([sys.executable, os.path.join(HERE, 'pretend.py'), path] + case['args'], check=True, stdout=subprocess.DEVNULL)
    pretended = json.load(open(os.path.splitext(path)[0] + '.json'))
    pretended['out'] = os.path.basename(pretended['out'])
    quiet = lambda *a: None
    found = check.check(path, os.path.join(folder, 'out'), say=quiet, picture=case['name'] == 'raw')
    extra = {}
    if case['name'] == 'raw' and 'failed' not in found:
        # The two ways round a corner mark that cannot be read: corners given by hand (here 12 pixels out), and
        # only three marks.
        rough = [(x + dx, y + dy) for (x, y), (dx, dy) in zip(found['geometry']['corners_in_photo'], ((12, -9), (-10, 12), (-12, 8), (9, -11)))]
        extra['by_hand'] = check.check(path, os.path.join(folder, 'by-hand'), say=quiet, corners=rough, size=(375, 375), picture=False)
        real = check.find_marks
        check.find_marks = lambda img: {k: v for k, v in real(img).items() if k != 'BR'}
        extra['three_marks'] = check.check(path, os.path.join(folder, 'three-marks'), say=quiet, picture=False)
        check.find_marks = real
    return case['name'], pretended, found, extra


def direct(job):
    """The same screen and camera simulated directly, with a reader that looks as far as check.py's."""
    import numpy as np
    import sim375
    m, blur, M, spaced = job
    if spaced == 'screen':                             # the number a page writes, 0 to 255 in even steps, as light
        v = np.round(255 * np.arange(M) / (M - 1)) / 255
        how = dict(levels=np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4))
    else:
        how = dict(gamma=spaced)
    return job, sim375.run(M, m, blur, 0.02, uneven=0.02, N=160, K=13, reach=2.0, **how)['total']


def places(folder):
    """Small files that do and do not say where they were taken (a made-up place: 0 north, 0 east), and what
    check.py makes of each: [file, what it should say, what it said]."""
    import numpy as np
    from PIL import Image
    import pillow_heif
    import check
    pillow_heif.register_heif_opener()
    im = Image.fromarray((np.random.default_rng(2).random((48, 64, 3)) * 255).astype(np.uint8))

    def exif(place):
        e = Image.Exif()
        e[272] = 'Pretend Phone'
        if place:
            g = e.get_ifd(0x8825)
            g[1], g[2], g[3], g[4] = 'N', (0.0, 0.0, 0.0), 'E', (0.0, 0.0, 0.0)
        return e

    def raw_like(order, place):                       # the start of a DNG: a first list of facts, and a GPS list if asked
        first = [(256, 3, 1, 8), (257, 3, 1, 8)] + ([(34853, 4, 1, 8 + 2 + 12 * 3 + 4)] if place else [])
        entry = lambda tag, kind, count, value: struct.pack(order + 'HHI', tag, kind, count) + (struct.pack(order + 'HH', value, 0) if kind == 3 else struct.pack(order + 'I', value))
        body = (b'II' if order == '<' else b'MM') + struct.pack(order + 'HI', 42, 8) + struct.pack(order + 'H', len(first)) + b''.join(entry(*t) for t in first) + struct.pack(order + 'I', 0)
        if place:
            gps = [(1, 2, 2, 0x4E), (2, 5, 3, 0), (3, 2, 2, 0x45), (4, 5, 3, 0)]
            body += struct.pack(order + 'H', len(gps)) + b''.join(struct.pack(order + 'HHII', *t) for t in gps) + struct.pack(order + 'I', 0)
        return body

    out = []
    for place in (True, False):
        name = 'place' if place else 'no-place'
        im.save(os.path.join(folder, name + '.jpg'), exif=exif(place))
        im.save(os.path.join(folder, name + '.heic'), exif=exif(place).tobytes())
        open(os.path.join(folder, name + '.dng'), 'wb').write(raw_like('<', place))
        open(os.path.join(folder, name + '-other-order.dng'), 'wb').write(raw_like('>', place))
        out += [(name + end, place) for end in ('.jpg', '.heic', '.dng', '-other-order.dng')]
    out.append(('not-a-photo.dng', None))
    return [(name, should, check.details(os.path.join(folder, name))[0]['says_where_it_was_taken']) for name, should in out]


def bits(found, who='half'):
    return [k[who]['bits_per_cell'] for k in found['carried']['kinds']]


def main():
    ap = argparse.ArgumentParser(description='Tests check.py on pretend photos. Simulation only.')
    ap.add_argument('cases', nargs='*', help='which cases (default: all): ' + ' '.join(c['name'] for c in CASES))
    ap.add_argument('--keep', help='a folder to keep the pretend photos and results in')
    ap.add_argument('--jobs', type=int, default=4)
    a = ap.parse_args()
    cases = [c for c in CASES if not a.cases or c['name'] in a.cases]
    import check
    if not RESULTS.endswith(f'v{check.VERSION}'):
        sys.exit(f'check.py reads version {check.VERSION} of the test picture: change RESULTS so that the old results are kept.')
    started = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        folder = a.keep or tmp
        os.makedirs(folder, exist_ok=True)
        import numpy as np
        from PIL import Image
        Image.fromarray((np.random.default_rng(1).random((600, 800, 3)) * 255).astype(np.uint8)).save(os.path.join(folder, 'not-the-picture.jpg'))
        open(os.path.join(folder, 'not-a-photo.dng'), 'w').write('not a photo')
        with get_context('spawn').Pool(a.jobs) as pool:            # spawn, not fork: the RAW reader's threads do not survive a fork
            sims = pool.map_async(direct, sorted({(c['sim'][0], c['sim'][1], M, spaced) for c in cases if c['sim'] for M, spaced in KINDS}, key=str))
            photos = pool.map(photo, [(c, folder) for c in cases])
            sims = dict(sims.get())
        wrong = {name: check.check(os.path.join(folder, name), os.path.join(folder, 'out'), say=lambda *x: None, picture=False) for name in ('not-the-picture.jpg', 'not-a-photo.dng')}
        where = places(folder)
        if not a.cases:                                  # keep one example of what check.py writes for a photo
            os.makedirs(RESULTS, exist_ok=True)
            for end in ('txt', 'png', 'json'):
                shutil.copy(os.path.join(folder, 'out', f'raw.dng.check.{end}'), os.path.join(RESULTS, f'selftest-raw.check.{end}'))

    lines, fails, record = [], [], dict(simulation=True, cases={}, direct={f'{m} {blur} {M} {spaced}': v for (m, blur, M, spaced), v in sims.items()})
    def expect(ok, what):
        if not ok:
            fails.append(what)
        return '' if ok else '   <-- NOT AS EXPECTED'
    by_name = {name: (pretended, found, extra) for name, pretended, found, extra in photos}
    lines += ['check.py tested on pretend photos.  SIMULATION ONLY: this tests the measuring tool, not a real screen or camera.', '',
              'Bits a cell.  "photo": check.py reading a pretend photo, as the reader that learns from half the cells.',
              '"few": the same photo, as the reader that knows 6% of the cells.  "direct": the same screen and camera',
              'simulated directly by research/sim/sim375.py with a reader that looks equally far (13 x 13 samples, 2 cells',
              f'each way), which has no photo to find, straighten or correct.  They should agree within {AGREE} bits a cell.', '',
              f"{'':{WIDE + 8}s}" + ''.join(f'{h:>9s}' for h in HEADS) + '     (dw: dark-weighted; dc: as dense codes)']
    apart = 0.0
    for c in cases:
        pretended, found, extra = by_name[c['name']]
        if 'failed' in found:
            lines.append(f"{c['words']:{WIDE}s}FAILED: {found['failed']}" + expect(False, c['name'] + ' failed'))
            continue
        b, few = bits(found), bits(found, 'few')
        record['cases'][c['name']] = dict(words=c['words'], pretended=pretended, photo=b, few=few, in_words=found['in_words'])
        row = lambda words, label, v: f"{words:{WIDE}s}{label:8s}" + ''.join(f'{x:9.2f}' for x in v[1:])
        lines.append(row(c['words'], 'photo', b))
        lines.append(row('', 'few', few))
        if c['sim']:
            d = [sims[(c['sim'][0], c['sim'][1], M, spaced)] for M, spaced in KINDS]
            record['cases'][c['name']]['direct'] = d
            worst = max(abs(x - y) for x, y in zip(b[1:], d))
            apart = max(apart, worst)
            lines.append(row('', 'direct', [0] + d) + expect(worst <= AGREE, f"{c['name']}: check.py and the direct simulation differ by {worst:.2f} bits a cell"))
        lines.append('')
    if apart:
        lines += [f'The furthest check.py was from the direct simulation: {apart:.2f} bits a cell.', '']
    if 'exact' in record['cases'] and 'mac' in record['cases']:
        best = lambda name: max(record['cases'][name]['photo'])
        lines += [f"In this model a Mac at its usual setting carried {best('mac'):.2f} bits a cell at best, against {best('exact'):.2f} at its exact setting from the same",
                  'distance. How a Mac blends pixels when it re-scales is a guess here (see pretend.py), and the readers know nothing', 'about re-scaling. Real photos will say.', '']

    lines += ['What check.py said about each photo, against what was pretended.', '']
    for c in cases:
        pretended, found, extra = by_name[c['name']]
        if 'failed' in found:
            continue
        g, e, raw = found['geometry'], found['exposure'], pretended['out'].endswith('.dng')
        m = g['camera_pixels_to_a_cell']['middle']
        lines.append(f"{c['words']}")
        lines.append(f"   camera pixels to a cell: pretended {pretended['m']}, found {m:.2f}" + expect(abs(m / pretended['m'] - 1) < 0.02, f"{c['name']}: size"))
        blur, lens = found['sharpness']['blur_camera_pixels'], found['sharpness'].get('as_in_simulation')
        if pretended['sub'] == 1 and raw:
            # check.py's blur has the sensor's own pixels and the filling in of colours in it as well as the lens.
            lines.append(f"   blur, camera pixels: pretended {pretended['blur']} in the lens; found " + (f"{blur[0]:.2f} to {blur[1]:.2f} in all, which it puts at {lens[0]:.2f} to {lens[1]:.2f} in the lens" if blur else 'no single answer')
                         + expect(blur and lens[0] - 0.2 <= pretended['blur'] <= lens[1] + 0.2, f"{c['name']}: blur"))
        rows, strength = found['flicker_bands']['rows'], pretended['bands'] / 2 ** 0.5
        lines.append(f"   flicker bands: pretended {strength:.1%}, found {rows['strength']:.1%}" + (' (corrected)' if rows['corrected'] else '')
                     + expect(abs(rows['strength'] - strength) < 0.006 and rows['corrected'] == (strength > 0.01), f"{c['name']}: bands"))
        blown = max(e['share_of_picture_blown_out'])
        if raw:
            lines.append(f"   blown out: pretended {'some' if pretended['white'] > 1 else 'none'}, found {blown:.1%} of the picture" + expect((blown > 0.01) == (pretended['white'] > 1), f"{c['name']}: blown out"))
        if raw and pretended['white'] <= 1:
            sees = found['colour']['camera_sees']
            mix = [[1.00, .25, .03], [.13, 1.00, .28], [.02, .22, 1.00]]
            off = max(abs(sees[name][j] - mix[i][j] / sum(mix[i])) for i, name in enumerate(('red', 'green', 'blue')) for j in range(3))
            lines.append(f"   colour mixing: found within {off:.3f} of what was pretended" + expect(off < 0.03, f"{c['name']}: colour mixing"))
            if pretended['sub'] == 1:
                r, bl = g['red_against_green']['offset_cells'][0], g['blue_against_green']['offset_cells'][0]
                lines.append(f"   the screen's red and blue lights sit a third of a cell either side of green: found {r:+.2f} and {bl:+.2f}" + expect(abs(r + 1 / 3) < 0.04 and abs(bl - 1 / 3) < 0.04, f"{c['name']}: where red and blue are"))
            lines.append(f"   tones: pretended straight (power 1), found {sum(found['tones']['power']) / 3:.2f}" + expect(abs(sum(found['tones']['power']) / 3 - 1) < 0.04, f"{c['name']}: tones"))
        if not raw:
            lines.append("   tones: the phone's curve was " + ('undone before reading' if 'tone_curve' in found else 'NOT undone') + expect('tone_curve' in found, f"{c['name']}: tone curve"))
        # A picture 375 page pixels wide holds 375 of the cells at one to a page pixel, 750 at one to a real pixel
        # of a 2x screen, and 187.5 at two page pixels to a cell: the KB must follow.
        across = 375 * pretended['page_said']['ratio'] / pretended['page_said']['cell']
        best = found['carried']['kinds'][-2]['half']
        if across != 375:
            right = abs(found['picture']['cells_across_375_page_pixels'] - across) < 1e-6 and abs(best['kilobytes']['375x375'] - across ** 2 * 0.92 * best['bits_per_cell'] * 0.85 / 8000) < 0.01
            lines.append(f"   cells across 375 page pixels: pretended {across:g}, found {found['picture']['cells_across_375_page_pixels']:g}; at {best['bits_per_cell']:.2f} bits a cell that is {best['kilobytes']['375x375']:.0f} KB in 375 x 375"
                         + expect(right, f"{c['name']}: KB for a picture 375 page pixels wide"))
        share, warned = found['picture']['share_in_photo'], any('OUTSIDE THE PHOTO' in line for line in found['in_words'])
        if share < 1 or warned or c['name'] == 'cut':
            lines.append(f"   in the photo: {share:.0%} of the picture" + (', and check.py said so' if warned else '')
                         + expect(c['name'] == 'cut' and 0.5 < share < 1 and warned, f"{c['name']}: how much of the picture is in the photo"))
        says = any('re-scaled' in line for line in found['in_words'])
        if says or pretended['rescale'] != 1:
            lines.append('   re-scaling: ' + ('check.py warned that this screen size means a Mac that re-scales' if says else 'no warning') + expect(says == (pretended['rescale'] != 1), f"{c['name']}: the re-scaling warning"))
        for name, label in (('by_hand', 'with the corners given by hand, 12 pixels out'), ('three_marks', 'with only three corner marks')):
            if name in extra:
                same = 'failed' not in extra[name] and max(abs(x - y) for x, y in zip(bits(extra[name]), bits(found))) < 0.05
                lines.append(f"   {label}: " + ('the same answer' if same else 'A DIFFERENT ANSWER') + expect(same, f"{c['name']}: {label}"))
        lines.append('')
    lines.append('Things that are not photos of the picture.')
    for name, r in wrong.items():
        lines.append(f"   {name}: {r.get('failed', 'NO COMPLAINT')}" + expect('failed' in r, f'{name} should fail'))
    if 'raw' in by_name and 'bands' in by_name and 'failed' not in by_name['bands'][1] and 'failed' not in by_name['raw'][1]:
        gap = max(abs(x - y) for x, y in zip(bits(by_name['raw'][1]), bits(by_name['bands'][1])))
        lines.append(f"   Flicker bands of 5%, once corrected, cost at most {gap:.2f} bits a cell." + expect(gap < 0.15, 'bands not corrected well'))
    lines += ['', 'Files that say where they were taken (the place is made up: 0 north, 0 east).']
    say = {True: 'says where', False: 'does not say where', None: 'cannot tell'}
    for name, should, said in where:
        lines.append(f"   {name + ':':28s}{say[said]}" + expect(said is should, f'{name}: the place check'))
    record['places'] = [dict(file=name, should=should, said=said) for name, should, said in where]
    lines.append('')
    lines.append(f"{len(fails)} thing{'s' if len(fails) != 1 else ''} not as expected." + ''.join('\n   ' + f for f in fails))
    lines.append(f"Took {time.time() - started:.0f} seconds.")
    print('\n'.join(lines))
    if not a.cases:
        open(os.path.join(RESULTS, 'selftest.txt'), 'w').write('\n'.join(lines[:-1]) + '\n')
        record['not_as_expected'] = fails
        json.dump(record, open(os.path.join(RESULTS, 'selftest.json'), 'w'), indent=1)
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
