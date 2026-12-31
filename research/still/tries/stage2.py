src=open(__import__('os').environ['S']+'/turbo.py').read().split("for rate in rates:")[0]
import sys; name=sys.argv[1]; sys.argv=[sys.argv[0],name,'2','130','0.7']
exec(src)
def cross(F,T,on,lam):
    part=np.random.default_rng(1).integers(0,2,SIDE*SIDE); Y=np.zeros((SIDE*SIDE,3))
    for h in (0,1):
        l=on&(part!=h); f=read.solve(F[l],T.reshape(-1,3)[l],lam=lam); Y[part==h]=read.use(f,F[part==h])
    return Y.reshape(SIDE,SIDE,3)
allc=ok; K=kn.ravel()
xb,_=softsym(llr0); 
Y1=cross(Z,xb,allc,1e-4); l1=demap(Y1,None); print('linear, taught by own guesses',round(info(l1*sg0),4))
print('linear, taught by the truth',round(info(demap(cross(Z,true,allc,1e-4),None)*sg0),4))
x=softsym(np.clip(l1,-12,12))[0]
own=[(2*R+1)**2//2*3+c for c in range(3)]
for r in range(4):
    A=nb(x); A=np.delete(A,own,1)
    F=np.concatenate([Z,A*3],1)
    Yk=cross(F,true,K,3e-3); Yt=cross(F,true,allc,1e-4)
    lk=demap(Yk,None); lt=demap(Yt,None)
    print(f'round {r}: with neighbours guesses beside it: taught by known cells {info(lk*sg0):.4f}, by the truth {info(lt*sg0):.4f}',flush=True)
    x=softsym(np.clip(lk,-12,12))[0]
A=np.delete(nb(true),own,1); print('if the neighbours were known for sure (truth)',round(info(demap(cross(np.concatenate([Z,A*3],1),true,allc,1e-4),None)*sg0),4))
