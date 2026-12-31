#!/usr/bin/env python3
"""Is the screen's pixel size in a photo (../grid.py) the true one, or a mirror image of it?

    python3 -I finer.py photo.jpg shown.jpg [photo shown ...]

A pixel grid finer than two camera pixels folds back and looks like a coarser one.  But a screen cannot show detail
finer than its own pixels: with P camera pixels to a screen pixel the shown detail ends at 0.5 / P.  So this prints how
much of the shown picture's detail reaches the photo along the screen's own two directions, band by band, and how
closely the two agree there (coherence, 1 is perfect).  Agreement well beyond 0.5 / P means that P is a mirror image.
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import softness as S
fy,fx,W,T=S._fy,S._fx,S.WIN,S.T
B=[(round(a,3),round(a+.03,3)) for a in np.arange(.04,.40,.03)]
def run(ph,sh,most=40):
    Y0,S0=S.light(ph),S.light(sh); H,Wd=Y0.shape
    sp=S.ndi.spline_filter(S0,order=5,output=np.float32); spots=[]
    for y in range(0,H-T+1,192):
        for x in range(0,Wd-T+1,192):
            X=S0[y:y+T,x:x+T]
            if X.std()<.01 or Y0[y:y+T,x:x+T].std()<.01: continue
            P=np.abs(np.fft.rfft2((X-X.mean())*W))**2; spots.append((P[(S.FR>.25)&(S.FR<.45)].sum(),y,x))
    acc=np.zeros((len(B),2,3)); n=0
    for _,y,x in sorted(spots,reverse=True)[:most]:
        Y=Y0[y:y+T,x:x+T]; dy,dx,pk=S.shift_of(Y,S0[y:y+T,x:x+T])
        if abs(dy)>60 or abs(dx)>60: continue
        p=np.array([-dy,0,0,-dx,0,0],float)
        for soft,ex in ((4,0),(2,0),(1.2,1.0)):
            p=S.lie(Y,sp,y,x,p,soft,ex)
            if p is None or np.abs(p).max()>90: p=None;break
        if p is None: continue
        X=S.lay(sp,y,x,p)
        if X is None: continue
        FY,FX=np.fft.rfft2((Y-Y.mean())*W),np.fft.rfft2((X-X.mean())*W)
        c=(FY*np.conj(FX)); low=(S.FR>.03)&(S.FR<.11)
        co=np.real(c[low]).sum()**2/((abs(FX[low])**2).sum()*(abs(FY[low])**2).sum())
        if co<.7: continue
        k=1/(abs(FX[low])**2).sum(); n+=1
        for i,(a,b) in enumerate(B):
            for d,(u,v) in enumerate(((fx,fy),(fy,fx))):
                o=(abs(u)>a)&(abs(u)<b)&(abs(v)<.05)
                acc[i,d]+=k*np.array([np.real(c[o]).sum(),(abs(FX[o])**2).sum(),(abs(FY[o])**2).sum()])
    print(ph.split('/')[-1],n,'tiles'); 
    for d,nm in enumerate(('across','down')):
        r=acc[:,d]; print('  ',nm,'H  ',' '.join(f'{v:6.2f}' for v in r[:,0]/r[:,1]),'| coherence',' '.join(f'{v:5.2f}' for v in r[:,0]*abs(r[:,0])/(r[:,1]*r[:,2])),flush=True)
if __name__=='__main__':
    print('bands from', ' '.join(f'{b[0]:.3f}' for b in B), '(each 0.03 wide)'); a=sys.argv[1:]
    for p,s in zip(a[::2],a[1::2]): run(p,s)
