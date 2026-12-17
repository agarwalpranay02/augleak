"""Regenerate architecture outcomes from recorded logits, without PyTorch."""
from pathlib import Path
import numpy as np,json,csv,hashlib
here=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,rows):
 with (here/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
R=4096
def scores(x,tests):
 w=x==x.max(axis=-1,keepdims=True)
 return (w*tests).sum(-1)/w.sum(-1)
full=[];models=[];mix=[];stability=[];seconds=0
for ds in ['brinjal','flowers']:
 manifest=here/'runs'/f'{ds}.json'
 g=json.loads(manifest.read_bytes());ids=sum((g[k] for k in ['common','A','B','T']),[])
 assert len(set(ids))==len(ids)==(850 if ds=='brinjal' else 3667)
 m=len(g['A']);t=len(g['T'])
 assert len(g['B'])==m and (m,t)==((127,128) if ds=='brinjal' else (500,1000))
 for arm in (0,1):
  preds={};labels=None
  for net in ['resnet','mobile','dino']:
   record=json.loads((here/'runs'/f'{ds}_{net}_{arm}.json').read_bytes())
   assert record['arm']==arm and record['model']==net and record['dataset']==ds
   assert record['meta']['images']==sha(manifest)
   assert record['meta']['script']==sha(here/'architecture.py') and record['meta']['plan']==sha(here/'PLAN.md')
   assert labels is None or labels==record['labels']
   labels=record['labels']; y=np.array(labels)
   assert np.array_equal(y[:m],y[m:2*m]) and len(y)==m*2+t
   assert np.isfinite(record['loss']).all() and len(record['loss'])==8
   seconds+=record['seconds']
   for ep in ['2','4','8']:
    z=np.asarray(record['logits'][ep])
    assert np.isfinite(z).all() and z.shape==(len(y),len(set(y)))
    h=z.argmax(1)==y
    ce=np.logaddexp.reduce(z,axis=1)-z[np.arange(len(y)),y]
    preds[net+ep]=h
    row=dict(dataset=ds,arm=arm,model=net,epoch=ep,train_ce=record['loss'][int(ep)-1])
    for desc,k in [('clean',1-arm),('exposed',arm),('test',2)]:
     sl=slice(m*k,m*(k+1) if k<2 else None)
     row[desc]=int(h[sl].sum());row[desc+'_ce']=float(ce[sl].mean())
    models.append(row)
  # Shared random positions for both directions and both pools. Pairing is within class.
  rng=np.random.default_rng(500287)
  order=rng.random((R,m)).argsort(1)
  # Paired stratified resampling conditional on the fitted models and recorded validation images.
  # Use one index schedule per class for both validation blocks, both pools and directions.
  yr=y[:m];resample=np.concatenate([rng.choice(np.flatnonzero(yr==c),(R,int((yr==c).sum()))) for c in np.unique(yr)],1)
  for pool in ['final','all']:
   names=[k for k in preds if k.endswith('8') or pool=='all']
   x=np.stack([preds[k] for k in names],1).astype(np.int16)
   a,b,test=np.split(x,[m,2*m]);cl,ex=(b,a) if arm==0 else (a,b)
   ct=100*test.mean(0);u=cl.sum(0);v=ex.sum(0)
   pick=lambda h:','.join(np.array(names)[h==h.max()])
   diff=scores(u,ct)-scores(v,ct)
   full.append(dict(dataset=ds,arm=arm,pool=pool,clean_winner=pick(u),exposed_winner=pick(v),clean=scores(u,ct),exposed=scores(v,ct),cost=diff,lift=100*(v-u).mean()/m))
   delta=(ex-cl)[order].cumsum(axis=1,dtype=np.int16)
   for q in [0,5,10,20,40,50,60,80,100]:
    k=(m*q+50)//100
    a1=u+delta[:,k-1] if k else np.tile(u,(R,1))
    assert k!=m or (a1==v).all()
    costs=scores(u,ct)-scores(a1,ct)
    mix.append(dict(dataset=ds,arm=arm,pool=pool,percent=q,k=k,n=m,cost=costs.mean(),loss_rate=(costs>1e-8).mean()))
   cc=cl[resample].sum(1);ee=ex[resample].sum(1)
   vals=scores(cc,ct)-scores(ee,ct)
   eq=lambda a,b:((a==a.max(1,keepdims=True))==(b==b.max())).all(1).mean()
   stability.append(dict(dataset=ds,pool=pool,arm=arm,clean_same_set=eq(cc,u),exposed_same_set=eq(ee,v),harm=(vals>1e-8).mean(),benefit=(vals< -1e-8).mean(),mean_cost=vals.mean()))
for name,rows in [('architecture_summary',full),('candidate_metrics',models),('architecture_mixtures',mix),('resampling',stability)]:write(name+'.csv',rows)
print('Elapsed fit timers',seconds)
for ds in ['brinjal','flowers']:
 for pool in ['final','all']:
  means=lambda rows,k:np.mean([r[k] for r in rows if r['dataset']==ds and r['pool']==pool])
  print(ds,pool,[round(means(full,k),5) for k in ['lift','clean','exposed','cost']], [round(means([r for r in mix if r['percent']==q],'cost'),4) for q in (0,5,10,20,40,50,60,80,100)])
