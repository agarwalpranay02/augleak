"""Evaluate every retained architecture fit. Run from a copy of the research directory."""
from pathlib import Path
import hashlib,json,csv,math,sys
import numpy as np
here=Path(__file__).resolve().parent
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def dump(name,rows):
 with (here/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
  w.writeheader();w.writerows(rows)
def fmt(t):
 return ', '.join(f'{v:.2f}' for v in t)
def analyse():
 records=[];curves=[];models=[]
 for run in range(3):
  folder=here/f'runs{run}' if run else here.parent/'finalstudy'/'runs'
  params=folder.parent
  for ds in ['brinjal','flowers']:
   manifest=folder/(ds+'.json')
   info=json.loads(manifest.read_bytes());n=len(info['A'])
   idx=sum((info[k] for k in ['A','B','T','common']),[])
   assert len(set(idx))==len(idx)==(850 if ds=='brinjal' else 3667)
   assert n==len(info['B'])==(127 if ds=='brinjal' else 500)
   assert len(info['T'])==(128 if ds=='brinjal' else 1000)
   if ds=='brinjal':
    old=json.loads((here.parent/'finalstudy/runs/brinjal.json').read_bytes())
    assert info['B']==old['B'] and info['T']==old['T']
   for arm in [0,1]:
    scores={};labels=None
    for model in ['dino','resnet','mobile']:
     obj=json.loads((folder/f'{ds}_{model}_{arm}.json').read_bytes())
     meta=obj['meta']
     assert meta['images']==sha(manifest) and meta.get('repeat',0)==run
     assert meta['plan']==sha(params/'PLAN.md') and meta['script']==sha(params/('retrain.py' if run else 'architecture.py'))
     assert (obj['arm'],obj['dataset'],obj['model'])==(arm,ds,model)
     assert labels is None or labels==obj['labels']
     labels=obj['labels']
     y=np.array(labels);assert labels[:n]==labels[n:2*n] and len(y)==2*n+len(info['T'])
     assert np.isfinite(obj['loss']).all() and len(obj['loss'])==8
     for epoch,loss in enumerate(obj['loss'],1):
      curves.append(dict(run=run,dataset=ds,arm=arm,model=model,epoch=epoch,training_ce=loss))
     for ep in ['2','4','8']:
      L=np.array(obj['logits'][ep])
      assert np.isfinite(L).all() and L.shape==(len(y),len(set(y)))
      pred=L.argmax(1);ce=np.logaddexp.reduce(L,1)-L[np.arange(len(y)),y]
      s=[]
      for block in (1-arm,arm,2):
       sl=slice(block*n,(block+1)*n if block<2 else None)
       acc=100*(pred[sl]==y[sl]).mean()
       f1=np.mean([200*((pred[sl]==c)&(y[sl]==c)).sum()/((pred[sl]==c).sum()+(y[sl]==c).sum()) for c in set(y)])
       s.append([acc,ce[sl].mean(),f1])
       models.append(dict(run=run,dataset=ds,arm=arm,model=model,epoch=ep,subset=('clean','exposed','test')[len(s)-1],accuracy=acc,cross_entropy=s[-1][1],macro_f1=f1))
      scores[model+ep]=np.array(s)
    for pool in [3,9]:
     names=[k for k in scores if pool==9 or k.endswith('8')]
     z=np.stack([scores[k] for k in names])
     # Accuracy is primary. Cross-entropy and macro-F1 comparisons are exploratory.
     for metric,col,sign in [('accuracy',0,1),('cross_entropy',1,-1),('macro_f1',2,1)]:
      u=z[:,:,col]*sign; wins=u==u.max(0)
      def pick(i):return '+'.join(k for k,v in zip(names,wins[:,i]) if v)
      clean,exp=[z[wins[:,i],2,:].mean(0) for i in (0,1)]
      records.append(dict(dataset=ds,run=run,arm='AB'[arm],pool=pool,criterion=metric,clean_pick=pick(0),exposed_pick=pick(1),clean_test=clean[0],exposed_test=exp[0],cost=clean[0]-exp[0],macro_f1_cost=clean[2]-exp[2],test_ce_increase=exp[1]-clean[1]))
 assert len(records)==72 and len(models)==324
 for ds in ['flowers','brinjal']:
  for pool in [3,9]:
   for metric in ['accuracy','cross_entropy','macro_f1']:
    group=[r for r in records if (r['dataset'],r['pool'],r['criterion'])==(ds,pool,metric)]
    costs=np.array([r['cost'] for r in group])
    print(ds,pool,metric,fmt(costs),'mean',fmt([costs.mean(),np.mean([r['macro_f1_cost'] for r in group]),np.mean([r['test_ce_increase'] for r in group])]))
 dump('outcomes.csv',records);dump('curves.csv',curves);dump('metrics.csv',models)
if __name__=='__main__':analyse()
