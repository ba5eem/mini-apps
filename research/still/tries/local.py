# let both fits differ from place to place
import sys, os
H=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(H,'talk_try3.py')).read().replace("os.path.abspath(__file__)","'"+os.path.join(H,'x')+"'").replace("talk.Talk(rd,","talk.Talk([rd],")
a,b=src.split("l=k.first\n"); b=b[b.index("class Dec:"):]; dec_src,loop=b.split("for rate in rates:\n"); loop="for rate in rates:\n"+loop
exec(a); exec(dec_src)
def windows(blocks):
    c=(np.arange(blocks)+.5)*SIDE/blocks; w=SIDE/blocks
    def one(x):   # tents that add up to one
        t=np.clip(1-np.abs(x[:,None]+.5-c)/w,0,None); t[:,0]=np.where(x+.5<c[0],1,t[:,0]); t[:,-1]=np.where(x+.5>c[-1],1,t[:,-1]); return t/t.sum(1,keepdims=True)
    a,b=one(I.astype(float)),one(J.astype(float))
    return [a[:,p]*b[:,q] for p in range(blocks) for q in range(blocks)]
def add_local(F,T,Y,teach,blocks,lam,part,parts):
    """What the fit for the whole picture leaves over, fitted again round each of blocks x blocks places."""
    out=Y.copy(); left=T-Y
    for w in windows(blocks):
        see=w>0
        for h in range(parts):
            l=np.flatnonzero(teach&(part!=h)&see); q=np.flatnonzero((part==h)&see)
            if len(q)==0: continue
            out[q]+=w[q,None]*read.use(read.solve(F[l],left[l],w[l],lam=lam),F[q])
    return out
half=np.random.default_rng(1).integers(0,2,N)
def first(T,blocks,lam,n):
    Zp=with_phase(k.Z,k.phase,100) if k.phase else k.Z; Y=two_halves(Zp,T,k.on,1e-4)
    return add_local(k.Z[:,-n:],T,Y,k.on,blocks,lam,half,2) if blocks>1 else Y
fold=np.full(N,-1); kk_=np.flatnonzero(k.known); fold[kk_]=np.random.default_rng(4).integers(0,5,len(kk_))
def second(cells,blocks=1,lam=3e-2,n=130):
    nr=k.Y1/k.Y1[k.on].std(0)*3; F=np.concatenate([nr.astype(np.float32),k.Z[:,-n:],k.around(k.levels(cells))*3],1)
    Y=by_known(F,k.truth,k.known,1e-3)
    if blocks>1:
        Fl=np.concatenate([nr.astype(np.float32),k.around(k.levels(cells))[:,[q*3+c for q in (6,7,8,11,12,15,16,17) for c in range(3)]]*3],1) if n==0 else F
        # known cells answered by fits that left them out; the rest by a fit on all the known ones
        A=add_local(Fl,k.truth,Y,k.known,blocks,lam,np.where(fold<0,99,fold),5); B=Y.copy(); left=k.truth-Y
        for w in windows(blocks):
            l=np.flatnonzero(k.known&(w>0)); q=np.flatnonzero(~k.known&(w>0)); B[q]+=w[q,None]*read.use(read.solve(Fl[l],left[l],w[l],lam=lam),Fl[q])
        A[~k.known]=B[~k.known]; Y=A
    return k.judge(Y)
if __name__=='__main__':
    T=rd.T.reshape(-1,3); which=sys.argv[3]
    def go(l,tag):
        global l2
        l2=l; say(tag,info(k.to_code(l))); exec(loop,globals())
    if which=='A':                                                              # as talk.py is
        go(k.again(k.again(k.first)),'as it is')
    else:
        b1,b2,lam=int(sys.argv[4]),int(sys.argv[5]),float(sys.argv[6]); again0=k.again
        k.again=lambda cells: second(cells,b2,lam)
        k.Y1=first(T,b1,1e-3,130); l=k.again(k.judge(k.Y1)); say('once',info(k.to_code(l)))
        T2=k.levels(l); T2[k.known]=k.truth[k.known]
        k.Y1=first(T2,b1,1e-3,130); say('first fit taught again',info(k.to_code(k.judge(k.Y1)))); l=k.again(l); go(l,f'blocks {b1} {b2} {lam}')
