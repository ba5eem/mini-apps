#!/usr/bin/env python3
"""The new reader on photo files that are still there from older trials, whose outcome with today's reader (../../trust/) is written down already.  SIMULATION ONLY.

    S=folder python3 again.py LIST OUT.jsonl        every line of the list that OUT has not got yet:  FOLDER SIZE, a folder with given/ (the photos) and truth, or ../truth/its-name

The reader is a program of its own, started by ../../reader/check/watch.py with the photos and nothing else, as in ../../trust/trial.py.  carried: the share of ALL the code's bits that the
guesses really carried, worked out afterwards with the true bytes: before the single pixels, when the code was first asked after them, and at best.
"""
import importlib.util, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('trust_trial', os.path.join(HERE, '..', '..', 'trust', 'trial.py'))
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)
T.FILES['weights'] = ('weights/read.py', 'weights/finer.py', 'weights/finer.c')
jobs, results = sys.argv[1:]
for l in open(jobs):
    if not l.strip() or l.startswith('#'):
        continue
    folder, size = l.split()
    name = os.path.basename(folder)
    done = [json.loads(x)['photos'] for x in open(results)] if os.path.exists(results) else []
    if name in done:
        continue
    d = os.path.join(os.environ['S'], name)
    os.makedirs(d, exist_ok=True)
    shutil.copytree(folder + '/given', d + '/given', dirs_exist_ok=True)
    truth = next(f for f in (folder + '/truth', os.path.join(os.path.dirname(folder), 'truth', name)) if os.path.isfile(f))
    shutil.copy(truth, d + '/truth')
    line = dict(simulated=True, photos=name, size=size, **T.read('weights', d, sorted(os.listdir(d + '/given')), size))
    with open(results, 'a') as f:
        f.write(json.dumps(line) + '\n')
    print(name, '|', line['read'], line['carried'], line['rounds'], 'rounds', line['seconds'], 's', line['most_mb'], 'MB', line['end'][-90:].replace('\n', ' / '), flush=True)
