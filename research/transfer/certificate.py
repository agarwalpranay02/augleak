"""Exploratory exact selection certificate under correct source checks.
Use only labelled validation predictions to choose an index. The oracle
reveals that index's clean bit only after the proposed check. No test scores.
"""
import itertools,json,csv,random,sys
from pathlib import Path
import numpy as np
from statistics import mean,stdev

def decide(known,remaining):
    # Score differences only. A unit on an unchecked record might go to j alone.
    winners=np.flatnonzero(known==known.max())
    first=winners[0]
    possible=(1-remaining).T@remaining
    if np.any(possible[np.ix_(winners,winners)]):return None
    outside=known!=known.max()
    if np.any(known[first]-known[outside]<=possible[first,outside]):return None
    return tuple(winners)

def exhaustive():
    # Three candidates, two unresolved bits, all binary row patterns,
    # all score vectors achievable from two known retained records.
    checked=0
    for k in itertools.product(range(3),repeat=3):
        for seq in itertools.product([0,1],repeat=6):
            r=np.array(seq).reshape(2,3)
            choices=set()
            for bits in itertools.product([0,1],repeat=2):
                scores=np.array(k)+np.array(bits)@r
                choices.add(tuple(np.flatnonzero(scores==scores.max())))
            assert decide(np.array(k),r)==(next(iter(choices)) if len(choices)==1 else None)
            checked+=1
    print('Exhaustive small cases:',checked)

def audit(x,ask,order,greedy=True):
    # Random tie order fixed before provenance lookup. Skip rows with no
    # influence on any surviving pair. An eliminated candidate cannot win
    # under any completion, even after further bits are revealed.
    n,m=x.shape
    active=np.arange(m)
    known=np.zeros(m,dtype=int)
    left=np.ones(n,dtype=bool)
    queries=[]
    while True:
        r=x[left][:,active]
        current=known[active]
        cert=decide(current,r)
        if cert is not None:return tuple(active[list(cert)]),queries
        lower=current[:,None]-current[None,:]-(1-r).T@r
        keep=~(lower>0).any(axis=0)
        if not keep.all():
            active=active[keep]
            continue
        val=x[order][:,active].sum(1)
        score=val*(len(active)-val)*left[order]
        assert score.max()>0
        i=int(order[score.argmax() if greedy else np.flatnonzero(score)[0]])
        queries.append(i)
        if ask(i):known+=x[i]
        left[i]=False

def random_stop(x,clean,rng,true):
    # Compute all prefix tests in parallel. Prefix k sees only its k responses.
    # Check all nonconstant rows in random order, using the same certificate.
    idx=np.flatnonzero(x.max(1)!=x.min(1))
    if not len(idx):return 0.
    orders=np.array([rng.permutation(idx) for _ in range(32)])
    # Precompute pairwise differences. Binary search the first certified prefix.
    low=np.full(len(orders),-1)
    high=np.full(len(orders),len(idx))
    while (high-low>1).any():
        mid=(low+high)//2
        for i in np.flatnonzero(high-low>1):
            k=mid[i];q=orders[i,:k]
            cert=decide(clean[q]@x[q],x[orders[i,k:]])
            if cert is None:low[i]=k
            else:
                assert cert==true
                high[i]=k
    return float(high.mean())

def run(base):
    exhaustive()
    rows=[]
    for ds in ('fashion','digit','svhn','path','flowers','cifar','euro'):
        for j in range(10):
            z=json.loads((base/'results'/f'{ds}_{j}.json').read_bytes())
            c,q=z['spec']['nc'],z['spec']['nq']
            which=np.arange(c*q)%q//(q//3)
            val=np.flatnonzero(which!=2)
            y=np.repeat(np.arange(c),q)[val]
            for arm in (0,1):
                pred=z['pred'][arm]
                names=sorted(k for k in pred if 'knn' in k or 'ridge' in k)
                assert len(names)==10
                x=np.stack([np.array(pred[k])[val]==y for k in names],axis=1).astype(int)
                clean=(which[val]!=arm).astype(int)
                rng=np.random.default_rng(730019+2*j+arm)
                # Shuffle to prevent using source position in the tie rule.
                order=rng.permutation(len(y))
                winner,calls=audit(x,lambda i:clean[i],order)
                target=clean@x
                true=tuple(np.flatnonzero(target==target.max()))
                assert winner==true and len(calls)==len(set(calls))
                random_n=random_stop(x,clean,rng,true)
                pruned=[]
                for _ in range(16):
                    win,seq=audit(x,lambda i:clean[i],rng.permutation(len(y)),False)
                    assert win==true
                    pruned.append(len(seq))
                remaining=np.setdiff1d(np.arange(len(y)),calls)
                k=x[calls].T@clean[calls] if calls else np.zeros(10,int)
                assert decide(k,x[remaining])==true
                rows.append(dict(dataset=ds,panel=j,arm=arm,total=len(y),
                    disagreement=int((x.max(1)!=x.min(1)).sum()),random=random_n,pruned=mean(pruned),adaptive=len(calls),winners=len(true)))
    with (base/'summary'/'certificate.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
    for ds in dict.fromkeys(r['dataset'] for r in rows):
        sub=[r for r in rows if r['dataset']==ds]
        print(ds,*[round(mean(100*r[k]/r['total'] for r in sub),2) for k in ('disagreement','random','pruned','adaptive')])
    print('Exact winner sets:',len(rows),'/',len(rows))
if __name__=='__main__':run(Path(__file__).resolve().parent)

