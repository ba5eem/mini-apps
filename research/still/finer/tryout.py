"""Keeps a reader as it stands after its first guesses, so that ways of going on can be compared on one photo.  SIMULATION ONLY.

    S=folder python3 tryout.py keep PHOTO TRUTH NAME            S/F_NAME.pkl
    S=folder python3 tryout.py on NAME [bend=0|1] [steps=3,5,7] [order=5]      prints what the guesses carry after each step
"""
import os, pickle, sys, time
import read                                                            # gives the reader of ../focus with this folder's front part
import numpy as np
cellcode, S = sys.modules['cellcode'], os.environ['S']
read.Reader.judge = read.Reader.__mro__[1].judge                       # without asking the code each time


def carried(llr, coded):
    return round(float(1 - np.mean(np.logaddexp(0, -llr * (1 - 2.0 * coded))) / np.log(2)), 4)


if sys.argv[1] == 'keep':
    photo, truth, name = sys.argv[2:5]

    class Stop(Exception):
        pass
    rd, plain = read.Reader(photo, log=print), read.Reader.judge

    def once(self, lay, Y):
        self.kept = plain(self, lay, Y)
        raise Stop
    read.Reader.judge = once
    try:
        print(rd.look())
    except Stop:
        pass
    read.Reader.judge = plain
    rd.X, rd.img, rd.log = None, None, None
    rd.coded = rd.lay.coded(open(truth, 'rb').read())
    rd.lay._code = None
    pickle.dump(rd.__dict__, open(f'{S}/F_{name}.pkl', 'wb'))
    print(name, rd.lay.name, 'first guesses carry', carried(rd.kept[0], rd.coded))
else:
    name, opt = sys.argv[2], dict(e.split('=') for e in sys.argv[3:])
    rd = read.Reader.__new__(read.Reader)
    rd.__dict__.update(pickle.load(open(f'{S}/F_{name}.pkl', 'rb')))
    rd.t0, rd.log = time.time(), (print if opt.get('loud') else None)
    rd.img = rd.light(rd.v)
    lay, (llr, T, sure, errs), order = rd.lay, rd.kept, int(opt.get('order', 5))
    sure[lay.frame] = 0
    print(name, opt, 'first', carried(llr, rd.coded), np.round(errs, 3), flush=True)
    for n, blocks in enumerate(int(b) for b in opt.get('steps', '1,3').split(',')):
        if int(opt.get('bend', 1)):
            rd.bend(lay, T, sure)
        rd.settle(lay, T, sure, order + min(n, 1), 3)
        rd.X = None
        Y = rd.answers(lay, T, 1.0 - lay.frame, blocks=blocks)
        llr, T, sure, errs = rd.judge(lay, Y)
        sure[lay.frame] = 0
        print(f'{name} {time.time() - rd.t0:4.0f} s  blocks {blocks}: carried {carried(llr, rd.coded)}, known cells wrong {np.round(errs, 3)}', flush=True)
    if opt.get('quilt'):
        quilt = sys.modules['quilt']
        rd.log, q, dec = print, quilt.Quilt([rd], lay, T, rd.say), read.Correct(lay.code)
        print(name, 'patches, first', carried(q.to_code(), rd.coded), flush=True)
        for r in range(int(opt['quilt'])):
            q.round()
            print(f'{name} {time.time() - rd.t0:4.0f} s  round {r + 1}: carried {carried(q.to_code(), rd.coded)}', flush=True)
            if r and opt.get('code'):
                bits, good, add = dec.run(q.to_code(), 25)
                print(name, 'the code', 'holds' if good else 'does not hold', carried(q.to_code() + add, rd.coded), flush=True)
                if good:
                    break
                q.give(add)
            q.pass_on()
        import resource
        print('most memory', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, 'MB')
