"""One membership answer per track. Exact bounds for counts, and prefix audits."""
from score import *
def all_bounds(x,truth,perm):
 # Compute bounds at all prefixes in parallel. Each track contributes one count per model.
 x=x[perm].astype(np.int32);t=truth[perm].astype(np.int32)
 d=x[:,:,None]-x[:,None,:]
 unknown=np.minimum(d,0)
 lead=np.cumsum(t[:,None,None]*d-unknown,axis=0)+unknown.sum(0)
 loss=np.maximum(0,(2*t[:,None,None]-1)*d)
 one=lead-np.maximum.accumulate(loss,axis=0)
 a=np.cumsum(x*t[:,None],axis=0)
 return a,np.cumsum(t),[lead,one]
def decide(a,cnt,bounds,b):
 w=a==a.max(1,keepdims=True)
 safe=(bounds>=0).all(2)
 cert=(cnt>b)&(safe==w).all(1)&((~w[:,:,None])|w[:,None,:]|(bounds>0)).all((1,2))
 # If all rows with positive status are clean in the simulated truth, all certificates agree.
 target=w[-1]
 assert (w[cert]==target).all()
 first=int(np.argmax(cert))+1 if cert.any() else len(w)
 return first,int(cert[-1]),int(safe[-1].any())
def verify():
 rng=np.random.default_rng(731)
 cases=0
 for _ in range(250):
  x=rng.integers(0,7,(7,4));t=rng.integers(0,2,7);p=rng.permutation(7)
  a,c,ls=all_bounds(x,t,p)
  masks=np.array(list(itertools.product([0,1],repeat=7)))
  for i in range(1,8):
   for b in range(2):
    if c[i-1]<=b:continue
    ok=np.sum(masks[:,p[:i]]!=t[p[:i]],axis=1)<=b
    scores=masks[ok]@x
    assert np.array_equal((scores[:,:,None]-scores[:,None,:]).min(0),ls[b][i-1])
    w=scores==scores.max(1,keepdims=True)
    assert (w==w[0]).all()==bool(decide(a[:i],c[:i],ls[b][:i],b)[1])
    cases+=1
 print('enumerated partial cases',cases)
def audits():
 verify();records=[]
 for pool,rep,arm,names,p,y in sets(False):
  if pool!='all6':continue
  x=(p[:,:5094]==y[:5094]).reshape(10,849,6).sum(2).T
  truth=(np.arange(849)//283!=arm).astype(int)
  gain=np.abs(x[:,:,None]-x[:,None,:]).sum((1,2))
  rng=np.random.default_rng(60211+rep*3+arm)
  rank=rng.permutation(len(x))
  hit=truth@x
  alt=hit+(1-2*truth[:,None])*x
  wins=hit==hit.max()
  changes=alt==alt.max(1,keepdims=True)
  for k in range(33):
   order=rank[np.argsort(-gain[rank],kind='stable')] if k==0 else rng.permutation(len(x))
   a,c,l=all_bounds(x,truth,order)
   for b in range(2):
    n,cert,single=decide(a,c,l[b],b)
    if b:
     assert cert==int((changes==wins).all())
     assert single==int((changes.all(0)&wins).any())
    else:assert single==cert==1
    records.append(dict(seed=941001+rep,arm=arm,order=k,b=b,checks=n,exact=cert,one=single))
 assert len(records)==1980
 write(here/'audits.csv',records)
 for b in [0,1]:
  z=[r for r in records if r['b']==b];d=[r for r in z if r['order']==0]
  print('b',b,'certified',sum(r['exact'] for r in d),'one',sum(r['one'] for r in d),'priority / random',*[100*np.mean([r['checks'] for r in z if (r['order']==0)==p])/849 for p in [True,False]])
if __name__=='__main__':audits()
