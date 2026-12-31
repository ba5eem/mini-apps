# COMPUTED.  One cell, no neighbours: y = s + e, e Gaussian, small along brightness and large along the two colour differences.
# How much does judging red, green and blue apart (each a Gaussian to the others, repeated until it rests) lose against judging the three together?
import numpy as np, sys
from scipy.special import logsumexp
rng=np.random.default_rng(1)
Lw=np.array([.25,.6,.15])
def gray(b):
    k=np.arange(2**b); return k^(k>>1)
def run(b,sy,sc,n=1500,ps=(0,.2,.4,.6,.8,.95)):
    M=[2**x for x in b]; lev=[(np.arange(m)-(m-1)/2)/(m-1) for m in M]
    bits=[((gray(x)[:,None]>>np.arange(x-1,-1,-1))&1) for x in b]
    # noise covariance: y errors: brightness error sy, each colour c: err = eY + dc with dc of size sc and Lw.d=0
    u=Lw/np.linalg.norm(Lw); P=np.eye(3)-np.outer(np.ones(3),Lw)   # removes brightness from a colour vector
    S=sy**2*np.ones((3,3))+sc**2*P@P.T
    A=np.linalg.inv(S)
    sym=np.stack([rng.integers(0,m,n) for m in M],1); s=np.stack([lev[c][sym[:,c]] for c in range(3)],1)
    y=s+rng.multivariate_normal(np.zeros(3),S,n)
    T=np.stack(np.meshgrid(*[np.arange(m) for m in M],indexing='ij'),-1).reshape(-1,3)
    TS=np.stack([lev[c][T[:,c]] for c in range(3)],1)
    out=[]
    for p in ps:
        known=[rng.random((n,x))<p for x in b]; big=30.
        lp=[ (known[c][:,None,:]*(bits[c][None]!=bits[c][sym[:,c]][:,None,:])).sum(-1)*-big for c in range(3)]   # log prior of every level
        # together
        d=y[:,None]-TS[None]; q=-.5*np.einsum('nta,ab,ntb->nt',d,A,d)+sum(lp[c][:,T[:,c]] for c in range(3))
        def info(post):   # post: list of log p(level) per colour, the bit's own prior in it.  extrinsic: for a bit not known a priori prior is 0, use only those; known bits get computed too with prior removed
            tot=0;cnt=0
            for c in range(3):
                for k in range(b[c]):
                    one=bits[c][:,k]==1
                    L=logsumexp(post[c][k][:,~one],1)-logsumexp(post[c][k][:,one],1)
                    sg=np.where(bits[c][sym[:,c],k]==1,-1,1)
                    tot+=np.mean(1-np.logaddexp(0,-np.clip(L*sg,-40,40))/np.log(2)); cnt+=1
            return tot/cnt
        def minus(c,k): return big*(known[c][:,None,k]&(bits[c][None,:,k]!=bits[c][sym[:,c],k][:,None]))
        joint=[]
        for c in range(3):
            m=np.stack([logsumexp(q[:,T[:,c]==j],1) for j in range(M[c])],1)
            joint.append([m+minus(c,k) for k in range(b[c])])
        J=info(joint)
        # apart: expectation propagation with one Gaussian message for each colour
        pi=np.stack([np.full(n,1/lev[c].var()) for c in range(3)],1); tau=np.zeros((n,3))
        for it in range(25):
            C=np.linalg.inv(A[None]+pi[:,:,None]*np.eye(3)); mu=np.einsum('nab,nb->na',C,y@A+tau)
            v=np.einsum('naa->na',C); cv=1/np.maximum(1/v-pi,1e-9); cm=cv*(mu/v-tau)
            post=[]
            for c in range(3):
                l=-(cm[:,c:c+1]-lev[c])**2/(2*cv[:,c:c+1]); post.append(l)
                w=l+lp[c]; w=np.exp(w-logsumexp(w,1)[:,None]); m1=w@lev[c]; va=np.maximum(w@lev[c]**2-m1**2,1e-7)
                pn=np.clip(1/va-1/cv[:,c],.02/lev[c].var(),1e6); tn=m1*(1/cv[:,c]+pn)-cm[:,c]/cv[:,c]
                pi[:,c]+=.7*(pn-pi[:,c]); tau[:,c]+=.7*(tn-tau[:,c])
        E=info([[post[c]+lp[c]+minus(c,k) for k in range(b[c])] for c in range(3)])
        out.append((p,J,E))
    # full information
    q0=-.5*np.einsum('nta,ab,ntb->nt',y[:,None]-TS[None],A,y[:,None]-TS[None])
    own=q0[np.arange(n),np.ravel_multi_index(sym.T,M)]
    I=(np.log(len(T))+np.mean(own-logsumexp(q0,1)))/np.log(2)
    x=np.array([o[0] for o in out]+[1.0]); j=np.array([o[1] for o in out]); e=np.array([o[2] for o in out])
    j=np.append(j,j[-1]+(j[-1]-j[-2])/(x[-2]-x[-3])*.05); e=np.append(e,e[-1]+(e[-1]-e[-2])/(x[-2]-x[-3])*.05)
    B=sum(b)
    print(f'{b} sy {sy:.3f} sc {sc:.2f}: all there is {I/B:.3f} | together: first {out[0][1]:.3f} area {np.trapezoid(np.minimum(j,1),x):.3f} | apart: first {out[0][2]:.3f} area {np.trapezoid(np.minimum(e,1),x):.3f} |',' '.join(f'{o[1]:.2f}/{o[2]:.2f}' for o in out),flush=True)
for b in ((3,3,3),(2,4,2)):
    for sy,sc in ((.05,.05),(.03,.1),(.03,.2),(.03,.3),(.05,.2),(.05,.3),(.015,.3),(.015,.2)):
        run(b,sy,sc)
