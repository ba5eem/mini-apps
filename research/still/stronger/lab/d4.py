from photos import *
import time,sys
t=time.time()
Q=[2,3,4,5,6,8,10,13,17,22,30,40,60]
G1=np.zeros((9,8),int)
x=np.zeros((13,1)); x[1]=RATE; p100=Mix(Q,x,np.array([1-RATE]))
xs=np.zeros((13,1))
for q,v in ((2,.304),(3,.371),(5,.156),(6,.084),(8,.043),(40,.042)): xs[Q.index(q)]=v*RATE
old=Mix(Q,xs,np.array([1-RATE]))
P=[even('flat',0,G1),even('half',.5,G1),even('full',1,G1),photo('g9001',G1),photo('g9015',G1)]
for p in P:
    print(p.name,'curve',np.round(p.mean,4),'area',round(np.trapezoid(p.mean,p.told),4),'perfect',round(p.perfect(),4),'p100 %.4f'%needs(p,p100)[1],'old %.4f'%needs(p,old)[1],round(time.time()-t),flush=True)
    b=optimise([p],start_mix(1,p.w,Q)); print('   ',b[2],b[1].show(),'| on the others',[round(needs(q,b[1])[1],4) for q in P],round(time.time()-t),flush=True)
