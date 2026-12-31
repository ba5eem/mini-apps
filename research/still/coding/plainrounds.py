"""Today's code and rounds on a kept photo, at any share of data.  A copy of ../tries/rate.py with one thing added.  SIMULATION.

    S=folder python3 plainrounds.py NAME RATE[,RATE..] [half] [fresh] [ROUNDS]

  half    each round starts from the mean of the last two, as read.py does
  fresh   each round judges every cell from the FIRST guesses and what the code adds now, not from the last round's guesses.
          The last round's guess at a neighbour already holds what the code said about this cell, so using it counts that twice.
"""
import os
for v_ in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS"): os.environ.setdefault(v_,"1")
import sys, pickle, time, numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.path.join(H,'..'),os.path.join(H,'..','..','wave')]; fresh='fresh' in sys.argv; most=next((int(a) for a in sys.argv[3:] if a.isdigit()),14)
import read, talk, ldpc
names=sys.argv[1].split('+'); rates=[float(x) for x in sys.argv[2].split(',')]; half='half' in sys.argv
rds=[pickle.load(open(f'{os.environ["S"]}/R_{n}.pkl','rb')) for n in names]; rd=rds[0]; lay=rd.lay; coded=rd.coded; sg=1-2.0*coded
info=lambda l: round(float(1-np.mean(np.logaddexp(0,-l*sg))/np.log(2)),3)
t0=time.time(); say=lambda *a: print(sys.argv[1],f'{time.time()-t0:4.0f} s',*a,flush=True)
talk.Talk.JOINT=int(os.environ.get('JOINT',130)); talk.Talk.TOP=int(os.environ.get('TOP',100))
T=getattr(rd,'last',rd.T)
if len(rds)>1:
    Y=np.empty((talk.SIDE,talk.SIDE,3))
    for c in range(3):
        A=np.stack([r.Y[:,:,c] for r in rds],-1); Y[:,:,c]=read.use(read.solve(A[lay.known],lay.level[c][lay.known_sym[:,:,c]][lay.known][:,None]),A.reshape(-1,len(rds)))[:,0].reshape(talk.SIDE,talk.SIDE)
    ll,T,_,errs=rd.judge(lay,Y); say('photos put together',info(ll))
k=talk.Talk(rds,lay,T,say); say('to start with',info(k.to_code(k.first)),'the known cells say',round(k.score(k.first),3))
for rate in rates:
    kk=int(lay.nbits*rate)//8*8; code=ldpc.Code(kk,lay.nbits); body=np.random.default_rng(1).integers(0,2,kk).astype(np.uint8); flip=(1-2.0*(code.encode(body)^coded)).astype(np.float32)
    dec=read.Correct(code); l=k.first; tr=[]; t=time.time()
    for r in range(most):
        b,good,add=dec.run(k.to_code(l)*flip,25)
        if good: break
        e=k.from_code(add*flip); new=k.again([a+b for a,b in zip(k.first if fresh else l,e)])
        l=[(a+b)/2 for a,b in zip(l,new)] if half and r>=2 else new
        tr.append(info(k.to_code(l)))
    print(f'{sys.argv[1]} rate {rate}: {kk//8-32} bytes','READ' if good and (b==body).all() else 'no',f'after {r} rounds, {time.time()-t:.0f} s',tr,flush=True)
