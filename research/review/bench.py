"""Compare adaptive orderings against matched random at fixed recorded answers."""
from pathlib import Path
import csv,sys,time,math
import numpy as np
here=Path(__file__).resolve().parent
root=here.parent
sys.path.insert(0,str(root/'sensitivity'))
from bounded import bounds,stop
import json

def run(x,y,order,b,policy):
 n,m=x.shape
 s=np.full(n,-1)
 used=0; first=n; one=n; frac=n; absolute=n
 hit=x.sum(0)
 lo=-(1-x).T@x
 a=np.zeros(m,int);bad=np.zeros((m,m),int)
 nc=0
 rank=np.empty(n,int);rank[order]=np.arange(n)
 while True:
    l=lo-np.minimum(b,bad)
    if nc>b:
        if one==n and (l.min(1)>=0).any():one=used
        if absolute==n and l.min(1).max()>=-1:absolute=used
        if stop(a,l):
            assert np.array_equal(a==a.max(),y@x==(y@x).max())
            first=used
            return first,one,absolute,1
    if used==n:
        assert np.array_equal(l,bounds(x,s,b)[1])
        return n,one,absolute,0
    live=~(l>0).any(0)
    z=x[:,live]
    u=z.sum(1);benefit=u*(z.shape[1]-u)
    if policy=='focus' and live.sum()>1:
        # Improve the currently tightest oriented margins against the empirical leader.
        j=np.flatnonzero(live)[np.argmax(a[live])]
        weights=1/(1+np.maximum(0,-l[j,live]))
        benefit=(np.abs(z-x[:,j,None])@weights)+benefit*1e-5
    if policy=='random':
        benefit=(benefit>0).astype(int)
    if policy=='uniform':benefit=np.zeros(n,int)
    ix=order[np.where(s[order]<0,benefit[order],-1).argmax()]
    s[ix]=y[ix];used+=1
    d=x[ix,:,None]-x[ix,None,:]
    lo+=y[ix]*d-np.minimum(d,0)
    bad+=((2*y[ix]-1)*d>0)
    nc+=int(y[ix]);a+=y[ix]*x[ix]
def run_all():
 rows=[];t=time.monotonic()
 for ds in ['fashion','digit','svhn','path','flowers','cifar','euro']:
    for j in range(10):
        z=json.loads((root/'transfer/results'/f'{ds}_{j}.json').read_bytes())
        c,q=z['spec']['nc'],z['spec']['nq']
        ix=np.arange(c*q);ix=ix[ix%q<2*q//3]
        for arm in range(2):
            p=z['pred'][arm]
            x=np.stack([np.array(p[k])[ix]==ix//q for k in sorted(p) if 'knn' in k or 'ridge' in k],1).astype(int)
            y=(ix%q//(q//3)!=arm).astype(int)
            order=np.random.default_rng(730019+2*j+arm).permutation(len(ix))
            for b in (0,1,2,5):
                for pol in ['random','greedy','focus']:
                    used,single,near,cert=run(x,y,order,b,pol)
                    assert near<=single<=used
                    rows.append(dict(data=ds,panel=j,arm=arm,b=b,policy=pol,total=len(y),used=used,one=single,near=near,cert=cert))
    print(ds,round(time.monotonic()-t,2),flush=True)
 original={(r['dataset'],int(r['panel']),int(r['arm']),int(r['budget'])):int(r['checks']) for r in csv.DictReader((root/'sensitivity/bounded.csv').open()) if r['ordering']=='greedy'}
 for r in rows:
    if r['policy']=='greedy':assert r['used']==original[r['data'],r['panel'],r['arm'],r['b']]
 with (here/'orders.csv').open('w',newline='') as fp:
    w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 for b in (0,1,2,5):
    for p in ['random','greedy','focus']:
        z=[r for r in rows if r['policy']==p and r['b']==b]
        print(b,p,[sum(r[k] for r in z) for k in ['total','used','one','near','cert']])
if __name__=='__main__':run_all()
