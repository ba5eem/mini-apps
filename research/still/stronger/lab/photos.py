import sys
sys.path[:0]=['/home/user/mini-apps/research/still/stronger']
import numpy as np
from design import *
D='/tmp/claude-0/s/527848912626/scratchpad/x100/'
def table(name):
    z=np.load(D+name+'.npz'); told,ring=z['told'],z['ring']; g=z['guess'].reshape(len(told),3,len(ring),3).astype(np.float32)
    mi=1-np.logaddexp(0,-g)/np.log(2)
    at=np.stack([mi[:,:,ring==r].mean(2) for r in range(8)],-1).reshape(len(told),9,8)
    many=np.repeat(np.bincount(ring,minlength=8)[None],9,0)/ring.size/9
    a0,a1=told[-2],told[-1]
    told=np.r_[told,1.]; at=np.concatenate([at,at[-1:]+(at[-1:]-at[-2:-1])*(1-a1)/(a1-a0)])
    return told,np.clip(at,0.003,.999),many
def photo(name,group,weight=1.0): return Photo(name,*table(name),group,weight)
def start_mix(K,w,Q,s=((2,.25),(3,.5),(6,.17),(13,.05),(40,.03))):
    x=np.zeros((len(Q),K))
    for q,v in s: x[list(Q).index(q)]=v*RATE*w
    return Mix(Q,x,(1-RATE)*w)
def optimise(P,m,rounds=40,tr=.03,d=.0012,say=None,**kw):
    w=[p.weight for p in P]; best=None; new=m
    for i in range(rounds):
        got,now,f=improve(P,new,trust=tr,d=d,**kw)
        sc=np.dot(now,w)
        if best is None or sc<best[0]-3e-5: best=(sc,new,now)
        else:
            tr/=2
            if tr<4e-4: break
            got,now,f=improve(P,best[1],trust=tr,d=d,**kw)
        if got is None: break
        new=got
        if say: say(i,tr,np.round(best[2],4))
    return best
