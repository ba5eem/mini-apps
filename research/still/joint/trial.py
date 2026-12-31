#!/usr/bin/env python3
"""The old way and the new way on the same holds.  SIMULATION ONLY.

    S=folder KEEP=folder python3 trial.py LIST.jobs OUT.jsonl        every line of a list that OUT has not got yet.  Two such programs may work on one list
    python3 trial.py one OUT.jsonl WAY SEED SIZE SCREEN PHONE PHOTOS LENS [name=value ...]       one line

A line of a list begins with the way:
  old    today's: ../recount/trial.py as it is, so a p100 picture and ../trust/other/read.py
  new    the picture is made by ../stronger/cellcode.py (z100, or any other size) and read by read.py of this folder
  same   the very photo files of the "old" line with the same words, which must have been run with the same KEEP before, read by read.py of this folder.  So only the reader differs
The other words are those of ../zoom/check/trial.py, camera.py and near.py.  Whatever the way, one SEED is one hold, light, hand and screen.  The noise starts from the
same number but falls otherwise when the picture is another one; so of three photos only the first is held the same in "old" and "new", the others are held anew.
The reader is a program of its own.  It gets the photo files and nothing else.  Only when it has ended are its bytes laid beside the true ones.
S: where the files of the moment go.  KEEP: where the photos stay, with their true bytes, so that a line can be looked into afterwards.  SAID: where all that the new reader says is kept.
A new read may take 3000 s, an old one 1500 as before.  A line that ends by a signal (no memory) is no result; it stays in OUT and is run again.
"""
import hashlib, json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.abspath(os.path.join(HERE, '..'))
THEIRS = os.path.join(STILL, 'zoom', 'check', 'trial.py')
PARTS = ('joint/read.py stronger/read.py stronger/x100.py stronger/lightcode.py stronger/decoder.py stronger/sums.c weights/finer.py weights/finer.c trust/other/read.py trust/read.py trust/judge.py '
         'trust/maps.py reader/read.py reader/places.py reader/lean.py final/read.py final/pixels.py final/rounds.py final/frame.py final/glass.py final/cellcode.py').split()
VERSION = hashlib.sha256(b''.join(open(os.path.join(STILL, f), 'rb').read() for f in PARTS)).hexdigest()[:8]       # a line says which reader it was, to the letter


def kept(words):
    return os.path.join(os.environ['KEEP'], '-'.join(words))


def new(way, args):
    """../zoom/check/trial.py word for word, with the sizes of ../stronger/ and the reader of this folder."""
    text = open(THEIRS).read()
    for a, b in (("os.path.join(STILL, 'desk', 'read.py')", repr(os.path.join(HERE, 'read.py'))),
                 ("*(('final', 'cellcode.py') if rung == 'k100' else ('nearer', 'cellcode.py'))", "'stronger', 'cellcode.py'"),
                 ("os.path.abspath(__file__), 'make'", f"{os.path.abspath(__file__)!r}, 'make', {way!r}"),
                 ("capture_output=True, text=True, env=env)", "capture_output=True, text=True, env=dict(env, KEEP=os.environ.get('KEEP', '')))"),
                 ("reader='desk'", f"reader='joint', way={way!r}, version={VERSION!r}"),
                 ("timeout=1500", "timeout=3000"), ("'after 1500 s'", "'after 3000 s'"),
                 ("if os.environ.get('KEEP'):", f"if os.environ.get('KEEP') and {way!r} == 'new':"),
                 ("    read = 'no' if", "    if os.environ.get('SAID'):\n        open(os.path.join(os.environ['SAID'], '-'.join([" + repr(way) + ", seed, rung, screen, phone, count, lens, *more])), 'w').write(said)\n    read = 'no' if")):
        assert text.count(a) == 1, a
        text = text.replace(a, b)
    sys.argv = [THEIRS] + args
    exec(compile(text, THEIRS, 'exec'), dict(__name__='__main__', __file__=THEIRS))


def make(way, args):
    """In a process of its own, so that its memory is given back."""
    if way == 'same':
        d, *words = args
        seed, rung, screen, phone, count, lens, *more = words
        there = kept([seed, rung, screen, phone, count, lens, *more])
        subprocess.run(f"cp '{there}'/given/* '{d}/given/' && cp '{there}/truth' '{there}/notes' '{d}/'", shell=True, check=True)
    else:
        new(way, ['make'] + args)


def one(out, way, *words):
    if way == 'old':
        return subprocess.run([sys.executable, os.path.join(STILL, 'recount', 'trial.py'), out, *words])
    new(way, [out, *words])


def done(out, way, words):
    for x in ([json.loads(l) for l in open(out)] if os.path.exists(out) else []):
        if (x.get('way') or 'old') == way and [str(x['seed']), x['rung'], x['screen'], x['camera'], str(x['photos']), *x['changed']] == words and not x['stopped'].startswith('by'):
            return True
    return False


def whole(jobs, out):
    claims = os.path.join(os.environ['S'], 'claims-' + os.path.basename(jobs))
    os.makedirs(claims, exist_ok=True)
    for _ in range(4):                                                    # a line ended by a signal comes up again
        for l in [l.split() for l in open(jobs) if l.strip() and not l.startswith('#')]:
            way, words = l[0], l[1:]
            if done(out, way, words):
                continue
            claim = os.path.join(claims, '-'.join(l))
            try:
                os.mkdir(claim)
            except FileExistsError:
                continue
            if way != 'same' and os.path.exists(kept(words)):               # what is left of a line that did not end
                subprocess.run(['rm', '-r', kept(words)])
            if way == 'same':
                while not done(out, 'old', words):
                    time.sleep(20)
            subprocess.run([sys.executable, os.path.abspath(__file__), 'one', out] + l)
            if not done(out, way, words):
                os.rmdir(claim)


if __name__ == '__main__':
    what, *rest = sys.argv[1:]
    if what == 'one':
        one(*rest)
    elif what == 'make':
        make(rest[0], rest[1:])
    else:
        whole(what, *rest)
