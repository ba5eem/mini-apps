"""One trial in three separate programs: make.py makes the photo, cage.py reads it, and this one compares the bytes.

    python3 trial.py RESULTS.txt RUNG COUNT EXT [EFFECT=NUMBER ...] [-- pretend.py's own options]

Adds one line to RESULTS.txt and keeps the reader's own words in logs/.  Works in $WORK (default: a new temporary folder).
"""
import os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
results, rung, count, ext, rest = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5:]
work = tempfile.mkdtemp(dir=os.environ.get('WORK'))
os.makedirs(work + '/photos'), os.makedirs(work + '/truth')
photos = [f'{work}/photos/{i}.{ext}' for i in range(count)]
truth, out, log = work + '/truth/bytes', work + '/out.bin', work + '/log.txt'
made = subprocess.run([sys.executable, HERE + '/make.py', rung, ','.join(photos), truth] + rest, capture_output=True, text=True)
if made.returncode:
    sys.exit(made.stderr)
subprocess.run([sys.executable, HERE + '/cage.py', out, log, work + '/truth:' + work + '/photos'] + photos)
said = open(log).read()
want = open(truth, 'rb').read()
got = open(out, 'rb').read() if os.path.exists(out) else None
verdict = 'NOT READ' if got is None else 'identical' if got == want else 'WRONG BYTES'
rounds = re.search(r"'rounds': (\d+)", said)
carried = re.findall(r'carried: ([\d.]+)', said)
size = sum(os.path.getsize(p) for p in photos) / count / 1e6
cut = rest.index('--') if '--' in rest else len(rest)
line = (f"{rung} {len(want):7d} .{ext} {f'x{count}' if count > 1 else '  '} {verdict:<9} rounds {rounds[1] if rounds else '-':>2}  "
        f"carried {'first ' + carried[1] + ' last ' + carried[-1] if len(carried) > 1 else 'enough the plain way   ' if got else '-'}  "
        f"{size:5.2f} MB  {' '.join(rest[:cut]) or 'none'} | {' '.join(rest[cut + 1:])}")
print(line, flush=True)
with open(os.path.join(HERE, results), 'a') as f:
    f.write(line + '\n')
n = len(open(os.path.join(HERE, results)).readlines())
os.makedirs(HERE + '/logs', exist_ok=True)
with open(f"{HERE}/logs/{os.path.splitext(os.path.basename(results))[0]}-{n:02d}.txt", 'w') as f:
    f.write(line + '\n\nThe maker said:\n' + made.stdout + '\nThe reader said:\n' + said.replace(work, '...'))
if not os.environ.get('KEEP'):
    shutil.rmtree(work)
