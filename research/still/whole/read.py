#!/usr/bin/env python3
"""The one whole reader.  EXPERIMENT, tried on pretend photos only.

    python3 read.py photo [photo ...] [out.bin]        .heic .jpg .png, or a raw .dng

It is given the photo files and nothing else.  It puts together what was made in the folders beside it, each replacing some steps of the ones below.  Only one thing about reading is new: a narrow vote
of finer.py is tried both ways before the reader gives up (vote() below; QUICK="-vote" leaves that out).

  ../anylens/read.py     finds the code whatever the lens did, never waits for ever, and stands on ../trust/, ../reader/, ../final/
  LIMIT = 4              the rule of ../trust/other/read.py: under 4 camera pixels to a cell an ordinary photo is judged the old way
  ../raw/read2.py        fills in photosites of a raw photo that show a wrong number, if there are any
  ../stronger/read.py    knows z100, the size with the stronger code, and gives it more patient rounds
  ../weights/finer.py    learns better how the photo makes a cell, for every size
  ../quick/quick.py      the slow functions of all of them in C
  swift.py               the slow functions of ../weights/ and ../stronger/ in C

Without a C compiler the old functions run, many times slower.  KEEP=folder keeps the compiled files, which take 15 to 20 seconds to make.  THREADS=4 shares the work out."""
import copy, importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.dirname(HERE)
sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]
LIMIT = 4                                                             # camera pixels to a cell


def load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STILL, *path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


anylens = load('anylens_reader', 'anylens', 'read.py')
trust = anylens.trust
base, judge, pixels = trust.base, trust.judge, sys.modules['pixels']
RULE = "trust.judge.far = lambda shot: not shot.raw and len(shot.parts) > 1 and sum(len(p['home']) for p in shot.parts) ** .5 / (SIDE + 2) < LIMIT"
with open(os.path.join(STILL, 'trust', 'other', 'read.py')) as _f:   # that file would load a second reader, so its rule stands here; and it must be the same
    assert RULE in _f.read()
exec(RULE, dict(trust=trust, LIMIT=LIMIT, SIDE=judge.SIDE))
stronger, finer = load('joint_reader', 'joint', 'read.py').join(trust)
_slow = os.environ.get('NO_FAST')
os.environ['NO_FAST'] = '1'                                           # its C files are compiled together with those of this folder, once
quick = load('quick', 'quick', 'quick.py')
del os.environ['NO_FAST']
if _slow is not None:
    os.environ['NO_FAST'] = _slow
swift = load('swift', 'whole', 'swift.py')
names = swift.put_in(quick, stronger, finer)
read_photos = trust.read_photos


# ------------------------------------------------------------------------------------------------ raw photos: photosites that show a wrong number

lean = sys.modules['lean']
with open(os.path.join(STILL, 'raw', 'read2.py')) as _f:             # its mend() alone: loading the whole file would load a second reader
    _text = _f.read()
_names = dict(np=trust.np, ndi=trust.ndi)
exec(compile(_text[_text.index('FAR = '):_text.index('plain, found')], 'raw/read2.py, mend', 'exec'), _names)
open_plain = lean.open_photo


def open_photo(path):
    img, processed, sites = open_plain(path)
    if processed or sites is None:
        return img, processed, sites
    np, ndi = trust.np, trust.ndi
    raw, n = _names['mend'](*sites)
    if not n:
        return img, processed, sites
    print(f'{n} photosites that showed a wrong number are filled in', flush=True)
    out = np.empty(raw.shape + (3,), np.float32)                      # the colours filled in again, the plain way
    for c, k in ((0, [[1, 2, 1], [2, 4, 2], [1, 2, 1]]), (1, [[0, 1, 0], [1, 4, 1], [0, 1, 0]]), (2, [[1, 2, 1], [2, 4, 2], [1, 2, 1]])):
        m = (sites[1] == c).astype(np.float32)
        k = np.array(k, np.float32)
        out[:, :, c] = ndi.convolve(raw * m, k, mode='mirror') / ndi.convolve(m, k, mode='mirror')
    return out, processed, (raw, sites[1])


lean.open_photo = open_photo


# ------------------------------------------------------------------------------------------------ a narrow vote, both ways

rounds = sys.modules['rounds']
plain_vote, plain_rounds, CLOSE, other = rounds.vote, rounds.plain, .01, []


def vote(jt, bt, cells, now, full, say):
    """finer.py's: does it help to take the three colours of a pixel apart?  The known cells say so, and what was not chosen is dropped.  Near the limit such a vote is often narrow, the draw of the pixels
    decides it, and then it decides whether the photo is read.  So here the other state is held on to, if it was not far behind: all but the big table, which a look from that state makes anew."""
    del other[:]
    keep, kept = finer.keep, []
    dice = lambda: [copy.deepcopy(s.rng) for s in jt.shots]

    def noted(jt):
        kept[:] = keep(jt)
        return tuple(kept)

    def both(jt, *a, **k):
        first = dice()
        new, then = full(jt, *a, **k)
        if abs(then - now - finer.BETTER) < CLOSE:
            chosen = then > now + finer.BETTER                        # what is not chosen is put aside by finer.py and not touched again, so no copies are needed
            whole, shots = kept if chosen else (jt.__dict__, [(s.band, s.moved, [dict(p) for p in s.parts]) for s in jt.shots])
            other[:] = [jt, not chosen, (dict(whole, G=None, Z=None), list(shots)), first if chosen else dice()]
        return new, then
    finer.keep = noted
    try:
        return plain_vote(jt, bt, cells, now, both, say)
    finally:
        finer.keep = keep


