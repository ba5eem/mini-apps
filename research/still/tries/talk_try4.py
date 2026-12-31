# variants of the round: A as is; B re-teach the phase/first fit with what the code adds; C also a fit taught at every cell by what the code adds
import sys, os
H=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(H,'talk_try3.py')).read(); a,b=src.split("for rate in rates:\n"); a=a.replace("range(4)","range(2)")
exec(a.replace("os.path.abspath(__file__)","'"+os.path.join(H,'x')+"'"))
var=sys.argv[3]
def again2(self,cells,e,lam=1e-3,first=True,every=True):
    T=self.levels(e)
    if first:
        Zp=with_phase(self.Z,self.phase,100); Y=two_halves(Zp,T,self.on,1e-4); self.Y1=self.Y1*0+Y
    near=self.Y1/self.Y1[self.on].std(0)*3
    F=np.concatenate([near.astype(np.float32),self.Z,self.around(self.levels(cells))*3],1)
    if every:
        Y2=two_halves(F,T,self.on,1e-4); F=np.concatenate([(Y2/Y2[self.on].std(0)*float(os.environ.get('BIG','10'))).astype(np.float32),F],1)
    return self.judge(by_known(F,self.truth,self.known,lam))
for rate in rates:
    kk=int(lay.nbits*rate)//8*8; code=ldpc.Code(kk,lay.nbits); body=np.random.default_rng(1).integers(0,2,kk).astype(np.uint8); flip=(1-2.0*(code.encode(body)^coded)).astype(np.float32)
    dec=Dec(code); l=l2; tr=[]; t=time.time(); Y0=k.Y1.copy()
    for r in range(12):
        h,good,add=dec.run(k.to_code(l)*flip,25)
        if good: break
        e=k.from_code(add*flip); s=[a+b for a,b in zip(l,e)]
        l=k.again(s) if var=='A' else again2(k,s,e,first=var in 'BC',every=var in 'CD'); tr.append(round(info(k.to_code(l)),3))
    k.Y1=Y0
    print(f'{var} rate {rate}: {kk//8-32} bytes','READ' if good and (h[:kk]==body).all() else 'no',f'after {r} rounds, {time.time()-t:.0f} s',tr,flush=True)
