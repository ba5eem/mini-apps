# how much is left to win: the second fit told the truth about the neighbours, taught by the truth, with and without the phase
import sys, os, pickle, time, numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.path.join(H,'..'),os.path.join(H,'..','..','wave')]
import read, talk
from talk import *
name=sys.argv[1]; rd=pickle.load(open(f'{os.environ["S"]}/R_{name}.pkl','rb')); lay=rd.lay; coded=rd.coded; sg=1-2.0*coded
info=lambda l: round(float(1-np.mean(np.logaddexp(0,-l*sg))/np.log(2)),4)
t0=time.time(); say=lambda *a: print(name,f'{time.time()-t0:4.0f} s',*a,flush=True)
rd.log=None; k=talk.Talk(rd,lay,rd.T,say); say('first fit',info(k.to_code(k.first)))
sym=lay.symbols(coded); tr=np.stack([lay.level[c][sym[:,:,c]] for c in range(3)],-1).reshape(-1,3); tr[~k.on]=0
Zp=with_phase(k.Z,k.phase,100)
say('first fit taught by the truth',info(k.to_code(k.judge(two_halves(Zp,tr,k.on,1e-4)))))
A=k.around(tr)*3
say('neighbours true, no phase',info(k.to_code(k.judge(two_halves(np.concatenate([k.Z,A],1),tr,k.on,1e-4)))))
say('neighbours true, phase on the photo only',info(k.to_code(k.judge(two_halves(np.concatenate([Zp,A],1),tr,k.on,1e-4)))))
if k.phase:
    a,b=2*np.pi*(J+.5)*k.phase,2*np.pi*(I+.5)*k.phase
    AP=np.concatenate([A]+[A*p[:,None].astype(np.float32) for p in (np.cos(a),np.sin(a),np.cos(b),np.sin(b))],1)
    say('neighbours true, phase on both',info(k.to_code(k.judge(two_halves(np.concatenate([Zp,AP],1),tr,k.on,1e-4)))))
