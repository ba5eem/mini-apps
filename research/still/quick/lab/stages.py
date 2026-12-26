"""python3 stages.py old.txt new.txt: seconds of each stage from what two readers said with MEM=1, and the most memory up to its end.  A line of a table for each."""
import re, sys
def stages(f):
    out, last = {}, 0.
    now = 'open the photo'
    def put(name, t, mb):
        nonlocal last
        a = out.setdefault(name, [0., 0]); a[0] += t - last; a[1] = max(a[1], mb); last = t
    code = 0
    for l in open(f):
        m = re.match(r' *([\d.]+) s +(\d+) +(\d+) MB  (.*)', l)
        if not m: continue
        t, mb, s = float(m[1]), int(m[3]), m[4].strip()
        if s.startswith('opened'): k = 'open the photo'
        elif 'four sides' in s or s.startswith('frame') or (s.startswith('light') and 'find the code, its light' not in out and 'place' not in str(out)) or s.startswith('taken'): k = 'find the code, its light'
        elif s.startswith('error-correcting') : k = 'the error-correcting code' if code else 'the code, asked for the first time'; code += 1
        elif s.startswith('pixels:') or s.startswith('a repeat'): k = 'take out the pixels, look for a repeat'
        elif s.startswith('patch'): k = 'learn and judge in the middle'
        elif 'after look' in s: k = 'learn and judge the whole picture'
        elif 'in round' in s or s.startswith('round') : k = 'judge again with what the code says'
        elif code == 0: k = 'place the cells'
        else: k = 'judge again with what the code says'
        put(k, t, mb)
    out['all'] = [last, max(v[1] for v in out.values())]
    return out
a, b = stages(sys.argv[1]), stages(sys.argv[2])
for k in a: print(f'| {k} | {a[k][0]:.1f} | {b.get(k, [0, 0])[0]:.1f} | {a[k][1]} | {b.get(k, [0, 0])[1]} |')
