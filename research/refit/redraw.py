"""Post-plan conditional analysis. Marginalize uniform six-of-24 frame draws within each sign."""
import math, itertools
from collections import Counter
from functools import lru_cache
from score import load, jobs, np, write
@lru_cache(maxsize=4096)
def local(groups,k):
    # Key is (number selected, correct-count R-D, correct-count M-D).
    a=Counter({(0,0,0):1})
    for (x,y),n in groups:
        b=Counter()
        for (q,i,j),c in a.items():
            for t in range(min(k-q,n)+1):
                b[q+t,i+x*t,j+y*t]+=c*math.comb(n,t)
        a=b
    out={(i,j):v for (q,i,j),v in a.items() if q==k}
    assert sum(out.values())==math.comb(sum(n for pair,n in groups),k)
    return out

def marginal(z,k):
    # Independent one-dimensional check on every pair, using univariate hypergeometric laws.
    p=np.array([1.])
    for row in z:
        pos=int((row==1).sum());neg=int((row==-1).sum());zero=len(row)-pos-neg
        b=np.zeros(2*k+1)
        for x in range(min(k,pos)+1):
            for y in range(min(k-x,neg)+1):
                b[x-y+k]+=math.comb(pos,x)*math.comb(neg,y)*math.comb(zero,k-x-y)
        p=np.convolve(p,b/math.comb(len(row),k))
    return p

def distribution(h,k):
    # Input is model by sign by frame. Sum independent two-dimensional count differences.
    assert h.shape[0]==3
    z=h.astype(np.int16)
    diff=z[:2]-z[2]
    tracks=[local(tuple(sorted(Counter(zip(x.tolist(),y.tolist())).items())),k) for x,y in diff.transpose(1,0,2)]
    p=np.ones((1,1));i0=j0=0
    for t in sorted(tracks,key=len,reverse=True):
        xs,ys=zip(*t);x0,y0=min(xs),min(ys)
        i0+=x0;j0+=y0
        if len(t)==1:continue
        new=np.zeros((p.shape[0]+max(xs)-x0,p.shape[1]+max(ys)-y0))
        for (x,y),v in t.items():
            i=x-x0;j=y-y0
            new[i:i+p.shape[0],j:j+p.shape[1]]+=p*(v/math.comb(z.shape[2],k))
        p=new
    assert abs(p.sum()-1)<1e-11
    i=np.arange(p.shape[0])[:,None]+i0
    j=np.arange(p.shape[1])[None,:]+j0
    for x,y,d in [(0,2,i),(1,2,j),(0,1,i-j)]:
        ix=np.broadcast_to(d,p.shape).ravel()+k*h.shape[1]
        check=marginal(z[x]-z[y],k)
        active=p.ravel()>0
        assert ix[active].min()>=0 and ix[active].max()<len(check)
        totals=np.bincount(ix[active],weights=p.ravel()[active],minlength=len(check))
        np.testing.assert_allclose(totals,check,rtol=0,atol=1e-11)
    peak=np.maximum(np.maximum(i,j),0)
    w=np.stack([i==peak,j==peak,0==peak])
    size=w.sum(axis=0)
    weights=(w*(p/size)).sum(axis=(1,2))
    assert abs(weights.sum()-1)<1e-11
    return weights/weights.sum(),float(p[size>1].sum()/p.sum())

def check():
    rng=np.random.default_rng(60214)
    for it in range(20):
        h=rng.integers(2,size=(3,3,5))
        if it==0:h[:]=1
        all_draws=np.array([sum(h[:,j,ix].sum(1) for j,ix in enumerate(draw))
            for draw in itertools.product(list(itertools.combinations(range(5),2)),repeat=3)])
        w=all_draws==all_draws.max(1,keepdims=True)
        wt,tie=distribution(h,2)
        np.testing.assert_allclose(wt,(w/w.sum(1,keepdims=True)).mean(0),atol=1e-12,rtol=0)
        assert abs(tie-(w.sum(1)>1).mean())<1e-12
    print('Exhaustive check passed on 20 designs with 1,000 joint draws each.',flush=True)

def run():
    check();rows=[]
    for part,seed in jobs:
        h,_,test,_,_=load(part,seed)
        acc=[]
        for b in range(3):
            x=h[:,:,b].transpose(0,2,1,3).reshape(3,283,24)
            wt,tie=distribution(x,6)
            acc.append(wt@test)
            rows.append(dict(part=part,seed=seed,block=b,resnet=wt[0],mobile=wt[1],dino=wt[2],tie=tie,expected_test=acc[-1]))
        print(part,seed,rows[-3],np.mean(acc[1:])-acc[0],flush=True)
    write('redraw',rows)
if __name__=='__main__':run()
