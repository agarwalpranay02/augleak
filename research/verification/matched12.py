"""Exact checks for common decision obligations. Python standard library. No solver imports."""
from itertools import product,combinations
from functools import lru_cache
from math import comb,prod
from pathlib import Path
import json,sys

def menu(kind,k,e):
    a,b=2*e+2,2*e+1
    m=a+b
    def unit(j):
        return tuple(int(j==i) for i in range(k+2))
    def inv(x):return tuple(1-v for v in x)
    A,B=unit(0),unit(1)
    P=tuple(range(2,k+2))
    if kind=='ties':
        selectors=[inv(A)]*a+[A]*b
        private=[[inv(unit(j))]*b for j in P]
        fixed=(0,*P,1)
    else:
        selectors=[B]*a+[inv(B)]*b
        private=[[unit(j)]+[inv(unit(j))]*(b-1) for j in P]
        fixed=(0,1,*P)
    x=selectors+sum(private,[])
    assert max(fixed,key=lambda i:sum(row[i] for row in x))==1
    if kind=='cross':
        for i in fixed:
            for j in fixed:
                if i!=j:assert any(row[j]>row[i] for row in x)
    return x,(m,)+(b,)*k,(fixed,(1,0,*P))

def winner(x,u,o):
    return max(o,key=lambda i:sum(row[i] for row,v in zip(x,u) if v))

def raw(x,orders):
    """No exchangeability. Enumerate all 1024 truths, all query masks and all relevant public states, e=1."""
    n=len(x)
    assert n==10
    U=range(1<<n)
    y=[[winner(x,[(i>>r)&1 for r in range(n)],o) for i in U] for o in orders]
    flips=[sum(1<<i for i in z) for q in range(3) for z in combinations(range(n),q)]
    good=[{u for u in U if all(f[u^h]==f[u] for h in flips)} for f in y]
    common=good[0]&good[1]
    assert all(y[0][i]==y[1][i] for i in common)
    def bits(indices):return sum(1<<i for i in indices)
    full=bits(U)
    ones=[bits(u for u in U if (u>>j)&1) for j in range(n)]
    for i,f in enumerate(y):
        bylabel=[bits(u for u in U if f[u]==j) for j in orders[i]]
        for mode,R in [('shared',common),('full',good[i])]:
            targets=bits(R)
            deltas={u^v for u in R for v in U if f[u]!=f[v]}
            F=min(s.bit_count() for s in U if all((s&h).bit_count()>2 for h in deltas))
            @lru_cache(None)
            def opt(left,z0,z1):
                worlds=z0|z1
                if not worlds&targets or any(not worlds&~s for s in bylabel):return 0
                return 1+min(max(opt(left^(1<<j),z0&s,(z1&s)|(z0&~s)) for s in (t,full^t))
                             for j,t in enumerate(ones) if left>>j&1)
            T=opt((1<<n)-1,full,0)
            states=opt.cache_info().currsize
            opt.cache_clear()
            yield (i,mode),(F,T,len(R),states)

def solve(kind,k,e):
    x,sizes,orders=menu(kind,k,e)
    grid=list(product(*(range(b+1) for b in sizes)))
    # Permute *oriented* bits. Labels are computed from the original hit rows.
    def unpack(g):
        bits=[b for s,t in zip(sizes,g) for b in [1]*t+[0]*(s-t)]
        return tuple(int(b==row[0]) for b,row in zip(bits,x))
    y=[[winner(x,unpack(g),o) for g in grid] for o in orders]
    def dist(a,b):return sum(abs(i-j) for i,j in zip(a,b))
    ok=[{i for i,u in enumerate(grid) if all(f[i]==f[j] or dist(u,v)>2*e for j,v in enumerate(grid))} for f in y]
    R=ok[0]&ok[1]
    assert {y[0][i] for i in R}=={0,1} and all(y[0][i]==y[1][i] for i in R)
    m,b=sizes[:2];n=sum(sizes)
    predicted={i for i,g in enumerate(grid) if
        (g[0]==m and (kind=='ties' or min(g[1:])==b)) or
        (g[0]<=1 and (kind=='cross' or min(g[1:])==b))}
    assert predicted==R
    exact=dict(raw(x,orders)) if n==10 else {}
    @lru_cache(None)
    def part(i,a,z,h):
        return sum(1<<t for t,g in enumerate(grid)
                   if max(0,a-g[i],g[i]+z-sizes[i])==h)
    @lru_cache(None)
    def mask(state):
        # Exact discrepancy classes, allowing a shared budget across all blocks.
        by=[(1<<len(grid))-1]+[0]*e
        for i,(a,z) in enumerate(state):
            by=[sum(by[j-h]&part(i,a,z,h) for h in range(j+1)) for j in range(e+1)]
        return sum(by)
    for j,f in enumerate(y):
        classes=[sum(1<<i for i,h in enumerate(f) if h==w) for w in orders[j]]
        for mode,req in [('shared',R),('full',ok[j])]:
            targets=sum(1<<i for i in req)
            def stop(state):
                possible=mask(state)
                return not possible&targets or any(not possible&~h for h in classes)
            @lru_cache(None)
            def tree(state):
                if stop(state):return 0
                def nextcost(i):
                    a,z=state[i]
                    return max(tree(state[:i]+(v,)+state[i+1:]) for v in [(a+1,z),(a,z+1)])
                return 1+min(nextcost(i) for i,p in enumerate(state) if sum(p)<sizes[i])
            T=tree(((0,0),)*len(sizes))
            states=tree.cache_info().currsize
            tree.cache_clear()
            # At a fixed batch any number of yes answers in each chosen block is possible.
            def sufficient(q):
                return all(stop(tuple(zip(ans,(t-v for t,v in zip(q,ans)))))
                           for ans in product(*(range(t+1) for t in q)))
            F=next(sum(q) for q in sorted(grid,key=sum) if sufficient(q))
            counts=[sum(prod(comb(a,v) for a,v in zip(sizes,grid[i])) for i in req if f[i]==w)
                    for w in range(k+2)]
            if kind=='ties':
                assert (F,T)==((n,m+k*(e+1)) if j==0 else (m,m))
            elif mode=='shared':assert (F,T)==(n,m-1+j+k*(e+1))
            if exact:assert exact[j,mode][:3]==(F,T,sum(counts))
            yield dict(menu=kind,k=k,e=e,n=n,priority='CH'[j],domain=mode,F=F,T=T,
                       required=sum(counts),by_winner=counts,states=states,
                       raw_states=exact[j,mode][3] if exact else None)
    mask.cache_clear()

if __name__=='__main__':
    if not __debug__:raise SystemExit("Turn on assertions")
    out=Path(sys.argv[1] if len(sys.argv)>1 else 'output/v12')
    out.mkdir(exist_ok=True,parents=True)
    rows=[]
    for kind in ['ties','cross']:
        for k,e in [(1,1),(2,1),(1,2),(3,1)]:
            for r in solve(kind,k,e):
                print(kind,k,e,r['priority'],r['domain'],r['F'],r['T'],r['required'],flush=True)
                rows.append(r)
    (out/'matched.json').write_bytes((json.dumps(rows,indent=2,sort_keys=True)+'\n').encode())