def rounds_both_ways(lay, *a, **k):
    """If the rounds between the reader and the code end with nothing, they are made once more from the state that was held."""
    del other[:]
    got = plain_rounds(lay, *a, **k)
    if got[0] is not None or not other:
        return got
    (jt, apart, state, dice), say, bt = other, a[4], rounds.Bits(lay)
    del other[:]
    say(f'that vote was narrow: once more from there, with the colours of a pixel {"taken apart" if apart else "as they are"}')
    finer.colours_apart(apart, jt)
    finer.put_back(jt, state)
    for s, d in zip(jt.shots, dice):
        s.rng = d
    jt.look(1.0, False)
    for _ in range(2):
        jt.judge(), jt.tune(), jt.pass_on()
    jt.together()
    begin, rounds.begin = rounds.begin, lambda *a, **k: (jt, bt, jt.out())
    try:
        more = plain_rounds(lay, *a, **k)
    finally:
        rounds.begin = begin
    return more[0], got[1] + more[1], got[2] + more[2]


if 'vote' not in os.environ.get('QUICK', ''):
    rounds.vote, rounds.plain = vote, rounds_both_ways


# ------------------------------------------------------------------------------------------------ each change sits where it should

def check():
    """What each part has put in must be what runs in the end, one over the other in this order.  A part that is loaded in another order would quietly undo a step of another one."""
    of = lambda C: [c.__module__ + '.' + c.__name__ for c in C.__mro__[:-1]]
    find, places, rounds = sys.modules['find'], sys.modules['places'], sys.modules['rounds']
    assert of(pixels.Shot) == ['finer.Shot', 'judge.Shot', 'lean.Shot', 'pixels.Shot'], of(pixels.Shot)
    assert of(pixels.Joint) == ['finer.Joint', 'anylens_reader.Joint', 'judge.Joint', 'lean.Joint', 'pixels.Joint'], of(pixels.Joint)
    assert base.Reader is anylens.Reader and of(base.Reader)[1] == 'trust_reader.Reader' and base.read_photos is trust.read_photos is anylens.read_photos
    assert trust.np.linalg.lstsq.__qualname__ == trust.np.linalg.svd.__qualname__ == 'careful.<locals>.f'
    assert pixels.edges is anylens.edges and places.Known is sys.modules['maps'].Known and places.find_frames is anylens.usual and find.SIDE == judge.SIDE
    assert plain_rounds.__module__ == 'stronger_read' and plain_vote is finer.vote and rounds.begin.__qualname__ == '_keep_the_best.<locals>.afresh' and rounds.keep is finer.keep
    assert all(n in sys.modules['cellcode'].RUNGS for n in ('z100', 'p100', 'k100')) and 'z100' in sys.modules['one_reader'].FIRST and 'mix' in judge.OFF
    assert not judge.far(type('S', (), dict(raw=False, parts=[dict(home=range(4 * 377 ** 2))] * 4))) and judge.far(type('S', (), dict(raw=False, parts=[dict(home=range(3 * 377 ** 2))] * 4)))
    assert lean.open_photo is open_photo
    if names and not swift.CHANGED and not os.environ.get('QUICK'):      # nothing has been left out by name
        assert base.Correct.__module__ == 'swift' and quick.classed is swift.classed and quick.PLAIN['weights'] is finer.Shot.weights and finer.pixels_learn.__module__ == 'quick'
        assert all(getattr(q, '__module__', '') == 'swift' for q in (finer.Shot.learn, finer.Shot.places, finer.Shot.through, finer.Shot.move_to, finer.Joint.lean, pixels.Screen.show))


check()


def said():
    """What is said before anything is read."""
    s = [f'{len(names)} functions are quick ones' if names else 'no compiler here: the old functions, which take many times as long']
    if swift.CHANGED:
        s.append(f'changed since the quick ones were made, so what stands on them is slow: {", ".join(swift.CHANGED)}')
    if quick.CHANGED:
        s.append(f'changed since the quick ones were made, so left as they are: {", ".join(quick.CHANGED)}')
    return s


def main(args):
    for s in said():
        print(s, flush=True)
    try:
        trust.main(args)
    except Exception as e:                                            # a file that is no picture, as a rule: what ../anylens/read.py says too
        import traceback
        traceback.print_exc()
        sys.exit(f'not read: {type(e).__name__}, {e}')


if __name__ == '__main__':
    main(sys.argv[1:])
