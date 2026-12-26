import sys, os, numpy as np, time
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','wave'))
import read, cellcode, ldpc
from cellcode import gray, SIDE
name=sys.argv[1]; R=int(sys.argv[2]); ND=int(sys.argv[3]); rates=[float(x) for x in sys.argv[4].split(',')]; per=int(sys.argv[5]) if len(sys.argv)>5 else 15
d=np.load(f'{os.environ["S"]}/F_{name}.npz'); X,coded=d['X'],d['coded']; lay=cellcode.layout(str(d['rung']))
sym=lay.symbols(coded); true=np.stack([lay.level[c][sym[:,:,c]] for c in range(3)],-1)
ok=(~lay.frame).ravel()
mx=X[ok].mean(0); w,V=np.linalg.eigh(np.cov((X[ok]-mx)[::7].T)); Z=((X-mx)@V[:,-ND:]).astype(np.float32); Z/=Z[ok].std(0)
da=lay.data; kn=lay.known
def nb(x):   # (SIDE,SIDE,3) -> (n,(2R+1)^2*3)
    P=np.pad(x,((R,R),(R,R),(0,0)))
    return np.stack([P[R+a:R+a+SIDE,R+b:R+b+SIDE,c] for a in range(-R,R+1) for b in range(-R,R+1) for c in range(3)],-1).reshape(SIDE*SIDE,-1).astype(np.float32)
mid=((2*R+1)**2//2)*3
i,j=np.divmod(np.arange(SIDE*SIDE),SIDE); inner=(i>=R)&(j>=R)&(i<SIDE-R)&(j<SIDE-R)
def equal(xb,first):
    A=nb(xb); A=np.concatenate([A,np.ones((len(A),1),np.float32)],1)
    tr=np.flatnonzero(inner&ok)
    if first: G=None
    AtA=(A[tr].T@A[tr]).astype(float); AtA[np.diag_indices(len(AtA))]+=1e-4*np.trace(AtA)/len(AtA)
    H=np.linalg.solve(AtA,(A[tr].T@Z[tr]).astype(float)).astype(np.float32)
    E=Z-A@H
    C=np.cov(E[tr].T)+1e-6*np.eye(ND)
    Y=np.zeros((SIDE*SIDE,3))
    for c in range(3):
        h=H[mid+c]; wv=np.linalg.solve(C,h); g=wv@h
        Y[:,c]=(E@wv.astype(np.float32))/g+A[:,mid+c]
    return Y.reshape(SIDE,SIDE,3)
lev=lay.level
def softsym(ext):  # bit extrinsic (order of coded) -> mean of each cell's level
    L=np.empty(lay.nbits); L[lay.perm]=ext*(1-2.0*lay.scramble)
    x=true*kn[:,:,None]; at=0
    pri=[]
    for c,b in enumerate(lay.b):
        l=L[at:at+lay.nd*b].reshape(lay.nd,b); at+=lay.nd*b
        Gm=(gray(b)[0][:,None]>>np.arange(b-1,-1,-1))&1
        lp=0.5*l@(1-2.0*Gm).T; lp-=lp.max(1,keepdims=True); p=np.exp(lp); p/=p.sum(1,keepdims=True)
        x[:,:,c][da]=p@lev[c]; pri.append(np.log(p+1e-30))
    x[lay.frame]=0
    return x,pri
def demap(Y,pri):
    llr=np.empty(lay.nbits,np.float32); at=0
    for c,b in enumerate(lay.b):
        g=read.Guess(lay,c,Y[:,:,c][kn],lay.known_sym[:,:,c][kn],Y[:,:,c][da])
        y=Y[:,:,c][da]; dd=-(y[:,None]-g.mu)**2/(2*g.va)-0.5*np.log(g.va)+(pri[c] if pri else 0)
        Gb=gray(b)[0]
        for q in range(b):
            one=(Gb>>(b-1-q))&1==1
            llr[at+q:at+lay.nd*b:b]=np.logaddexp.reduce(dd[:,~one],1)-np.logaddexp.reduce(dd[:,one],1)
        at+=lay.nd*b
    return llr[lay.perm]*(1-2.0*lay.scramble)
class Dec:
    def __init__(s,code): s.c=code; s.back=np.zeros(len(code.chk),np.float32)
    def run(s,llr,n):
        c=s.c; back=s.back
        for it in range(n):
            to=(llr+np.bincount(c.var,weights=back,minlength=c.n).astype(np.float32))[c.var]-back
            neg=to<0; sg=1-2*((np.add.reduceat(neg.astype(np.int32),c.starts)&1)[c.chk]^neg).astype(np.float32)
            t=-np.log(np.tanh(np.clip(np.abs(to),1e-4,24)/2)); r=np.add.reduceat(t,c.starts)[c.chk]-t
            back=(sg*-np.log(np.tanh(np.clip(r,1e-7,12)/2))).astype(np.float32)
            post=llr+np.bincount(c.var,weights=back,minlength=c.n)
            h=post<0
            if not (np.add.reduceat(h[c.var].astype(np.int32),c.starts)&1).any(): s.back=back; return h,True,post
        s.back=back; return h,False,post
def info(l): return 1-np.mean(np.log2(1+np.exp(-np.clip(l,-40,40))))
sg0=1-2.0*coded
# start: linear answers from known cells with truth-free training
T0=true*kn[:,:,None]
f=read.solve(Z[kn.ravel()],true[kn],lam=1e-2); Y0=read.use(f,Z).reshape(SIDE,SIDE,3)
llr0=np.clip(demap(Y0,None),-12,12); print(name,'linear, known cells only: info',round(info(llr0*sg0),4))
for rate in rates:
    k=int(lay.nbits*rate)//8*8; code=ldpc.Code(k,lay.nbits); body=np.random.default_rng(1).integers(0,2,k).astype(np.uint8)
    flip=1-2.0*(code.encode(body)^coded)      # stand-in scramble: lets one photo try any size
    dec=Dec(code); llr=llr0.copy(); t=time.time(); tr=[]
    xb,pri=softsym(np.clip(demap(Y0,None),-12,12))    # first, its own guesses (not extrinsic)
    for r in range(25):
        h,good,post=dec.run((llr*flip).astype(np.float32),per)
        if good: break
        ext=np.clip((post-llr*flip)*flip,-12,12)
        xb,pri=softsym(ext)
        Y=equal(xb,False); llr=np.clip(demap(Y,pri)-ext,-12,12); tr.append(round(info(llr*sg0),3))
    print(f'rate {rate}: {k//8-32} bytes', 'READ' if good and (h[:k]==body).all() else 'no',f'after {r} rounds, {time.time()-t:.0f} s',tr,flush=True)
