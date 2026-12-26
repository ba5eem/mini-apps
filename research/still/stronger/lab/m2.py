import time; t=time.time()
from photos import *
import mix
from mix import *
G=np.zeros((9,8),int)
P=[even('flat',0,G),even('half',.5,G),even('full',1,G),photo('g9001',G),photo('g9015',G)]
s0=words('2:0.25 3:0.45 6:0.2 13:0.05 40:0.05')
for w in ([1,0,0,0,0],[0,1,0,0,0],[0,0,1,0,0],[0,0,0,1,0],[0,0,0,0,1],[0,0,0,1,1],[.2,.5,.2,1,1],[.5,.5,.2,1,1],[1,.5,.2,1,1]):
    S=[]
    for p,v in zip(P,w):
        p.weight=v/sum(w)
        if v: S.append(p)
    b=optimise(S,s0,d=.0008,end=.08)
    print(w,show(b[1]),'| slack',np.round(b[2],4),'| no slack',[round(float(needs(p,b[1],1e-5,.02)),4) for p in P],round(time.time()-t),flush=True)
