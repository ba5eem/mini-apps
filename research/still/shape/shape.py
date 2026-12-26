# COMPUTED.  One cell, no neighbours, the noise of area.py.  The best choice of colours (Blahut-Arimoto on a grid of the whole cube) against p100's and k100's.
import numpy as np
from scipy.special import logsumexp
Lw=np.array([.25,.6,.15])
def S_(sy,sc):
    P=np.eye(3)-np.outer(np.ones(3),Lw); return sy**2*np.ones((3,3))+sc**2*P@P.T
def info(TS,w,S,n=6000,seed=1):
    rng=np.random.default_rng(seed); A=np.linalg.inv(S); i=rng.choice(len(TS),n,p=w)
    y=TS[i]+rng.multivariate_normal(np.zeros(3),S,n); R=np.linalg.cholesky(A)
    a,b=y@R,TS@R; lw=np.log(np.maximum(w,1e-30)); tot=0
    for k in range(0,n,1000):
        q=-.5*((a[k:k+1000,None]-b[None])**2).sum(-1); own=q[np.arange(len(q)),i[k:k+1000]]; tot+=np.sum(own-logsumexp(q+lw,1))
    return tot/n/np.log(2)
def grid(ms): 
    ax=[np.linspace(-.5,.5,m) for m in ms]; return np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3)
def best(S,m=10,K=16,its=60):
    TS=grid((m,)*3); rng=np.random.default_rng(3); R=np.linalg.cholesky(np.linalg.inv(S)); b=TS@R
    y=(np.repeat(b,K,0)+rng.normal(size=(len(b)*K,3))).astype(np.float32); b=b.astype(np.float32)
    lq=np.empty((len(y),len(b)),np.float32)
    for k in range(0,len(y),2000): lq[k:k+2000]=np.exp(-.5*((y[k:k+2000,None]-b[None])**2).sum(-1))
    w=np.full(len(b),1/len(b)); own=lq[np.arange(len(y)),np.repeat(np.arange(len(b)),K)]
    for _ in range(its):
        den=lq@w.astype(np.float32); D=np.log(own/den).reshape(len(b),K).mean(1); w=w*np.exp(D); w/=w.sum()
    return TS,w
for sy,sc in ((.03,.1),(.03,.2),(.03,.3),(.05,.2),(.05,.3),(.015,.2),(.015,.3)):
    S=S_(sy,sc); u=lambda ms:info(grid(ms),np.full(np.prod(ms),1/np.prod(ms)),S)
    TS,w=best(S)
    top=info(TS,w,S)
    Y=TS@Lw; sd=lambda w,v:np.sqrt((w*v**2).sum()-((w*v).sum())**2)
    print(f'sy {sy} sc {sc}: p100 {u((8,8,8)):.2f}  k100 {u((4,16,4)):.2f}  2,32,2 {u((2,32,2)):.2f}  4,8,4 {u((4,8,4)):.2f} | best {top:.2f} bits; brightness spread {sd(w,Y):.2f} (p100 {.33*np.linalg.norm(Lw):.2f}), R-Y {sd(w,TS[:,0]-Y):.2f}, weight on the 8 corners {w[np.all(np.abs(TS)>.49,1)].sum():.2f}',flush=True)
