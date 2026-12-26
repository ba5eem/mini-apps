import sys, time
sys.path[:0]=['/home/user/mini-apps/research/still/stronger','/home/user/mini-apps/research/still/final']
import numpy as np, decoder, cellcode, read
code=cellcode.layout('p100').code
noise=np.random.default_rng(3).normal(size=code.n)
def carr(s): return 1-np.logaddexp(0,-(s*s/2+s*noise)).mean()/np.log(2)
def size(w):
    lo,hi=.01,12.
    for _ in range(40):
        m=(lo+hi)/2; lo,hi=(m,hi) if carr(m)<w else (lo,m)
    return lo
for want in (.715,.720,.7225,.725,.73):
    s=size(want); llr=(s*s/2+s*noise).astype(np.float32)
    a=decoder.Fast(code); t=time.time()
    while a.passes<400:
        x=a.run(llr,25)
        if x[1]: break
    print(want,a.passes,x[0].mean(),x[1],(time.time()-t)/a.passes,'s a pass',flush=True)
