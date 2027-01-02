"""Exact one-error benchmark for a single target with unit spread. All positions are indexed from zero."""
from collections import defaultdict
from functools import lru_cache
def exact(p,quota,cap):
    # A key with no truthful gain can safely be bypassed by simulating its truthful answer.
    slots=defaultdict(list)
    for i,h in enumerate(p):
        if any(h):slots[tuple(h)].append(i)
    types=sorted(slots,key=lambda v:-sum(v))
    counts=tuple(len(slots[h]) for h in types)
    # Reorder by tightness using total slack on each column.
    J=range(len(quota))
    weights=[1/(1+sum(v[j] for v in p)-quota[j]) for j in J]
    types.sort(key=lambda h:-sum(weights[j]*h[j] for j in J))
    counts=tuple(len(slots[h]) for h in types)
    # Any set of columns gives a valid projected capacity constraint.
    cuts=[]
    for mask in range(1,1<<len(quota)):
        ix=[j for j in J if mask>>j&1]
        gains=[sum(t[j] for j in ix) for t in types]
        if len(ix)>1 and max(gains)==len(ix):continue
        caps=[]
        for i in range(len(types)):
            a=sorted((gains[r] for r in range(i,len(types)) for _ in slots[types[r]]),reverse=True)
            caps.append([sum(a[:k]) for k in range(cap)])
        cuts.append((ix,caps))
    covers=[]
    def rec(idx,remaining,q,V):
        if max(q)==0:
            covers.append(V+(0,)*(len(types)-idx));return
        if idx==len(types) or max(q)>remaining:return
        if any(sum(q[j] for j in ix)>caps[idx][remaining] for ix,caps in cuts):return
        t=types[idx]
        for h in range(min(remaining,counts[idx],max((q[j] for j in J if t[j]),default=0)),-1,-1):
            rec(idx+1,remaining-h,tuple(max(0,q[j]-h*t[j]) for j in J),V+(h,))
    rec(0,cap-1,tuple(quota),())
    # Covers may be nonminimal. All inclusion-minimal covers are retained.
    @lru_cache(None)
    def good(prefix):
        n=sum(prefix)
        possible=[v for v in covers if sum(max(0,v[j]-prefix[j]) for j in range(len(v)))<=cap-1-n]
        if any(all(x<=z for x,z in zip(v,prefix)) for v in possible):return [],[]
        if not possible:return None
        for idx,t in enumerate(types):
            if prefix[idx]==counts[idx]:continue
            alt=next((v for v in possible if v[idx]<counts[idx]),None)
            if alt is None or not any(v[idx]>prefix[idx] for v in possible):continue
            a=list(prefix);a[idx]+=1
            new=good(tuple(a))
            if new is not None:
                suffix=[l for j,v in enumerate(alt) for l in slots[types[j]][a[j]:a[j]+max(0,v-prefix[j])]]
                return [slots[t][prefix[idx]]]+new[0],[suffix]+new[1]
        return None
    z=good((0,)*len(types))
    ans=dict(listed=len(covers),prefixes=good.cache_info().currsize)
    if z is None:return dict(result='no_tree',**ans)
    return dict(result='tree',subset=z[0],suffix=z[1],**ans)
if __name__=='__main__':
    from limits12 import *
    rr=json.loads((out/'final.json').read_bytes())
    for r in rr:
        if r['result'] not in ('open','no_tree') or r['cap']>12:continue
        a=data[r['id']];x=np.array(a['x'],int);u=np.array(a['u'],int)
        o=list(range(x.shape[1]))
        if r['rule']=='H':
            h=int(x.sum(0).argmax());o.remove(h);o.insert(0,h)
        w=max(o,key=(u@x).__getitem__)
        g=x[:,[w]]-x
        d=(-np.minimum(0,g).sum(0)+(np.argsort(o)<o.index(w)))
        v=(2*u-1)[:,None]*g[:,d>0];p=np.maximum(0,v);d=d[d>0]
        assert abs(v).max()<=1 and not np.any((v.min(1)<0)&(v.max(1)>0))
        z=exact(p.tolist(),(d+1).tolist(),r['cap'])
        print(r['id'],r['rule'],z['result'],z['listed'],z['prefixes'],flush=True)
        if r['result']=='no_tree':assert z['result']=='no_tree'
        r.update(z)
    (out/'unit.json').write_bytes(json.dumps(rr,sort_keys=True,separators=(',',':')).encode())
