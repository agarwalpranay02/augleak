"""One fixed proposed model, one comparison. Audit queries are trusted track statuses."""
from pathlib import Path
import numpy as np,math,itertools,sys,hashlib,json,csv,time
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'tracks'))
from design import blocks,sha
from score import sets,testdata
def proxy(cache,out):
    info,y=testdata()
    src=json.loads((here.parent/'tracks/runs/source.json').read_bytes())
    assert sha(cache)==src['112']['sha']
    frame=np.load(cache,mmap_mode='r')
    vec=np.empty((26640,588),np.float64)
    for j in range(0,len(vec),128):
        pix=frame[j:min(j+128,len(vec))]
        vec[j:j+len(pix)]=pix.reshape(-1,14,8,14,8,3).mean((2,4)).reshape(len(pix),-1)
    records=[]
    for seed in range(941001,941011):
        a=blocks(info,seed)
        lab=info[a[:,:,0],0].ravel()
        def feature(ix):
            v=vec[ix].mean(1)
            v-=v.mean(1,keepdims=True)
            return v/np.linalg.norm(v,axis=1,keepdims=True)
        q=feature(a[:,:,:6].reshape(849,6))
        for arm in range(3):
            z=feature(a[arm,:,6:12])
            cosine=q@z.T
            cosine[lab[:,None]!=lab[:283][None,:]]=-np.inf
            records.append(cosine.max(1))
    np.save(out,np.array(records))
def logfall(n,k,logf):
    return logf[n]-logf[np.maximum(n-k,0)]
def boundaries(n,k):
    return np.unique([0,k//4,k//2,3*k//4,9*k//10])
def stop(errors,k,alpha):
    # errors are observed in random token order. Only the consumed prefix is charged.
    n=errors.shape[-1]
    if k>n:return np.zeros(errors.shape[:-1],int)
    a=errors.cumsum(-1,dtype=int)
    b=np.arange(1,n+1)-a
    lf=np.r_[0.,np.log(np.arange(1,n+1)).cumsum()]
    den=logfall(k,a,lf)+logfall(n-k,b,lf)
    mix=np.zeros_like(den)
    alt=boundaries(n,k)
    for h in alt:
        delta=logfall(h,a,lf)+logfall(n-h,b,lf)-den
        mix+=np.where((a<=h)&(b<=n-h),np.exp(np.minimum(600,delta)),0.)
    passes=(b>n-k)|((a<k)&(mix>len(alt)/alpha*(1+1e-9)))
    # failure sentinel n+1 -> exact census
    return np.where(passes.any(-1),passes.argmax(-1)+1,n+1)
def audit(x,report,truth,rng,R=64,alpha=.05):
    # truth is only used for responses in the specified orders and post hoc scoring.
    m=(report@x).argmax()
    d=x[:,[m]]-x
    lead=report@d
    weights=np.maximum((2*report[:,None]-1)*d,0)
    N=len(x)
    keys=rng.random((R,N,max(1,weights.max())))
    used=np.zeros((R,N),bool);fallback=np.zeros(R,bool)
    for j in range(x.shape[1]):
        g,t=np.where(np.arange(keys.shape[2])[None,:]<weights[:,j,None])
        k=int(lead[j])+1
        if k>len(g):continue
        order=g[keys[:,g,t].argsort(1)]
        consumed=stop((report!=truth)[order],k,alpha)
        fallback|=consumed>len(g)
        ix,iy=np.where(np.arange(len(g))[None,:]<consumed[:,None])
        used[ix,order[ix,iy]]=1
    used[fallback]=1
    correct=(truth@d>=0).all()
    return int(m),used.sum(1),fallback,bool(correct)
def tests():
    # All sequences of up to 12 tokens, every threshold and null count.
    count=0;maxrisk=0;passed=0
    for n in range(1,13):
        a=np.array(list(itertools.product((0,1),repeat=n)))
        total=a.sum(1)
        for k in range(1,n+1):
            result=stop(a,k,.05)
            assert (result[total<k]<=n).all()
            for m in range(k,n+1):
                selected=result[total==m]<=n
                count+=1;maxrisk=max(maxrisk,selected.mean())
                passed+=selected.sum()
                assert selected.mean()<=.05+1e-12
    print('Null configurations',count,'max risk',maxrisk,'crossings',passed)
def main():
    tests()
    records=[];proxy_scores=np.load(here/'similarity.npy')
    assert proxy_scores.shape==(30,849) and np.isfinite(proxy_scores).all()
    rng=np.random.default_rng(130941)
    start=time.perf_counter()
    for pool,rep,arm,names,p,y in sets(False):
        if pool!='all6':continue
        truth=(np.arange(849)//283!=arm).astype(int)
        x=(p[:,:5094]==y[:5094]).reshape(10,849,6).sum(-1).T
        cls=y[:5094:6]
        for mode in ['image','placebo','reversed']:
            score=proxy_scores[3*rep+arm] if mode=='image' else rng.random(849)
            reported=np.ones(849,int)
            for c in range(43):
                ix=rng.permutation(np.flatnonzero(cls==c))
                assert len(ix)%3==0
                reported[ix[(-score[ix]).argsort()[:len(ix)//3]]]=0
            if mode=='reversed':reported=1-truth
            m,used,full,ok=audit(x,reported,truth,rng)
            # Deterministic alternative uses the same proposed winner and a fixed ordering.
            d=x[:,[m]]-x
            priority=np.abs(d).sum(1)
            ix=rng.permutation(len(x))
            ix=ix[np.argsort(-priority[ix],kind='stable')]
            lo=(np.minimum(d,0).sum(0)+np.cumsum((truth[:,None]*d-np.minimum(d,0))[ix],0))
            good=(lo>=0).all(1)
            exact=int(good.argmax()+1) if good.any() else len(x)
            assert good.any()==ok
            # Deterministic baselines prioritising the predicted gain, with and without adaptation.
            gains=np.maximum((2*reported[:,None]-1)*d,0)
            order=ix[np.argsort(-gains[ix].sum(1),kind='stable')]
            lo=np.minimum(d,0).sum(0)
            inc=truth[:,None]*d-np.minimum(d,0)
            valid=((lo+np.cumsum(inc[order],axis=0))>=0).all(1)
            guide=int(valid.argmax()+1) if valid.any() else len(x)
            adapt=0;unseen=np.ones(len(x),bool)
            while (lo<0).any() and adapt<len(x):
                # Saturate against the current deficit. Fallback ties use absolute gaps.
                benefit=np.minimum(np.maximum(-lo,0),gains).sum(1)
                k=ix[np.argmax(np.where(unseen[ix],benefit[ix],-1))]
                unseen[k]=False;lo+=inc[k];adapt+=1
            assert ((lo>=0).all()==ok)
            records.append(dict(rep=rep,arm=arm,mode=mode,wrong=int((reported!=truth).sum()),model=names[m],correct=int(ok),exact=exact,guide=guide,adaptive=adapt,mean=used.mean(),minimum=used.min(),maximum=used.max(),fallback=int(full.sum()),false=int((~full).sum()) if not ok else 0))
    with open(here/'risk.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
    for mode in ('image','placebo','reversed'):
        z=[r for r in records if r['mode']==mode]
        print(mode,{k:sum(r[k] for r in z) for k in ['wrong','correct','exact','guide','adaptive','mean','fallback','false']})
    print('seconds',time.perf_counter()-start)
if __name__=='__main__':
    if len(sys.argv)>1:proxy(Path(sys.argv[1]),here/'similarity.npy')
    main()
