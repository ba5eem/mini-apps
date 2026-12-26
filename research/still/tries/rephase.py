# teach the first fit again from the second fit's guesses, once or twice, before the code is asked anything
import sys, os
H=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(H,'talk_try3.py')).read().replace("os.path.abspath(__file__)","'"+os.path.join(H,'x')+"'").replace("talk.Talk(rd,","talk.Talk([rd],")
a,b=src.split("l=k.first\n"); b=b[b.index("class Dec:"):]; dec_src,loop=b.split("for rate in rates:\n")
exec(a); exec(dec_src); loop="for rate in rates:\n"+loop
l=k.again(k.again(k.first)); say('0 times: ',info(k.to_code(l))); l2=l; exec(loop)
for t_ in (1,2):
    T=k.levels(l); T[k.known]=k.truth[k.known]
    k.Y1=two_halves(with_phase(k.Z,k.phase,100),T,k.on,1e-4); say(t_,'times: first fit',info(k.to_code(k.judge(k.Y1))))
    l=k.again(l); say(' then second',info(k.to_code(l))); l=k.again(l); say(' then second',info(k.to_code(l)))
    l2=l; exec(loop)
