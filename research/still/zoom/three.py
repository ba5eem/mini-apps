#!/usr/bin/env python3
"""Makes count-three.jobs by the rule at the end of count.jobs: every line of its parts A, C and F that was not read from one photo, again with three.

    python3 three.py > count-three.jobs

Parts A, C and F are the lines of p100 with a 2x camera, the careful or the soft lens and one photo.  A line that was stopped by a signal is no result and is not looked at."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
lines = [json.loads(l) for l in open(os.path.join(HERE, 'count.jsonl'))]
print('# Made by three.py from count.jsonl, by the rule written at the end of count.jobs before anything was run:')
print('# every line of parts A, C and F that was not read from its one photo, again with three photos read together.')
n = 0
for d in lines:
    if d['rung'] == 'p100' and d['camera'].endswith('2') and d['photos'] == 1 and d['changed'][0] in ('careful', 'soft') and d['read'] != 'yes' and not d['stopped'].startswith('by'):
        print(d['seed'], d['rung'], d['screen'], d['camera'], 3, *d['changed'])
        n += 1
if not n:
    print('# No such line: all of them were read from one photo.')
