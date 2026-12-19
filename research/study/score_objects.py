"""Extract validation choices first. Test data are read for scoring only after the choices file is fixed."""
from pathlib import Path
import numpy as np, json, hashlib,csv
from objects import sha,make_split
here=Path(__file__).resolve().parent
r=here/'runs'
f=r/'manifest.json'
m=json.loads(f.read_bytes())
assert m['plan']==sha(here/'PLAN.md') and m['driver']==sha(here/'objects.py')
labels=np.array(m['y']);o=np.array(m['objects'])
assert m['splits']==make_split(labels,o)
assert sorted(sum([a['test'] for a in m['splits'][::2]],[]))==list(range(3280))
names=['scratch','tune','augment']
def save(file,rows):
 with (here/file).open('w',encoding='utf8',newline='') as fh:
    w=csv.DictWriter(fh,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def read(i,k):
 z=np.load(r/f'{i}_{names[k]}.npz')
 assert int(z['arm'])==i and str(z['recipe'])==names[k] and int(z['seed'])==73100+i//2
 assert str(z['token'])==sha(f) and float(z['change'])>0
 assert np.isfinite(z['loss']).all() and len(z['loss'])==16
 return z
def choose():
 rows=[];timers=[]
 for i,s in enumerate(m['splits']):
    for k in range(3):
        z=read(i,k)
        timers.append(dict(arm=i,model=names[k],first=z['loss'][0],last=z['loss'][-1],seconds=float(z['seconds']),peak=int(z['peak'])))
    z=np.array([read(i,k)['logits'][:,:1344].astype(float) for k in range(3)])
    for ep in (0,1):
        scores=[]
        for b,block in enumerate(('clean','exposed')):
            y=labels[s[block]];v=z[:,ep,b*672:(b+1)*672]
            assert np.all(np.bincount(y)==84)
            acc=(v.argmax(-1)==y).sum(1)
            ce=(np.logaddexp.reduce(v,axis=2)-v[:,np.arange(672),y]).mean(1)
            scores.append((acc,-ce))
        for recipe,ks in [('all',[0,1,2]),('pretrained',[1,2])]:
            for j,criterion in enumerate(['accuracy','ce']):
                def pick(block):
                    vals=scores[block][j]
                    return ''.join(str(k) for k in ks if vals[k]==max(vals[ks]))
                cl,ex=pick(0),pick(1)
                rows.append(dict(fold=i//2,arm=i,pool=recipe,epoch=(ep+1)*8,metric=criterion,clean=cl,exposed=ex,
                    lift=np.mean(scores[1][0][ks]-scores[0][0][ks])/6.72,disjoint=int(set(cl).isdisjoint(ex)),tied=int(max(len(cl),len(ex))>1),
                    clean_counts=' '.join(map(str,scores[0][0])),exposed_counts=' '.join(map(str,scores[1][0]))))
 assert len(rows)==80
 save('timing.csv',timers)
 save('choices.csv',rows)
 print('Choices sha256',sha(here/'choices.csv'))
 print('Elapsed',sum(x['seconds'] for x in timers),'peak',max(x['peak'] for x in timers)/2**20)
def score():
 rows=list(csv.DictReader((here/'choices.csv').open()))
 for t in rows:
    i=int(t['arm']);e=int(t['epoch'])//8-1
    y=labels[m['splits'][i]['test']]
    assert np.all(np.bincount(y)==82)
    cnt=np.array([(read(i,k)['logits'][e,1344:].argmax(-1)==y).sum() for k in range(3)])
    a,b=[100*cnt[list(map(int,t[key]))]/656 for key in ['clean','exposed']]
    t.update(test_counts=' '.join(map(str,cnt)),clean_test=a.mean(),exposed_test=b.mean(),cost=a.mean()-b.mean(),first=a[0]-b[0],last=a[-1]-b[-1],mincost=a.min()-b.max(),maxcost=a.max()-b.min())
 save('outcomes.csv',rows)
 for ep in ['8','16']:
    for pool in ['all','pretrained']:
        for metric in ['accuracy','ce']:
            u=[z for z in rows if (z['epoch'],z['pool'],z['metric'])==(ep,pool,metric)]
            print(ep,pool,metric,{k:round(np.mean([float(z[k]) for z in u]),4) for k in ['lift','clean_test','exposed_test','cost','disjoint','tied','first','last','mincost','maxcost']})
            if ep=='16' and pool=='all' and metric=='accuracy':
                print('fold',np.array([t['cost'] for t in u]).reshape(5,2).mean(1))
if __name__=='__main__':choose();score()
