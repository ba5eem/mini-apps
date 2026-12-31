"""What the reader's guesses for all 1.2 million coded bits are really worth, by the true bytes, look by look and round by round.  Finer than "read or not", and than what the reader believes itself.

    python3 worth.py photos/ out.jsonl "knobs" set [set ...]

photos/ holds a folder for each set, as for ../count.py; a set is named by the beginning of its name.  knobs, any number of them in one word: NAME=number (one of the numbers in quick.py),
-Nname (the old function in place of the quick one of that name), -DBLOCK=1 (for the compiler), NO_FAST (the old reader altogether), DICE=4 (another draw of the pixels to learn from).
ROUNDS=2 in the environment stops after that many tries of the code.  Every value comes twice: as the guesses are, and with the best scaling of how sure they say they are."""
import importlib.util, json, os, re, sys, time
import numpy as np
Q = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
P, out, words, *sets = sys.argv[1:]
kn, ROUNDS = words.split(), int(os.environ.get('ROUNDS', 4))
d = [w for w in kn if w.startswith('-D')]
if d: os.environ.pop('KEEP', None)
os.environ['QUICK'] = ' '.join('-' + w[2:] for w in kn if w.startswith('-N'))
if 'NO_FAST' in kn: os.environ['NO_FAST'] = '1'
sys.argv = ['read.py']
spec = importlib.util.spec_from_file_location('quick_reader', Q + '/read.py'); r = importlib.util.module_from_spec(spec); sys.modules['quick_reader'] = r; spec.loader.exec_module(r)
q = r.quick
if d: q.LIB = q.compiled(more=d)
LESSON = [0.]
if q.LIB is not None:
    lesson0 = q.LIB.lesson
    def lesson_(*a):
        t_ = time.perf_counter(); lesson0(*a); LESSON[0] += time.perf_counter() - t_
    q.LIB.lesson = lesson_
if 'NO_FAST' in kn:
    dice = [int(w[5:]) for w in kn if w.startswith('DICE=')]; kn = [w for w in kn if not w.startswith('DICE=')]
    if dice:
        import pixels
        first = next(c for c in reversed(pixels.Shot.__mro__) if '__init__' in c.__dict__ and c is not object); i0 = first.__init__
        def init_(self, *a, **k): i0(self, *a, **k); self.rng = np.random.default_rng(dice[0])
        first.__init__ = init_
for w in kn:
    if '=' in w and not w.startswith('-'):
        k, v = w.split('=', 1); assert hasattr(q, k), k; setattr(q, k, float(v) if '.' in v or 'e' in v else int(v))
import cellcode, rounds
base, rounds = sys.modules['read'], sys.modules['rounds']
class Enough(Exception): pass
TRUE = {}
def worth(llr):
    l, z = np.asarray(llr, np.float64), TRUE['z']
    l = l * z
    # the best scaling is allowed: only what the numbers know counts, not how sure they say they are
    best = max(1 - np.mean(np.logaddexp(0, -l * s)) / np.log(2) for s in (.7, .8, .9, 1, 1.12, 1.25))
    return [round(1 - float(np.mean(np.logaddexp(0, -l)) / np.log(2)), 5), round(float(best), 5)]
C = base.Correct; run = C.run
def run_(self, llr, passes):
    if TRUE.get('looks'):
        TRUE['rounds'].append(worth(llr))
        if len(TRUE['rounds']) >= ROUNDS: raise Enough
    return run(self, llr, passes)
C.run = run_
score = rounds.Bits.score
def score_(self, cells, who=None):
    now = score(self, cells, who)
    if who is not None and who.sum() > 1000 and sys._getframe(1).f_code.co_name == 'full' and now:
        TRUE['looks'].append(worth(self.to_code(cells)))
    return now
rounds.Bits.score = score_
for s in sets:
    full = next(x for x in sorted(os.listdir(P)) if x.startswith(s)); truth = open(f'{P}/{full}/truth', 'rb').read()
    lay = cellcode.layout(re.search('p100|k100', full).group(0) if s != 'prof-e' else 'p100')
    TRUE.update(z=1 - 2.0 * np.asarray(lay.coded(truth), float), looks=[], rounds=[])
    t, lines, LESSON[0] = time.process_time(), [], 0.
    try: r.read_photos([f'{P}/{full}/given/{f}' for f in sorted(os.listdir(f'{P}/{full}/given'))], log=lambda *a: lines.append(' '.join(map(str, a)))); end = 'ended'
    except Enough: end = ''
    row = dict(knobs=words, set=s, cpu=round(time.process_time() - t, 1), looks=TRUE['looks'], rounds=TRUE['rounds'], end=end, lesson=round(LESSON[0], 2), load=round(os.getloadavg()[0], 1))
    open(out, 'a').write(json.dumps(row) + '\n'); print(row, flush=True)
