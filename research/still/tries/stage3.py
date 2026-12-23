src=open(__import__('os').environ['S']+'/stage2.py').read().split("Y1=cross(")[0]
exec(src)
# judge by the known cells: where each level's answers sit and how far they spread, from cells whose level is certain
def judge2(Y,pri=None,cal=True):
    llr=np.empty(lay.nbits,np.float32); at=0
    for c,b in enumerate(lay.b):
        yk=Y[:,:,c][kn]; s=lay.known_sym[:,:,c][kn]; y=Y[:,:,c][da]; Mc=lay.M[c]
        mu=np.array([yk[s==k].mean() for k in range(Mc)]); va=np.array([yk[s==k].var() for k in range(Mc)]); va=.7*va+.3*va.mean()
        def D(y,t): return np.logaddexp(-(y[:,None]-mu)**2/(2*va*t)-.5*np.log(va*t), np.log(.05)-(y[:,None]-mu)**2/(2*va*6)-.5*np.log(va*6))
        G=gray(b)[0]
        def bits(dd):
            return np.stack([np.logaddexp.reduce(dd[:,~((G>>(b-1-q))&1==1)],1)-np.logaddexp.reduce(dd[:,(G>>(b-1-q))&1==1],1) for q in range(b)],1)
        tb=np.stack([1-2.0*((G[s]>>(b-1-q))&1) for q in range(b)],1)
        best=max((np.mean(1-np.log2(1+np.exp(-np.clip(bits(D(yk,t))*tb*sc,-40,40)))),t,sc) for t in (.5,.7,.85,1.) for sc in (.6,.8,1.,1.2))
        llr[at:at+lay.nd*b]=(bits(D(y,best[1]))*best[2]).ravel(); at+=lay.nd*b
    return np.clip(llr[lay.perm]*(1-2.0*lay.scramble),-12,12)
own=[(2*R+1)**2//2*3+c for c in range(3)]
def stage(x,extra=None,lam=3e-3,taught=None):
    A=np.delete(nb(x),own,1); F=np.concatenate([Z,A*3]+([] if extra is None else extra),1)
    return cross(F,true if taught is None else taught,K if taught is None else allc,lam)
l=judge2(Y0); print(name,'linear',round(info(l*sg0),4))
x0=softsym(l)[0]; hist=[]
for r in range(4):
    Y=stage(x0,[np.delete(nb(h),own,1)*3 for h in hist[-1:]]); l=judge2(Y); print(f'round {r}: known cells teach {info(l*sg0):.4f}',flush=True)
    hist.append(softsym(l)[0])
    if r==0: l1=l
if len(sys.argv)>5: pass
import ldpc
for rate in [float(a) for a in os.environ['RATES'].split(',')]:
    k=int(lay.nbits*rate)//8*8; code=ldpc.Code(k,lay.nbits); body=np.random.default_rng(1).integers(0,2,k).astype(np.uint8); flip=1-2.0*(code.encode(body)^coded)
    dec=Dec(code); l=l1.copy(); tr=[]; t=time.time()
    for r in range(12):
        h,good,post=dec.run((l*flip).astype(np.float32),25)
        if good: break
        x=softsym(np.clip(post*flip,-12,12))[0]
        l=judge2(stage(x)); tr.append(round(float(info(l*sg0)),3))
    print(f'rate {rate}: {k//8-32} bytes','READ' if good and (h[:k]==body).all() else 'no',f'after {r} rounds, {time.time()-t:.0f} s',tr,flush=True)
