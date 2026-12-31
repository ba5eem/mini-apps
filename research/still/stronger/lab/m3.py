import time,os; t=time.time()
from photos import *
os.environ['DESIGNS']=D+'designs.json'
import mix, designs
from mix import *
G=np.zeros((9,8),int)
P=[even('flat',0,G),even('half',.5,G),even('full',1,G),photo('g9001',G),photo('g9015',G)]
s0=words('2:0.30 3:0.45 6:0.17 13:0.0 30:0.05 80:.015')
for name,w,k in (('d1',[.7,.6,.2,1,1],{}),('d2',[.7,.6,.2,1,1],dict(most_edges=5.4))):
    for p,v in zip(P,w): p.weight=v/sum(w)
    b=optimise(P,s0,d=.0008,end=.12,**k)
    print(w,show(b[1]),'| slack',np.round(b[2],4),'| no slack',[round(float(needs(p,b[1],1e-5,.02)),4) for p in P],round(time.time()-t),flush=True)
    designs.add_mix(name,{int(q):round(float(v)/RATE,4) for q,v in zip(Q,b[1]) if v>3e-4},weights=w)
