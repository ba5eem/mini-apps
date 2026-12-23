import sys, os, pickle, time, numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.path.join(H,'..'),os.path.join(H,'..','..','wave')]
import read, talk, ldpc
name=sys.argv[1]; rates=[float(x) for x in sys.argv[2].split(',')]
rd=pickle.load(open(f'{os.environ["S"]}/R_{name}.pkl','rb')); lay=rd.lay; coded=rd.coded; sg=1-2.0*coded
info=lambda l: 1-np.mean(np.logaddexp(0,-l*sg))/np.log(2)
t0=time.time(); print(name,'as read.py left it',round(info(rd.llr),4))
k=talk.Talk(rd,lay,rd.T,rd.llr,print); print(f'first fit {info(k.llr):.4f}  {time.time()-t0:.0f} s',flush=True)
for n in (30,60,130):
  for lam in (1e-3,1e-2):
    print(f'neighbours beside it, {n} directions, lam {lam}: {info(k.again(k.llr,lam,n)):.4f}',flush=True)
class Dec:
    def __init__(s,c): s.c=c; s.back=np.zeros(len(c.chk),np.float32)
    def run(s,llr,n):
        c=s.c; back=s.back
        for it in range(n):
            to=(llr+np.bincount(c.var,weights=back,minlength=c.n).astype(np.float32))[c.var]-back
            neg=to<0; sg=1-2*((np.add.reduceat(neg.astype(np.int32),c.starts)&1)[c.chk]^neg).astype(np.float32)
            t=-np.log(np.tanh(np.clip(np.abs(to),1e-4,24)/2)); r=np.add.reduceat(t,c.starts)[c.chk]-t
            back=(sg*-np.log(np.tanh(np.clip(r,1e-7,12)/2))).astype(np.float32)
            post=llr+np.bincount(c.var,weights=back,minlength=c.n); h=post<0
            if not (np.add.reduceat(h[c.var].astype(np.int32),c.starts)&1).any(): s.back=back; return h,True,post
        s.back=back; return h,False,post
l1=k.again(k.llr)
for rate in rates:
    kk=int(lay.nbits*rate)//8*8; code=ldpc.Code(kk,lay.nbits); body=np.random.default_rng(1).integers(0,2,kk).astype(np.uint8); flip=(1-2.0*(code.encode(body)^coded)).astype(np.float32)
    dec=Dec(code); l=l1; tr=[]; t=time.time()
    for r in range(14):
        h,good,post=dec.run(l*flip,25)
        if good: break
        l=k.again(post*flip); tr.append(round(float(info(l)),3))
    print(f'rate {rate}: {kk//8-32} bytes','READ' if good and (h[:kk]==body).all() else 'no',f'after {r} rounds, {time.time()-t:.0f} s',tr,flush=True)
