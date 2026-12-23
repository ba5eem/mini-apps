#!/usr/bin/env python3
"""Takes a few files out of a big zip on a web server without downloading all of it.

    python3 -I fetch.py ZIP-ADDRESS                       lists what is in it
    python3 -I fetch.py ZIP-ADDRESS folder name [name..]  saves those files (never runs them)

Used for UHDM, a 48 GB zip of which about 0.8 GB was needed.  The names used are the photos in results/match.txt:
train/train/pair_NN/MMMM_moire.jpg is the photo, MMMM_gt.jpg the picture that was shown.  From each folder without
"mi" in its name (the iPhones) the three with the biggest _gt.jpg were taken, for their fine detail.  From DCID the
eight with the biggest _gt.jpg in each of test/iphone_1, _2 and _3 (_m.jpg is the photo).
The photos belong to others and are not kept here.
"""
import io,sys,zipfile,urllib.request,time
class R(io.RawIOBase):
    def __init__(s,u):
        s.u=u;r=urllib.request.urlopen(urllib.request.Request(u,method='HEAD'));s.n=int(r.headers['Content-Length']);s.p=0;s.url=r.geturl();s.c={}
    def seekable(s):return True
    def readable(s):return True
    def tell(s):return s.p
    def seek(s,o,w=0):
        s.p=o if w==0 else s.p+o if w==1 else s.n+o;return s.p
    def read(s,n=-1):
        if n<0:n=s.n-s.p
        if n==0 or s.p>=s.n:return b''
        out=b''
        B=1<<20
        while n>0 and s.p<s.n:
            k=s.p//B
            if k not in s.c:
                if len(s.c)>40:s.c.pop(next(iter(s.c)))
                for t in range(5):
                    try:
                        s.c[k]=urllib.request.urlopen(urllib.request.Request(s.u,headers={'Range':f'bytes={k*B}-{min(s.n,(k+1)*B)-1}'}),timeout=60).read();break
                    except Exception as e: print(e,file=sys.stderr);time.sleep(2)
            d=s.c[k][s.p-k*B:][:n];out+=d;s.p+=len(d);n-=len(d)
        return out
    def readinto(s,b):
        d=s.read(len(b));b[:len(d)]=d;return len(d)
if __name__=='__main__':
    z=zipfile.ZipFile(R(sys.argv[1]))
    if len(sys.argv)==2:
        for i in z.infolist(): print(i.file_size,i.compress_type,i.date_time,i.filename)
    else:
        import os
        for f in sys.argv[3:]:
            o=os.path.join(sys.argv[2],f.replace('/','_').replace('..',''))
            open(o,'wb').write(z.read(f));print(o,os.path.getsize(o))
