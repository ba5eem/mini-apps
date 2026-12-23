"""Reads a pretend photo as far as the last fit and keeps the reader, so that what comes after can be tried quickly.
S=folder python3 state.py NAME RUNG EXT SEED [options]"""
import sys, os, pickle
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import read, shoot
name, rung, ext, seed = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); opts=sys.argv[5:]
path=f'{os.environ["S"]}/st{os.getpid()}.{ext}'
shoot.shoot(rung,path,seed,opts)
rd=read.Reader(path); data,f=rd.read(rounds=0); os.remove(path)
rd.v=None; rd.log=None; rd.X=None; rd.coded=rd.lay.coded(shoot.data_for(rung,seed)); rd.lay._code=None
pickle.dump(rd,open(f'{os.environ["S"]}/R_{name}.pkl','wb'))
print(name,'read',data is not None,f.get('passes'),f.get('errs'))
