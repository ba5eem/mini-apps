import sys, time
sys.path[:0]=['/home/user/mini-apps/research/still/stronger']
import numpy as np, decoder, mixcode
from design import RATE
X=np.random.default_rng(1).normal(size=400000)
share=lambda s: 1-np.logaddexp(0,-(s*s/2+s*X)).mean()/np.log(2)
def size(w):
    lo,hi=.01,12.
    for _ in range(40):
        m=(lo+hi)/2; lo,hi=(m,hi) if share(m)<w else (lo,m)
    return lo
TOLD, MORE = np.array([0, .25, .5, .75, .9, 1]), np.array([0, .051, .098, .132, .138, .142])
n=1200069//9*9; k=801280
grid=np.linspace(.4,.95,300); sg=np.array([size(w) for w in grid])
def carried(add):
    a=np.minimum(np.abs(add),40.0); p=1/(1+np.exp(-a)); return 1-(p*np.logaddexp(0,-a)+(1-p)*np.logaddexp(0,a))/np.log(2)
def comes(code,start,much,noise,rounds=100,per=25):
    dec=decoder.Fast(code); told=0; was=[]
    for r in range(rounds):
        s=np.interp(start+much*np.interp(told,TOLD,MORE),grid,sg)
        bits,good,add=dec.run((s*s/2+s*noise).astype(np.float32),per)
        wrong=bits.mean(); told=carried(add[::7]).mean(); was.append(told)
        if good: return True,r+1,wrong
        if r>8 and was[-1]<was[-6]+.0004: break
    return False,r+1,wrong
if __name__=='__main__':
    Q=[2,3,4,5,6,8,10,13,17,22,30,40,60]
    designs={'flat':'2:0.234 3:0.363 5:0.009 6:0.128 8:0.143 17:0.082 22:0.004 60:0.038','full':'2:0.313 3:0.476 4:0.005 5:0.070 6:0.070 22:0.044 60:0.023','mix':'2:0.284 3:0.417 5:0.025 6:0.187 8:0.033 13:0.020 60:0.033'}
    noise=np.random.default_rng(3).normal(size=n)
    for name,d in designs.items():
        x=np.zeros((len(Q),1))
        for e in d.split():
            q,v=e.split(':'); x[Q.index(int(q))]=float(v)
        code=mixcode.Mixed(k,n,Q,x*RATE,np.array([1-RATE]),np.zeros(n,int))
        for much,wants in ((0,(.675,.68,.685,.69,.70,.71,.72)),(1,(.58,.585,.59,.595,.6))):
            for w in wants:
                t=time.time(); ok=comes(code,w,much,noise)
                print(name,'much',much,'start',w,ok,round(time.time()-t),'s',flush=True)
                if ok[0]: break
