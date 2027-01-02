"""Enumerate binary three-model menus. Python 3.10+, no imports outside the standard library."""
from itertools import combinations_with_replacement,product
from functools import lru_cache
from collections import Counter
from math import factorial,prod
from pathlib import Path
import json,csv,sys

PATTERNS=('001','010','011','100','101','110')
EXAMPLES=('001 001 001 001 010 010 011 110','010 010 011 011 100 100 101 110')

@lru_cache(None)
def public_states(n):
    U=range(1<<n)
    near=[sum(1<<v for v in U if (u^v).bit_count()<=2) for u in U]
    one=[sum(1<<v for v in U if v>>i&1) for i in range(n)]
    nodes=[]
    @lru_cache(None)
    def make(seen,yes):
        worlds=(1<<(1<<n))-1
        clean=worlds
        for i in range(n):
            if seen>>i&1:
                same=one[i] if yes>>i&1 else ~one[i]
                worlds=(worlds&same)|clean
                clean &=same
        children=[(i,make(seen|(1<<i),yes),make(seen|(1<<i),yes|(1<<i))) for i in range(n) if not seen>>i&1]
        nodes.append((seen,yes,worlds,children))
        return len(nodes)-1
    root=make(0,0)
    return nodes,root,near

def compute(profile,details=False):
    n=len(profile);U=range(1<<n)
    nodes,root,near=public_states(n)
    hits=[sum((int(r[j])<<i) for i,r in enumerate(profile)) for j in range(3)]
    scores=[tuple((u&h).bit_count() for h in hits) for u in U]
    first=max(range(3),key=scores[-1].__getitem__)
    orders=[(0,1,2),(first,*(j for j in range(3) if j!=first))]
    def rule(order):
        f=[max(order,key=t.__getitem__) for t in scores]
        sets=[sum(1<<u for u in U if f[u]==j) for j in range(3)]
        keep=sum(1<<u for u in U if not near[u]&~sets[f[u]])
        return f,sets,keep
    left,right=map(rule,orders)
    req=left[2]&right[2]
    ids=[i for i in U if req>>i&1]
    labels={left[0][i] for i in ids}
    same=all(left[0][i]==right[0][i] for i in ids)
    def solve(problem):
        f,sets,_=problem
        bad=set();trace={}
        @lru_cache(None)
        def cost(idx):
            mask,yes,W,edges=nodes[idx]
            if not W&req or any(not W&~z for z in sets):return 0
            # Every prefix of an ambiguous required transcript is ambiguous and required.
            # Visiting all branches therefore discovers every insufficient mask.
            bad.add(mask)
            candidates=[(1+max(cost(a),cost(b)),j,a,b) for j,a,b in edges]
            value,j,a,b=min(candidates)
            if details:
                trace[str(idx)]=dict(mask=mask,yes=yes,depth=value,ask=j,
                    children=[a,b],action_depths={i:c for c,i,_,_ in candidates})
            return value
        T=cost(root)
        F=min(m.bit_count() for m in U if m not in bad)
        assert T<=F
        if details:
            # Cross-check batch masks by distances and execute the chosen decisions on every allowed report.
            forced={}
            for i in range(n):
                v=next(((u,h) for u in ids for h in U if f[u]!=f[h] and ((u^h)&~(1<<i)).bit_count()<=2),None)
                if v:forced[i]=v
            if F==n:assert len(forced)==n
            paths=0
            for u in U:
                for err in [0]+[1<<i for i in range(n)]:
                    s=root;depth=0
                    while cost(s):
                        z=trace[str(s)]
                        s=z['children'][((u^err)>>z['ask'])&1]
                        depth+=1
                    W=nodes[s][2]
                    assert (W>>u)&1 and depth<=T
                    if req>>u&1:assert not W&~sets[f[u]]
                    paths+=1
            info=dict(root=root,nodes=trace,forced=forced,paths=paths,required={i:f[i] for i in ids})
        else:info=None
        cost.cache_clear()
        return F,T,info
    cf,ct,cw=solve(left);hf,ht,hw=solve(right) if first else (cf,ct,cw)
    row=dict(profile=' '.join(profile),permutations=factorial(n)//prod(factorial(i) for i in Counter(profile).values()),
             incumbent='ABC'[first],C_required=left[2].bit_count(),H_required=right[2].bit_count(),
             common=len(ids),labels=len(labels),same=int(same),CF=cf,CT=ct,HF=hf,HT=ht)
    return row,dict(C=cw,H=hw)

def main(dest):
    dest.mkdir(parents=True,exist_ok=True)
    rows=[compute(x)[0] for x in combinations_with_replacement(PATTERNS,8)]
    subset=[a for a in rows if a['labels']>1 and a['incumbent']!='A']
    changed=[a for a in subset if a['CF']-a['CT']!=a['HF']-a['HT']]
    counts=[len(rows),sum(a['common']>0 for a in rows),sum(a['incumbent']!='A' for a in rows),
            sum(a['labels']>1 for a in rows),len(subset),len(changed)]
    print('All, shared nonempty, promoted, multiple labels, both, changed',counts)
    print('Matched costs',Counter((a['CF']-a['CT'],a['HF']-a['HT']) for a in subset))
    print('Ordered profiles',sum(a['permutations'] for a in changed),sum(a['permutations'] for a in subset))
    for key in EXAMPLES:print(next(a for a in rows if a['profile']==key))
    with (dest/'profiles.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    outputs={a['profile']:compute(a['profile'].split(),True)[1] for a in changed}
    (dest/'trees.json').write_bytes(json.dumps(outputs,separators=(',',':')).encode())
if __name__=='__main__':main(Path(sys.argv[1] if len(sys.argv)>1 else 'results'))
