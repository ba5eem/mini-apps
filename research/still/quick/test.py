"""Every quick function against the old one, on what it is really given while a photo is read.

    python3 test.py out.json photo [photo ...]

The old reader reads the photo.  At some calls of each function that quick.py replaces, the quick one goes first on a copy of everything, then the old one, and the reader goes on with what
the old one says.  So the quick ones are tried on true input and their mistakes, if any, do not add up here; whether they add up is what the counts are for (count.py).
Some quick functions know only what other quick ones have made (the places of the pixels in 16 bits, the weights as sums of fine bumps).  Given what the old ones made they give way to the old
one, which is counted and is no comparison: those are to be tried with REST=new.
Kept for each function: how often it was called and compared, the seconds of both on the same calls, and for everything it gives back or changes the biggest difference and the usual one
(the root of the mean square), each as a share of how much the numbers themselves vary.  ONLY="learn times" tries only these, and with
REST=new the reader uses the quick ones for all others, which is sooner done.  SET="MORE=1" changes numbers at the top of quick.py's functions: with it learn() is given the same pixels as
the old one, and what is compared is the sums and not the luck of the draw.  QUICK="-look" leaves the quick look() out, so that what it calls is compared one by one."""
import copy, json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
out, *photos = sys.argv[1:]
os.environ['QUICK'], os.environ['WAYS'] = os.environ.get('QUICK', ''), '1'
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location('quick_reader', os.path.join(HERE, 'read.py'))
r = importlib.util.module_from_spec(spec)
sys.modules['quick_reader'] = r
spec.loader.exec_module(r)
quick, ONLY, REST = r.quick, os.environ.get('ONLY', '').split(), os.environ.get('REST', 'old')
CALLS = {0, 1, 2, 3, 5, 8, 13, 21, 40, 80, 160, 320, 640, 1280, 2560}
LEAVE = {'log', 't0', 'found', 'lay', 'reader', 'rd', 'code', 'last', 'kept', 'shots', 'solo', 'alone', 'for', 'finely', 'src', 'P_'}
MODE, found = [None], {}
for s in os.environ.get('SET', '').split():
    assert hasattr(quick, s.split('=')[0])
    setattr(quick, s.split('=')[0], type(getattr(quick, s.split('=')[0]))(float(s.split('=')[1])))


