"""Robust partial provenance audit, given the class predictions in the supplement."""
from pathlib import Path
import numpy as np,itertools,json,csv,sys
def bounds(x,status,b):
 # status = -1 unknown, 0 exposed, 1 clean. b may apply to checked rows only.
 c=x[status==1];e=x[status==0];u=x[status<0]
 a=c.sum(0)
 adverse=c.T@(1-c)+(1-e).T@e
 return a,a[:,None]-a[None,:]-(1-u).T@u-np.minimum(b,adverse)
def stop(a,l):
 w=a==a.max()
 return (l[w][:,w]>=0).all() and (l[w][:,~w]>0).all()
def verify():
 count=0
 for x0 in itertools.product([0,1],repeat=9):
  x=np.asarray(x0).reshape(3,3)
  for states in itertools.product([-1,0,1],repeat=3):
   s=np.asarray(states)
   for b in range(min(sum(s==1),3)):
    a,l=bounds(x,s,b)
    masks=np.array([k for k in itertools.product([0,1],repeat=3) if sum((s>=0)&(s!=k))<=b])
    scores=masks@x
    assert (l==(scores[:,:,None]-scores[:,None,:]).min(0)).all()
    assert stop(a,l)==bool(((scores==scores.max(1,keepdims=True))==(a==a.max())).all())
    count+=1
 print('Small complete enumerations',count)
def run(x,true,order,b,method):
 n,m=x.shape;s=np.full(n,-1);history=[]
 while True:
  a,l=bounds(x,s,b);available=(s[order]<0)
  if sum(s==1)>b and stop(a,l):
   assert np.array_equal(a==a.max(),(true@x)==(true@x).max())
   return len(history),True
  if not available.any():return n,False
  active=~(l>0).any(0)
  z=x[order][:,active]
  u=z.sum(1);v=z.shape[1]-u
  benefit=u*v
  if method=='margin':
   score=a[active]
   wt=1/(1+np.abs(score[:,None]-score[None,:]))
   benefit=((z@wt)*(1-z)).sum(1)
  k=order[np.where(available,benefit,-1).argmax()]
  history.append(k);s[k]=true[k]
def main(root,dest):
 verify()
 rows=[]
 for ds in ['fashion','digit','svhn','path','flowers','cifar','euro']:
  for j in range(10):
   z=json.loads((root/'transfer/results'/f'{ds}_{j}.json').read_bytes())
   c,q=z['spec']['nc'],z['spec']['nq']
   ix=np.arange(c*q);ix=ix[ix%q<2*q//3]
   for arm in range(2):
    p=z['pred'][arm]
    x=np.stack([np.array(p[k])[ix]==ix//q for k in sorted(p) if 'knn' in k or 'ridge' in k],1).astype(int)
    true=(ix%q//(q//3)!=arm).astype(int)
    order=np.random.default_rng(730019+2*j+arm).permutation(len(ix))
    for budget in [0,1,2,5]:
     for method in ['greedy','margin']:
      used,valid=run(x,true,order,budget,method)
      rows.append(dict(dataset=ds,panel=j,arm=arm,budget=budget,ordering=method,checks=used,total=len(ix),certified=int(valid)))
 with (dest/'bounded.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
 for budget in [0,1,2,5]:
  for method in ['greedy','margin']:
   v=[r for r in rows if r['budget']==budget and r['ordering']==method]
   assert sum(r['certified'] for r in v)=={0:140,1:58,2:33,5:9}[budget]
   print(budget,method,sum(r['certified'] for r in v),sum(r['checks'] for r in v),sum(r['checks'] for r in v if r['certified']),sum(r['total'] for r in v if r['certified']))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
