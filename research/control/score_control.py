"""Freeze both choices for every fit before evaluating any test score."""
import numpy as np, csv, json
from control import sha,make_split,root
r=root/'runs'
manifest=r/'manifest.json'
m=json.loads(manifest.read_bytes())
assert sha(root/'control.py')==m['driver'] and sha(root/'PLAN.md')==m['plan']
y=np.array(m['y']); obj=np.array(m['objects'])
assert make_split(y,obj)==m['splits']
assert sorted(sum([s['test'] for s in m['splits'][::3]],[]))==list(range(len(y)))
def save(name,rows):
 with (root/(name+'.csv')).open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def data(i):
 out=[]
 for name in ['scratch','tune','augment']:
    z=np.load(r/f'{i}_{name}.npz')
    assert int(z['seed'])==81200+i//3 and int(z['arm'])==i and str(z['recipe'])==name
    assert str(z['token'])==sha(manifest) and float(z['change'])>0
    assert len(z['loss'])==16 and np.isfinite(z['loss']).all()
    out.append(z)
 return out
def choose():
 rows=[];timing=[]
 for i,s in enumerate(m['splits']):
    zs=data(i)
    for z in zs:timing.append(dict(arm=i,recipe=str(z['recipe']),seconds=float(z['seconds']),peak=int(z['peak']),change=float(z['change'])))
    for e in [0,1]:
        for h,key in enumerate('AB'):
            v=np.stack([z['logits'][e,h*336:(h+1)*336] for z in zs]).astype(float)
            t=y[s[key]]
            assert np.isfinite(v).all() and np.all(np.bincount(t)==42)
            acc=(v.argmax(-1)==t).sum(1)
            ce=(np.logaddexp.reduce(v,axis=2)-v[:,np.arange(336),t]).mean(1)
            for metric,a in [('accuracy',acc),('ce',-ce)]:
                for pool,start in [('all',0),('tuned',1)]:
                    w=np.flatnonzero(a[start:]==a[start:].max())+start
                    rows.append(dict(fold=i//3,arm='0AB'[i%3],block=key,epoch=(e+1)*8,pool=pool,metric=metric,winners=''.join(map(str,w)),scores=' '.join(map(str,a))))
 assert len(rows)==240
 save('timing',timing);save('choices',rows)
 print('Choice hash',sha(root/'choices.csv'),'total seconds',sum(t['seconds'] for t in timing),'peak',max(t['peak'] for t in timing))
def score():
 rows=list(csv.DictReader((root/'choices.csv').open()))
 tests={}
 for i,s in enumerate(m['splits']):
    t=y[s['test']]
    assert np.all(np.bincount(t)==82)
    tests[i]=np.stack([(z['logits'][:,672:].argmax(-1)==t).sum(1) for z in data(i)],1)
 for row in rows:
    v=tests[int(row['fold'])*3+'0AB'.index(row['arm'])][int(row['epoch'])//8-1]
    row.update(test_counts=' '.join(map(str,v)),accuracy=100*v[list(map(int,row['winners']))].mean()/656)
 save('outcomes',rows)
 report=[]
 for epoch in ('8','16'):
    for metric in ('accuracy','ce'):
        for pool in ('all','tuned'):
            for k in range(5):
                q={x['arm']+x['block']:x for x in rows if (x['epoch'],x['metric'],x['pool'],x['fold'])==(epoch,metric,pool,str(k))}
                assert len(q)==6
                a={x:z['accuracy'] for x,z in q.items()}
                def dis(x):return int(set(q[x+'A']['winners']).isdisjoint(q[x+'B']['winners']))
                cl=(a['AB']+a['BA'])/2;ex=(a['AA']+a['BB'])/2
                gap=a['0A']-a['0B']
                report.append(dict(epoch=epoch,metric=metric,pool=pool,fold=k,clean=cl,exposed=ex,cost=cl-ex,gap=gap,absolute=abs(gap),joint=(a['0A']+a['0B'])/2-ex,switches=dis('A')+dis('B'),control=dis('0'),ties=sum(len(x['winners'])>1 for x in q.values())))
            print(epoch,metric,pool,[round(np.mean([t[x] for t in report[-5:]]),4) for x in list(report[0])[4:]])
 save('folds',report)
if __name__=='__main__':choose();score()
