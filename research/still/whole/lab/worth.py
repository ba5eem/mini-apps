"""What the reader's guesses for all the coded bits are really worth, by the true bytes, look by look and round by round.  Finer than "read or not".  ../../quick/lab/worth.py's, for ../read.py.

    python3 worth.py out.jsonl "knobs" folder [folder ...]

A folder holds given/ (the photos) and truth.  knobs, any number of them in one word: NAME=number (one of the numbers in ../swift.py, or else in ../../quick/quick.py), -Nname (the old function in
place of the quick one of that name), -DBLOCK=1 (for the compiler), DICE=4 (another draw of the pixels to learn from).  READER=joint: ../../joint/read.py under ../../quick/, as it was.
ROUNDS=2 in the environment stops after that many tries of the code.  Every value comes twice: as the guesses are, and with the best scaling of how sure they say they are."""
import importlib.util, json, os, re, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.abspath(os.path.join(HERE, '..', '..'))
out, words, *sets = sys.argv[1:]
kn, ROUNDS, joint = words.split(), int(os.environ.get('ROUNDS', 3)), 'READER=joint' in words
d = [w for w in kn if w.startswith('-D')]
if d:
    os.environ.pop('KEEP', None)
os.environ['QUICK'] = ' '.join('-' + w[2:] for w in kn if w.startswith('-N'))
if joint:
    os.environ['BASE'] = '../joint/read.py'
sys.argv = ['read.py']
spec = importlib.util.spec_from_file_location('whole', os.path.join(STILL, 'quick' if joint else 'whole', 'read.py'))
r = importlib.util.module_from_spec(spec)
sys.modules['whole'] = r
if d:                                                                 # the words for the compiler have to be there before it is asked
    text = open(spec.origin).read()
    text = text.replace("names = swift.put_in(", f"swift.MORE = {d!r}\nnames = swift.put_in(")
    exec(compile(text, spec.origin, 'exec'), r.__dict__)
else:
    spec.loader.exec_module(r)
for w in kn:
    if '=' in w and not w.startswith('-') and not w.startswith('READER'):
        k, v = w.split('=', 1)
        m = next(m for m in (getattr(r, 'swift', None), r.quick) if hasattr(m, k))
        setattr(m, k, float(v) if '.' in v or 'e' in v else int(v))
exec(os.environ.get('PATCH', ''))                                       # PATCH="r.quick.quick_enough = lambda *a: False": anything else that is to be tried; r is the reader
import cellcode, rounds                                                # noqa: E402
base, stronger = sys.modules['read'], sys.modules['stronger_read']
TRUE = {}


class Enough(Exception):
    pass


def worth(llr):
    l = np.asarray(llr, np.float64) * TRUE['z']
    best = max(1 - np.mean(np.logaddexp(0, -l * s)) / np.log(2) for s in (.7, .8, .9, 1, 1.12, 1.25))
    return [round(1 - float(np.mean(np.logaddexp(0, -l)) / np.log(2)), 5), round(float(best), 5)]


make = base.Correct


def spied(code):
    dec = make(code)
    run = dec.run

    def run_(llr, passes):
        if TRUE.get('looks'):
            TRUE['rounds'].append(worth(llr))
            if len(TRUE['rounds']) >= ROUNDS:
                raise Enough
        return run(llr, passes)
    dec.run = run_
    return dec


base.Correct = spied
score = rounds.Bits.score


def score_(self, cells, who=None):
    now = score(self, cells, who)
    if who is not None and who.sum() > 1000 and sys._getframe(1).f_code.co_name == 'full' and now:
        TRUE['looks'].append(worth(self.to_code(cells)))
    return now


rounds.Bits.score = score_
for s in sets:
    truth, size = open(f'{s}/truth', 'rb').read(), re.search('p100|k100|z100', s)
    lay = cellcode.layout(size.group(0) if size else os.environ.get('SIZE', 'p100'))
    code = lay.code
    TRUE.update(z=1 - 2.0 * np.asarray(lay.coded(truth), float), looks=[], rounds=[])
    if getattr(code, 'real', None) is not None:
        code.real = None
    t, lines = time.process_time(), []
    try:
        data, _ = r.read_photos([f'{s}/given/{f}' for f in sorted(os.listdir(f'{s}/given'))], log=lambda *a: lines.append(' '.join(map(str, a))))
        end = 'read' if data == truth else 'WRONG' if data else 'not read'
    except Enough:
        end = ''
    row = dict(knobs=words, patch=os.environ.get('PATCH', ''), set=os.path.basename(s), cpu=round(time.process_time() - t, 1), looks=TRUE['looks'], rounds=TRUE['rounds'], end=end, load=round(os.getloadavg()[0], 1))
    open(out, 'a').write(json.dumps(row) + '\n')
    print(row, flush=True)
