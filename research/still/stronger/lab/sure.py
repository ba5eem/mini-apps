"""Are the reader's guesses as sure as they should be, place by place?  SIMULATED, and it uses the truth: only for finding out.  Needs what guesses.py leaves behind.
TRUE: what the guesses carry.  Then how much more they would carry with one factor for all, with one for each channel, bit and ring, and with a table for each.
The table of factors: lines are channel and bit, columns the rings from the middle outwards.  Above 1: not sure enough.  Below 1: too sure."""
import numpy as np
for s in ('9001','9015'):
    z=np.load(f'/tmp/claude-0/s/527848912626/scratchpad/x100/g{s}.npz'); ring=z['ring']
    for i in (0,3,5,8):
        g=z['guess'][i].reshape(3,len(ring),3).astype(np.float32)
        mi=lambda l:(1-np.logaddexp(0,-l)/np.log(2))
        ts=np.arange(.5,1.7,.05)
        base=mi(g).mean(); 
        allt=max(mi(t*g[:, ::7]).mean() for t in ts)-mi(g[:, ::7]).mean()
        tot=0; T=np.zeros((3,3,8))
        for c in range(3):
            for b in range(3):
                for r in range(8):
                    l=g[c,ring==r,b]; v=[mi(t*l).mean() for t in ts]; T[c,b,r]=ts[int(np.argmax(v))]; tot+=(max(v)-mi(l).mean())*len(l)
        # finer: by size of the hint too (isotonic-like, 12 bins of |l| in each class)
        tot2=0
        for c in range(3):
            for b in range(3):
                for r in range(8):
                    l=g[c,ring==r,b]; a=np.abs(l); q=np.quantile(a,np.linspace(0,1,13)); k=np.clip(np.searchsorted(q,a)-1,0,11)
                    ok=(l>0); p=np.array([ok[k==j].mean() if (k==j).any() else .5 for j in range(12)]); n=np.bincount(k,minlength=12)
                    h=lambda p:-(p*np.log2(np.maximum(p,1e-9))+(1-p)*np.log2(np.maximum(1-p,1e-9)))
                    tot2+=(n*(1-h(p))).sum()-mi(l).sum()
        print(s,z['told'][i],'TRUE',round(float(base),4),'one scale',round(float(allt),4),'a scale for each class',round(tot/g.size,4),'a table for each class',round(tot2/g.size,4))
        if i==0: print(np.round(T.reshape(9,8),2))
