"""Independent brute force checks for linear and fractional robust regret, plus GTSRB group checks."""
from pathlib import Path
import numpy as np, itertools, json, sys,csv
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tracks'))
from score import sets
def lower(z,s,b):
    # z: group, focal candidate, rival
    a=z[s==1].sum(axis=0)+np.minimum(z[s<0],0).sum(0)
    if b:
        reductions=(2*s[s>=0,None,None]-1)*z[s>=0]
        a-=np.maximum(np.sort(reductions,axis=0)[-b:],0).sum(0)
    return a
def regret(x,n,s,b):
    assert (s==1).sum()>b
    d=x[:,:,None]-x[:,None,:]
    low=lower(d,s,b)
    count=np.max(-low,axis=1)
    l=np.zeros(len(count));r=np.ones(len(count))
    for _ in range(36):
        mid=(l+r)/2
        ok=lower(d+n[:,None,None]*mid[None,:,None],s,b).min(axis=1)>=0
        r=np.where(ok,mid,r);l=np.where(ok,l,mid)
    return count,(l+r)/2
def check():
    rng=np.random.default_rng(713)
    for j in range(320):
        g=int(rng.integers(1,9));m=int(rng.integers(2,7))
        s=rng.integers(-1,2,g);s[0]=1
        b=int(rng.integers(min(4,(s==1).sum())))
        n=rng.integers(1,9,g);x=rng.integers(0,n[:,None]+1,(g,m))
        if j%9==0:x[:]=x[:,0,None]
        masks=np.array(list(itertools.product([0,1],repeat=g)))
        masks=masks[((s>=0)&(masks!=s)).sum(1)<=b]
        win=masks@x
        gap=win.max(1,keepdims=True)-win
        assert (masks@n).min()>0
        c,f=regret(x,n,s,b)
        assert np.array_equal(c,gap.max(0))
        assert np.max(abs(f-(gap/(masks@n)[:,None]).max(0)))<2e-10
    print('320 grouped regret checks passed')
def real():
    rows=[]
    for pool,rep,arm,names,p,y in sets(False):
        if pool!='all6':continue
        x=(p[:,:5094]==y[:5094]).reshape(10,849,6).sum(2).T
        lab=y[:5094:6]
        s=(np.arange(849)//283!=arm).astype(int)
        # Denominators are fixed at pooled validation frequencies for both methods.
        weights=1/np.bincount(lab)[lab]
        for metric in ['raw','fixed']:
            w=np.ones(len(s)) if metric=='raw' else weights
            h=x*w[:,None];t=s@h
            winner=np.flatnonzero(abs(t-t.max())<1e-10)
            assert len(winner)==1
            flag=int(winner[0])
            order=np.argsort(-np.abs(h[:,:,None]-h[:,None,:]).sum((1,2)),kind='stable')
            for b in (0,1,2,5,10,20):
                # Monotonic after more than b positives, since truth and reported answers coincide here.
                def works(k):
                    q=np.full(len(s),-1);q[order[:k]]=s[order[:k]]
                    if (q==1).sum()<=b:return False
                    d=h[:,flag,None]-h
                    return bool((np.delete(lower(d[:,:,None],q,b).ravel(),flag)>1e-9).all())
                a,z=0,len(s)+1
                while z-a>1:
                    mid=(a+z)//2
                    if works(mid):z=mid
                    else:a=mid
                assert not works(z-1)
                if z<=len(s):assert works(z)
                rows.append(dict(seed=941001+rep,arm=arm,metric=metric,winner=names[flag],budget=b,certified=int(z<=len(s)),checks=min(len(s),z)))
    for metric in ['raw','fixed']:
        for b in (0,1,2,5,10,20):
            q=[r for r in rows if r['metric']==metric and r['budget']==b]
            print(metric,b,sum(r['certified'] for r in q),round(sum(r['checks'] for r in q)/25470*100,2))
    with (root/'review/groups.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
if __name__=='__main__':check();real()
