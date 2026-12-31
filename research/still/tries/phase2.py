exec(open(__import__('os').environ['S']+'/phase.py').read().split("for nd in")[0])
s=1.7414; a,b=2*np.pi*(j+.5)*s,2*np.pi*(i+.5)*s
c=[np.ones_like(a),np.cos(a),np.sin(a)]; e=[np.ones_like(b),np.cos(b),np.sin(b)]
for nd,kind in ((130,'5'),(130,'9'),(60+30,'9')):
    Z=((X-mx)@V[:,-nd:]).astype(np.float32); Z/=Z.std(0)
    P=[c[0],c[1],c[2],e[1],e[2]] if kind=='5' else [x*y for x in c for y in e]
    t=time.time(); Y=cross(np.concatenate([Z*p[:,None].astype(np.float32) for p in P],1),1e-4); rep(f'phase {kind} terms, {nd} directions',Y); print(round(time.time()-t,1),'s')
