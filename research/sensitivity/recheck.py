"""Post-hoc sensitivity audit. Python 3.10+ with NumPy. Pass extracted AugLeak_Supplement as argv[1]."""
import numpy as np
from pathlib import Path
import sys,json,csv,math
base=Path(sys.argv[1])
out=Path(sys.argv[2] if len(sys.argv)>2 else "analysis")
out.mkdir(exist_ok=True)
def read(name):return json.loads((base/name).read_bytes())
def write(name,rows):
 with (out/name).open('w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]); w.writeheader();w.writerows(rows)
datasets=['cifar','euro','fashion','digit','svhn','path','flowers']
sizes=dict(flowers=(5,5),path=(9,10))
reps=512
levels=[0,5,10,20,40,50,60,80,100]
def pools(d,j,a):
 f=read(f'transfer/results/{d}_{j}.json')['pred'][a]
 yield 'ResNet-Mobile', {k:v for k,v in f.items() if 'knn' in k or 'ridge' in k}
 if d in ('cifar','euro'):
  z=read(f'results/crossover/{d}_{j}.json')['arms'][a]
  assert z['exposed']==a
  f=z['predictions']
  yield 'DINO-CLIP',{k:v for k,v in f.items() if '_' in k}
  yield 'CNN',{k:v for k,v in f.items() if '_' not in k}
 else:
  yield 'ViT-Mixer',read(f'transfer/patch/{d}_{j}.json')['pred'][a]
 if d in ('flowers','svhn'):
  path='runs' if d=='flowers' else 'street'
  z=read(f'large/{path}/{d}_{j}_{a}.json')
  assert (z['panel'],z['arm'])==(j,a)
  yield 'DINO-finetuned',z['pred']
def balanced_order(r,c,n):
 # One example per class per round in shuffled order. Remainder classes sampled uniformly.
 idx=r.random((reps,c,n)).argsort(axis=2)+np.arange(c)[None,:,None]*n
 return np.take_along_axis(idx.transpose(0,2,1),r.random((reps,n,c)).argsort(axis=2),axis=2).reshape(reps,c*n)
def F1(y,z,c):
 m=np.bincount(c*y+z,minlength=c*c).reshape(c,c)
 return (200*np.diag(m)/(m.sum(axis=0)+m.sum(axis=1))).mean()
def best(vec):return vec==vec.max(axis=-1,keepdims=True)
def average(vec,win):return (win*vec).sum(axis=-1)/win.sum(axis=-1)
def ci(x):return 2.262157163*np.std(x,ddof=1)/np.sqrt(10)
def validate(d,pool,val):
 if pool in ['ResNet-Mobile','ViT-Mixer']:
  menu='main' if pool=='ResNet-Mobile' else 'patch'
  rows=list(csv.DictReader((base/'transfer/summary/summary.csv').open()))
  ref=float(next(r for r in rows if r['dataset']==d and r['menu']==menu)['cost'])
 elif pool=='DINO-finetuned':
  rows=list(csv.DictReader((base/'large/statistics/panels.csv').open()))
  ref=np.mean([float(r['cost']) for r in rows if r['dataset']==d and r['model']=='pretrained'])
 else:ref={'DINO-CLIP':{'cifar':9.61,'euro':.25},'CNN':{'cifar':-.94,'euro':-.74}}[pool][d]
 assert abs(val-ref)<.00501,(d,pool,val,ref)
groups={};details=[];robust=[]
for di,d in enumerate(datasets):
 c,n=sizes.get(d,(10,10));N=c*n
 for j in range(10):
  rng=np.random.default_rng(615032+100*di+j)
  order=balanced_order(rng,c,n)
  for a in [0,1]:
   for pool,p in pools(d,j,a):
    names=sorted(p)
    assert len(names)=={'DINO-CLIP':10,'ResNet-Mobile':10,'CNN':6,'ViT-Mixer':6,'DINO-finetuned':3}[pool]
    y=np.repeat(np.arange(c),n)
    z=np.array([p[k] for k in names]).reshape(len(names),c,3,n).transpose(2,1,3,0).reshape(3,N,len(names))
    h=(z==y[None,:,None]).astype(np.int16)
    clean,exposed,ts=h[1-a],h[a],h[2]
    tc=ts.mean(axis=0)*100; tf=np.array([F1(y,v,c) for v in z[2].T])
    cl=clean.sum(axis=0);ex=exposed.sum(axis=0)
    wc=best(cl);we=best(ex)
    val=average(tc,wc);diff=val-average(tc,we)
    def det(step):
     return tc[::step][wc[::step].argmax()]-tc[::step][we[::step].argmax()]
    metrics=np.array([diff,det(1),det(-1),average(tf,wc)-average(tf,we),tc.max()-val,tc.max()-average(tc,we),int(not np.any(wc&we)),int(wc.sum()>1 or we.sum()>1)])
    # Paired row swaps within class. Each retained validation set has exactly N records.
    delta=(exposed-clean)[order].cumsum(axis=1,dtype=np.int16)
    costs=[]
    for level in levels:
     k=(N*level+50)//100
     count=cl+delta[:,k-1] if k else cl[None,:]
     costs.append(float((val-average(tc,best(count))).mean()))
    assert abs(costs[-1]-diff)<1e-8
    groups.setdefault((d,pool),[]).append((costs,metrics))
    details.append(dict(dataset=d,pool=pool,panel=j,arm=a,clean_ties=wc.sum(),exposed_ties=we.sum(),cost=diff,first=det(1),last=det(-1),**{'q'+str(l):v for l,v in zip(levels,costs)}))
    if pool=='ResNet-Mobile':
     # Full inspection. For unique leader m, rival j can improve by at most one per bit flip.
     # A tie changes with one flip iff some row distinguishes tied leaders or an outsider is one step away.
     m=int(np.argmax(cl));outside=np.flatnonzero(~wc)
     flip=[]
     for b in outside:
      margin=int(cl[m]-cl[b])
      avail=int(((clean[:,m]>clean[:,b])).sum()+((exposed[:,m]<exposed[:,b])).sum())
      if avail>=margin:flip.append(margin)
     if wc.sum()>1 and np.any(np.ptp(h[:2,:,wc],axis=2)>0):flip.append(1)
     k=min(flip,default=999)
     robust.append(dict(dataset=d,panel=j,arm=a,leaders=int(wc.sum()),min_flips_to_change_winner_set=k if k<999 else 'inf',stable_1=int(k>1),stable_2=int(k>2),stable_5=int(k>5)))
summary=[];curve=[]
for (d,pool),g in groups.items():
 v=np.array([x[0] for x in g]).reshape(10,2,-1).mean(axis=1)
 m=np.array([x[1] for x in g]).reshape(10,2,-1)
 s=m.mean(axis=1)[:,0];u=m.mean(axis=(0,1))
 validate(d,pool,u[0])
 summary.append(dict(dataset=d,pool=pool,cost=u[0],ci_low=u[0]-ci(s),ci_high=u[0]+ci(s),positive_panels=int((s>1e-8).sum()),negative_panels=int((s< -1e-8).sum()),absolute_panel_mean=abs(s).mean(),best_panel=s.min(),worst_panel=s.max(),first=u[1],last=u[2],test_macroF1_cost=u[3],shortfall_clean=u[4],shortfall_exposed=u[5],disjoint_arms=int(m[:,:,6].sum()),tied_arms=int(m[:,:,7].sum())))
 c,n=sizes.get(d,(10,10));N=c*n
 for i,q in enumerate(levels):
  x=v[:,i];k=(N*q+50)//100
  curve.append(dict(dataset=d,pool=pool,target_percent=q,exposed=k,N=N,actual_percent=k*100/N,cost=x.mean(),ci_low=x.mean()-ci(x),ci_high=x.mean()+ci(x)))
 print(d,pool,' '.join(f'{x:.2f}' for x in v.mean(axis=0)), 'first last F1',' '.join(f'{x:.2f}' for x in u[1:4]))
assert len(robust)==140 and len(groups)==18
assert sum(r['stable_1'] for r in robust)==58
for k in [1,2,5]:print('stable within',k,'errors',sum(r['stable_'+str(k)] for r in robust))
for f,r in [('endpoints.csv',summary),('mixtures.csv',curve),('individual.csv',details),('robustness.csv',robust)]:write(f,r)
for path in ['transfer/patch','large/runs','large/street']:
 print(path,sum(json.loads(f.read_bytes())['seconds'] for f in (base/path).glob('*.json')))
