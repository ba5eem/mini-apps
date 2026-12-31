#!/usr/bin/env python3
"""Pretend photos at settings measured from real iPhone photos, read by one or more readers.  SIMULATION ONLY.

    python3 trial.py RESULTS.jsonl SCREEN CAMERA RUNG COUNT [READER ...]

SCREEN and CAMERA are names from the two lists below.  COUNT photos are made of one code holding fresh random bytes
(make.py), and each READER (a folder; default ..) is given only the photos, in a program of its own.  One line is
added to RESULTS.jsonl for each reader.  WORK=folder keeps the photos there under a fixed name, so another reader can be tried on them.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
# Camera pixels to a cell of 2 x 2 screen pixels, for an iPhone 14 Pro or 15 Pro at its closest focus, 20 cm, at 1x (../real2x)
SCREENS = dict(exact='--sub 2 --m 3.3', usual='--sub 2 --m 2.9 --rescale 0.8707', tablet='--sub 2 --m 2.8', phone='diamond=1 --phone --sub 3 --ss 12 --m 2.4',
               # an iPhone 13 Pro, or a 17 Pro Max by a weak source, gets to 15 cm
               exact15='--sub 2 --m 4.8', usual15='--sub 2 --m 4.1 --rescale 0.8707', tablet15='--sub 2 --m 4.0', phone15='diamond=1 --phone --sub 3 --ss 12 --m 3.5')
# Blur and sharpening: ../real (middle of the four readings, and the cautious end).  Saving quality: ../check2 (eight real files).
# Noise 0.02 is rougher at a code's sizes of detail than two real screen photos were (../realnoise).  The rest are guesses.
CAMERAS = dict(likely='disc=1 --blur 0.8 --sharpen 1.2 --contrast 0.8 --quality 60 --noise 0.02',
               careful='disc=1 red=1.2 blue=1.4 clean=1 --blur 1.2 --sharpen 0.6 --contrast 0.8 --quality 60 --noise 0.02',
               soft='disc=1 --blur 1.5 --sharpen 0.6 --contrast 0.8 --quality 60 --noise 0.02',
               # after the separate check of ../real (E38): 1.0 in the middle, softer in the corners, sharpening 1.2, a little more noise
               typical='disc=1 edge=1.35 --blur 1.0 --sharpen 1.2 --contrast 0.8 --quality 60 --noise 0.025', typical_raw='disc=1 edge=1.35 --blur 1.0 --noise 0.02',
               # an app of its own can take the finished picture before it is saved with loss
               likely_unsaved='disc=1 --blur 0.8 --sharpen 1.2 --contrast 0.8 --noise 0.02', careful_unsaved='disc=1 red=1.2 blue=1.4 clean=1 --blur 1.2 --sharpen 0.6 --contrast 0.8 --noise 0.02',
               # and it can take what the sensor saw
               likely_raw='disc=1 --blur 0.8 --noise 0.02', careful_raw='disc=1 red=1.2 blue=1.4 --blur 1.2 --noise 0.02', soft_raw='disc=1 --blur 1.5 --noise 0.02')


def main():
    results, screen, camera, rung, count, readers = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]), sys.argv[6:] or ['..']
    ext = 'png' if camera.endswith('unsaved') else 'dng' if camera.endswith('raw') else 'heic'
    words = (SCREENS[screen] + ' ' + CAMERAS[camera]).split()
    fx, opts = [w for w in words if re.match(r'[a-z]+=', w)], [w for w in words if not re.match(r'[a-z]+=', w)]
    keep = os.environ.get('WORK')
    work = os.path.join(keep, f'{screen}-{camera}-{rung}-{count}') if keep else tempfile.mkdtemp()
    os.makedirs(work, exist_ok=True)
    photos, truth = [f'{work}/{i}.{ext}' for i in range(count)], work + '/truth'
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
    if not os.path.exists(truth):
        made = subprocess.run([sys.executable, HERE + '/make.py', rung, ','.join(photos), truth] + fx + ['--'] + opts, capture_output=True, text=True, env=env)
        if made.returncode:
            sys.exit(made.stderr)
    want = open(truth, 'rb').read()
    first = False
    for reader in readers:
        if first and os.environ.get('UNTIL_READ'):                     # a later reader is only wanted if the ones before it failed
            break
        out, t = work + '/out.bin', time.time()
        if os.path.exists(out):
            os.remove(out)
        ran = subprocess.run([sys.executable, HERE + '/say.py', os.path.join(HERE, reader)] + photos + [out], capture_output=True, text=True, env=env)
        said = ran.stdout + ran.stderr
        got = open(out, 'rb').read() if os.path.exists(out) else None
        rounds, carried = re.search(r"'rounds': (\d+)", said), re.findall(r'carried: ([\d.]+)', said)
        line = dict(screen=screen, camera=camera, rung=rung, bytes=len(want), photos=count, reader=reader,
                    verdict='not read' if got is None else 'read' if got == want else 'WRONG BYTES', rounds=rounds and int(rounds[1]),
                    carried=[float(c) for c in carried[:1] + carried[-1:]], file_mb=round(os.path.getsize(photos[0]) / 1e6, 2), seconds=round(time.time() - t))
        first = first or got == want
        if got is None and 'rounds' not in said:
            line['said'] = said[-300:]
        print(json.dumps(line), flush=True)
        with open(os.path.join(HERE, results), 'a') as f:
            f.write(json.dumps(line) + '\n')
    if not keep:
        shutil.rmtree(work)


if __name__ == '__main__':
    main()
