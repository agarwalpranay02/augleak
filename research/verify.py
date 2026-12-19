"""Integrity check and alternate replay of the principal accuracy contrasts."""
from pathlib import Path
import json, csv, hashlib, statistics as st, math
from fractions import Fraction as F
base=Path(__file__).resolve().parent
def require(cond,msg):
 if not cond:raise ValueError(msg)
def hashes():
 count=0
 for line in (base/'SHA256SUMS').read_text('utf8').splitlines():
    digest,key=line.split('  ',1)
    require(hashlib.sha256((base/key).read_bytes()).hexdigest()==digest,key)
    count+=1
 print('Verified files:',count)
def records(key):return list(csv.DictReader((base/key).open(encoding='utf-8')))
def check_objects(folder,n,rows):
 import numpy as np
 run=base/folder/'runs'
 path=run/'manifest.json'
 meta=json.loads(path.read_bytes())
 token=hashlib.sha256(path.read_bytes()).hexdigest()
 require(len(set(meta['digests']))==3280,'duplicate arrays')
 labels=meta['y'];objs=meta['objects']
 require(len(meta['splits'])==5*n,'folds')
 results=[];tests=[];specs=meta['splits']
 for i,s in enumerate(specs):
    items=s['train'];test=s['test']
    group=lambda x:set(objs[j] for j in x)
    a,b=(s['clean'],s['exposed']) if n==2 else (s['A'],s['B'])
    require(len(items)==640 and len(test)==656 and len(a)==len(b)==rows,'sizes')
    require(len(set(items+test+a+b))==640+656+2*rows,'overlapping files')
    require(not group(test)&group(items+a+b) and not group(a)&group(b),'overlap')
    mode=i%n if n==3 else 2
    for h,v in enumerate([a,b],1):require(group(v)&group(items)==(group(v) if h==mode else set()),'membership')
    if i%n==0:tests.extend(test)
    else:require(test==specs[i-i%n]['test'],'test changed')
    if n==3:
        require((a,b)==(specs[i-i%n]['A'],specs[i-i%n]['B']),'query changed')
        orig=specs[i-i%n]['train']
        require(sum(j!=k for j,k in zip(items,orig))==(320 if mode else 0),'donors')
        require(all(labels[j]==labels[k] for j,k in zip(items,orig)),'labels')
    correct=[]
    for recipe in ('scratch','tune','augment'):
        with np.load(run/f'{i}_{recipe}.npz',allow_pickle=False) as z:
            require(str(z['token'])==token and z['change']>0,'run id')
            logits=z['logits'][-1]
            require(np.isfinite(logits).all(),'nonfinite')
            # Direct per-row argmax and ties in validation counts.
            hit=[max(range(8),key=v.__getitem__)==labels[j] for j,v in zip(a+b+test,logits)]
            correct.append([sum(hit[:rows]),sum(hit[rows:2*rows]),sum(hit[2*rows:])])
    def select(col):
        best=max(t[col] for t in correct)
        win=[F(t[2]*100,656) for t in correct if t[col]==best]
        return sum(win)/len(win)
    results.append((select(0),select(1)))
 require(sorted(tests)==list(range(3280)),'incomplete test')
 if n==2:costs=[(results[2*k][0]-results[2*k][1]+results[2*k+1][0]-results[2*k+1][1])/2 for k in range(5)]
 else:costs=[(results[k+1][1]-results[k+1][0]+results[k+2][0]-results[k+2][1])/2 for k in range(0,15,3)]
 print(folder,'folds',[round(float(x),5) for x in costs],'mean',float(st.mean(costs)))
 if n==3:
    t=[r for r in records('control/folds.csv') if r['epoch']=='16' and r['metric']=='accuracy' and r['pool']=='all']
    require(len(t)==5 and all(abs(float(a)-float(b['cost']))<1e-9 for a,b in zip(costs,t)),'control cost')
 else:require(round(float(st.mean(costs)),2)==.55,'original cost')
def check_frozen():
 for pool in ('cnn','frozen'):
    panels=[]
    for j in range(10):
        z=json.loads((base/f'results/crossover/cifar_{j}.json').read_bytes())
        vals=[]
        for a,r in enumerate(z['arms']):
            c=[]
            for k,v in r['predictions'].items():
                if ('_' in k)!=(pool=='frozen'):continue
                c.append([sum(int(t==i//30) for i,t in enumerate(v) if (i//10)%3==b) for b in range(3)])
            require(len(c)==(6 if pool=='cnn' else 10),'pool')
            def pick(b):return st.mean(F(row[2]) for row in c if row[b]==max(x[b] for x in c))
            vals.append(pick(1-a)-pick(a))
        panels.append(float(st.mean(vals)))
    avg=st.mean(panels);err=st.stdev(panels)*2.26215716285/math.sqrt(10)
    print(pool,'CIFAR',avg,avg-err,avg+err)
    require(round(avg,2)==(-.94 if pool=='cnn' else 9.61),'CIFAR')
def check_audit():
 z=records('quota/audit.csv')
 require(len(z)==6160,'quota records')
 for mode,b,expected in [('none','1',[58,107,107]),('exact','1',[140]*3),('exact','2',[39,75,113]),('none','2',[33,61,61])]:
    q=[r for r in z if r['mode']==mode and r['b']==b and r['budget']=='100']
    require(len(q)==140 and [sum(int(r[k]) for r in q) for k in ['fixed','one','near']]==expected,'quota')
 for key,expected in [('image',9.25),('placebo',74.03),('reversed',100)]:
    q=[r for r in records('risk/risk.csv') if r['mode']==key]
    require(len(q)==30 and round(sum(float(r['mean']) for r in q)/254.7,2)==expected,'risk')
 print('Audit totals match')
if __name__=='__main__':
 hashes();check_frozen();check_objects('study',2,672);check_objects('control',3,336);check_audit()
