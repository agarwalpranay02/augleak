"""Exploratory track substitutions at fixed fits. Run after the primary analysis."""
from score import *
levels=[0,5,10,20,40,50,60,70,80,90,100]
def analyze():
 rows=[]
 for pool,rep,arm,names,p,y in sets(False):
  if pool!='all6':continue
  q=(p[:,:5094]==y[:5094]).reshape(10,3,283,6).sum(-1).transpose(1,2,0).astype(np.int16)
  test=100*(p[:,5094:]==y[5094:]).mean(1)
  for other in range(3):
   if other==arm:continue
   pairs=q[arm]-q[other]
   clean=q[other].sum(0);t0=test[clean==clean.max()].mean()
   ref=np.flatnonzero(clean==clean.max())
   assert len(ref)==1 and names[ref[0]]=='M-L0.1'
   gen=np.random.default_rng(170033+rep*9+arm*3+other)
   order=np.stack([gen.permutation(283) for _ in range(1024)])
   diffs=pairs[order].cumsum(1,dtype=np.int16)
   assert (diffs[:,-1]+clean==q[arm].sum(0)).all()
   for level in levels:
    k=(283*level+50)//100
    a=clean+(diffs[:,k-1] if k else np.zeros((1024,10),int))
    w=a==a.max(1,keepdims=True)
    w=w/w.sum(1,keepdims=True)
    avg=t0-(w*test).sum(1)
    rows.append(dict(seed=941001+rep,arm=arm,other=other,percent=level,k=k,cost=avg.mean(),switch=1-w[:,ref[0]].mean(),mcse=avg.std(ddof=1)/32))
 assert len(rows)==660
 write(here/'dose.csv',rows)
 body=[]
 for lvl in levels:
  r=[z for z in rows if z['percent']==lvl]
  costs=[np.mean([z['cost'] for z in r if z['seed']==j]) for j in range(941001,941011)]
  print(lvl,r[0]['k'],np.mean(costs),np.mean([z['switch'] for z in r]),np.std(costs,ddof=1)*2.262157163/np.sqrt(10))
if __name__=='__main__':analyze()
