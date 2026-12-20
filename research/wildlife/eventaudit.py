"""Exploratory transfer of verification policies. Validation inputs only for verification."""
from pathlib import Path
import sys,numpy as np,csv,json
from collections import Counter
from math import comb
from functools import lru_cache
root=Path(__file__).resolve().parent
base=root.parent if (root.parent/'risk/risk.py').exists() else root.parent/'next'
sys.path.insert(0,str(base/'risk'))
from risk import audit
meta=json.loads((root/'manifest.json').read_bytes())
rec=meta['records']
def location(i):return rec[i]['camera'][0]
def label(i):return rec[i]['label']
def thumbnails():
    x=np.load(root/'pixels.npy')
    p=x.reshape(900,2,14,8,14,8,3).mean((3,5)).reshape(900,2,-1)
    p-=p.mean(-1,keepdims=True)
    p/=np.linalg.norm(p,axis=-1,keepdims=True)
    scores=[]
    for s in meta['split']:
        t=s['train'];q=s['A']+s['B']
        c=p[q,1]@p[t,0].T
        c[np.not_equal.outer(list(map(label,q)),list(map(label,t)))]=-np.inf
        scores.append(c.max(1))
    np.save(root/'proxy.npy',np.array(scores))
@lru_cache(None)
def threshold(n,k,a,b):
    if a>=k:return False
    if b>n-k:return True
    H=set([0,k//4,k//2,3*k//4,9*k//10])
    from fractions import Fraction as F
    return sum(F(comb(n-a-b,h-a),comb(n,h)) for h in H if a<=h)>20*len(H)*F(comb(n-a-b,k-a),comb(n,k))
def independent(x,r,u,state):
    """Reimplement unit audit with exact rational thresholds and one unit per event."""
    rng=np.random.default_rng()
    rng.bit_generator.state=state
    keys=rng.random((64,len(x)))
    m=int(np.argmax(r@x))
    used=np.zeros_like(keys,bool);fail=np.zeros(64,bool)
    for j in range(3):
        d=x[:,m]-x[:,j]
        idx=np.flatnonzero(np.where(r,d,-d)>0)
        k=int(r@d)+1
        if k>len(idx):continue
        for a,order in enumerate(keys[:,idx].argsort(1)):
            errs=0
            for pos,i in enumerate(idx[order],1):
                used[a,i]=True
                errs+=int(r[i]!=u[i])
                if threshold(len(idx),k,errs,pos-errs):break
                if errs>=k:
                    fail[a]=True;break
            else:raise AssertionError()
    used[fail]=True
    return used.sum(1),fail
def reselect(x,r,u):
    # Verify a prefix in decreasing number of separated pairs. Break ties by
    # proposed overstatement, then original input index. Any sure winner suffices.
    lead=r@x;m=lead.argmax()
    h=x.sum(1)
    warning=np.maximum((x[:,[m]]-x)*(2*r[:,None]-1),0).sum(1)
    ids=np.lexsort((np.arange(len(x)),-warning,-h*(3-h)))
    d=x[:,:,None]-x[:,None,:]
    lower=np.minimum(d,0)
    inc=d*u[:,None,None]-lower
    scores=lower.sum(0)+np.concatenate([np.zeros_like(d[:1]),inc[ids].cumsum(0)])
    valid=(scores>=0).all(2)
    n=np.flatnonzero(valid.any(1))[0]
    assert (u@x)[valid[n]].min()==(u@x).max()
    return n,int(np.count_nonzero((h>0)&(h<3)))
def main():
    if '--pixels' in sys.argv:thumbnails()
    proxy=np.load(root/'proxy.npy')
    rng=np.random.default_rng(812501);out=[];sub=[]
    sites=Counter(location(i) for i in range(0,800,20))
    print('locations (number of classes: number of sites)',Counter(sites.values()))
    for i in range(90):
        if i%3==0:continue
        j=(i//9)*3+i%3;s=meta['split'][j]
        q=s['A']+s['B'];t=s['test']
        y=np.array(list(map(label,q+t)))
        pred=np.array([np.load(root/'fits'/f'fit{3*i+m:03}.npz')['logits'][-1,:400].argmax(1) for m in range(3)]).T
        hits=(pred==y[:,None]).astype(int)
        x=hits[:320]
        u=np.array([int(v not in s['train']) for v in q])
        assert u.sum()==160
        for mode in ['image','random','reverse']:
            if mode=='reverse':r=1-u
            else:
                z=proxy[j] if mode=='image' else rng.random(320)
                r=np.ones(320,int)
                for c in range(10):
                    k=rng.permutation(np.flatnonzero(y[:320]==c))
                    r[k[(-z[k]).argsort()[:16]]]=0
            state=rng.bit_generator.state
            m,n,fail,ok=audit(x,r,u,rng)
            a,b=independent(x,r,u,state)
            assert np.array_equal(n,a) and np.array_equal(fail,b)
            anywin,allsep=reselect(x,r,u)
            assert anywin<=allsep
            out.append(dict(pool=i,mode=mode,errors=int((r!=u).sum()),valid=int(ok),mean=n.mean(),fallback=int(fail.sum()),wrong=int((~fail).sum()) if not ok else 0,exact=anywin,allsep=allsep))
        for kind in ['single','multi']:
            keep=np.array([(sites[location(v)]>1)==(kind=='multi') for v in q+t])
            z=hits[320:][keep[320:]].mean(0)*100
            for restricted in [False,True]:
                a=x*keep[:320,None] if restricted else x
                val=[u@a,(1-u)@a]
                c,e=[z[p==max(p)].mean() for p in val]
                sub.append(dict(pool=i,kind=kind,restricted=int(restricted),size=int(keep[320:].sum()),clean=c,exposed=e,cost=c-e))
    for path,rows in [('eventaudit.csv',out),('subsets.csv',sub)]:
        with (root/path).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    for mode in ['image','random','reverse']:
        a=[r for r in out if r['mode']==mode]
        print(mode,[sum(r[k] for r in a) for k in ['errors','valid','fallback','wrong']],np.mean([[r[k]/3.2 for k in ['mean','exact','allsep']] for r in a],0))
    for kind in ['single','multi']:
        for h in [0,1]:
            a=[r for r in sub if (r['kind'],r['restricted'])==(kind,h)]
            print(kind,h,a[0]['size'],np.mean([[r[k] for k in ['clean','exposed','cost']] for r in a],0))
if __name__=='__main__':main()
