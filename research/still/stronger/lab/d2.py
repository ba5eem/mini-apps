# how gaussian are the guesses inside a class, and what the classes carry; photo 9001
import sys
sys.path[:0]=['/home/user/mini-apps/research/still/stronger']
import numpy as np
from design import *
z=np.load(sys.argv[1]); told,ring=z['told'],z['ring']; g=z['guess']
nd=len(ring); g=g.reshape(len(told),3,nd,3).astype(np.float32)
mi=lambda l: (1-np.logaddexp(0,-l)/np.log(2)).mean()
print(told)
rng=np.random.default_rng(0)
for a in (0,4):
  for c in range(3):
    for b in range(3):
        for r in (0,5,7):
            l=g[a,c,ring==r,b]; C=mi(l); v=V(C)
            out=[]
            for add in (1.,4.,9.):
                out.append((mi(l+add/2+np.sqrt(add)*rng.normal(size=len(l))),float(J2(v+add))))
            # self consistent?
            p=1/(1+np.exp(-np.abs(l))); said=(1+(p*np.log2(p)+(1-p)*np.log2(np.maximum(1-p,1e-12)))).mean()
            print(a,c,b,r,len(l),f'C {C:.3f} said {said:.3f} sd|l| {np.abs(l).mean():.2f}',' '.join(f'{x:.3f}/{y:.3f}' for x,y in out))
