"""One trial in three programs: photo.py makes the photo, cage.py reads a renamed copy, this one compares the bytes.  SIMULATION.

    python3 trial.py RESULTS.txt READER[,READER] RUNG COUNT EXT [EFFECT=NUMBER ...] [-- pretend.py's own options]

The rung is drawn with ../coding/cellcode.py if it is one of the chained ones (it starts with c and a number), else with ../cellcode.py.
Adds one line per reader to RESULTS.txt; what the reader said goes to logs/.  WORK: where to work.  KEEP=name keeps the photo there.
"""
import json, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
results, readers, rung, count, ext, rest = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5], sys.argv[6:]
work = tempfile.mkdtemp(dir=os.environ.get('WORK'))
os.makedirs(work + '/photos'), os.makedirs(work + '/truth')
photos = [f'{work}/photos/{i}.{ext}' for i in range(count)]
truth, out, log = work + '/truth/bytes', work + '/out', work + '/log.txt'
folder = os.path.join(HERE, '..', 'coding') if re.match(r'c\d', rung) else os.path.join(HERE, '..')
made = subprocess.run([sys.executable, HERE + '/photo.py', folder, rung, ','.join(photos), truth] + rest, capture_output=True, text=True)
if made.returncode:
    sys.exit(made.stderr)
subprocess.run([sys.executable, HERE + '/cage.py', out, log, work + '/truth:' + work + '/photos', readers] + photos)
said, want = open(log).read(), open(truth, 'rb').read()
size = sum(os.path.getsize(p) for p in photos) / count / 1e6
lines = []
got_any = False
for r in [json.loads(x) for x in re.findall(r'^RESULT (.*)$', said, re.M)] or [dict(crashed=said[-200:])]:
    name = r.get('reader', readers)
    p = f'{out}.{name}'
    got = open(p, 'rb').read() if os.path.exists(p) else None
    verdict = r.get('why') or ('CRASHED' if 'crashed' in r else 'NOT READ' if got is None else 'identical' if got == want else 'WRONG BYTES')
    lines.append(f"{rung:<4} {len(want):6d} .{ext} x{count} {name:<7} {verdict:<9} rounds {r.get('rounds', '-'):>3}  {r.get('look_s', 0)}+{r.get('rest_s', 0)} s  {size:5.2f} MB  {' '.join(rest)}")
for l in lines:
    print(l, flush=True)
with open(os.path.join(HERE, results), 'a') as f:
    f.write('\n'.join(lines) + '\n')
n = len(os.listdir(HERE + '/logs')) + 1
with open(f"{HERE}/logs/{n:02d}-{rung}.txt", 'w') as f:
    f.write('\n'.join(lines) + '\n\nThe maker said:\n' + made.stdout + '\nThe reader said:\n' + said.replace(work, '...'))
if os.environ.get('KEEP') or 'keep' in os.environ:
    keep = os.path.join(os.environ['WORK'], os.environ['KEEP'])
    shutil.rmtree(keep, ignore_errors=True)
    shutil.move(work, keep)
else:
    shutil.rmtree(work)
