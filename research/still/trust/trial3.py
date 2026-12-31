#!/usr/bin/env python3
"""The count after the check: check/trial.py as it is, with two more kinds of sets (take.py here).  SIMULATION ONLY.

    S=folder python3 trial3.py list LIST.jobs OUT.jsonl        every line of a list (READERS KIND SEED SIZE SCREEN PHOTOS ENDING and what is put in)
    S=folder python3 trial3.py OUT.jsonl READER[,READER] KIND SEED SIZE SCREEN PHOTOS ENDING [name=value ...]

Everything is done by check/trial.py: each reader is a program of its own, shut in, with an empty disk over the repository and over the true bytes, and strace
listing what it opens.  What is in OUT already is left out, and a read that ended by signal 9 is run again and never written down.  Changed here, as it is loaded:
  the photos are made by take.py here, which knows "rawnear" and "three" and gives every other kind to check/take.py;
  the reader is given the files that are in the folder, by their names in order (a set may have a .dng and a .heic);
  SECOND=1: this run is a second one beside another of mine.  It starts a read or a photo only while nobody else's trial is running, and takes the list from
  its end.  CLAIMS=folder: a line is taken by the run that first makes a folder for it there, so that two runs never do the same line.
LIMIT: seconds for a read (check/trial.py: 900).  PURE=1 runs read.py itself, without watch.py round it.
"""
import hashlib, importlib.util, json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('check_trial', os.path.join(HERE, 'check', 'trial.py'))
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)
T.HERE = HERE                                                         # so that take.py here makes the photos
read, wait = T.read, T.B.wait


def others():
    """Trials that are not mine."""
    said = subprocess.run(['pgrep', '-af', 'trial'], capture_output=True, text=True).stdout.splitlines()
    return [l for l in said if 'trial' in l and '/trust/' not in l and 'pgrep' not in l]


def my_turn():
    wait()
    while os.environ.get('SECOND') and others():
        time.sleep(30)
        wait()


T.B.wait = my_turn
T.read = lambda reader, d, photos: read(reader, d, sorted(os.listdir(f'{d}/given')))

if __name__ == '__main__':
    if sys.argv[1] == 'list':
        jobs, results = sys.argv[2:]
        lines = [l for l in open(jobs) if l.strip() and not l.startswith('#')]
        for l in lines[::-1] if os.environ.get('SECOND') else lines:
            readers, *job = l.split()
            done = [json.loads(x) for x in open(results)] if os.path.exists(results) else []
            same = lambda x: [x['kind'], str(x['seed']), x['size'], x['screen'], str(x['photos']), x['ending']] + x['changed'] == job
            left = [r for r in readers.split(',') if not any(x['reader'] == r and same(x) for x in done)]
            while left and os.environ.get('SECOND') and others():       # takes no line before it may start
                time.sleep(30)
            if left and os.environ.get('CLAIMS'):
                try:
                    os.mkdir(os.path.join(os.environ['CLAIMS'], hashlib.sha256(' '.join(job).encode()).hexdigest()[:16]))
                except FileExistsError:
                    continue
            if left:
                T.trial(results, left, *job)
    else:
        T.trial(sys.argv[1], sys.argv[2].split(','), *sys.argv[3:])
