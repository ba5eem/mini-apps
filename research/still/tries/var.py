import sys, os, numpy as np, time
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import read, shoot, cellcode
rung, ext, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]); opts=sys.argv[4:]
path=f'{os.environ["S"]}/var{os.getpid()}.{ext}'
shoot.shoot(rung,path,seed,opts)
rd=read.Reader(path); data,f=rd.read(turbo=1); os.remove(path)
lay=rd.lay; coded=lay.coded(shoot.data_for(rung,seed)); sg=1-2.0*coded
sym=lay.symbols(coded)
def inf(llr): return 1-np.mean(np.log2(1+np.exp(-np.clip(llr*sg,-40,40))))
print(rung,ext,opts,'read',data is not None,f.get('passes'))
def rep(n,Y):
    llr,T,sure,e=rd.judge(lay,Y); sure[lay.frame]=0
    print(f'{n:<34} info {inf(llr):.4f} errs {np.round(e,3).tolist()}',flush=True); return llr,T,sure
true=np.stack([lay.level[c][sym[:,:,c]] for c in range(3)],-1)
T0=np.where(lay.known[:,:,None],true,0); s0=lay.known.astype(float)
one=np.ones((375,375)); one[lay.frame]=0
l,T,sure=rep('known only, global',rd.answers(lay,T0,s0))
rep('  soft T, weighted, global',rd.answers(lay,T,sure))
l1,T1,s1=rep('  soft T, all equal, global',rd.answers(lay,T,one))
rep('  soft T, weighted, 5 blocks',rd.answers(lay,T,sure,blocks=5))
l2,T2,s2=rep('  soft T, all equal, 5 blocks',rd.answers(lay,T,one,blocks=5))
rep('  soft T, all equal, 3 blocks',rd.answers(lay,T,one,blocks=3))
rep('  truth, 5 blocks',rd.answers(lay,true,one,blocks=5))
rep('  truth, 1 block',rd.answers(lay,true,one))
u,v=read.middles(np.ones((375,375),bool)); X0=rd.X
rd.X=read.around(rd.img,rd.pl,u,v,reach=2.0,K=11)
rep('  wider look 2.0/11, truth, 3 blocks',rd.answers(lay,true,one,blocks=3))
rep('  wider look 2.0/11, soft, 3 blocks',rd.answers(lay,T,one,blocks=3))
rd.X=X0
np.savez(f'{os.environ["S"]}/llr_{rung}_{ext}.npz',llr=l2,coded=coded)
