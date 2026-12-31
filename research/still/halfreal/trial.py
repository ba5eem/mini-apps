#!/usr/bin/env python3
"""Does the reader of E79 (../joint/read.py) read half-real photos?  HALF REAL: a pretend screen and hold, a measured camera (halfreal.py).

    S=folder python3 trial.py LIST.jobs OUT.jsonl            every line of a list that OUT has not got yet, one after the other

A line:  SEED SCREEN LENS KIND PHOTOS [name=value ...]       LENS: those of halfreal.py, or near-close, near-main15: ../zoom/check/near.py as it is, for comparison
The code is ../stronger/cellcode.py's z100 (100,128 bytes) with bytes fresh from the operating system.  The reader is a program of its own in an empty folder that holds the photo files and nothing else; only when
it has ended are its bytes laid beside the true ones.  pre=numbers: before the read, the file's numbers go through the sRGB curve once more; the reader, which undoes that curve and
then looks for straight sums of cells, so finds them on the file's own numbers, where real phones do their smoothing (where-smooth.py).  3000 s at most.  A line that ends by a signal (no memory) is no result and is run again.  Photos are made and read only when 5000 MB are free.
"""
import json, os, re, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.abspath(os.path.join(HERE, '..'))
ENV = dict(PATH=os.environ['PATH'], OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1')


def room():
    while int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read())[1]) < 5000 * 1024:
        time.sleep(15)


def make(d, n, seed, screen, lens, kind, count, *more):
    """photo n, in a process of its own, so that its memory is given back"""
    import numpy as np
    sys.path.insert(0, HERE)
    import halfreal as H
    N = H.load('near', '..', 'zoom', 'check', 'near.py')
    book = N.camera.module('cellcode', 'stronger', 'cellcode.py')
    if n == '0':
        truth = os.urandom(book.layout('z100').nbytes)
        open(d + '/truth', 'wb').write(truth); np.save(d + '/cells.npy', book.make('z100', truth))
    cells = np.load(d + '/cells.npy')
    pre, more = 'pre=numbers' in more, [w for w in more if w != 'pre=numbers']
    if lens.startswith('near-'):
        phone = lens[5:]; m, rng = N.load(phone), np.random.default_rng([int(seed), 77]); s = N.draw(rng, screen, phone, lens)
        for _ in range(int(n)):
            t = N.draw(rng, screen, phone, lens); s = dict(s, **{k: t[k] for k in ('mm', 'tip', 'tip_way', 'turn', 'off_x', 'off_y', 'focus_off', 'shake', 'shake_way')})
        s.update((k, type(s[k])(v)) for k, v in (w.split('=') for w in more))
        while not N.camera.inside(m, s):
            s['mm'] *= 1.005
        p, facts = N.camera.shoot(m, cells, s, rng)
        facts = dict(facts, mm=s['mm'], quality=s['quality'])
    else:
        p, facts = H.photo(cells, int(seed), lens, screen, kind, int(n), **dict(w.split('=') for w in more))
        m = N.load(facts['phone'])
    if pre:                                                                           # the photo file as the phone left it, opened, its numbers put through the sRGB curve once more, and saved with little loss
        from PIL import Image
        m.save(p, f'{d}/first.heic', facts['quality'])
        p = np.round(255 * H.number(np.asarray(Image.open(f'{d}/first.heic').convert('RGB')) / 255.)).astype(np.uint8); os.remove(f'{d}/first.heic')
    m.save(p, f'{d}/given/{n}.heic', 95 if pre else facts['quality'])
    json.dump({k: facts[k] for k in ('pixels_a_cell', 'corners_degrees', 'mm', 'noise_y', 'shown_y', 'left', 'sides', 'law', 'too_dark', 'too_bright', 'corners') if k in facts}, open(f'{d}/notes{n}', 'w'))


def one(out, words):
    seed, screen, lens, kind, count, *more = words
    line = dict(half_real=not lens.startswith('near-'), line=' '.join(words))
    with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
        os.mkdir(d + '/given'); made = []
        for n in range(int(count)):
            room()
            r = subprocess.run([sys.executable, os.path.abspath(__file__), 'make', d, str(n), *words], capture_output=True, text=True, env=ENV)
            if r.returncode:
                print(words, 'no photo', r.returncode, r.stderr[-800:], flush=True)
                open(out, 'a').write(json.dumps(dict(line, read='no', stopped=f'no photo, {r.returncode}')) + '\n')
                return
            made.append(json.load(open(f'{d}/notes{n}')))
        truth = open(d + '/truth', 'rb').read(); os.remove(d + '/truth'); os.remove(d + '/cells.npy')
        room(); t = time.time(); stopped = ''
        with open(d + '/said', 'w') as f:
            try:
                q = subprocess.run([sys.executable, os.path.join(STILL, 'joint', 'read.py'), *sorted(os.listdir(d + '/given')), d + '/out.bin'], stdout=f, stderr=f, env=ENV, timeout=3000, cwd=d + '/given')
                stopped = f'by signal {-q.returncode}' if q.returncode < 0 else ''
            except subprocess.TimeoutExpired:
                stopped = 'after 3000 s'
        said = open(d + '/said').read().replace(d, '')
        got = open(d + '/out.bin', 'rb').read() if os.path.exists(d + '/out.bin') else None
    numbers = lambda what: [float(x) for x in re.findall(what + r' ([\d.]+)', said)]
    line.update(read='no' if got is None else 'yes' if got == truth else 'WRONG', stopped=stopped, seconds=round(time.time() - t), first=numbers('first look: the known cells carry'),
                carried=numbers('(?<!first look: the )(?:known cells carry|judged together:|arried:?)'), rounds=[int(x) for x in re.findall(r"'rounds': (\d+)", said)], made=made, said=said.strip().splitlines()[-5:])
    open(out, 'a').write(json.dumps(line) + '\n')
    print(' '.join(words), '|', line['read'], stopped, 'first', line['first'], 'then', line['carried'][-3:], line['rounds'], line['seconds'], 's | px a cell', [m['pixels_a_cell'] for m in made], flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'make':
        make(*sys.argv[2:])
    else:
        for l in open(sys.argv[1]):
            w = l.split('#')[0].split()
            done = [json.loads(x) for x in open(sys.argv[2])] if os.path.exists(sys.argv[2]) else []
            if w and not any(x['line'] == ' '.join(w) and not x['stopped'].startswith(('by', 'no')) for x in done):
                one(sys.argv[2], w)
