import numpy as np
for s in ('9001','9015'):
    z=np.load(f'g{s}.npz')
    for i in (0,3,5,7,8):
        l=np.clip(z['guess'][i].astype(np.float32),-30,30)
        C=(1-np.logaddexp(0,-l)/np.log(2)).mean()
        a=np.abs(l); B=(1/np.cosh(a/2)).mean()   # as said
        best=min((np.exp(-t*l).mean(),t) for t in np.arange(.2,.8,.05))
        print(s,z['told'][i],round(float(C),4),'B true at best',best,'at half',np.exp(-l/2).mean(),'as said',B)
