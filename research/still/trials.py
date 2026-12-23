"""Many pretend photos of still codes, each read by read.py from the file alone.  SIMULATION ONLY.

    python3 trials.py one TAG RUNG EXT SEED [pretend.py options]     one photo; adds a line to results/TAG.jsonl
    python3 trials.py several TAG RUNG EXT SEED COUNT [options]      COUNT photos of one code, read together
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


def several(tag, rung, ext, seed, count, options):
    """`count` photos of one code, read together."""
    with tempfile.TemporaryDirectory() as d:
        paths = [os.path.join(d, f'{i}.{ext}') for i in range(count)]
        for i, p in enumerate(paths):
            shoot.shoot(rung, p, seed, options, another=i)
        lines = []
        data, facts = read.read_several(paths, log=lines.append)
    ok = data == shoot.data_for(rung, seed)
    r = dict(simulation=True, tag=tag, rung=rung, bytes=cellcode.layout(rung).nbytes, ext=ext, seed=seed, photos=count, options=' '.join(options),
             read=ok, wrong_bytes_accepted=bool(data is not None and not ok), facts=facts, log=lines)
    with open(os.path.join(RES, tag + '.jsonl'), 'a') as f:
        f.write(json.dumps(r) + '\n')
    print(rung, r['bytes'], ext, seed, f'{count} photos', r['options'], '| READ' if ok else '| not read', facts.get('errs'), facts.get('passes'), facts.get('why', ''), flush=True)


def climb(tag, ext, rungs, options):
    for g in rungs:
        if all(one(tag, g, ext, seed, options)['read'] for seed in (1, 2, 3)):
            return


def table(tags):
    """The biggest size read from every one of at least three photos, for each kind of photo, and how the next one up did."""
    got = {}
    for t in tags:
        for l in open(os.path.join(RES, t + '.jsonl')):
            r = json.loads(l)
            got.setdefault((r['options'], r['ext']), {}).setdefault(r['bytes'], {})[r['seed']] = r['read']
    print('SIMULATION ONLY: pretend photos, read from the file alone.  "setting": the Mac\'s exact display setting, or the usual one')
    print('that shrinks what a page draws, or the screen of another phone.  Blur is in camera pixels.  Three photos of each size; a size counts if all three read.\n')
    print('setting  photo  pixels a cell  blur |  biggest read | the next size up')
    def key(k):
        return (2 * ('--phone' in k[0]) + ('rescale' in k[0]), float(k[0].split('--m ')[1].split()[0]), float(k[0].split('--blur ')[1].split()[0]), k[1])
    for k in sorted(got, key=key):
        sizes = got[k]
        full = [b for b, v in sizes.items() if len(v) >= 3 and all(v.values())]
        top = max(full, default=0)
        up = sorted(b for b in sizes if b > top)
        print(f"{('exact', 'usual', 'phone')[key(k)[0]]:<8} {'raw' if k[1] == 'dng' else k[1]:<8} {key(k)[1]:9.1f} {key(k)[2]:7.1f} | {f'{top:,}' if top else 'none':>13} | "
              + (f'{up[0]:,}: {sum(sizes[up[0]].values())} of {len(sizes[up[0]])} read' if up else 'bigger sizes not tried'))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        one(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]), sys.argv[6:])
    elif sys.argv[1] == 'several':
        several(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]), int(sys.argv[6]), sys.argv[7:])
    elif sys.argv[1] == 'climb':
        climb(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
    else:
        table(sys.argv[2:])
