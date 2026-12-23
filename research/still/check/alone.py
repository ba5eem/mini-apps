"""Runs ../read.py by itself on one photo: a copy of the reader's own four files in a new folder, a fresh process, and the
whole repository hidden from it (an empty disk is laid over it, so this needs Linux and root).  Lists every file it opened.

    python3 alone.py photo.heic out.bin          the photo must be outside the repository
"""
import os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
INSIDE = r'''
import sys, os, importlib.util
sys.dont_write_bytecode = True
photo, out, seen = sys.argv[1], sys.argv[2], []
def hook(ev, a):
    if ev == 'open' and isinstance(a[0], (str, bytes)):
        p = os.fsdecode(a[0])
        if 'site-packages' not in p and not p.startswith(('/usr/', '/opt/', '/proc', '/sys', '/etc')) and p not in seen: seen.append(p)
sys.path.insert(0, os.path.join(os.getcwd(), 'still'))
sys.addaudithook(hook)
for bad in ('shoot', 'pretend', 'trials', 'check'):
    assert importlib.util.find_spec(bad) is None, bad
assert not os.listdir(sys.argv[3]), 'the repository can still be seen'
import read
data, facts = read.Reader(photo, log=print).read()
print(facts, '\nread' if data else '\nnot read', len(data or b''), 'bytes\nfiles opened outside the system folders:', *seen, sep='\n  ')
if data: open(out, 'wb').write(data)
'''
photo, out = map(os.path.abspath, sys.argv[1:3])
with tempfile.TemporaryDirectory() as d:
    os.makedirs(d + '/still'), os.makedirs(d + '/wave')
    for f in ('still/read.py', 'still/talk.py', 'still/cellcode.py', 'wave/ldpc.py'):
        shutil.copy(os.path.join(HERE, '..', '..', f), os.path.join(d, f))
    open(d + '/inside.py', 'w').write(INSIDE)
    sys.exit(subprocess.call(['unshare', '-m', 'sh', '-c', 'mount -t tmpfs none "$0" && cd "$1" && exec python3 inside.py "$2" "$3" "$0"', REPO, d, photo, out]))
