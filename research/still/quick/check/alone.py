"""Three C functions of photo.c called alone, with one place that is no number, without end, or very big.  Each in a process of its own, so that one that ends by a signal is only noted.  MEASURED.

    cd ..; cc -O3 -march=native -ffast-math -fopenmp-simd -shared -fPIC photo.c fits.c cells.c code.c -o /somewhere/quick.so -lm -lpthread; python3 check/alone.py /somewhere/quick.so
"""
import ctypes, os, sys
import numpy as np
lib=ctypes.CDLL(sys.argv[1]); P=lambda a: ctypes.c_void_p(a.ctypes.data) if a is not None else None
L,D,I,F=ctypes.c_long,ctypes.c_double,ctypes.c_int,ctypes.c_float
def pixels(bad):
    H,W=64,64; gw=W//8+3+24; gh=H//8+3+24
    g=np.linspace(-20,400,gw)[None].repeat(gh,0); gu=g.copy(); gv=np.linspace(-20,400,gh)[:,None].repeat(gw,1).copy()
    if bad: gu[bad[0],:]=bad[1]; gv[:,bad[0]]=bad[1]
    a=np.zeros((H,W,3),np.uint8); table=np.zeros((3,256),np.float32); many=np.zeros(385*385,np.int64)
    many=np.zeros(385*385+4000000,np.int64)   # room, so that a write outside shows
    lib.pixels_of(P(gu),P(gv),L(gw),L(H),L(W),I(1),I(0),None,L(0),None,L(0),P(a),I(0),L(W*3),P(table),F(1),None,None,None,I(385),I(5),P(many),None,None,None,None)
    print('pixels_of',bad,'counted',many[:385*385].sum(),'outside',many[385*385:].sum(),flush=True)
def s8(v):
    a=np.zeros((64,64,3),np.uint8); x=np.full(40,10.); x[7]=v; o=np.empty(40)
    lib.spots8(P(a),L(64),L(64),L(192),L(40),P(x),P(x),P(o)); print('spots8',v,o[7],flush=True)
def sp(v):
    a=np.zeros((64,64),np.float32); x=np.full(40,10.); x[7]=v; o=np.empty(40,np.float32)
    lib.spots(P(a),I(0),L(64),L(64),L(40),P(x),P(x),P(o)); print('spots',v,o[7],flush=True)
for f,args in ((pixels,[None,(14,np.nan),(14,np.inf),(14,1e300)]),(sp,[np.nan,np.inf,1e300,-1e300]),(s8,[np.nan,np.inf,1e300])):
    for v in args:
        pid=os.fork()
        if pid==0:
            f(v); os._exit(0)
        _,s=os.waitpid(pid,0)
        if s: print(f.__name__,v,'ENDED BY SIGNAL',os.WTERMSIG(s) if os.WIFSIGNALED(s) else s,flush=True)
