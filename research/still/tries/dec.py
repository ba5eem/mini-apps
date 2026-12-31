import sys,numpy as np,time
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','wave')); sys.path.insert(0,'/home/user/mini-apps/research/wave/x-peaks')
import ldpc, wave3
d=np.load(sys.argv[1]); llr,c=d['llr'],d['coded']; n=len(llr)
l0=llr*(1-2.0*c)   # as if zeros were sent
inf=1-np.mean(np.log2(1+np.exp(-l0)))
print(sys.argv[1][-12:],'info',round(inf,4))
for kind in ('min','sum'):
    for share in (0.95,0.94,0.93,0.92,0.91,0.9):
        k=int(n*inf*share)//8*8
        code=ldpc.Code(k,n); body=np.random.default_rng(1).integers(0,2,k).astype(np.uint8); sg=1-2.0*code.encode(body)
        t=time.time(); b,ok,it,_=wave3.Passes(code,kind).run(l0*sg,100)
        good=ok and (b==body).all()
        print(kind,share,round(k/n,3),good,it,round(time.time()-t,1),flush=True)
        if good: break
