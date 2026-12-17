"""Worst-case regret in correct counts, using only validation labels and membership."""
import csv,sys,json
from pathlib import Path
import numpy as np
from bounded import bounds,stop
base=Path(sys.argv[1]);dest=Path(sys.argv[2]);rows=[]
for ds in ['cifar','euro','fashion','digit','svhn','path','flowers']:
 for j in range(10):
  z=json.loads((base/'transfer/results'/f'{ds}_{j}.json').read_bytes())
  c,q=z['spec']['nc'],z['spec']['nq']
  ix=np.arange(c*q);ix=ix[ix%q<2*q//3]
  for a in [0,1]:
   p=z['pred'][a];names=sorted(k for k in p if 'knn' in k or 'ridge' in k)
   x=np.stack([np.array(p[k])[ix]==ix//q for k in names],1).astype(int)
   s=(ix%q//(q//3)!=a).astype(int)
   for budget in [0,1,2,5]:
    counts,l=bounds(x,s,budget)
    regret=(-l).max(1)
    best=regret.min()
    if budget<=2:
     # Check every model's worst-case shortfall by enumerating all allowed flips.
     losses=[counts[None,:]]
     diff=x*(1-2*s[:,None])
     if budget>=1:losses.append(counts+diff)
     if budget==2:
      i,k=np.triu_indices(len(x),1)
      losses.append(counts+diff[i]+diff[k])
     mat=np.vstack(losses)
     assert np.array_equal(regret,(mat.max(1,keepdims=True)-mat).max(0))
    rows.append(dict(dataset=ds,panel=j,arm=a,budget=budget,complete=int(stop(counts,l)),minimax=int(best),first=names[regret.argmin()]))
with (dest/'regret.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
for b in [0,1,2,5]:
 v=[r for r in rows if r['budget']==b]
 print(b,sum(r['complete'] for r in v),np.bincount([r['minimax'] for r in v]))
