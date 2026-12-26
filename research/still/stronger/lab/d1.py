import sys, time
sys.path[:0]=['/home/user/mini-apps/research/still/stronger']
import numpy as np, design
from design import *
G=np.zeros((9,8),int)
P=[even('flat',0,G,weight=.25),even('half',.5,G,weight=.35),even('full',1,G,weight=.4)]
print('perfect',[round(p.perfect(),4) for p in P])
Q=[2,3,4,5,6,8,10,13,17,22,30,40,60]
x=np.zeros((len(Q),1)); x[1]=RATE
m=Mix(Q,x,np.array([1-RATE]))
t=time.time()
for d in (1e-4,.0012): print('p100',d,[round(needs(p,m,d=d)[1],4) for p in P], time.time()-t)
x[:]=0
for q,v in ((2,.304),(3,.371),(5,.156),(6,.084),(8,.043),(40,.042)): x[Q.index(q)]=v*RATE
m=Mix(Q,x,np.array([1-RATE]))
for d in (1e-4,.0012): print('search.py',d,[round(needs(p,m,d=d)[1],4) for p in P], time.time()-t)
for w in ([1,1e-3,1e-3],[1e-3,1,1e-3],[1e-3,1e-3,1],[.25,.35,.4]):
    for p,a in zip(P,w): p.weight=a
    x=np.zeros((len(Q),1)); x[1]=.7*RATE; x[0]=.2*RATE; x[7]=.1*RATE
    m=Mix(Q,x,np.array([1-RATE])); tr=.03; best=None
    for i in range(30):
        new,now,f=improve(P,m,trust=tr)
        sc=np.dot(now,w)
        if best is None or sc<best[0]-1e-5: best=(sc,m,now)
        else:
            tr/=2; m=best[1]
            if tr<3e-4: break
            new,now,f=improve(P,m,trust=tr)
        if new is None: break
        m=new
    print(w,i,round(time.time()-t),np.round(best[2],4),best[1].show(),flush=True)
