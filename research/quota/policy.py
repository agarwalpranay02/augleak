"""Gold queries for ETH-80. Exact one-step minimax reduction using local enumeration."""
from itertools import combinations
from pathlib import Path
import numpy as np,csv,json,hashlib
from solver import assess
here=Path(__file__).resolve().parent
run=here.parent/'study/runs'
manifest=run/'manifest.json'
meta=json.loads(manifest.read_bytes())
token=hashlib.sha256(manifest.read_bytes()).hexdigest()
def instances():
 for i,r in enumerate(meta['splits']):
    ix=r['clean']+r['exposed']
    y=np.array(meta['y'])[ix]
    obj=np.array(meta['objects'])[ix]
    cols=[]
    for name in ['scratch','tune','augment']:
        z=np.load(run/f'{i}_{name}.npz')
        assert str(z['token'])==token
        cols.append((z['logits'][1,:len(ix)].argmax(1)==y).astype(int))
    raw=np.stack(cols,1);v=np.unique(obj)
    x=np.array([raw[obj==k].sum(0) for k in v])
    labels=np.array([y[obj==k][0] for k in v])
    assert np.array_equal(labels,np.repeat(np.arange(8),8))
    truth=np.isin(v,obj[:672]).astype(int)
    assert np.all(truth.reshape(8,8).sum(1)==4)
    yield x,truth
def run_one(x,truth,cost,tie,policy,verify=False):
 # For each class and each 4-of-8 subset, store the 3x3 pairwise margins.
 masks=np.array([[int(j in h) for j in range(8)] for h in combinations(range(8),4)])
 sums=masks@x.reshape(8,8,3)
 vals=sums[:,:,:,None]-sums[:,:,None,:]
 possible=np.ones((8,len(masks)),bool)
 disagreement=np.abs(x[:,:,None]-x[:,None,:]).sum((1,2))
 asked=np.zeros(64,bool);trace=[];path=[]
 while True:
    loc=np.where(possible[:,:,None,None],vals,10000).min(1);lead=loc.sum(0)
    regret=(-lead).max(1)
    r=regret.min()
    if verify:
        ref=assess(x,np.full(64,21),np.where(asked,truth+2,-1),np.arange(64)//8,[(4,4)]*8,0)
        assert np.array_equal(ref['margin'],lead)
    m=regret.argmin()
    track=truth@x
    assert 0<=track.max()-track[m]<=r
    trace.append((int(r),int(cost[asked].sum()),int(track.max()-track[m]),len(path)))
    if r==0:break
    # Work only with classes whose compatible subsets may differ.
    options=np.where(possible[:,:,None],masks[None,:,:],-1)
    eligible=((options==0).any(1)&(options==1).any(1)).ravel()
    assert eligible.any() and not (eligible&asked).any()
    gain=np.zeros(64,int)
    if policy=='lookahead':
        worst=np.zeros(64,int)
        for value in (0,1):
            updated=np.where((options==value)[:,:,:,None,None],vals[:,:,None,:,:],10000).min(1)
            l=lead+updated-loc[:,None,:,:]
            worst=np.maximum(worst,(-l).max(3).min(2).ravel())
        gain[eligible]=r-worst[eligible]
        assert gain.min()>=0
    fallback=np.zeros(64) if policy=='random' else disagreement/(cost if policy in ['price','lookahead'] else 1)
    a=np.lexsort((tie,-fallback,-gain/cost,~eligible))[0]
    assert eligible[a]
    asked[a]=True
    possible[a//8]&=(masks[:,a%8]==truth[a])
    path.append(a)
 return trace,path
def main():
 out=[]
 for i,(x,y) in enumerate(instances()):
    for j in range(32):
        rng=np.random.default_rng(193943+32*i+j)
        cost=rng.choice([1,2,4],64);tie=rng.random(64)
        for policy in ('random','pairs','price','lookahead'):
            z,path=run_one(x,y,cost,tie,policy,j==0)
            for tau in [0,1,2]:
                r,c,l,n=next(t for t in z if t[0]*100<=tau*672)
                out.append(dict(arm=i,draw=j,policy=policy,tolerance=tau,checks=n,spent=c,total=cost.sum(),fraction=100*c/cost.sum(),worst=r,loss=l,order=' '.join(map(str,path[:n]))))
    print(i,flush=True)
 with (here/'policy.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
 for tau in (0,1,2):
    for p in ('random','pairs','price','lookahead'):
        u=[t for t in out if t['policy']==p and t['tolerance']==tau]
        print(tau,p,*(round(float(np.mean([t[k] for t in u])),3) for k in ['checks','fraction','loss']),max(t['loss'] for t in u))
if __name__=='__main__':main()
