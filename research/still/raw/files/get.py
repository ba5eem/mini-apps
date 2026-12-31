"""get.py OUTFOLDER LIST.json : fetches [(name,url,size)] one after another, each into its own new folder"""
import sys,json,os,time,urllib.request
out=sys.argv[1]; os.makedirs(out,exist_ok=True)
for n,u,s in json.load(open(sys.argv[2])):
    n=os.path.basename(n); d=os.path.join(out,n+'.d'); p=os.path.join(d,n)
    if os.path.exists(p): continue
    os.makedirs(d,exist_ok=True)
    for k in range(5):
        try:
            with urllib.request.urlopen(u,timeout=120) as r: b=r.read(200_000_000)
            if s and len(b)!=s: raise IOError('short')
            open(p+'.part','wb').write(b); os.rename(p+'.part',p); print(n,len(b),flush=True); break
        except Exception as e:
            print(n,repr(e)[:100],flush=True); time.sleep(5*(k+1))
    time.sleep(.6)
