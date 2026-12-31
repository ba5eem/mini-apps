from photos import *
import pickle, os, sys
os.environ['DESIGNS']=D+'designs.json'
import designs
Q=[2,3,4,5,6,8,10,13,17,22,30,40,60]
G1=np.zeros((9,8),int)
def one(s):
    x=np.zeros((len(Q),1))
    for e in s.split():
        q,v=e.split(':'); x[Q.index(int(q))]=float(v)
    x*=RATE/x.sum(); return Mix(Q,x,np.array([1-RATE]))
designs.add('a1',one('2:0.320 3:0.428 5:0.064 6:0.083 13:0.067 17:0.007 60:0.032'),G1,why='one kind of place, for 9001 alone')
designs.add('b1',one('2:0.363 3:0.498 4:0.024 17:0.085 60:0.030'),G1,why='one kind of place, for 9015 alone')
designs.add('c1',one('2:0.299 3:0.428 5:0.123 6:0.078 22:0.025 30:0.019 60:0.028'),G1,why='one kind of place, for all')
m,G=pickle.load(open('k9-9001.pkl','rb')); designs.add('a9',m,G,why='nine kinds of place, for 9001 alone')
