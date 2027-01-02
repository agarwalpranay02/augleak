"""Read recorded hits and independently validate all per-instance bounds without numerical optimization."""
from pathlib import Path
from unit12 import exact
from collections import Counter
import json,csv,sys,hashlib
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.')
out=root/'output/v12'
out.mkdir(parents=True,exist_ok=True)
ref=Path(sys.argv[2]) if len(sys.argv)>2 else root/'v12/checked.json'
witnesses=json.loads(ref.read_bytes())
inputs=json.loads((root/'output/v5/certificates.json').read_bytes())
r0=list(csv.DictReader((root/'output/v11/transfer.csv').open(encoding='utf-8-sig')))
lookup={(r['id'],r['rule']):r for r in r0 if r['budget']=='10%' and r['policy']=='row' and r['archive']!='Bike'}
def check(w,r):
    a=inputs[r['id']]
    x=a['x'];u=a['u'];n=len(x);M=range(len(x[0]))
    assert n==int(r['N'])==len(u) and set(u)<={0,1} and any(len(set(h))==1 for h in x)
    b=n//10
    assert w['cap']==b and w['archive']==r['archive'] and w['old']==r['status']
    pr=list(M)
    pooled=max(M,key=lambda i:sum(z[i] for z in x))
    if w['rule']=='H':pr.remove(pooled);pr.insert(0,pooled)
    m=max(pr,key=lambda i:sum(z[i] for z,t in zip(x,u) if t))
    d=[sum(max(z[j]-z[m],0) for z in x)+int(pr.index(j)<pr.index(m)) for j in M]
    J=[j for j in M if d[j]]
    # A bit favouring the true choice improves that comparison's initial lower bound.
    def pay(i,j,flip=False):
        return max(0,(1 if bool(u[i])!=flip else -1)*(x[i][m]-x[i][j]))
    p=[[pay(i,j) for i in range(n)] for j in M]
    feasible=all(sum(sorted(p[j])[:-2])>=d[j] for j in J)
    assert feasible==bool(int(r['census']))
    status=w['result']
    assert (status=='census')==(not feasible)
    details=0
    if feasible and J:
        W=w['weights'];L=w['scale']
        assert len(W)==len(J) and type(L)==int and L>0 and all(type(t)==int and t>=0 for t in W)
        threshold=[]
        for j in J:
            prefix=0
            for h in sorted(p[j]):
                if prefix>=d[j]:break
                prefix+=h
            assert prefix>=d[j]
            threshold.append(d[j]+h)
        # h is the smallest level for which sum of payments <= h minus h can reach d.
        # At the first prefix already reaching d, a further entry (perhaps larger) must be present.
        total=sum(t*q for t,q in zip(threshold,W))
        for i in range(n):
            cost=sum(p[j][i]*t for j,t in zip(J,W))
            total-=max(0,cost-L)
        assert w['lower']==1+(total+L-1)//L
        assert (status=='excluded')==(total>L*(b-1))
    def guard(S,bad):
        assert len(S)==len(set(S))<=b and all(0<=i<n and len(set(x[i]))>1 for i in S)
        # Compute the lead directly by completing unchecked rows against the winner, then changing a checked bit.
        for j in J:
            deltas=[x[i][m]-x[i][j] for i in S]
            checked=[int(bool(u[i])!=(i==bad)) for i in S]
            lead=sum(c*l-min(0,l) for c,l in zip(checked,deltas))
            loss=max([0]+[(2*c-1)*l for c,l in zip(checked,deltas)])
            assert lead-loss>=d[j],(w['id'],j,bad,lead,loss,d[j])
    if status in ('batch','repair','tree'):
        S=w['subset']
        assert w['lower']<=b
        if status=='batch':
            assert all(sum(sorted(p[j][i] for i in S)[:-2])>=d[j] for j in J)
        guard(S,None)
        for pos,i in enumerate(S):
            if status=='tree':path=S[:pos+1]+w['suffix'][pos]
            elif status=='repair':path=S+[w['backup'][pos]]
            else:path=S
            guard(path,i)
        details=len(S)+1
    elif status=='critical':
        from itertools import product
        key=w['key'];weights=w['prices']
        assert 0<=key<n and len(weights)==len(J) and all(type(z)==int and z>=0 for z in weights)
        pairs=[(j,z) for j,z in zip(J,weights) if z]
        assert pairs and all(pay(key,j,True)==0 for j,z in pairs)
        for levels in product(*(range(1,max(p[j])+1) for j,z in pairs)):
            costs=[sum(z*min(p[j][i],h) for (j,z),h in zip(pairs,levels)) for i in range(n) if i!=key]
            need=sum(z*(d[j]+h) for (j,z),h in zip(pairs,levels))
            assert sum(sorted(costs,reverse=True)[:b-1])<need
        assert r['passed']=='0'
    elif status=='no_tree':
        assert all(max(z)-min(z)<=1 for z in x)
        sol=exact([[p[j][i] for j in J] for i in range(n)],[d[j]+1 for j in J],b)
        assert sol['result']=='no_tree' and all(w[k]==v for k,v in sol.items())
    else:assert status in ('census','excluded','open')
    if status in ('excluded','census','no_tree'):assert r['passed']=='0'
    return dict(id=w['id'],archive=r['archive'],rule=w['rule'],cap=b,greedy=int(r['passed']),
                census=int(feasible),result=status,bound=w.get('lower',''),checked_paths=details)
assert len(witnesses)==len(lookup)==444
outcomes=[check(w,lookup.pop((w['id'],w['rule']))) for w in witnesses]
assert not lookup
def save(name,rr):
    with (out/name).open('w',encoding='utf-8',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(rr[0]),lineterminator='\n')
        wr.writeheader();wr.writerows(rr)
summary=[]
for j in 'CH':
    for arch in ['all','outside']+sorted({r['archive'] for r in outcomes}):
        sub=[r for r in outcomes if r['rule']==j and (arch=='all' or r['archive']==arch or (arch=='outside' and r['archive']!='iWildCam-2022'))]
        c=Counter(r['result'] for r in sub)
        lo=c['batch']+c['tree']+c['repair']
        assert sum(c.values())==len(sub)
        summary.append(dict(rule=j,archive=arch,n=len(sub),greedy=sum(r['greedy'] for r in sub),
                  census_fail=c['census'],price_fail=c['excluded'],tree_fail=c['no_tree']+c['critical'],
                  batch=c['batch'],branch=c['repair']+c['tree'],achievable=lo,ceiling=lo+c['open'],unresolved=c['open']))
save('verification.csv',outcomes);save('summary.csv',summary)
print('Integer checks passed for',len(outcomes),'cases and',sum(t['checked_paths'] for t in outcomes),'paths')
for row in summary:print(*row.values())
