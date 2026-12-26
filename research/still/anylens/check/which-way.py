#!/usr/bin/env python3
"""Which photos can the new way of finding change at all?  Only those on which the known cells agree 0.5 or less with what the usual way finds; for all others nothing new is asked.  SIMULATION ONLY.

    S=folder python3 which-way.py LIST.jobs >> which-way.txt      old photos that ../../trust/ (by way of ../../raw/read.py and its like) has read.  Only the finding of ../read.py is run, not the reading.
"""
import importlib.util, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
if __name__ == '__main__' and len(sys.argv) == 2:
    import shutil
    spec = importlib.util.spec_from_file_location('trial', os.path.join(HERE, 'trial.py'))
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    for l in open(sys.argv[1]):
        words = [w for w in l.split('#')[0].split() if not w.startswith('reader=')]
        if not words:
            continue
        d = os.path.join(os.path.abspath(os.environ['S']), 'ww-' + '-'.join(words))
        for n in trial.T.make(d, words) or []:
            p = subprocess.run([sys.executable, __file__, 'one', f'{d}/given/{n}'], capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
            print(' '.join(words), n, '|', p.stdout.strip().replace('\n', ' | ') or p.stderr[-300:], flush=True)
        os.environ.get('KEEP') or shutil.rmtree(d, ignore_errors=True)
elif __name__ == '__main__':
    spec = importlib.util.spec_from_file_location('anylens_read', os.path.join(HERE, '..', 'read.py'))
    new = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(new)

    class Enough(Exception):
        pass

    def stop(*a):
        raise Enough
    new.places.Known = stop
    said = []
    r = new.Reader(sys.argv[2], said.append)
    try:
        print(r.look())
    except Enough:
        ways = [s.split('known cells agree ')[1] for s in said if 'known cells agree' in s]
        taken = 'find.py' if isinstance(r.frame.k1, new.find.Lens) else 'usual'
        asked = any('looking for bent sides' in s for s in said)
        x, y = r.pl(new.np.array([0., 375, 375, 0]), new.np.array([0., 0, 375, 375]), 1)
        print(f'{"find.py asked" if asked else "find.py not asked"}, known cells agree {ways}, taken: {taken}')
