#!/usr/bin/env python3
"""How wide are the edges of the pretend 2x cameras of trial.py, WITH the more blur of the colour differences that their lenses put in?  SIMULATED.

    python3 colour-more.py FOLDER_FOR_THE_PICTURES > colour-more.txt
    python3 colour-more.py FOLDER_FOR_THE_PICTURES NAME:LENS_BLUR:BLOCKS:COLOUR ... > colour-set.txt       other rows than the ten here
    python3 colour-more.py FOLDER_FOR_THE_PICTURES all [NAME:...] > colour-all.txt                         with red and blue light blurred more, as "all" has it

quad-colour.py measured the two patterns of colour patches without that blur, and sources.txt, part 8, reckoned the rest ("about 2.2", "about 3.5", not run).  This
runs it: the same drawn patches, the same pretend sensor and the same measure (chart-edges.py), and the writer of ../check2/make.py with its "chroma", which is
what trial.py's colour= hands on.  Not in it: noise reduction and the other flaws of "all" (but see the word all above), a screen, and the hand.  The real photos to compare with are in chart.txt.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
text = open(os.path.join(HERE, 'quad-colour.py')).read().split('\ndef main')[0]
old = "make.writer({'quad': 1.0} if quad else {})(path, dn, cfa, args)"
lens = 'ndi.gaussian_filter(a[:, :, c], sigma * ss)'
assert text.count(old) == 1 and text.count('quality=60, seed=1)') == 1 and text.count(lens) == 1
text = text.replace(old, "make.writer(dict({'quad': 1.0} if quad else {}, **({'chroma': chroma} if chroma else {})))(path, dn, cfa, args)").replace('quality=60, seed=1)', 'quality=60, seed=1, chroma=0.0, rb=(1.0, 1.0, 1.0))')
text = text.replace(lens, 'ndi.gaussian_filter(a[:, :, c], sigma * ss * rb[c])')        # red and blue light blurred more by the lens, as "all" has it (red=1.2 blue=1.4)
Q = dict(__name__='quad_colour', __file__=os.path.join(HERE, 'quad-colour.py'))
exec(compile(text, 'quad-colour.py, with chroma', 'exec'), Q)
CE = Q['CE']
CE.KEEP = 1500
folder = sys.argv[1]
print('SIMULATED.  Width of an edge in pixels of the photo (photosites, "fine pixels"): the sharpest tenth, quarter and half.  n: edges found.')
print('Real photos (chart.txt, 24 megapixels at 1x, in fine pixels): brightness 0.55 to 0.81, colour 1.5 to 3.2 (the sharpest tenth)')
print(f"{'lens of trial.py':34s} | lens blur | patches | colour= | brightness                   | blue minus brightness        | red minus brightness")
ROWS = (('likely', 1.0, 0, 1.4), ('honest', 0.7, 1, 0.0), ('careful', 1.0, 1, 1.5), ('careful colour=0', 1.0, 1, 0.0), ('careful colour=3', 1.0, 1, 3.0),
        ('careful mid=1.5', 1.5, 1, 1.5), ('soft', 1.5, 1, 2.0), ('careful mid=2.0', 2.0, 1, 1.5), ('bad (its lens and colour only)', 2.0, 1, 2.5), ('careful mid=2.4', 2.4, 1, 1.5))
RB = (1.0, 1.0, 1.0)
if 'all' in sys.argv[2:]:                                         # the word "all": red light blurred 1.2 times and blue 1.4 times as much by the lens, as trial.py's "all" has it
    RB = (1.2, 1.0, 1.4)
    sys.argv.remove('all')
    print('In these rows the lens blurs red light 1.2 times and blue light 1.4 times as much as green ("all" of trial.py: red=1.2 blue=1.4).')
if len(sys.argv) > 2:                                             # other rows, each as NAME:LENS_BLUR:BLOCKS(0 or 1):COLOUR
    ROWS = [(n, float(s), int(q), float(c)) for n, s, q, c in (e.split(':') for e in sys.argv[2:])]
for name, sigma, quad, chroma in ROWS:
    p = os.path.join(folder, f'more-{sigma}-{quad}-{chroma}.heic')
    keep = sys.stdout
    sys.stdout = open(os.devnull, 'w')
    try:
        Q['shot'](p, sigma, quad, chroma=chroma, rb=RB)
    finally:
        sys.stdout = keep
    P = CE.planes(p)
    row = []
    for plane in ('light', 'blue', 'red'):
        m = CE.measure(P[plane], 0.95 + 0.002 * (plane == 'light'))
        w = m.get('all')
        row.append(f"{w['width'][0]:5.2f} {w['width'][1]:5.2f} {w['width'][2]:5.2f}  n {w['n']:<5d}" if w else f"too few            n {m['edges']:<5d}")
    print(f"{name:34s} | {sigma:9.1f} | {'2 x 2  ' if quad else 'single '} | {chroma:7.1f} | " + ' | '.join(f'{r:28s}' for r in row), flush=True)
