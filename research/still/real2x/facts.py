"""What an iPhone photo file says about itself: phone, lens, zoom, exposure.  Never prints a place, only whether one is in it.

    python3 -I facts.py FILE...        JPEG, HEIC or DNG; the first 60,000 bytes of a file are usually enough
"""
import sys,struct,io,os,re
TY={1:1,2:1,3:2,4:4,5:8,6:1,7:1,8:2,9:4,10:8,11:4,12:8,13:4}
FM={1:'B',3:'H',4:'I',6:'b',8:'h',9:'i',11:'f',12:'d',13:'I'}
def ifd(b,base,off,e):
    out={}
    try: n=struct.unpack_from(e+'H',b,base+off)[0]
    except struct.error: return out,0
    for k in range(n):
        p=base+off+2+12*k
        if p+12>len(b): break
        t,ty,c=struct.unpack_from(e+'HHI',b,p)
        s=TY.get(ty,1)*c; q=p+8 if s<=4 else base+struct.unpack_from(e+'I',b,p+8)[0]
        if q+s>len(b) or s>2_000_000: out[t]=None; continue
        if ty in(5,10):
            v=[]
            for i in range(c):
                a,d=struct.unpack_from(e+('II' if ty==5 else 'ii'),b,q+8*i); v.append(a/d if d else None)
        elif ty in FM: v=list(struct.unpack_from(e+str(c)+FM[ty],b,q))
        elif ty==2: v=b[q:q+s].split(b'\0')[0].decode('latin1')
        else: v=b[q:q+s]
        if isinstance(v,list) and len(v)==1: v=v[0]
        out[t]=v
    nx=base+off+2+12*n
    return out,(struct.unpack_from(e+'I',b,nx)[0] if nx+4<=len(b) else 0)
def tiff(b,base=0):
    e={b'II':'<',b'MM':'>'}.get(b[base:base+2])
    if not e: return None
    return e,struct.unpack_from(e+'I',b,base+4)[0]
def find(b):
    """Offset of the Exif TIFF header."""
    if b[:2] in(b'II',b'MM'): return 0
    i=b.find(b'Exif\0\0')
    while i>=0:
        if b[i+6:i+8] in(b'II',b'MM'): return i+6
        i=b.find(b'Exif\0\0',i+1)
    return None
def facts(b):
    base=find(b)
    if base is None: return {}
    e,off=tiff(b,base); i0,_=ifd(b,base,off,e); r={}
    ex=ifd(b,base,i0[0x8769],e)[0] if isinstance(i0.get(0x8769),int) else {}
    g=lambda t:ex.get(t,i0.get(t))
    r.update(make=i0.get(271),model=i0.get(272),software=i0.get(305),lens=g(0xa434),f=g(33437),exposure=g(33434),iso=g(0x8827),focal=g(37386),focal35=g(0xa405),zoom=g(0xa404),w=g(0xa002),h=g(0xa003),distance=g(37382),orientation=i0.get(274),dngver=i0.get(50706),unique=i0.get(50708))
    mn=g(37500)
    if isinstance(mn,bytes) and mn[:9]==b'Apple iOS':
        ee={b'II':'<',b'MM':'>'}.get(mn[12:14],'>'); a,_=ifd(mn,0,14,ee)
        r['focus_range']=a.get(0x0c); r['focus_pos']=a.get(0x0f) if 0x0f in a else None; r['hdrgain']=a.get(0x21); r['img_type']=a.get(0x14); r['maker_tags']={hex(k):a[k] for k in(0x0a,0x0e,0x14,0x17,0x1f,0x25,0x2e,0x3f,0x40,0x45) if k in a and not isinstance(a[k],bytes)}
    r['gps']=0x8825 in i0
    return r
if __name__=='__main__':
    for p in sys.argv[1:]:
        r=facts(open(p,'rb').read()); print(os.path.basename(p),{k:(round(v,5) if isinstance(v,float) else v) for k,v in r.items() if v is not None})
