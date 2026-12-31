import sys, os, numpy as np, time
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import read, cellcode
d=np.load(f'{os.environ["S"]}/F_{sys.argv[1]}.npz'); X,coded=d['X'],d['coded']; lay=cellcode.layout(str(d['rung']))
sg=1-2.0*coded; sym=lay.symbols(coded)
true=np.stack([lay.level[c][sym[:,:,c]] for c in range(3)],-1).reshape(-1,3)
class R: judge=read.Reader.judge
def rep(n,Y):
    llr,T,s,e=R().judge(lay,Y.reshape(375,375,3)); print(f'{n:<40} info {1-np.mean(np.log2(1+np.exp(-llr*sg))):.4f} {np.round(e,3).tolist()}',flush=True); return llr
ok=(~lay.frame).ravel()
mx=X[ok].mean(0); C=np.cov((X[ok]-mx)[::7].T); w,V=np.linalg.eigh(C); 
i,j=np.divmod(np.arange(375*375),375); part=np.random.default_rng(1).integers(0,2,375*375)
def cross(F,lam=1e-5):
    Y=np.zeros((375*375,3))
    for h in (0,1):
        l=ok&(part!=h); f=read.solve(F[l],true[l],lam=lam); Y[part==h]=read.use(f,F[part==h])
    return Y
for nd in (60,120,200):
    Z=((X-mx)@V[:,-nd:]).astype(np.float32); Z/=Z.std(0)
    rep(f'plain, {nd} directions',cross(Z,1e-4))
Z=((X-mx)@V[:,-90:]).astype(np.float32); Z/=Z.std(0)
rep('plain, 90',cross(Z,1e-4))
for s in [float(a) for a in sys.argv[2:]]:
    a,b=2*np.pi*(j+.5)*s,2*np.pi*(i+.5)*s
    P=[np.ones_like(a),np.cos(a),np.sin(a),np.cos(b),np.sin(b)]
    rep(f'phase {s:.4f}, 90 x 5',cross(np.concatenate([Z*p[:,None].astype(np.float32) for p in P],1),1e-4))
