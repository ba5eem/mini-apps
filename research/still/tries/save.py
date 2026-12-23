# keep a photo's features so ideas can be tried quickly
import sys, os, numpy as np
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import read, shoot, cellcode
name, rung, ext, seed = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); opts=sys.argv[5:]
path=f'{os.environ["S"]}/sv{os.getpid()}.{ext}'
shoot.shoot(rung,path,seed,opts)
rd=read.Reader(path); data,f=rd.read(turbo=1); os.remove(path)
lay=rd.lay; coded=lay.coded(shoot.data_for(rung,seed))
u,v=read.middles(np.ones((375,375),bool))
X=read.around(rd.img,rd.pl,u,v,reach=2.0,K=11)
np.savez(f'{os.environ["S"]}/F_{name}.npz',X=X.astype(np.float32),coded=coded,rung=rung)
print(name,'read',data is not None,f.get('passes'),f.get('errs'))
