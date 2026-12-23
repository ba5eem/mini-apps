"""Many pretend photos of still codes, each read by read.py from the file alone.  SIMULATION ONLY.

    python3 trials.py one TAG RUNG EXT SEED [pretend.py options]     one photo; adds a line to results/TAG.jsonl
    python3 trials.py climb TAG EXT RUNGS [pretend.py options]       from the biggest of RUNGS (as in "hgfe") down, until one is
                                                                     read from three photos out of three
    python3 trials.py table TAG [TAG ...]                            what came back, grouped -> printed

A photo counts as read only if the bytes that came out are the bytes that went in (they are made again from the seed
here, after the reader has finished).
"""
import collections, json, os, sys, tempfile
import cellcode, read, shoot
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')


def one(tag, rung, ext, seed, options, show=False):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, 'photo.' + ext)
        shoot.shoot(rung, path, seed, options)
        size = os.path.getsize(path)
        lines = []
        try:
            data, facts = read.Reader(path, log=lines.append).read()
        except Exception as e:                                       # a reader that falls over has not read it
            data, facts = None, dict(why=repr(e))
    ok = data == shoot.data_for(rung, seed)
    r = dict(simulation=True, tag=tag, rung=rung, bytes=cellcode.layout(rung).nbytes, ext=ext, seed=seed, options=' '.join(options),
             read=ok, wrong_bytes_accepted=bool(data is not None and not ok), file_bytes=size, facts=facts)
    if show or not ok:
        r['log'] = lines
    os.makedirs(RES, exist_ok=True)
    with open(os.path.join(RES, tag + '.jsonl'), 'a') as f:
        f.write(json.dumps(r) + '\n')
    print(rung, r['bytes'], ext, seed, r['options'], '| READ' if ok else '| not read', facts.get('errs'), facts.get('passes'), facts.get('why', ''), flush=True)
    return r


def climb(tag, ext, rungs, options):
    for g in rungs:
        if all(one(tag, g, ext, seed, options)['read'] for seed in (1, 2, 3)):
            return


def table(tags):
    got = collections.OrderedDict()
    for t in tags:
        for l in open(os.path.join(RES, t + '.jsonl')):
            r = json.loads(l)
            got.setdefault((r['options'], r['ext'], r['bytes'], r['rung']), []).append(r['read'])
    for (o, e, b, g), v in sorted(got.items()):
        print(f'{o:<60} {e:<5} {g} {b:7d} bytes  read {sum(v)} of {len(v)}')


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        one(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]), sys.argv[6:])
    elif sys.argv[1] == 'climb':
        climb(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
    else:
        table(sys.argv[2:])
