import sys,time
sys.path[:0]=['/home/user/mini-apps/research/still/stronger']
import numpy as np, lightcode, mix
x=mix.words('2:0.305 3:0.443 4:0.036 5:0.042 6:0.107 30:0.045 40:0.007 80:0.015')
t=time.time()
c=lightcode.Light(801280,1200060,{int(q):v for q,v in zip(mix.Q,x) if v>0},314)
print('made',time.time()-t,'table',sum(len(a) for a in c.table),len(c.table))
s=np.diff(np.r_[c.starts,len(c.chk)]); print('sizes of sums',np.unique(s,return_counts=True)); print('bits',np.unique(np.bincount(c.bit),return_counts=True))
d=np.random.default_rng(0).integers(0,2,c.k); w=c.encode(d); print('holds',(np.add.reduceat(w[c.var].astype(int),c.starts)&1).any(), len(w))
