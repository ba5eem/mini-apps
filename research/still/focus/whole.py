"""Whole reads, from the photo file alone, by the old reader (../read.py) and the new one (read.py here).  Simulated photos.

    S=folder python3 whole.py make NAME RUNG SEED [EFFECT=NUMBER ...] [-- pretend.py's own options]
    S=folder python3 whole.py old|new NAME

`make` takes the photo and keeps the bytes that went in beside it.  Reading is done by another process, which is given the
photo's name and nothing else; what it wrote is compared with those bytes here.  One line comes out for each read.
"""
import os, re, subprocess, sys, time
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
H, S = os.path.dirname(os.path.abspath(__file__)), os.environ['S']
what, name = sys.argv[1:3]
photo, true, out = (f'{S}/W_{name}{x}' for x in ('.heic', '.truth', f'.{what}.bin'))
if what == 'make':
    import state, shoot
    rung, seed, rest = sys.argv[3], int(sys.argv[4]), sys.argv[5:]
    state.photo(rung, photo, seed, rest)
    os.remove(photo[:-5] + '.json')
    open(true, 'wb').write(shoot.data_for(rung, seed))
    open(f'{S}/W_{name}.txt', 'w').write(f'{rung} {len(shoot.data_for(rung, seed))} bytes, seed {seed}: {" ".join(rest)}')
else:
    if os.path.exists(out):
        os.remove(out)
    t = time.time()
    r = subprocess.run([sys.executable, os.path.join(H, '..' if what == 'old' else '.', 'read.py'), photo, out], capture_output=True, text=True)
    same = os.path.exists(out) and open(out, 'rb').read() == open(true, 'rb').read()
    rounds = re.findall(r"'rounds': (\d+)", r.stdout)
    print(f'{what} {name:<8} {"READ, the same bytes" if same else "WRONG BYTES" if os.path.exists(out) else "not read":<21} rounds {rounds[0] if rounds else "-":>2}  {time.time() - t:4.0f} s | {open(f"{S}/W_{name}.txt").read()}', flush=True)
    if not rounds:
        print(r.stdout[-300:], r.stderr[-600:])
