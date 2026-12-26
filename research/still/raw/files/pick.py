"""which photos: drawn at random with fixed seeds, as list.txt says"""
import json,random,collections
L={x[0]:x for x in json.load(open('lists/necf-list.json'))}
by=collections.defaultdict(list)
for l in open('lists/necf-heads.jsonl'):
    d=json.loads(l); by[(d['model'],d['focal'])].append(d['file'])
out={}
for key,n in ((('iPhone 13 Pro',5.7),80),(('iPhone 13',5.1),40),(('iPhone 11',4.25),40),(('iPhone XR',4.25),40),(('iPhone 13 Pro',9.0),20)):
    f=sorted(by[key]); random.Random(20261225).shuffle(f); out['%s %s'%key]=f[:n]
    json.dump([(x,L[x][1],L[x][2] if len(L[x])>2 else 0) for x in f[:n]],open('lists/pick-%s-%s.json'%(key[0].replace(' ',''),key[1]),'w')); print(key,len(f),f[:2])
json.dump(out,open('lists/pick.json','w'),indent=0)
