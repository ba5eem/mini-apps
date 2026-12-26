"""state.py for a harsher pretend photo (../check/harsh.py).  S=folder python3 state_harsh.py NAME RUNG EXT SEED EFFECT=.. -- options"""
import sys, os, pickle, subprocess
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(H,'..'))
import read
name, rung, ext, seed = sys.argv[1:5]; path=f'{os.environ["S"]}/sh_{name}.{ext}'
subprocess.run([sys.executable,os.path.join(H,'..','check','harsh.py'),rung,path,seed]+sys.argv[5:],check=True,stdout=subprocess.DEVNULL)
rd=read.Reader(path); f=rd.look()
rd.v=None; rd.X=None; rd.coded=rd.lay.coded(open(path[:-len(ext)-1]+'.truth','rb').read() if os.path.exists(path[:-len(ext)-1]+'.truth') else open(path+'.truth','rb').read()); rd.lay._code=None
pickle.dump(rd,open(f'{os.environ["S"]}/R_{name}.pkl','wb')); print(name,f)
