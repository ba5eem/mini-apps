"""Reads a kept photo again with other readers.   WORK=folder python3 again.py RESULTS.txt NAME READER[,READER]     SIMULATION."""
import json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
results, name, readers = sys.argv[1:4]
work = os.path.join(os.environ['WORK'], name)
photos = [f'{work}/photos/{f}' for f in sorted(os.listdir(work + '/photos'))]
out, log = work + '/again', work + '/again.txt'
for f in os.listdir(work):
    if f.startswith('again.') and f != 'again.txt':
        os.remove(f'{work}/{f}')
subprocess.run([sys.executable, HERE + '/cage.py', out, log, work + '/truth:' + work + '/photos', readers] + photos)
said, want = open(log).read(), open(work + '/truth/bytes', 'rb').read()
lines = []
for r in [json.loads(x) for x in re.findall(r'^RESULT (.*)$', said, re.M)] or [dict(crashed=said[-200:])]:
    p = f"{out}.{r.get('reader')}"
    got = open(p, 'rb').read() if os.path.exists(p) else None
    verdict = 'CRASHED' if 'crashed' in r else 'NOT READ' if got is None else 'identical' if got == want else 'WRONG BYTES'
    asked = next((x for x in readers.split(',') if x.split(':')[0] == r.get('reader')), readers)
    lines.append(f"{name:<9} {len(want):6d} x{len(photos)} {asked:<10} {verdict:<9} rounds {r.get('rounds', '-'):>3}  {r.get('rest_s', 0)} s")
for l in lines:
    print(l, flush=True)
with open(os.path.join(HERE, results), 'a') as f:
    f.write('\n'.join(lines) + '\n')
n = len(os.listdir(HERE + '/logs')) + 1
with open(f"{HERE}/logs/{n:02d}-again-{name}.txt", 'w') as f:
    f.write('\n'.join(lines) + '\n\nThe reader said:\n' + said.replace(work, '...'))
