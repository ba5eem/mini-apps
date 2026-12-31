import time,os,sys; t=time.time()
from photos import *
import mix
from mix import *
def ways2(s, x, b=B, turns=60, OFF=((0,1.),)):
    n, nb = len(x), len(b)
    R = x.sum(1); P = 1 - R; edges = x @ Q; c = edges / P
    c0=c-sum(o*p for o,p in OFF)
    lo = np.floor(c0); fr = c0 - lo
    a, bp = np.zeros((n, nb)), np.zeros((n, nb))
    use = np.flatnonzero(x.any(0)); es = x[:, use] * Q[use] / edges[:, None]; big = np.broadcast_to
    parts=[(lo+o,(1-fr)*p) for o,p in OFF]+[(lo+o+1,fr*p) for o,p in OFF]
    for t in range(turns):
        D = sum(es[:, i, None, None] * s.at(a, big((Q[q] - 1) * b, a.shape), 'left') for i, q in enumerate(use))
        L = np.log1p(-np.minimum(D, 1 - 1e-7))
        for _ in range(3):
            Y = np.log1p(-np.minimum(s.at(a, bp, 'left'), 1 - 1e-7))
            say = 1 - sum((-w[:,None,None]*np.expm1(d[:,None,None]*L+Y)) for d,w in parts) @ COUNT
            bp = V(say)
        known = sum(x[:, q, None] * s.at(a, big(Q[q] * b, a.shape), 'known') for q in use) + P[:, None] * s.at(a, 2 * bp, 'known')
        a_new = np.interp(1 - known, s.open, s.alike)
        still = np.abs(a_new - a).max(); a = a_new
        if still < 2e-5 and t > 2: break
    Y = np.log1p(-np.minimum(s.at(a, bp, 'left'), 1 - 1e-7))
    return 1 - sum((-(w*d/c)[:,None,None]*np.expm1((d-1)[:,None,None]*L+2*Y)) for d,w in parts) @ COUNT, a
G=np.zeros((9,8),int)
P=[even('flat',0,G),even('half',.5,G),even('full',1,G),photo('g9001',G),photo('g9015',G)]
w=[.5,.5,.5,1,1]
for p,v in zip(P,w): p.weight=v/sum(w)
s0=words('2:0.291 3:0.485 5:0.046 6:0.108 30:0.053 80:0.016')
import functools
for OFF in (((0,1.),),((-3,.5),(3,.5)),((-6,.3),(2.571,.7)),((-3,.85),(17,.15))):
    OFF=tuple((int(round(o)),p) for o,p in OFF)
    mix.ways=functools.partial(ways2,OFF=OFF)
    b=optimise(P,s0,d=.0006,end=.12,trust=.02,rounds=14)
    print(OFF,round(float(b[0]),5),show(b[1]),np.round(b[2],4),round(time.time()-t),flush=True)
