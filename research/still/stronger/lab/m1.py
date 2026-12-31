import time; t=time.time()
from photos import *
import mix
from mix import *
print('setup',time.time()-t, POWER, sum(COUNT))
G=np.zeros((9,8),int)
P=[even('flat',0,G),even('half',.5,G),even('full',1,G),photo('g9001',np.zeros((9,8),int)),photo('g9015',np.zeros((9,8),int))]
c1=words('2:0.299 3:0.428 5:0.123 6:0.078 22:0.025 30:0.019 60:0.028')
a1=words('2:0.320 3:0.428 5:0.064 6:0.083 13:0.067 17:0.007 60:0.032')
b1=words('2:0.363 3:0.498 4:0.024 17:0.085 60:0.030')
for n,x in (('p100',words('3:1')),('a1',a1),('b1',b1),('c1',c1)):
    print(n,[round(needs(p,x),4) for p in P],'no slack',[round(needs(p,x,1e-5,.02),4) for p in P],round(time.time()-t),flush=True)
