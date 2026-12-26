#!/usr/bin/env python3
"""Whole trials with the pretend close-up camera of close.py: a code of fresh random bytes, a photo (or several), a read.  SIMULATION ONLY.

    python3 trial.py RESULTS.jsonl SCREEN CAMERA RUNG COUNT [reader=nearer|main|focus] [photos=1] [kind=heic|dng|png] [limit=seconds] [note=word] [name=value ...]
    GLASS=1: with ../mac's way of judging (not tried from near; the count was made without).  KEEP=folder: copies of the photos that were not read go there

Each reader is another process, which is given the names of the photos and nothing else.  Every trial is one line of RESULTS.jsonl,
read or not.  "carried" is the share of the known cells' bits that the guesses carry when first judged and at their best;
the code's own rate is what is needed.  Numbers and names that close.py knows (m, mid, side, tiltx ...) can be changed.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
WHERE = dict(nearer=HERE, main=os.path.join(HERE, '..'), focus=os.path.join(HERE, '..', 'focus'))


def main():
    results, screen, camera, rung, count = *sys.argv[1:5], int(sys.argv[5])
    more = dict(e.split('=') for e in sys.argv[6:])
    readers, photos, kind, limit = more.pop('reader', 'nearer').split('+'), int(more.pop('photos', 1)), more.pop('kind', 'heic'), int(more.pop('limit', 1500))
    note = more.pop('note', None)
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
    for _ in range(count):
        with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
            names = [f'{d}/p{i}.{kind}' for i in range(photos)]
            r = subprocess.run([sys.executable, f'{HERE}/close.py', rung, ','.join(names), f'{d}/truth', screen, camera] + [f'{k}={v}' for k, v in more.items()], capture_output=True, text=True, env=env)
            if r.returncode:
                sys.exit(r.stderr[-1500:])
            made = [l.strip() for l in r.stdout.splitlines() if 'simulation' in l]
            for reader in readers:
                t, out = time.time(), f'{d}/out'
                if os.path.exists(out):
                    os.remove(out)
                log, err = f'{d}/said', ''
                with open(log, 'w') as f, open(log + '.err', 'w') as g:                       # in files, so that a long read can be watched
                    try:
                        subprocess.run([sys.executable, '-u', f'{HERE}/say.py', WHERE[reader]] + names + [out], stdout=f, stderr=g, env=env, timeout=limit)
                    except subprocess.TimeoutExpired:
                        err = f'stopped after {limit} s'
                said, err = open(log).read(), err or open(log + '.err').read()[-300:]
                same = os.path.exists(out) and open(out, 'rb').read() == open(f'{d}/truth', 'rb').read()
                carried = [float(x) for x in re.findall(r'(?:carried:|known cells carry|judged together:) ([\d.]+)', said)]
                fact = said.strip().splitlines()[-1] if said.strip() else ''
                line = dict(screen=screen, camera=camera, rung=rung, reader=reader, kind=kind, photos=photos, changed=more, read='yes' if same else 'WRONG' if os.path.exists(out) else 'no',
                            carried=[carried[0], max(carried)] if carried else None, light=re.findall(r'darkest part has (\[.*?\]) of', said)[-1:], guesses=re.findall(r'(?:first guesses|again): known cells wrong (\[.*?\])', said)[-1:],
                            bytes=os.path.getsize(f'{d}/truth'), seconds=round(time.time() - t), made=made, facts=fact[:300], trouble=err if not same and 'not read' not in err else '')
                if note:
                    line['note'] = note
                if not same and os.environ.get('KEEP'):                                      # photos that were not read, to look into
                    for k, n in enumerate(names + [f'{d}/truth', log]):
                        shutil.copy(n, os.path.join(os.environ['KEEP'], f'{int(t)}-{os.path.basename(n)}'))
                open(results, 'a').write(json.dumps(line) + '\n')
                print(f"{screen:7s} {camera:13s} {rung} {kind} x{photos} {reader:7s} {line['read']:5s} carried {line['carried']} light {line['light']} wrong {line['guesses']} {line['seconds']} s {more} {line['trouble'][-200:]} {fact[:90] if not same else ''}", flush=True)


if __name__ == '__main__':
    main()
