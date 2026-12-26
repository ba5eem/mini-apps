from photos import *
import time,sys,pickle
t=time.time()
Q=[2,3,4,5,6,8,10,13,17,22,30,40,60]
zone=eval(sys.argv[1]); names=sys.argv[2].split(','); 
Z=max(zone)+1
G=np.arange(9)[:,None]*Z+np.array(zone)[None]
make={'flat':lambda:even('flat',0,G),'half':lambda:even('half',.5,G),'full':lambda:even('full',1,G)}
P=[make[n]() if n in make else photo(n,G) for n in names]
w=[float(v) for v in sys.argv[3].split(',')]
for p,v in zip(P,w): p.weight=v/sum(w)
b=optimise(P,start_mix(9*Z,P[0].w,Q),rounds=int(sys.argv[4]),say=lambda *a: print(round(time.time()-t),*a,flush=True))
m=b[1]; print(sys.argv[1:],'needs',np.round(b[2],4),m.show(),round(time.time()-t),flush=True)
pickle.dump((m,G),open(sys.argv[5],'wb'))
p=P[-1]
for k in range(9*Z): print(k//Z//3,k//Z%3,k%Z,'carries',round(float((J2(p.v[0,k])*p.p[k]).sum()),2),'parity',round(m.y[k]/p.w[k],2),' '.join(f'{int(q)}:{v:.2f}' for q,v in zip(Q,m.x[:,k]/p.w[k]) if v>.005))
