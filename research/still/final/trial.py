#!/usr/bin/env python3
"""Whole reads of fresh pretend photos by a reader that is given the files and nothing else.  SIMULATION ONLY.

    python3 trial.py RESULTS.jsonl SCREEN CAMERA PHOTOS [SIZE] [EFFECT=NUMBER ...]        one trial, one more line in RESULTS.jsonl

SCREEN  exact, usual (a Mac that shrinks the page), tablet, phone; and exact15 ... for the main camera at 15 cm (../realcam/trial.py)
CAMERA  close: the iPhone's close-up camera at 4 to 6 cm, held by hand (../nearer/close.py, lens "careful").  Drawn at random for every trial:
          tipped by up to 10 degrees any way, turned by up to 5, up to 5 cells off the middle, m 5.7 to 6.1, a screen of 300 to 500 nits
          (that gives the noise), a hand of 2 to 8 mm a second, 1/40 s
        typical, careful, typical_raw, careful_raw ...: the main camera at 20 cm (../realcam/trial.py), tipped, turned and placed at random in
          the same way.  Its noise is fixed and its hand is still.
PHOTOS  how many are taken of the code, as if in one go, and read together

A code is made of random bytes from the operating system, photos are taken of it, read.py reads them in a program of its own, and the bytes
that it wrote are compared with those that went in by a third (cmp).
EFFECT: what ../check2/make.py and close.py know, and for the main camera also
  edge=1.4               the blur grows from the camera's own in the middle of the picture to 1.4 camera pixels at its corners
  rule=cubic-light-0.37  a Mac that shrinks its picture by another rule, and starts it elsewhere on its pixels (../mac/screen.py)
NOTE=words is kept in the line, SAID=file keeps all that the reader said, LIMIT=seconds stops it (1500 if not given)."""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
ENV = {k: v for k, v in dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1').items() if k not in ('NOTE', 'SAID')}
READER = 'read.py frame.py pixels.py pixels.c glass.py rounds.py cellcode.py'.split()
CLOSE = 'wide_careful hold=10 m=5.9 nits=400 time=.025 speed=5 vary=1'.split()


def make(argv):
    """In a program of its own: ../check2/make.py, with the sizes of this folder and the blur that grows."""
    sys.path[:0] = [HERE, os.path.join(HERE, '..'), os.path.join(HERE, '..', 'check2'), os.path.join(HERE, '..', '..', 'chart')]
    import cellcode                                                    # noqa: F401  (first: make.py would find the one in the folder above)
    import make as m
    import numpy as np
    edge = [a for a in argv if a.startswith('edge=')]
    rule = [a[5:] for a in argv if a.startswith('rule=')]
    argv = [a for a in argv if not a.startswith(('edge=', 'rule='))]
    if rule:
        import importlib.util
        spec = importlib.util.spec_from_file_location('mac_screen', os.path.join(HERE, '..', 'mac', 'screen.py'))
        mac = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mac)
        m.real_screen = mac.real_screen(rule[0])
    if edge:
        far = float(edge[0][5:])

        class Lens(m.Lens):
            def gaussian_filter(self, x, sig, **kw):
                if kw.get('mode') != 'reflect':
                    return super().gaussian_filter(x, sig, **kw)
                a, no, near = self.a, self.colour, self.a.blur
                px = sig / np.sqrt(near ** 2 + 1 / 12)                   # samples to a camera pixel
                down, across = [((np.arange(n) - n / 2) / (375 / 2 * a.m * px)) ** 2 for n in x.shape]
                r2 = np.clip((down[:, None] + across[None]) / 2, 0, 1).astype(np.float32)             # 1 at the corners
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


def held():
    """How the main camera is held: words for ../../chart/pretend.py."""
    import numpy as np
    rng = np.random.default_rng(int.from_bytes(os.urandom(8), 'big'))
    way, tilt = rng.uniform(0, 2 * np.pi), 10 * np.sqrt(rng.uniform(0, 1))
    return [str(round(w, 2)) if isinstance(w, float) else w for w in
            ('--tilt', tilt * np.cos(way), tilt * np.sin(way), '--rotate', rng.uniform(-5, 5), '--shift', rng.uniform(-10, 10), rng.uniform(-10, 10))]


def main():
    sys.path.insert(0, os.path.join(HERE, '..', 'realcam'))
    from trial import CAMERAS, SCREENS
    results, screen, camera, count, more = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5:]
    size = more.pop(0) if more and '=' not in more[0] else 'k100'
    work = tempfile.mkdtemp()
    reader = hashlib.sha256(b''.join(open(os.path.join(HERE, f), 'rb').read() for f in READER)).hexdigest()[:8]      # so that no two readers are added up
    try:
        ext = 'png' if camera.endswith('unsaved') else 'dng' if camera.endswith('raw') else 'heic'
        photos, truth, out, said = [f'{work}/{i}.{ext}' for i in range(count)], work + '/truth', work + '/out.bin', work + '/said'
        if camera == 'close':
            take = [os.path.join(HERE, '..', 'nearer', 'close.py'), size, ','.join(photos), truth, screen] + CLOSE + more
        else:
            words = (SCREENS[screen] + ' ' + CAMERAS[camera]).split() + more
            effects = [w for w in words if re.match(r'[a-z]+=', w)]
            take = [__file__, 'make', size, ','.join(photos), truth] + effects + ['--'] + [w for w in words if w not in effects] + held()
        made = subprocess.run([sys.executable] + take, capture_output=True, text=True, env=ENV)
        if made.returncode:
            sys.exit(made.stderr)
        size_, photo_mb = os.path.getsize(truth), round(os.path.getsize(photos[0]) / 1e6, 2)
        shutil.move(truth, work + '.truth')                              # out of the photos' folder while the reader runs
        t, stopped = time.time(), False
        with open(said, 'w') as f:
            try:
                subprocess.run([sys.executable, os.path.join(HERE, 'read.py')] + photos + [out], stdout=f, stderr=f, env=ENV, timeout=int(os.environ.get('LIMIT', 1500)))
            except subprocess.TimeoutExpired:
                stopped = True
        took, said = time.time() - t, open(said).read()
        wrote = os.path.exists(out)
        same = wrote and subprocess.run(['cmp', '-s', out, work + '.truth']).returncode == 0
        rounds, carried = re.search(r"'rounds': (\d+)", said), [float(c) for c in re.findall(r'carried: ([\d.]+)', said)]
        line = dict(screen=screen, camera=camera, photos=count, more=more, size=size, bytes=size_, verdict='read' if same else 'WRONG BYTES' if wrote else 'not read',
                    rounds=rounds and int(rounds[1]), carried=carried and [carried[0], max(carried)], seconds=round(took), file_mb=photo_mb,
                    taken=[l.strip() for l in made.stdout.splitlines() if 'simulation' in l], reader=reader, note=os.environ.get('NOTE', ''))
        if not same:
            line['said'] = ('stopped after so long; ' if stopped else '') + said[-300:]
        print(json.dumps(line), flush=True)
        with open(results, 'a') as f:
            f.write(json.dumps(line) + '\n')
        if os.environ.get('SAID'):
            with open(os.environ['SAID'], 'a') as f:
                f.write(said + json.dumps(line) + '\n\n')
    finally:
        shutil.rmtree(work)
        if os.path.exists(work + '.truth'):
            os.remove(work + '.truth')


if __name__ == '__main__':
    make(sys.argv[2:]) if sys.argv[1] == 'make' else main()
