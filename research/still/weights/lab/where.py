#!/usr/bin/env python3
"""Where does the difference between the reader's own weights and the true ones come from?  SIMULATION ONLY: it uses the true bytes.

    [LIMIT=4] python3 where.py SEED TRIAL [TRIAL ...]

Every trial starts from the reader's state after its first looks.  A trial is a row of letters, one look each:
    o  weights and noise from the reader's own guesses, as it does it         w  weights from the truth, noise from its own guesses
    n  weights from its own guesses, noise from the truth                      b  both from the truth
    k  the weights as they are, noise from its own guesses                    K  the weights as they are, noise from the truth
"""
from lab import *

lab = Lab(ARGS[0])
jt = lab.begin(talk=True)
kept = lab.state(jt)
true, W = {}, {}
Shot = pixels.Shot
learn, noise = Shot.learn, Shot.noise
now = 'o'
Shot.learn = lambda self, X, E, *a, **k: None if now in 'kK' else learn(self, *(true['XE'] if now in 'wb' else (X, E)), *a, **k)
Shot.noise = lambda self, X, E, *a, **k: noise(self, *(true['XE'] if now in 'nbK' else (X, E)), *a, **k)


def look(jt, how):
    global now
    now, show = how, type(jt.src).show.__get__(jt.src)

    def both(jt):
        own = show(jt)
        true['XE'] = lab.oracle(jt)
        return own
    jt.src.show = both
    jt.look(1.0)
    for _ in range(2):
        jt.judge()
        jt.tune()
        jt.pass_on()
    jt.together()
    return jt.out()


for trial in ARGS[1:]:
    jt = lab.back(kept)
    for n, how in enumerate(trial):
        cells = look(jt, how)
        say(f'{lab.seed} limit {LIMIT:g} {trial[:n + 1]:8s}', lab.spy(cells), f'known {rounds.Bits(lab.lay).score(cells, jt.held):.4f}')
