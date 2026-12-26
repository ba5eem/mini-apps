#!/usr/bin/env python3
"""The lines of a list that have no result yet:   python3 rest.py LIST.jobs OUT.jsonl | xargs -P 2 -L 1 python3 trial.py OUT.jsonl

A line has a result when OUT.jsonl holds one with the same seed, code, screen, camera, number of photos and words.  A line that was stopped by a signal (the computer
ran out of memory) is no result, so it is given out again.  Nothing is run twice, and no line of results is touched.  jobs.sh runs a whole list; this is for a list
that was cut off (count.jobs was, after five lines, when the computer was restarted)."""
import json, os, sys
done = set()
if os.path.exists(sys.argv[2]):
    for l in open(sys.argv[2]):
        d = json.loads(l)
        if not d['stopped'].startswith('by'):
            done.add(' '.join([str(d['seed']), d['rung'], d['screen'], d['camera'], str(d['photos'])] + d['changed']))
for l in open(sys.argv[1]):
    l = ' '.join(l.split('#')[0].split())
    if l and l not in done:
        done.add(l)
        print(l)
