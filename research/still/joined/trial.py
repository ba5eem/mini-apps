#!/usr/bin/env python3
"""Counts, not single trials: fresh pretend photos at the settings of ../realcam/trial.py, read by a reader that is given the files and
nothing else.  SIMULATION ONLY.

    python3 trial.py RESULTS.jsonl SCREEN CAMERA SIZE PHOTOS TIMES [reader=FOLDER] [edge=1.4] [EFFECT=NUMBER ...]

TIMES codes are made of fresh random bytes, one after another, and PHOTOS pretend photos are taken of each (../check2/make.py, noise and
bytes from the operating system).  Each is read by read.py (of this folder unless reader= says otherwise) in a program of its own, and the
bytes it wrote are compared with those that went in by a third (cmp).  One line is added to RESULTS.jsonl for each.
edge=1.4: the blur grows from the camera's own in the middle of the picture to 1.4 camera pixels at its corners (green light;
red and blue keep their ratio to it)."""
import json, os, re, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
ENV = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')


def make(argv):
    """In a program of its own: ../check2/make.py, with the sizes of this folder and the blur that grows."""
    sys.path[:0] = [HERE, os.path.join(HERE, '..'), os.path.join(HERE, '..', 'check2'), os.path.join(HERE, '..', '..', 'chart')]
    import cellcode                                                    # noqa: F401  (first: make.py would find the one in the folder above)
    import make as m
    import numpy as np
    edge = [a for a in argv if a.startswith('edge=')]
    argv = [a for a in argv if not a.startswith('edge=')]
    if edge:
        far = float(edge[0][5:])

        class Lens(m.Lens):
            def gaussian_filter(self, x, sig, **kw):
                if kw.get('mode') != 'reflect':
                    return super().gaussian_filter(x, sig, **kw)
                a, no, near = self.a, self.colour, self.a.blur
                px = sig / np.sqrt(near ** 2 + 1 / 12)                   # samples to a camera pixel
                n = x.shape[0]
                q = (np.arange(n) - n / 2) / (375 / 2 * a.m * px)
                r2 = np.clip((q[:, None] ** 2 + q[None] ** 2) / 2, 0, 1).astype(np.float32)          # 1 at the corners
                steps = 4
                out = np.zeros_like(x)
                for k in range(steps):                                  # the square of the blur grows with the square of the distance
                    a.blur, self.colour = np.sqrt(near ** 2 + (far ** 2 - near ** 2) * k / (steps - 1)), no
                    out += super().gaussian_filter(x, px * np.sqrt(a.blur ** 2 + 1 / 12), **kw) * np.clip(1 - np.abs(r2 * (steps - 1) - k), 0, 1)
                a.blur = near
                return out
        m.Lens = Lens
    sys.argv = ['make.py'] + argv
    m.main()


def main():
    sys.path.insert(0, os.path.join(HERE, '..', 'realcam'))
    from trial import CAMERAS, SCREENS
    results, screen, camera, size, count, times = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]), int(sys.argv[6])
    more = [a for a in sys.argv[7:] if not a.startswith('reader=')]
    reader = ([a[7:] for a in sys.argv[7:] if a.startswith('reader=')] or [HERE])[0]
    ext = 'png' if camera.endswith('unsaved') else 'dng' if camera.endswith('raw') else 'heic'
    words = (SCREENS[screen] + ' ' + CAMERAS[camera]).split() + more
    fx, opts = [w for w in words if re.match(r'[a-z]+=', w)], [w for w in words if not re.match(r'[a-z]+=', w)]
    for n in range(times):
        work = tempfile.mkdtemp()
        try:
            photos, truth, out = [f'{work}/{i}.{ext}' for i in range(count)], work + '/truth', work + '/out.bin'
            made = subprocess.run([sys.executable, __file__, 'make', size, ','.join(photos), truth] + fx + ['--'] + opts, capture_output=True, text=True, env=ENV)
            if made.returncode:
                sys.exit(made.stderr)
            size_, photo_mb = os.path.getsize(truth), round(os.path.getsize(photos[0]) / 1e6, 2)
            shutil.move(truth, work + '.truth')                              # out of the photos' folder while the reader runs
            t = time.time()
            ran = subprocess.run([sys.executable, os.path.join(reader, 'read.py')] + photos + [out], capture_output=True, text=True, env=ENV)
            took = time.time() - t
            wrote = os.path.exists(out)
            same = wrote and subprocess.run(['cmp', '-s', out, work + '.truth']).returncode == 0
            said = ran.stdout + ran.stderr
            rounds, carried, seeds = re.search(r"'rounds': (\d+)", said), re.findall(r'carried: ([\d.]+)', said), re.findall(r'seed (\d+)', made.stdout)
            line = dict(screen=screen, camera=camera, more=more, size=size, bytes=size_, photos=count, verdict='read' if same else 'WRONG BYTES' if wrote else 'not read',
                        rounds=rounds and int(rounds[1]), carried=[float(c) for c in carried[:1] + carried[-1:]], file_mb=photo_mb, seconds=round(took), seeds=[int(s) for s in seeds],
                        reader=os.path.basename(os.path.normpath(reader)))
            if not wrote and not rounds:
                line['said'] = said[-300:]
            print(json.dumps(line), flush=True)
            with open(results, 'a') as f:
                f.write(json.dumps(line) + '\n')
        finally:
            shutil.rmtree(work)
            if os.path.exists(work + '.truth'):
                os.remove(work + '.truth')


if __name__ == '__main__':
    make(sys.argv[2:]) if sys.argv[1] == 'make' else main()
