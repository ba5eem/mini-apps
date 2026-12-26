"""Whole reads: draw a code, take a pretend photo, read it from the file alone, compare the bytes.  SIMULATION.

    python3 prove.py SIZE POINT SEED [SEED ...]        adds a line for each to results/whole.jsonl
    python3 prove.py table                             what came back

POINT is one of the three kinds of photo this folder is about: 2x3.5 (exact setting, the 2x button, blur 3.5), usual1.0 (a
Mac's usual setting, 1x, blur 1.0) or 1x2.5 (exact setting, 1x, blur 2.5), all saved as HEIC with a phone's contrast.
"""
import json, os, subprocess, sys, tempfile, time
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import cellcode, shoot                                          # noqa: E402
POINTS = {'2x3.5': '--sub 2 --m 6.6 --blur 3.5 --noise 0.04 --contrast 0.8', 'usual1.0': '--sub 2 --m 2.9 --blur 1.0 --rescale 0.8707 --contrast 0.8',
          '1x2.5': '--sub 2 --m 3.3 --blur 2.5 --contrast 0.8'}
OUT = os.path.join(H, 'results', 'whole.jsonl')


def one(size, point, seed):
    with tempfile.TemporaryDirectory() as d:
        photo, out = os.path.join(d, 'photo.heic'), os.path.join(d, 'out.bin')
        shoot.shoot(size, photo, seed, POINTS[point].split())
        os.remove(os.path.join(d, 'photo.json'))                # what was pretended is no business of the reader's
        t = time.time()
        run = subprocess.run([sys.executable, os.path.join(H, 'read.py'), photo, out], capture_output=True, text=True, cwd=d)
        data = open(out, 'rb').read() if os.path.exists(out) else None
        ok = data == shoot.data_for(size, seed)
        r = dict(simulation=True, size=size, bytes=cellcode.layout(size).nbytes, chained=bool(cellcode.layout(size).start), point=point, options=POINTS[point], seed=seed,
                 read=ok, wrong_bytes_accepted=bool(data is not None and not ok), seconds=round(time.time() - t), log=run.stdout.splitlines()[-30:], error=run.stderr[-500:])
    with open(OUT, 'a') as f:
        f.write(json.dumps(r) + '\n')
    print(size, r['bytes'], point, seed, 'READ' if ok else 'not read', f'{r["seconds"]} s', run.stderr[-200:], flush=True)


def table():
    got = {}
    for l in open(OUT):
        r = json.loads(l)
        got.setdefault(r['point'], {}).setdefault((r['bytes'], r['size'], r['chained']), {})[r['seed']] = r['read']
    print('SIMULATION: pretend photos, read from the file alone, bytes compared.')
    for p in POINTS:
        for (b, s, ch), v in sorted(got.get(p, {}).items()):
            print(f'{p:<9} {b:>8,} bytes  {"chained" if ch else "as before":<10} size {s:<4} {sum(v.values())} of {len(v)} read (photos {", ".join(map(str, sorted(v)))})')


if __name__ == '__main__':
    if sys.argv[1] == 'table':
        table()
    else:
        for s in sys.argv[3:]:
            one(sys.argv[1], sys.argv[2], int(s))
