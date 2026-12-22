#!/usr/bin/env python3
"""What might a Mac's re-scaling cost?  SIMULATION ONLY, and with a guess in it.

A 13-inch MacBook Air has 2,560 real pixels across.  At its usual display setting it draws as if it had 2,940
(what a page sees as 1,470, two to a page pixel) and shrinks the result to fit, so a cell the page drew as 2 x 2
pixels lands on 1.74 real ones, blended with its neighbours.  At its exact setting (1,280) a cell is 2 x 2 real
pixels and the picture is bigger on the glass, so from the same distance the camera gets 1.15 times as many
pixels to a cell.

This makes pretend photos of both settings with pretend.py and reads them with check.py: once with 4 camera
pixels to a cell at the usual setting, which is about what a 12-megapixel photo gets from as close as a phone
focuses, and once as if the camera had twice the pixels each way with the same blur and noise in each pixel,
which no real camera quite has.

Two web searches found nothing that says how a Mac blends pixels when it scales (../prior-art.md), so pretend.py
uses the plainest guess (see `screen` there).  And check.py's readers know nothing about re-scaling.  Real photos
of both settings are what settles it (../photos/README.md).

    python3 rescale.py        about five minutes -> results/v2/rescale.txt and .json
"""
import json, os, subprocess, sys, tempfile
from multiprocessing import get_context

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
# Results are kept by the version of the test picture they were made with, so a new version never overwrites them.
RESULTS = os.path.join(HERE, 'results', 'v2')
SHRINK = 2560 / 2940
CASES = [(name, setting, m, sensor) for name, m, sensor in (('a 12-megapixel photo from close up', 4.0, (4032, 3024)), ('twice the camera pixels each way', 8.0, (8064, 6048)))
         for setting in ('usual', 'exact')]


def one(job):
    (name, setting, m, sensor), folder = job
    import check
    m = m if setting == 'usual' else round(m / SHRINK, 2)
    path = os.path.join(folder, f'{setting}-{m}.dng')
    subprocess.run([sys.executable, os.path.join(HERE, 'pretend.py'), path, '--sub', '2', '--m', str(m), '--sensor', str(sensor[0]), str(sensor[1])]
                   + (['--rescale', f'{SHRINK:.4f}'] if setting == 'usual' else []), check=True, stdout=subprocess.DEVNULL)
    found = check.check(path, os.path.join(folder, 'out'), say=lambda *a: None, picture=False)
    return name, setting, m, found


if __name__ == '__main__':
    import check
    if not RESULTS.endswith(f'v{check.VERSION}'):
        sys.exit(f'check.py reads version {check.VERSION} of the test picture: change RESULTS so that the old results are kept.')
    with tempfile.TemporaryDirectory() as tmp, get_context('spawn').Pool(2) as pool:        # two at a time: the big photos need 2 GB each
        got = pool.map(one, [(c, tmp) for c in CASES])
    lines = ["What a Mac's re-scaling might cost.  SIMULATION ONLY, with a guess at how a Mac blends pixels.", '',
             'Bits a cell, read by check.py from pretend RAW photos (blur 1.5, noise 0.02) of a 375 x 375 picture, one cell to a',
             'page pixel.  "usual": the screen says 1470 x 956 and shrinks what the page drew to 0.8707 of its size.',
             '"exact": the screen says 1280 x 832 and every cell is 2 x 2 real pixels.  Each pair is from the same distance.',
             'The second pair is the same again as if the camera had twice the pixels each way, with the same blur and noise',
             'in each pixel, which no real camera quite has.  half and few are the two readers (see README.md).  KB is for a',
             '375 x 375 picture, by the usual formula.', '',
             f"{'':44s}{'setting':9s}{'camera pixels':>14s}{'':4s}{'64':>7s}{'512':>7s}{'4,096':>7s}{'best':>8s}{'KB':>6s}{'':4s}{'few: best':>10s}{'KB':>6s}",
             f"{'':44s}{'':9s}{'to a cell':>14s}"]
    for name, setting, m, found in got:
        if 'failed' in found:
            lines.append(f"{name if setting == 'usual' else '':44s}{setting:9s}{m:14.2f}    FAILED: {found['failed']}")
            continue
        k = found['carried']['kinds']
        pair = lambda who, *which: max(k[i][who]['bits_per_cell'] for i in which)                  # the best of the three ways of spacing the levels
        h, f = found['headline']['half'], found['headline']['few']
        lines.append(f"{name if setting == 'usual' else '':44s}{setting:9s}{found['geometry']['camera_pixels_to_a_cell']['middle']:14.2f}{'':4s}"
                     + ''.join(f"{pair('half', *which):7.2f}" for which in ((1, 2, 3), (4, 5, 6), (7, 8, 9)))
                     + f"{h['bits_per_cell']:8.2f}{h['kilobytes']['375x375']:6.0f}{'':4s}{f['bits_per_cell']:10.2f}{f['kilobytes']['375x375']:6.0f}"
                     + ('' if found['picture']['share_in_photo'] == 1 else f"   (only {found['picture']['share_in_photo']:.0%} of the picture was in the photo)"))
    lines += ['', '100 KB in a 375 x 375 picture needs 7.27 bits a cell.']
    print('\n'.join(lines))
    os.makedirs(RESULTS, exist_ok=True)
    open(os.path.join(RESULTS, 'rescale.txt'), 'w').write('\n'.join(lines) + '\n')
    json.dump([dict(distance=name, setting=setting, camera_pixels_to_a_cell=m, simulation=True, in_words=found['in_words'],
                    kinds=[dict(name=k['name'], half=k['half']['bits_per_cell'], few=k['few']['bits_per_cell']) for k in found.get('carried', {}).get('kinds', [])])
               for name, setting, m, found in got], open(os.path.join(RESULTS, 'rescale.json'), 'w'), indent=1)
