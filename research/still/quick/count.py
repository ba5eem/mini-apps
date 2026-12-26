"""Runs a reader on photos that were made earlier, one after another, and writes down what came of it.  One line of JSON for each set of photos.

    python3 count.py photos/ out.jsonl name=/path/to/read.py [words of the sets to take ...]

photos/ holds a folder for each set, with given/ (the photos) and truth (the bytes that were put in).  Each reader is started afresh, gets the photos' names and nothing else, and its
bytes are compared here.  seconds: by the clock; cpu: what the one core worked, which other programs on the computer change less; mb: the most memory it ever held.
Environment for the reader: whatever stands before the command.  CORES=0-1 ties it to some cores."""
import json, os, re, subprocess, sys, time

photos, out, reader, *want = sys.argv[1:]
name, path = reader.split('=', 1)
for d in sorted(os.listdir(photos)):
    if not os.path.exists(f'{photos}/{d}/taken') or want and not any(w in d for w in want):
        continue
    given = [f'{photos}/{d}/given/{f}' for f in sorted(os.listdir(f'{photos}/{d}/given'))]
    if os.path.exists(out) and any((r := json.loads(l))['set'] == d and r['reader'] == name for l in open(out)):
        continue
    log, got = f'{out}.{name}.{d}.txt', f'{out}.{name}.bin'
    if os.path.exists(got):
        os.remove(got)
    t = time.time()
    with open(log, 'w') as f:
        p = subprocess.Popen([sys.executable, path, *given, got], stdout=f, stderr=subprocess.STDOUT, env=dict(os.environ, MEM='1', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1'))
        _, status, used = os.wait4(p.pid, 0)
    s = open(log).read()
    code, truth = os.waitstatus_to_exitcode(status), f'{photos}/{d}/truth'
    data = open(got, 'rb').read() if os.path.exists(got) else None
    facts = re.findall(r"'rounds': (\d+)", s)
    row = dict(set=d, reader=name, read=data is not None, right=data is not None and data == open(truth, 'rb').read() if os.path.exists(truth) else None, exit=code,
               seconds=round(time.time() - t, 1), cpu=round(used.ru_utime + used.ru_stime, 1), mb=used.ru_maxrss // 1024, rounds=int(facts[-1]) if facts else None,
               first=[float(x) for x in re.findall(r'known cells carry ([\d.]+)', s)], carried=[float(x) for x in re.findall(r'carried: ([\d.]+)', s)],
               told=[float(x) for x in re.findall(r'the code tells ([\d.]+)', s)], load=round(os.getloadavg()[0], 1), when=time.strftime('%d %B %H:%M', time.gmtime()))
    with open(out, 'a') as f:
        f.write(json.dumps(row) + '\n')
    print(row, flush=True)
