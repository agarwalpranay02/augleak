"""Minimum paired substitutions to change the clean winner set. No test scores used."""
from pathlib import Path
from itertools import product
import numpy as np, sys, json, csv
base=Path(sys.argv[1]); out=Path(sys.argv[2]); new=Path(sys.argv[3])
def radius(x,y):
 counts=x.sum(0)
 w=counts==max(counts)
 changes=y-x
 best=len(x)+1
 for m in np.flatnonzero(w):
  for j in range(len(counts)):
   if m==j:continue
   required=counts[m]-counts[j]+int(w[j])
   benefit=changes[:,j]-changes[:,m]
   z=np.sort(benefit[benefit>0])[::-1]
   if z.sum()>=required:
    k=1+np.searchsorted(z.cumsum(),required)
    best=min(best,k)
 return best
def test():
 g=np.random.default_rng(107)
 masks=np.array(list(product([0,1],repeat=8)))
 for i in range(1000):
  x,y=g.integers(2,size=(2,8,5))
  p=x.sum(0)+masks@(y-x)
  win=p==p.max(1,keepdims=True)
  size=masks[(win!=win[0]).any(1)].sum(1)
  assert radius(x,y)==min(size,default=9)
test()
rows=[]
def save(ds,pool,j,a,x,y):
 k=radius(x,y);n=len(x)
 rows.append(dict(dataset=ds,pool=pool,panel=j,arm=a,n=n,minimum=int(k) if k<=n else 'inf',stable_10pct=int(10*k>n),stable_all=int(k>n)))
for ds in ['cifar','euro','fashion','digit','svhn','path','flowers']:
 for j in range(10):
  z=json.loads((base/'transfer/results'/f'{ds}_{j}.json').read_bytes())
  c,n=z['spec']['nc'],z['spec']['nq']//3
  for a in range(2):
   pools={'R+M':{k:v for k,v in z['pred'][a].items() if 'ridge' in k or 'knn' in k}}
   if ds in ('cifar','euro'):
    t=json.loads((base/'results/crossover'/f'{ds}_{j}.json').read_bytes())['arms'][a]['predictions']
    for key,flag in [('CNN',False),('D+C',True)]:pools[key]={k:v for k,v in t.items() if ('_' in k)==flag}
   else:pools['Patch']=json.loads((base/'transfer/patch'/f'{ds}_{j}.json').read_bytes())['pred'][a]
   if ds in ('flowers','svhn'):
    folder='runs' if ds=='flowers' else 'street'
    pools['ViT-S']=json.loads((base/'large'/folder/f'{ds}_{j}_{a}.json').read_bytes())['pred']
   for pool,models in pools.items():
    h=np.stack([np.array(v).reshape(c,3,n)==np.arange(c)[:,None,None] for v in models.values()],-1).astype(int)
    blocks=[h[:,q].reshape(c*n,-1) for q in range(2)]
    save(ds,pool,j,a,blocks[1-a],blocks[a])
for ds in ('flowers','brinjal'):
 for a in [0,1]:
  hs=[]
  for net in ['dino','resnet','mobile']:
   r=json.loads((new/'runs'/f'{ds}_{net}_{a}.json').read_bytes())
   n=r['validation_size']
   hs.append((np.array(r['logits']['8']).argmax(1)==r['labels'])[:2*n])
  block=np.stack(hs,1).astype(int).reshape(2,n,3)
  save(ds,'epoch8',0,a,block[1-a],block[a])
with (out/'radii.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
for ds,key in sorted(set((r['dataset'],r['pool']) for r in rows)):
 v=[r for r in rows if (ds,key)==(r['dataset'],r['pool'])]
 print(ds,key,sum(r['stable_10pct'] for r in v),sum(r['stable_all'] for r in v),[r['minimum'] for r in v])
