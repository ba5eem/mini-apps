#!/usr/bin/env python3
"""Half-real photos of our code, given to the whole reader.  HALF REAL.

    W=folder REST=folder STILL=copy of ../../ python3 trial.py LIST.jobs OUT.jsonl

A line of a list:  SEED SCREEN LENS REST PHOTOS SIZE [name=value ...]         REST, LENS and the words: photo.py.  PHOTOS: 1, 2 or 3 of one hold.  SIZE: z100, or a smaller size of ../../final/cellcode.py
Words for this file, not for the photo:
  reader=NAME.py   a reader of this folder in place of ../../whole/read.py           near=1   the photo is near.py's as it is (SIMULATED, to compare)
  NAME=value       in capitals: a setting for that reader
The bytes hang on the seed and the size.  The reader is a program of its own, in an empty folder with the photo files and nothing else; its bytes are laid beside the true ones when it has ended.
A read or a photo that a signal ended is no result: it is noted in OUT.jsonl.stopped and done again.  Photos are kept in W, so that a line with two photos has the first one of the line before.
"""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.environ.get('STILL') or os.path.abspath(os.path.join(HERE, '..', '..'))
W = os.environ['W']
ENV = dict({k: os.environ[k] for k in ('PATH', 'REST', 'KEEP_LIGHT') if k in os.environ}, STILL=STILL, HALFREAL=os.path.join(STILL, 'halfreal'), OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1')


def room(mb):
    while int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read())[1]) < mb * 1024:
        time.sleep(10)


def make(out, seed, screen, lens, rest, n, size, *words):
    """photo n of a hold, in a process of its own"""
    import numpy as np
    sys.path.insert(0, HERE)
    import photo as P
    words = dict(w.split('=') for w in words); H = P.halfreal(); N = H.load('near', '..', 'zoom', 'check', 'near.py')
    book = N.camera.module('cellcode', 'stronger', 'cellcode.py')
    truth = np.random.default_rng([int(seed), sum(size.encode()), 11]).integers(0, 256, book.layout(size).nbytes, np.uint8).tobytes()
    cells = book.make(size, truth)
    if int(words.pop('near', 0)):
        phone = dict(close='close', main='main15')[lens]; m, rng = N.load(phone), np.random.default_rng([int(seed), 77]); s = N.draw(rng, screen, phone, 'near-' + phone)
        for _ in range(int(n)):
            t = N.draw(rng, screen, phone, 'near-' + phone); s = dict(s, **{k: t[k] for k in ('mm', 'tip', 'tip_way', 'turn', 'off_x', 'off_y', 'focus_off', 'shake', 'shake_way')})
        s.update((k, type(s[k])(v)) for k, v in words.items())
        while not N.camera.inside(m, s):
            s['mm'] *= 1.005
        p, facts = N.camera.shoot(m, cells, s, rng); facts = dict(facts, mm=s['mm'], quality=s['quality'])
    else:
        p, facts = P.photo(cells, int(seed), lens, screen, rest, int(n), os.environ['REST'], **words)
        m = N.load('close' if lens == 'close' else 'main15')
    open(out + '.truth', 'wb').write(truth)
    m.save(p, out + '.part.heic', facts['quality'])
    json.dump({k: v for k, v in facts.items() if isinstance(v, (int, float, str, list))}, open(out + '.facts', 'w'))
    json.dump({k: facts[k] for k in ('pixels_a_cell', 'corners_degrees', 'mm', 'own', 'times', 'put_in', 'all_finenesses', 'shown_y', 'shown_c', 'too_dark', 'too_bright', 'corners', 'screen', 'f', 'tip') if k in facts}, open(out + '.json', 'w'))
    os.rename(out + '.part.heic', out + '.heic')


