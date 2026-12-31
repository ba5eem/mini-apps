import os,sys,time
os.environ['DESIGNS']='/tmp/claude-0/s/527848912626/scratchpad/x100/designs.json'
sys.path.insert(0,'/home/user/mini-apps/research/still/stronger')
import numpy as np, trials, designs, decoder, mixcode
from trials import *
ph=Kept('9015')
import cellcode
kinds0=np.zeros(1200060,int)
def rnd(name):
    d=designs.all_of_them()[name]['mix']; Q=[int(q) for q in d]; x=np.array([[d[q]] for q in d])*.6677/sum(d.values())
    c=mixcode.Mixed(801280,1200060,Q,x,np.array([.3323]),kinds0); return c,c.place
cs={'x100 by lot':rnd('x100'),'x100':designs.get('x100'),'d1':designs.get('d1')}
for st in (.6221,.63):
    ph.ready(st); l=ph.hints()
    print(st,'gain',ph.gain,'TRUE',(1-np.logaddexp(0,-l)/np.log(2)).mean(),'says',carried(l).mean())
    for n,(code,place) in cs.items():
        dec=decoder.Fast(code); out=[]
        for r in range(4):
            bits,good,add=dec.run(l[place],50); out.append((round(float(carried(add).mean()),4),round(float(bits.mean()),4)))
        print('  ',n,out,flush=True)
