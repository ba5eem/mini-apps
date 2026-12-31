from photos import *
import time,sys
t=time.time()
Q=[2,3,4,5,6,8,10,13,17,22,30,40,60]
G1=np.zeros((9,8),int)
A=[even('flat',0,G1),even('half',.5,G1),even('full',1,G1),photo('g9001',G1),photo('g9015',G1)]
for w in ([0,0,0,1,1],[0,1,0,1,1],[.1,.5,.2,1,1],[.3,.5,.2,1,1],[.6,.5,.2,1,1]):
    P=[]
    for p,v in zip(A,w):
        p.weight=v/sum(w)
        if v: P.append(p)
    b=optimise(P,start_mix(1,P[0].w,Q)); print(w,b[1].show(),'| needs',[round(needs(q,b[1])[1],4) for q in A],round(time.time()-t),flush=True)
