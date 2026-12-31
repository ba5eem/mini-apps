import sys, os, pickle, time, numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.path.join(H,'..'),os.path.join(H,'..','..','wave')]
import read, talk, ldpc
from talk import *
name=sys.argv[1]; rates=[float(x) for x in sys.argv[2].split(',')]
rd=pickle.load(open(f'{os.environ["S"]}/R_{name}.pkl','rb')); lay=rd.lay; coded=rd.coded; sg=1-2.0*coded
info=lambda l: round(float(1-np.mean(np.logaddexp(0,-l*sg))/np.log(2)),4)
t0=time.time(); say=lambda *a: print(name,f'{time.time()-t0:4.0f} s',*a,flush=True)
k=talk.Talk(rd,lay,rd.T,say); say('first fit',info(k.to_code(k.first)))
l=k.first
for r in range(4):
    l=k.again(l); say('neighbours, no code, round',r,info(k.to_code(l)))
    if r==0: l1=l
    if r==1: l2=l
class Dec:
    def __init__(s,c): s.c=c; s.back=np.zeros(len(c.chk),np.float32)
    def run(s,llr,n):
        c=s.c; back=s.back
        for it in range(n):
            to=(llr+np.bincount(c.var,weights=back,minlength=c.n).astype(np.float32))[c.var]-back
            neg=to<0; sg=1-2*((np.add.reduceat(neg.astype(np.int32),c.starts)&1)[c.chk]^neg).astype(np.float32)
            t=-np.log(np.tanh(np.clip(np.abs(to),1e-4,24)/2)); r=np.add.reduceat(t,c.starts)[c.chk]-t
            back=(sg*-np.log(np.tanh(np.clip(r,1e-7,12)/2))).astype(np.float32)
            add=np.bincount(c.var,weights=back,minlength=c.n); h=llr+add<0
            if not (np.add.reduceat(h[c.var].astype(np.int32),c.starts)&1).any(): s.back=back; return h,True,add
        s.back=back; return h,False,add
for rate in rates:
    kk=int(lay.nbits*rate)//8*8; code=ldpc.Code(kk,lay.nbits); body=np.random.default_rng(1).integers(0,2,kk).astype(np.uint8); flip=(1-2.0*(code.encode(body)^coded)).astype(np.float32)
    dec=Dec(code); l=l2; tr=[]; t=time.time()
    for r in range(12):
        h,good,add=dec.run(k.to_code(l)*flip,25)
        if good: break
        e=k.from_code(add*flip); l=k.again([a+b for a,b in zip(l,e)]); tr.append(round(info(k.to_code(l)),3))
    print(f'rate {rate}: {kk//8-32} bytes','READ' if good and (h[:kk]==body).all() else 'no',f'after {r} rounds, {time.time()-t:.0f} s',tr,flush=True)
