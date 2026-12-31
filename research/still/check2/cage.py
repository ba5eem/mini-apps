"""Runs the still code's reader on one or more photos, shut away from everything else.  Linux, needs root and strace.

    python3 cage.py out.bin LOG FOLDERS_TO_HIDE photo.heic [more photos]

- The reader's own four files are copied to a new folder.  The photos are copied beside them under random names.
- The repository and every folder in FOLDERS_TO_HIDE (joined by ":", where the truth lies) are covered with an empty disk.
- There is no network, and the environment holds nothing but a path.
- strace writes down every file that is opened, by Python or by anything it calls.
- The only things the reader is told are the names of the photos.  How many bits the known cells carry is printed after
  each round, worked out by the reader's own code from what it has.
Exit status 0 if the reader gave bytes.
"""
import hashlib, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..')
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
INSIDE = r'''
import sys, os, importlib.util
sys.dont_write_bytecode = True
hidden, photos = sys.argv[1].split(':'), sys.argv[2:]
for h in hidden:
    assert not os.listdir(h), h + ' can still be seen'
sys.path.insert(0, 'still')
for bad in ('shoot', 'pretend', 'trials', 'make'):
    assert importlib.util.find_spec(bad) is None, bad
import read, talk
real = talk.Talk.again
def again(self, *a, **k):
    out = real(self, *a, **k)
    print(f'         carried: {self.score(out):.4f} of the bits (the code needs a little more than {self.lay.rate})')
    return out
talk.Talk.again = again
data, facts = read.Reader(photos[0], log=print).read() if len(photos) == 1 else read.read_several(photos, log=print)
print('FACTS', facts)
if data is None: sys.exit(3)
open('out.bin', 'wb').write(data)
'''
out, log, hide = sys.argv[1:4]
photos = sys.argv[4:]
hide = [REPO] + [os.path.abspath(h) for h in hide.split(':') if h]
with tempfile.TemporaryDirectory() as d:
    os.makedirs(d + '/still'), os.makedirs(d + '/wave')
    marks = []
    for f in ('still/read.py', 'still/talk.py', 'still/cellcode.py', 'wave/ldpc.py'):
        src = os.path.join(STILL, '..', f)
        if 'READER' in os.environ and os.path.exists(os.path.join(os.environ['READER'], os.path.basename(f))):
            src = os.path.join(os.environ['READER'], os.path.basename(f))          # a changed reader, if one is being tried
        shutil.copy(src, os.path.join(d, f))
        marks.append(os.path.basename(f) + ' ' + hashlib.sha256(open(src, 'rb').read()).hexdigest()[:8])
    names = []
    for p in photos:
        names.append('IMG_' + str(int.from_bytes(os.urandom(2), 'big')) + os.path.splitext(p)[1])
        shutil.copyfile(p, os.path.join(d, names[-1]))
    with open(d + '/inside.py', 'w') as f:
        f.write(INSIDE)
    cover = ' && '.join(f'mount -t tmpfs none "{h}"' for h in hide)
    run = f'{cover} && cd "{d}" && exec strace -f -qq -e trace=open,openat,openat2 -o opened.txt python3 -u inside.py "{":".join(hide)}" {" ".join(names)}'
    with open(log, 'w') as f:
        code = subprocess.call(['unshare', '-m', '-n', 'env', '-i', 'PATH=' + os.environ['PATH'], 'OPENBLAS_NUM_THREADS=1', 'OMP_NUM_THREADS=1',
                                'sh', '-c', run], stdout=f, stderr=subprocess.STDOUT)
        seen = []
        for line in open(d + '/opened.txt'):
            m = re.search(r'"([^"]*)".* = (-?\d+)', line)
            if m and int(m[2]) >= 0 and m[1] not in seen and 'site-packages' not in m[1] and not m[1].startswith(('/usr/', '/lib', '/etc/', '/opt/', '/proc/', '/sys/', '/dev/')):
                seen.append(m[1])
        f.write('files opened outside the system folders:\n' + ''.join('  ' + s.replace(d, '.') + '\n' for s in seen))
        f.write('reader: ' + ', '.join(marks) + '\n')
    if code == 0:
        shutil.copyfile(d + '/out.bin', out)
sys.exit(code)
