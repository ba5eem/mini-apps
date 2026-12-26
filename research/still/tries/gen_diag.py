import sys,os
H=os.path.dirname(os.path.abspath(__file__)); src=open(os.path.join(H,'gen.py')).read().replace("os.path.abspath(__file__)","'"+os.path.join(H,'x')+"'").split("if __name__")[0]
name=sys.argv[1]
sys.argv=['x',name,'0.5','5','5','all']; exec(src)
sym=lay.symbols(coded); tr=np.stack([lay.level[c][sym[:,:,c]] for c in range(3)],-1).reshape(-1,3); tr[~k.on]=0
l,_=round_(k,k.first)
f=lambda Y: info(k.to_code(k.judge(Y)))
for tn in (5,9):
    terms_n=tn
    for bins in (1,5):
        say(tn,'terms',bins,'bins: learnt and undone with guesses',f(undo(k,l)),'| learnt from truth',f(undo(k,l,learn=tr)),'| undone with truth',f(undo(k,l,use=tr)),'| both',f(undo(k,l,learn=tr,use=tr)))
