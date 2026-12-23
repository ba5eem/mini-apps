import sys, os, pickle, time, numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.path.join(H,'..'),os.path.join(H,'..','..','wave')]
import read, talk
from talk import *
name=sys.argv[1]
rd=pickle.load(open(f'{os.environ["S"]}/R_{name}.pkl','rb')); lay=rd.lay; coded=rd.coded; sg=1-2.0*coded
info=lambda l: round(float(1-np.mean(np.logaddexp(0,-l*sg))/np.log(2)),4)
t0=time.time(); say=lambda *a: print(name,f'{time.time()-t0:4.0f} s',*a,flush=True)
k=talk.Talk(rd,lay,rd.T,rd.llr,say); say('first fit',info(k.llr))
f=k.phase
a2=k.again(k.llr,1e-3,130); say('neighbours',info(a2))
if f:
    for it in range(2):
        T=k.levels(a2); 
        for n,lam in ((100,1e-4),(130,1e-4),(100,1e-3),(60,1e-4)) if it==0 else ((100,1e-4),):
            Y=two_halves(with_phase(k.Z,f,n),T,k.on,lam); say('phase taught by better guesses',n,lam,info(k.judge(Y)))
        Y=two_halves(with_phase(k.Z,f,100),T,k.on,1e-4); k.Y1=Y; a2=k.again(a2,1e-3,130); say('neighbours',info(a2))
    Y=two_halves(with_phase(k.Z,f,100),np.where(lay.data.ravel()[:,None],rd.truth if hasattr(rd,'truth') else 0,k.truth),k.on,1e-4) if hasattr(rd,'truth') else None
x=k.levels(a2)
i1,j1=(I-187)/187.,(J-187)/187.
for tag,extra in (('plain',[]),('guesses x place',[k.around(x)[:, :]*3*p[:,None].astype(np.float32) for p in (i1,j1)]),('Y1 x place',[(k.Y1/k.Y1[k.on].std(0)*3*p[:,None]).astype(np.float32) for p in (i1,j1,i1*i1,j1*j1,i1*j1)])):
  for lam in (3e-4,1e-3):
    F=np.concatenate([k.Y1.astype(np.float32)/k.Y1[k.on].std(0).astype(np.float32)*3,k.Z,k.around(x)*3]+extra,1)
    say('second time,',tag,lam,info(k.judge(by_known(F,k.truth,k.known,lam))))
    if tag=='plain':
        p=k.known; sub=np.random.default_rng(5).random(N)<.3
        Yt=two_halves(F,k.levels(a2),k.on,lam); say('   taught by the guesses themselves',info(k.judge(Yt)))
