"""Exact nonempty group completion for a binary status budget. No quotas."""
from itertools import product
import numpy as np
def margins(x,s,b):
    # s=-1 unchecked, 0 reported excluded, 1 reported eligible.
    x=np.asarray(x,dtype=np.int64);s=np.asarray(s)
    assert b>=0 and len(x)==len(s) and np.isin(s,[-1,0,1]).all()
    d=x[:,:,None]-x[:,None,:];u=d[s==-1];p=d[s==1];z=d[s==0]
    r=len(p)
    adverse=np.maximum(np.concatenate((p,-z)),0)
    lo=p.sum(0)+np.minimum(u,0).sum(0)
    if b:lo-=np.sort(adverse,axis=0)[::-1][:b].sum(0)
    if r>b:return lo
    legal=[]
    if len(u):legal.append(u.min(0))
    if r:legal.append(p.min(0))
    if len(z) and r<b:legal.append(z.min(0))
    if len(z) and r==b and r:legal.append(z.min(0)+p.min(0))
    if not legal:return None
    return np.where(lo==0,np.minimum.reduce(legal),lo)
def check(x,s,b):
    m=margins(x,s,b)
    mask=np.array(list(product((0,1),repeat=len(x))))[1:]
    ok=mask[(((s>=0)&(mask!=s)).sum(1)<=b)]
    if not len(ok):
        assert m is None
        return 1
    scores=ok@x
    assert np.array_equal(m,(scores[:,:,None]-scores[:,None,:]).min(0))
    wins=scores==scores.max(1,keepdims=True)
    core=(m>=0).all(1)
    assert np.array_equal(wins.all(0),core)
    assert ((core.any() and (m[core][:,~core]>0).all())==np.all(wins==wins[:1]))
    return 0
if __name__=='__main__':
    n=bad=0
    for bits in product((0,1),repeat=9):
        x=np.array(bits).reshape(3,3)
        for s in product((-1,0,1),repeat=3):
            for b in range(4):
                bad+=check(x,np.array(s),b);n+=1
    print(n,bad)
    rng=np.random.default_rng(939817)
    for _ in range(2000):
        size=int(rng.integers(1,9));k=int(rng.integers(2,8))
        sizes=rng.integers(1,12,(size,1))
        check(rng.integers(0,sizes+1,(size,k)),rng.integers(-1,2,size),int(rng.integers(size+1)))
    print('2000 grouped cases passed')
