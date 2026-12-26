# learn how the cells make the photo (rather than how to get from the photo to a cell), with the phase in it, and undo that
import sys, os
H=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(H,'talk_try3.py')).read(); a,b=src.split("for rate in rates:\n"); a=a.replace("range(4)","range(2)")
exec(a.replace("os.path.abspath(__file__)","'"+os.path.join(H,'x')+"'"))
terms_n=int(sys.argv[3]); bins=int(sys.argv[4]); mode=sys.argv[5]
def moments(self,cells):
    x=np.zeros((N,3)); v=np.zeros((N,3))
    for c,b in enumerate(self.lay.b):
        side=1-2.0*((gray(b)[0][:,None]>>np.arange(b-1,-1,-1))&1); p=0.5*cells[c]@side.T
        p=np.exp(p-logsumexp(p,axis=1,keepdims=True)); x[:,c]=p@self.lay.level[c]; v[:,c]=p@self.lay.level[c]**2-x[:,c]**2
    x[~self.on]=0; v[~self.on]=0
    return x,v
def near(x,R=2):
    P=np.pad(x.reshape(SIDE,SIDE,3),((R,R),(R,R),(0,0)))
    return np.stack([P[R+a:R+a+SIDE,R+b:R+b+SIDE,c] for a in range(-R,R+1) for b in range(-R,R+1) for c in range(3)],-1).reshape(N,-1).astype(np.float32)
def basis(self):
    one=np.ones(N)
    if not self.phase: 
        i1,j1=(I-187)/187.,(J-187)/187.
        return [one,i1,j1][:terms_n]
    a,b=2*np.pi*(J+.5)*self.phase,2*np.pi*(I+.5)*self.phase
    A=[one,np.cos(a),np.sin(a)]; B=[one,np.cos(b),np.sin(b)]
    return [x*y for x in A for y in B] if terms_n==9 else [A[0],A[1],A[2],B[1],B[2]]
def undo(self,cells,learn=None,use=None):
    Z=self.Z; x,v=moments(self,cells); xk=x.copy(); xk[self.known]=self.truth[self.known]; vk=v.copy(); vk[self.known]=0
    if learn is not None: xk=learn; vk=vk*0
    if use is not None: x=use
    B=basis(self); on=self.on; n0=75
    At=near(xk); V=near(vk).astype(np.float64)
    F=np.concatenate([At*p[:,None].astype(np.float32) for p in B]+[np.stack(B,1).astype(np.float32)],1)
    G=(F[on].T@F[on]).astype(np.float64)
    for i,p in enumerate(B):
        for j,q in enumerate(B):
            G[i*n0+np.arange(n0),j*n0+np.arange(n0)]+=((p*q)[on]@V[on])
    G[np.diag_indices(len(G))]+=1e-5*np.trace(G)/len(G)
    W=np.linalg.solve(G,(F[on].T@Z[on]).astype(np.float64)).astype(np.float32)          # (regressors, directions)
    # what is left when everything guessed is taken away; the known cells are guessed here like the rest
    A=near(x); F=np.concatenate([A*p[:,None].astype(np.float32) for p in B]+[np.stack(B,1).astype(np.float32)],1)
    E=Z-F@W; Y=np.zeros((N,3)); mid=36
    if self.phase and bins>1:
        bi=np.floor(((J+.5)*self.phase%1)*bins).astype(int)*bins+np.floor(((I+.5)*self.phase%1)*bins).astype(int)
    else: bi=np.zeros(N,int)
    C0=(E[on].T@E[on]).astype(np.float64)/on.sum()
    for b in range(bi.max()+1):
        m=bi==b; mo=m&on; k=mo.sum()
        C=(E[mo].T@E[mo]).astype(np.float64)/k; s=k/(k+130.); C=s*C+(1-s)*C0; C[np.diag_indices(130)]+=1e-6*np.trace(C)/130
        P=np.stack([p[m] for p in B],1)                                            # (cells, terms)
        hs=[np.stack([W[i*n0+mid+c] for i in range(len(B))]) for c in range(3)]      # (terms, directions)
        for c in range(3):
            h=P@hs[c]; Ch=np.linalg.solve(C,h.T).T
            Y[m,c]=np.sum(Ch*E[m],1)/np.sum(Ch*h,1)+x[m,c]
    return Y
def round_(self,cells):
    Yg=undo(self,cells); l=self.judge(Yg); 
    if mode=='only': return l,l
    near_=self.Y1/self.Y1[self.on].std(0)*3
    sg_=Yg/Yg[self.on].std(0)*float(os.environ.get('BIG','6'))
    fs=[sg_.astype(np.float32),near_.astype(np.float32),self.Z,self.around(self.levels(cells))*3] if mode=='all' else [sg_.astype(np.float32),near_.astype(np.float32),self.Z[:,-40:]]
    return self.judge(by_known(np.concatenate(fs,1),self.truth,self.known,1e-3)),l
if __name__=='__main__':
    l=k.first
    for r in range(5):
        l,lg=round_(k,l); say('undo: round',r,'by itself',info(k.to_code(lg)),'with the rest',info(k.to_code(l)))
    l2=l
    for rate in rates:
        kk=int(lay.nbits*rate)//8*8; code=ldpc.Code(kk,lay.nbits); body=np.random.default_rng(1).integers(0,2,kk).astype(np.uint8); flip=(1-2.0*(code.encode(body)^coded)).astype(np.float32)
        dec=Dec(code); l=l2; tr=[]; t=time.time()
        for r in range(12):
            h,good,add=dec.run(k.to_code(l)*flip,25)
            if good: break
            e=k.from_code(add*flip); l,_=round_(k,[a+b for a,b in zip(l,e)]); tr.append(round(info(k.to_code(l)),3))
        print(f'{name} {sys.argv[3:]} rate {rate}: {kk//8-32} bytes','READ' if good and (h[:kk]==body).all() else 'no',f'after {r} rounds, {time.time()-t:.0f} s',tr,flush=True)
