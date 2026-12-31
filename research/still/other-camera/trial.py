"""One trial: fresh random bytes -> a pretend photo -> the reader, in a process of its own -> compare.  Simulated.

    python3 trial.py results.jsonl NOTE mild|careful tablet|laptop [setting=value ...]

The reader gets a photo called photo.heic in an empty folder and the name of the file to write, and nothing else: no
settings, no seed, no truth, an environment with only PATH and thread counts.  A line of JSON is added per trial,
read or not.  With READER=longer.py another reader
is run, and the line in the results says which.  With WATCH=file, strace lists every file and connection the reader opens.
"""
import hashlib, json, os, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'nearer')]
import numpy as np
import camera, cellcode                                                                  # noqa: E402

READER = os.environ.get('READER', os.path.join('..', 'nearer', 'read.py'))
results, note, kind, screen = sys.argv[1:5]
seed = int.from_bytes(os.urandom(6), 'big')
rng = np.random.default_rng(seed)
while True:
    s = camera.draw(rng, kind)
    s['screen'] = screen
    for a in sys.argv[5:]:
        k, v = a.split('=')
        s[k] = v if k in ('blend', 'screen') else type(s[k])(float(v))
    if camera.fits(s) or 'mm' in ' '.join(sys.argv[5:]):
        break
truth = os.urandom(cellcode.layout('p100').nbytes)
t0 = time.time()
photo, facts = camera.shoot(cellcode.make('p100', truth), s, rng)
with tempfile.TemporaryDirectory(dir=os.environ.get('PHOTOS')) as d:
    name, out = os.path.join(d, 'photo.heic'), os.path.join(d, 'out.bin')
    camera.save(photo, name, s['quality'])
    if os.environ.get('KEEP'):
        camera.save(photo, os.environ['KEEP'], s['quality'])
    size = os.path.getsize(name)
    del photo
    t1 = time.time()
    try:
        watch = ['strace', '-f', '-e', 'trace=file,network', '-o', os.environ['WATCH']] if os.environ.get('WATCH') else []
        p = subprocess.run(watch + [sys.executable, os.path.join(HERE, READER), name, out], cwd=d,
                           capture_output=True, text=True, timeout=1800,
                           env=dict(PATH=os.environ['PATH'], OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
                                    PYTHONUNBUFFERED='1'))
        said = (p.stdout + p.stderr).replace(d, '').strip().splitlines()
    except subprocess.TimeoutExpired as e:
        said = (e.stdout or b'').decode().replace(d, '').strip().splitlines() + ['stopped after 1800 s']
    got = open(out, 'rb').read() if os.path.exists(out) else b''
    wrong = None if len(got) != len(truth) else int((np.frombuffer(got, np.uint8) != np.frombuffer(truth, np.uint8)).sum())
line = dict(note=note, reader=READER, simulated=True, read=got == truth, bytes_wrong=wrong, screen=screen, kind=kind,
            changed=sys.argv[5:], facts=facts, file_bytes=size, make_s=round(t1 - t0), read_s=round(time.time() - t1),
            said=said[-16:], settings={k: round(v, 5) if isinstance(v, float) else v for k, v in s.items()}, seed=seed)
with open(results, 'a') as f:
    f.write(json.dumps(line) + '\n')
print(note, screen, kind, *sys.argv[5:], 'READ' if line['read'] else 'NOT READ', said[-2:])
