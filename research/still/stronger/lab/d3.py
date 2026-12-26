from photos import *
import time,sys
t=time.time()
Q=[2,3,4,5,6,8,10,13,17,22,30,40,60]
name=sys.argv[1]
G1=np.zeros((9,8),int)
p=photo(name,G1); print('curve',np.round(p.mean,4),'area',np.trapezoid(p.mean,p.told),'perfect needs',p.perfect())
x=np.zeros((13,1)); x[1]=RATE
print('p100 needs',needs(p,Mix(Q,x,np.array([1-RATE]))))
b=optimise([p],start_mix(1,p.w,Q)); print('one kind',b[2],b[1].show(),round(time.time()-t),flush=True)
zone=[0,0,0,0,1,1,2,2]
G=np.arange(9)[:,None]*3+np.array(zone)[None]
p=photo(name,G)
b=optimise([p],start_mix(27,p.w,Q),rounds=25); print('27 kinds',b[2],b[1].show(),round(time.time()-t),flush=True)
m=b[1]
for k in range(27): print(k//3//3,k//3%3,k%3,'carries',round(float((J2(p.v[0,k])*p.p[k]).sum()),2),'parity',round(m.y[k]/p.w[k],2),' '.join(f'{int(q)}:{v:.2f}' for q,v in zip(Q,m.x[:,k]/p.w[k]) if v>.005))
