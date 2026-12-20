"""A fixed, imperfect lookup table. Audit risk is per decision, not per dataset."""
import numpy as np,json,itertools,hashlib
from pathlib import Path
from fractions import Fraction as Q
from functools import lru_cache
from math import comb
root=Path(__file__).resolve().parent
@lru_cache(None)
def pass_now(n,k,a,b):
    if a>=k:return False
    if b>n-k:return True
    H={0,k//4,k//2,3*k//4,9*k//10}
    p=lambda h:Q(comb(n-a-b,h-a),comb(n,h)) if a<=h else Q(0)
    return sum(map(p,H))>20*len(H)*p(k)
def budget(w,B):return sum(sorted(map(int,w),reverse=True)[:B])
def trial(x,r,v,B,keys):
    m=int((r@x).argmax())
    seen=set()
    for j in range(x.shape[1]):
        d=x[:,m]-x[:,j]
        w=np.maximum((2*r-1)*d,0)
        k=int(r@d)+1-budget(w,B)
        g,t=np.where(np.arange(keys.shape[1])[None,:]<w[:,None])
        if k>len(g):continue
        if k<=0:return False,len(seen)
        a=0
        for p,i in enumerate(g[keys[g,t].argsort()],1):
            seen.add(i)
            a+=int(r[i]!=v[i])
            if a>=k:return False,len(seen)
            if pass_now(len(g),k,a,p-a):break
        else:raise AssertionError
    return True,len(seen)
def check():
    # All signed margins of up to three groups of size two, all reports,
    # nonempty truths, proxy tables, and minimal Hamming budgets.
    ncase=0;bad=0
    for n in range(1,4):
        t=np.array(list(itertools.product([0,1],repeat=n)))
        for dd in itertools.product(range(-2,3),repeat=n):
            d=np.array(dd)
            for r in t:
                if r@d<0:continue
                w=np.maximum((2*r-1)*d,0)
                for u in t[1:]:
                    for v in t:
                        B=np.count_nonzero(u!=v)
                        k=r@d+1-budget(w,B)
                        ncase+=1
                        if u@d<0:
                            assert (r!=v)@w>=k
                            bad+=1
    # Independent recursion over remaining successes, including impossible prefixes.
    worst=Q(0);pairs=0
    for n in range(1,15):
        for k in range(1,n+1):
            for h in range(k,n+1):
                @lru_cache(None)
                def recur(a,b):
                    if a>=k:return Q(0)
                    if pass_now(n,k,a,b):return Q(1)
                    den=n-a-b
                    return (Q(h-a,den)*recur(a+1,b) if a<h else 0)+(Q(n-h-b,den)*recur(a,b+1) if b<n-h else 0)
                worst=max(worst,recur(0,0));pairs+=1
    assert worst<=Q(1,20)
    return ncase,bad,pairs,str(worst)
def run():
    base=next(d/'wildlife' for d in root.parents if (d/'wildlife/proxy.npy').exists())
    meta=json.loads((base/'manifest.json').read_bytes())
    proxy=np.load(base/'proxy.npy')
    rng=np.random.default_rng(87011)
    res=[]
    for i in range(90):
        if i%3==0:continue
        j=(i//9)*3+i%3;s=meta['split'][j];q=s['A']+s['B']
        y=np.array([meta['records'][z]['label'] for z in q])
        x=np.array([np.load(base/'fits'/f'fit{3*i+m:03}.npz')['logits'][-1,:320].argmax(1)==y for m in range(3)]).T.astype(int)
        u=np.array([int(z not in s['train']) for z in q])
        r=np.ones(len(q),int)
        for c in range(10):
            ids=np.flatnonzero(y==c)
            r[ids[np.argsort(-proxy[j,ids],kind='stable')[:16]]]=0
        order=rng.permutation(len(u))
        keys=rng.random((64,len(q),1))
        for B in (0,1,2,4):
            v=u.copy();v[order[:B]]=1-v[order[:B]]
            good=(u@x)[(r@x).argmax()]==(u@x).max()
            D=int(np.any(x!=x[:,:1],axis=1).sum())
            for key in keys:
                ok,used=trial(x,r,v,B,key)
                res.append([B,ok,used,used if ok else D,ok and not good])
    a=np.array(res)
    for b in (0,1,2,4):
        z=a[a[:,0]==b]; print('B, passes, orders, %checked, %with D fallback, false accepts',b,z[:,1].sum(),len(z),z[:,2].mean()/3.2,z[:,3].mean()/3.2,z[:,4].sum())
if __name__=='__main__':
    print(check())
    run()