def save(o, seen):
    if isinstance(o, np.ndarray):
        return ('array', o, o.copy()) if o.flags.writeable else ('as it is', o, None)
    if isinstance(o, dict):
        return 'dict', o, {k: save(v, seen) if k not in LEAVE else ('as it is', v, None) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return 'list', o, [save(v, seen) for v in o]
    if isinstance(o, np.random.Generator):
        return 'dice', o, copy.deepcopy(o.bit_generator.state)
    if hasattr(o, '__dict__') and type(o).__module__ in KNOWN and id(o) not in seen:
        seen.add(id(o))
        return 'object', o, {k: save(v, seen) if k not in LEAVE else ('as it is', v, None) for k, v in vars(o).items()}
    return 'as it is', o, None


KNOWN = {'slow_reader', 'anylens_reader', 'trust_reader', 'one_reader', 'read', 'places', 'maps', 'judge', 'pixels', 'lean', 'frame', 'glass', 'lens', 'find', 'finer', 'decoder'}


def back(s):
    """Puts everything back as it was, in the very same objects."""
    kind, o, kept = s
    if kind == 'array':
        np.copyto(o, kept)
    elif kind == 'dict':
        for k in [k for k in o if k not in kept]:
            del o[k]
        for k, v in kept.items():
            o[k] = back(v)
    elif kind == 'list':
        new = [back(v) for v in kept]
        if isinstance(o, list):
            o[:] = new
    elif kind == 'dice':
        o.bit_generator.state = kept
    elif kind == 'object':
        for k in [k for k in vars(o) if k not in kept]:
            delattr(o, k)
        for k, v in kept.items():
            object.__setattr__(o, k, back(v))
    return o


def plain(o, name, res, seen=None):
    """Everything with numbers in it, by name, copied."""
    seen = set() if seen is None else seen
    if isinstance(o, quick.Sums):
        o = o.full()
    if isinstance(o, np.ndarray) and o.dtype.kind in 'fiub':
        res[name] = o.astype(np.float64 if o.size < 2e6 else np.float32)
    elif isinstance(o, (int, float, np.number, bool)):
        res[name] = np.array([float(o)])
    elif isinstance(o, dict):
        for k, v in o.items():
            if k not in LEAVE: plain(v, f'{name}.{k}', res, seen)
    elif isinstance(o, (list, tuple)):
        for k, v in enumerate(o):
            plain(v, f'{name}[{k}]', res, seen)
    elif hasattr(o, '__dict__') and type(o).__module__ in KNOWN and id(o) not in seen:
        seen.add(id(o))
        for k, v in vars(o).items():
            if k not in LEAVE: plain(v, f'{name}.{k}', res, seen)
    return res


def changed(args, before):
    """What a call left in what it was given, without what is as it was."""
    now, old = plain(args, 'given', {}), before
    return {k: v for k, v in now.items() if k not in old or old[k].shape != v.shape or not np.array_equal(old[k], v, equal_nan=True)}


def compare(label, new, old):
    f = found[label]
    for k in sorted(set(new) | set(old)):
        short = ''.join(c for c in k if not c.isdigit()).replace('[]', '')
        w = f['off'].setdefault(short, dict(most=0., usual=0.))
        if k not in new or k not in old or new[k].shape != old[k].shape:
            w['most'] = w['usual'] = 'not the same thing'
            continue
        if isinstance(w['most'], str) or not old[k].size:
            continue
        a, b = new[k], old[k]
        same = ~(np.isfinite(a) & np.isfinite(b))
        d = np.where(same, 0, a - b)
        size = float(np.std(np.where(same, 0, b))) or float(np.abs(np.where(same, 0, b)).max()) or 1.
        w['most'], w['usual'] = max(w['most'], float(np.abs(d).max()) / size), max(w['usual'], float(np.sqrt(np.mean(d ** 2))) / size)
        if (np.isfinite(a) != np.isfinite(b)).any():
            w['no numbers'] = int((np.isfinite(a) != np.isfinite(b)).sum())


def widened(args):
    """scipy, which the old functions look the photo up with, knows no numbers of 16 bits: they get it in 32.  -> what to give, and what to put back."""
    swapped, given = [], []
    for a in args:
        if isinstance(a, np.ndarray) and a.dtype == np.float16:
            a = a.astype(np.float32)
        for o in (a, getattr(a, 'rd', None)):
            if type(o).__module__ in KNOWN and isinstance(vars(o).get('img'), np.ndarray) and o.img.dtype == np.float16:
                swapped.append((o, o.img))
                o.img = o.img.astype(np.float32)
            if type(o).__module__ in KNOWN and getattr(getattr(o, 'src', None), 'planes', None) is not None:
                quick.unplaned(o.src)                                 # nor do they know the quick show()'s way of keeping what a screen shows
        given.append(a)
    return given, swapped


def drawn(src, given, mask=None):
    """What show() leaves and gives, in one form for both.  The quick one draws only what is looked at (mask), and its errors are other ones of the same size."""
    X, E = given
    mask = X.any(1) if mask is None else mask
    H = int(len(X) ** .5)
    if getattr(src, 'planes', None) is not None:
        flat = lambda a: a[:, :, :H].transpose(2, 1, 0).reshape(H * H, -1).astype(np.float32)[mask]
        mean, rest, slope = (flat(a) for a in src.planes[:3])
    else:
        mean, rest, slope = src.mean.reshape(H * H, -1)[mask], src.rest.reshape(H * H, -1)[mask], src.slope.reshape(H * H, -1)[mask]
    return {'X': X[mask], 'the size of E': E[mask].std(0), 'mean': mean, 'rest': rest, 'slope': slope}, mask


def both(label, new, old):
    f = found[label] = dict(calls=0, compared=0, gave_way=0, quick=0., slow=0., off={})

    def call(*a, **k):
        if MODE[0]:
            return (new if MODE[0] == 'new' else old)(*a, **k)
        n, f['calls'] = f['calls'], f['calls'] + 1
        if n not in CALLS or ONLY and label not in ONLY:
            if REST == 'new':
                return new(*a, **k)
            MODE[0] = 'old'
            try:
                return old(*a, **k)
            finally:
                MODE[0] = None
        args = list(a) + list(k.values())
        kept, was = save(args, set()), plain(args, 'given', {})
        try:
            MODE[0] = 'new'
            t, w = time.process_time(), quick.WAYS.get(label, 0)
            given = new(*a, **k)
            f['gave_way'] += quick.WAYS.get(label, 0) > w
            f['quick'] += time.process_time() - t
            got = dict(plain(given, 'gives', {}), **changed(args, was))
            if label == 'show':
                got, mask = drawn(a[0], given)
            back(kept)
            MODE[0] = 'old'
            wide, swapped = widened(a)
            t = time.process_time()
            given = old(*wide, **k)
            f['slow'] += time.process_time() - t
            for o, img in swapped:
                o.img = img
            compare(label, got, drawn(a[0], given, mask)[0] if label == 'show' else dict(plain(given, 'gives', {}), **changed(args, was)))
            f['compared'] += 1
        finally:
            MODE[0] = None
        return given
    return call


for name, (where, old) in quick.BEFORE.items():
    setattr(where, name, old)
WHOLE = 'finish', 'Code', 'levels', 'score'                            # these call the old one
whole = lambda label: label in WHOLE or label.startswith('whole ')
for label, (where, name, old) in sorted(quick.DONE.items(), key=lambda d: not whole(d[0])):
    if whole(label):                  # and leave nothing out here
        if any(name in c.__dict__ for c in where.__mro__[1:]) and old in [c.__dict__.get(name) for c in where.__mro__[1:]]:
            delattr(where, name)                                      # it had been taken over from another class
        else:
            setattr(where, name, old)
        continue
    new = where.__dict__[name] if isinstance(where, type) else getattr(where, name)
    twice = both(label, new, old)
    setattr(where, name, twice)
    for other in [m for n, m in sys.modules.items() if n.split('.')[0] not in ('numpy', 'scipy')]:
        if getattr(other, name, None) is new and not isinstance(where, type) and other is not quick:
            setattr(other, name, twice)
try:
    r.trust.main(photos)
except SystemExit as e:
    print('exit', e)
finally:
    with open(out, 'w') as f:
        json.dump(dict(photos=[os.path.basename(p) for p in photos], functions=found), f, indent=1)
    for label, f in found.items():
        print(f'{label:16} {f["calls"]:6} calls, {f["compared"]:3} compared{" (the quick one gave way " + str(f["gave_way"]) + " times)" if f["gave_way"] else ""}: {f["slow"]:8.3f} s, now {f["quick"]:7.3f} s')
        for k, w in f['off'].items():
            print(f'      {k:40} most {w["most"] if isinstance(w["most"], str) else format(w["most"], ".2g"):>10}   usual {w["usual"] if isinstance(w["usual"], str) else format(w["usual"], ".2g"):>10}', w.get('no numbers', ''))
