"""After run11.py. Construct independently checkable impossibility and feasibility witnesses."""
import numpy as np
from scipy.optimize import linprog,milp,LinearConstraint,Bounds
from pathlib import Path
import csv,json,sys,time
from collections import Counter
root=Path(sys.argv[1] if len(sys.argv)>1 else '.')
out=root/'output/v12'
out.mkdir(exist_ok=True,parents=True)
data=json.loads((root/'output/v5/certificates.json').read_bytes())
records=list(csv.DictReader((root/'output/v11/transfer.csv').open(encoding='utf8')))
def bound(p,d):
    # On a successful truthful path each active rival must lose its largest payment and still meet its demand.
    # A lower bound for that largest payment is the first positive level where the truncated pool suffices.
    q=[]
    for v,h in zip(p.T,d):
        level=next(i for i in sorted(set(v)) if i>0 and v[v<=i].sum()-i>=h)
        q.append(h+level)
    # Maximize the box relaxation dual. Emit only nonnegative integer weights. Rounding cannot make the inequality invalid.
    U,c=np.unique(p,axis=0,return_counts=True)
    res=linprog(np.r_[-np.array(q),c],A_ub=np.c_[U,-np.eye(len(c))],b_ub=np.ones(len(c)),method='highs')
    assert res.success
    L=10**6
    w=np.maximum(np.rint(res.x[:len(d)]*L),0).astype(np.int64)
    rhs=int(w@q-np.maximum(p@w-L,0).sum())
    return 1+(rhs+L-1)//L,w.tolist(),L
def cover(p,d,erases,b):
    # Sufficient, conservative cover with one or two copies of the largest available gain reserved.
    U,I,c=np.unique(p,axis=0,return_inverse=True,return_counts=True)
    need=d+erases*p.max(0)
    res=milp(np.ones(len(c)),integrality=1,bounds=Bounds(0,c),
             constraints=LinearConstraint(U.T,need,np.inf),options={'mip_rel_gap':0.0})
    if not res.success:return None
    v=np.rint(res.x).astype(int)
    if sum(v)>b:return None
    S=[int(i) for t in np.flatnonzero(v) for i in np.flatnonzero(I==t)[:v[t]]]
    assert np.all(np.sort(p[S],axis=0)[:-erases].sum(0)>=d)
    return S
def assess(r):
    a=data[r['id']];x=np.array(a['x'],int);u=np.array(a['u'],int);b=int(r['cap'])
    order=list(range(x.shape[1]))
    if r['rule']=='H':
        h=int(x.sum(0).argmax());order.remove(h);order.insert(0,h)
    w=max(order,key=(u@x).__getitem__)
    g=x[:,[w]]-x
    d=(-np.minimum(0,g).sum(0)+(np.argsort(order)<order.index(w)))
    p=np.maximum(0,(2*u-1)[:,None]*g)[:,d>0];d=d[d>0]
    assert (np.ptp(x,axis=1)==0).any()
    assert int(np.all(np.sort(p,axis=0)[:-2].sum(0)>=d))==int(r['census'])
    if not int(r['census']):return dict(result='census')
    if not len(d):return dict(result='batch',subset=[],lower=0)
    lb,wgt,scale=bound(p,d)
    z=dict(lower=lb,weights=wgt,scale=scale)
    if lb>b:return dict(result='excluded',**z)
    S=cover(p,d,2,b)
    if S is not None:return dict(result='batch',subset=S,**z)
    S=cover(p,d,1,b-1)
    if S is not None:
        # Query a one-deletion cover. On a discrepancy with the proposed transcript, supply a fresh replacement.
        extra=[]
        pool=np.ones(len(p),bool);pool[S]=False
        for i in S:
            q=np.flatnonzero(pool & (p>=p[i]).all(1))
            if len(q):extra.append(int(q[0]));continue
            q=np.vstack([np.delete(p[S],S.index(i),axis=0),np.zeros((1,len(d)),int)])
            t=q.sum(0);m=q.max(0)
            qs=np.flatnonzero(pool & ((t+p-np.maximum(m,p))>=d).all(1))
            if not len(qs):break
            extra.append(int(qs[0]))
        if len(extra)==len(S):return dict(result='repair',subset=S,backup=extra,**z)
    return dict(result='greedy' if int(r['passed']) else 'open',**z)
def main():
    rows=[]
    for r in records:
        if r['archive']=='Bike' or r['policy']!='row' or r['budget']!='10%':continue
        c=assess(r)
        assert not (int(r['passed']) and c['result'] in ('excluded','census'))
        rows.append(dict(id=r['id'],rule=r['rule'],archive=r['archive'],cap=int(r['cap']),old=r['status'],**c))
    assert len(rows)==444
    (out/'witnesses.json').write_text(json.dumps(rows,sort_keys=True,separators=(',',':')),encoding='utf8')
    for rule in 'CH':
        for arch in ['all','outside']+sorted(set(r['archive'] for r in rows)):
            s=[r for r in rows if r['rule']==rule and (arch=='all' or r['archive']==arch or (arch=='outside' and r['archive']!='iWildCam-2022'))]
            print(rule,arch,len(s),Counter(r['result'] for r in s))
            if arch=='all':
                print([(r['id'],r['lower'],r['cap'],r['old']) for r in s if r['result']=='open'][:10])
if __name__=='__main__':main()
