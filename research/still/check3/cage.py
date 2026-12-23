"""Reads photos with one or more readers, shut away from everything else.  Linux, needs root and strace.

    python3 cage.py OUT LOG FOLDERS_TO_HIDE READER[,READER...] photo.heic [more photos]

READER: old (../read.py), focus (../focus), coding (../coding), joined, mended and steady (see what is in them), or another
folder that holds a changed reader.  READER:40 allows it 40 rounds instead of 14.  After ../check2/cage.py.
- Only the readers' own code files are copied to a new folder, and the photos, under random names.
- The repository and FOLDERS_TO_HIDE (joined by ":") are covered with an empty disk; no network; an empty environment.
- strace lists every file that is opened.
Two readers that differ only in what comes after the first look (old and focus do: `diff ../read.py ../focus/read.py`) look at the
photo once and go on from there one after the other, to save time.  What each gives is written to OUT.reader.
"""
import hashlib, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.abspath(os.path.join(HERE, '..'))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
INSIDE = r'''
import importlib, importlib.util, json, os, sys, time
sys.dont_write_bytecode = True
hidden, readers, photos = sys.argv[1].split(':'), sys.argv[2].split(','), sys.argv[3:]
for h in hidden:
    assert not os.listdir(h), h + ' can still be seen'
OURS = ('read', 'talk', 'field', 'cellcode', 'ldpc', 'chaincode', 'chaintalk', 'chaintalk_base')
def load(name):
    for m in OURS:
        sys.modules.pop(m, None)
    sys.path[:] = [p for p in sys.path if not p.startswith(os.getcwd())]
    sys.path.insert(0, os.path.join(os.getcwd(), name))
    for bad in ('shoot', 'pretend', 'harsh', 'photo', 'state'):
        assert importlib.util.find_spec(bad) is None, bad
    import read
    try:
        import talk
        real = talk.Talk.score
        def score(self, cells):
            s = real(self, cells)
            self.last_score = s
            return s
        talk.Talk.score = score
    except ImportError:
        pass
    return read
def finish(read, lay, rds, T, llr, most):
    t = time.time()
    data, passes, rounds = read.Reader.finish(rds[0], lay, T, llr, most, rds)
    return data, rounds, time.time() - t
most = {r.split(':')[0]: int((r + ':14').split(':')[1]) for r in readers}
readers = list(most)
first = load(readers[0])
t = time.time()
rds, facts = [], []
for p in photos:
    rd = first.Reader(p, log=print)
    f = rd.look()
    print('FACTS', f)
    if 'why' not in f:
        rds.append(rd)
look = time.time() - t
if not rds:
    print('RESULT', json.dumps(dict(why='no code found'))); sys.exit()
if len(rds) == 1:
    lay, T, llr = rds[0].lay, rds[0].last, rds[0].llr
else:                                                    # as read_several() in read.py puts them together
    import numpy as np
    S = first.SIDE
    lay = max(rds, key=lambda r: sum(o.lay.name == r.lay.name for o in rds)).lay
    rds = [r for r in rds if r.lay.name == lay.name]
    Y = np.empty((S, S, 3))
    for c in range(3):
        A = np.stack([r.Y[:, :, c] for r in rds], -1)
        want = lay.level[c][lay.known_sym[:, :, c]][lay.known]
        Y[:, :, c] = first.use(first.solve(A[lay.known], want[:, None]), A.reshape(-1, len(rds)))[:, 0].reshape(S, S)
    llr, T, _, errs = rds[0].judge(lay, Y)
for n, name in enumerate(readers):
    read = first if n == 0 else load(name)
    print('READER', name)
    try:
        data, rounds, s = finish(read, lay, rds, T, llr, most[name])
    except Exception as e:
        import traceback; traceback.print_exc(); print('RESULT', json.dumps(dict(reader=name, crashed=repr(e)[:200]))); continue
    if data is not None:
        open('out.' + name, 'wb').write(data)
    print('RESULT', json.dumps(dict(reader=name, code=lay.name, gave_bytes=data is not None, rounds=rounds, look_s=round(look), rest_s=round(s))), flush=True)
'''
out, log, hide, readers = sys.argv[1:5]
photos, names = sys.argv[5:], []
hide = [REPO] + [os.path.abspath(h) for h in hide.split(':') if h]
FILES = ('read.py', 'talk.py', 'field.py', 'fast.c', 'cellcode.py', 'chaincode.py', 'chaintalk.py', 'chaintalk_base.py')
with tempfile.TemporaryDirectory() as d:
    marks, inner, rounds = [], [], []
    for r, most in [(r + ':14').split(':')[:2] for r in readers.split(',')]:
        rounds.append(most)
        src = STILL if r == 'old' else os.path.join(STILL, r) if r in ('focus', 'coding') else os.path.join(HERE, r)
        inner.append(os.path.basename(src) if r != 'old' else 'old')
        os.makedirs(os.path.join(d, inner[-1]))
        for f in FILES:
            at = os.path.join(src, f)
            if inner[-1] == 'steady' and f != 'read.py':                # ../focus with another read.py
                at = os.path.join(STILL, 'focus', f)
            if inner[-1] in ('joined', 'mended') and f != 'chaintalk.py':       # their chaintalk.py says what comes from where
                at = os.path.join(STILL, 'coding' if inner[-1] == 'mended' or f in ('read.py', 'cellcode.py', 'chaincode.py', 'chaintalk_base.py') else 'focus', f.replace('_base', ''))
            if not os.path.exists(at) and f == 'cellcode.py':
                at = os.path.join(STILL, f)
            if os.path.exists(at):
                shutil.copy(at, os.path.join(d, inner[-1], f))
                marks.append(f'{inner[-1]}/{f} ' + hashlib.sha256(open(at, 'rb').read()).hexdigest()[:8])
    # cellcode.py looks for ldpc.py in ../wave, or in ../../wave for the copy in coding/: both are the same file
    for w in (os.path.join(d, 'wave'),):
        os.makedirs(w)
        shutil.copy(os.path.join(STILL, '..', 'wave', 'ldpc.py'), w)
    for r in inner:
        shutil.copy(os.path.join(STILL, '..', 'wave', 'ldpc.py'), os.path.join(d, r))
    for p in photos:
        names.append('IMG_' + str(int.from_bytes(os.urandom(2), 'big')) + os.path.splitext(p)[1])
        shutil.copyfile(p, os.path.join(d, names[-1]))
    with open(d + '/inside.py', 'w') as f:
        f.write(INSIDE)
    os.makedirs(d + '/tmp')
    cover = ' && '.join(f'mount -t tmpfs none "{h}"' for h in hide)
    run = f'{cover} && cd "{d}" && exec strace -f -qq -e trace=open,openat,openat2 -o opened.txt python3 -u inside.py "{":".join(hide)}" "{",".join(f"{r}:{m}" for r, m in zip(inner, rounds))}" {" ".join(names)}'
    with open(log, 'w') as f:
        code = subprocess.call(['unshare', '-m', '-n', 'env', '-i', 'PATH=' + os.environ['PATH'], 'TMPDIR=' + d + '/tmp', 'OPENBLAS_NUM_THREADS=1',
                                'OMP_NUM_THREADS=1', 'sh', '-c', run], stdout=f, stderr=subprocess.STDOUT)
        seen = []
        for line in open(d + '/opened.txt'):
            m = re.search(r'"([^"]*)".* = (-?\d+)', line)
            if m and int(m[2]) >= 0 and m[1] not in seen and 'site-packages' not in m[1] and not m[1].startswith(('/usr/', '/lib', '/etc/', '/opt/', '/proc/', '/sys/', '/dev/')):
                seen.append(m[1])
        f.write('files opened outside the system folders:\n' + ''.join('  ' + s.replace(d, '.') + '\n' for s in seen))
        f.write('code: ' + ', '.join(marks) + '\n')
    for r in inner:
        if os.path.exists(f'{d}/out.{r}'):
            shutil.copyfile(f'{d}/out.{r}', f'{out}.{r}')
sys.exit(code)
