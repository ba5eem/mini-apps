import sys, time
sys.path[:0]=['/home/user/mini-apps/research/still/stronger','/home/user/mini-apps/research/still/final']
import numpy as np, decoder, cellcode, read
from scipy import stats
lay=cellcode.layout('p100'); code=lay.code
rng=np.random.default_rng(3); noise=rng.normal(size=code.n)
data=rng.integers(0,2,code.k).astype(np.uint8); cw=code.encode(data); sg=1-2.0*cw
for s in (3.02,3.10):
    llr=((s*s/2+s*noise)*sg).astype(np.float32)
    print('carried',1-np.logaddexp(0,-llr*sg).mean()/np.log(2))
    a=decoder.Fast(code); b=read.Correct(code)
    for r in range(6):
        t=time.time(); x=a.run(llr,25); ta=time.time()-t
        t=time.time(); y=b.run(llr,50) if r<3 else y; tb=time.time()-t
        print(r, 'fast',ta, (x[0]!=data).mean(), x[1], np.abs(x[2]).mean(),'| slow 50',tb,(y[0]!=data).mean(), y[1], np.abs(y[2]).mean(), flush=True)