def one(out, words):
    seed, screen, lens, rest, count, size, *more = words
    reader = dict(w.split('=') for w in more).get('reader', '')
    words_ = [w for w in more if not w.startswith('reader=') and not w.split('=')[0].isupper()]
    told = dict(w.split('=') for w in more if w.split('=')[0].isupper())
    line = dict(half_real='near=1' not in more, line=' '.join(words)); made = []
    for n in range(int(count)):
        name = '-'.join([seed, screen, lens, rest, size, *words_, str(n)]).replace('/', '_'); at = f'{W}/photos/{name}'
        for _ in range(6):
            if os.path.exists(at + '.heic'):
                break
            room(5200); t = time.time()
            r = subprocess.run([sys.executable, os.path.abspath(__file__), 'make', at, seed, screen, lens, rest, str(n), size, *words_], capture_output=True, text=True, env=dict(ENV, W=W))
            if r.returncode == 0:
                print(time.strftime('%H:%M'), name, 'made', round(time.time() - t), 's', flush=True)
            else:
                print(name, 'no photo', r.returncode, r.stderr[-800:], flush=True)
                open(out + '.stopped', 'a').write(json.dumps(dict(what=name, exit=r.returncode)) + '\n')
                if r.returncode > 0:
                    return
                time.sleep(20)
        made.append(at)
    for _ in range(6):
        with tempfile.TemporaryDirectory(dir=W) as d:
            os.mkdir(d + '/given')
            for n, at in enumerate(made):
                shutil.copy(at + '.heic', f'{d}/given/{n}.heic')
            room(3000); t = time.time(); stopped = ''
            with open(d + '/said', 'w') as f:
                try:
                    q = subprocess.run([sys.executable, os.path.join(HERE, reader) if reader else os.path.join(STILL, 'whole', 'read.py'), *sorted(os.listdir(d + '/given')), d + '/out.bin'], stdout=f, stderr=f,
                                       env=dict(ENV, KEEP=W + '/kept', **told), timeout=3000, cwd=d + '/given').returncode
                except subprocess.TimeoutExpired:
                    q, stopped = 'late', 'after 3000 s'
            said = open(d + '/said').read().replace(d, '')
            got = open(d + '/out.bin', 'rb').read() if os.path.exists(d + '/out.bin') else None
        if not (isinstance(q, int) and q < 0):
            break
        open(out + '.stopped', 'a').write(json.dumps(dict(what=line['line'], exit=q)) + '\n'); time.sleep(20)
    else:
        return
    open(f"{W}/said/{line['line'].replace(' ', '-').replace('/', '_')}.txt", 'w').write(said)
    truth, asked = open(made[0] + '.truth', 'rb').read(), said.split('round 1:')[0]
    votes, looks = re.findall(r'the known cells carry ([\d.]+), before ([\d.]+): (kept|not kept)', asked), [float(x) for x in re.findall(r'carried: ([\d.]+) \(rate', asked)]
    after = [float(x) for x in re.findall(r'carried: ([\d.]+) \(rate [\d.]+\) in round', said)]
    line.update(read='no' if got is None else 'yes' if got == truth else 'WRONG', bytes=len(got) if got else 0, exit=q, stopped=stopped, seconds=round(time.time() - t), size_found=re.findall(r'code (\w+), \d quarter', said)[-1:],
                first=[float(x) for x in re.findall(r'first look: the known cells carry (-?[\d.]+)', said)], asked=float(votes[-1][0 if votes[-1][2] == 'kept' else 1]) if votes else looks[-1] if looks else None,
                best=max(after) if after else None, end=after[-1] if after else None, rounds=len(after), needs=(re.findall(r'\(rate ([\d.]+)\)', said) or [None])[0], made=[json.load(open(a + '.json')) for a in made], tail=said.strip().splitlines()[-2:])
    open(out, 'a').write(json.dumps(line) + '\n')
    print(time.strftime('%H:%M'), line['line'], '|', line['read'], stopped, 'first', line['first'], 'asked', line['asked'], 'best', line['best'], 'end', line['end'], line['rounds'], 'rounds', line['seconds'], 's | px', [m['pixels_a_cell'] for m in line['made']],
          'put in', [m.get('put_in') for m in line['made']], flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'make':
        make(*sys.argv[2:])
    else:
        for k in ('photos', 'said', 'kept'):
            os.makedirs(f'{W}/{k}', exist_ok=True)
        for l in open(sys.argv[1]):
            w = l.split('#')[0].split()
            done = [json.loads(x)['line'] for x in open(sys.argv[2])] if os.path.exists(sys.argv[2]) else []
            if os.path.exists(f'{W}/stop'):
                print('told to stop', flush=True); break
            if w and ' '.join(w) not in done:
                one(sys.argv[2], w)
        print('list done', flush=True)
