"""Tighten or complete the bounds only where the initial witnesses leave ambiguity."""
from limits12 import *
from functools import lru_cache
def binary(p,d,b):
    # For unit spreads a reversed profitable key earns zero against every rival of the target.
    types,rev,counts=np.unique(p,axis=0,return_inverse=True,return_counts=True)
    rev=rev.reshape(-1)
    avail=tuple(map(int,counts))
    slots=[[int(i) for i in np.flatnonzero(rev==j)] for j in range(len(types))]
    @lru_cache(None)
    def search(left,need,budget,may_flip):
        if max(need)<=0:return [],[]
        if max(need)+may_flip>budget:return None
        need0=np.array(need)
        for j in np.argsort(-(types@(need0>0))):
            if not left[j] or not any((need0>0)&(types[j]>0)):continue
            ll=list(left);ll[j]-=1
            ll=tuple(ll);pos=slots[j][ll[j]]
            if may_flip:
                onbad=search(ll,need,budget-1,0)
                if onbad is None:continue
            ongood=search(ll,tuple(map(int,np.maximum(need0-types[j],0))),budget-1,may_flip)
            if ongood is not None:
                return [pos]+ongood[0],([onbad[0]]+ongood[1] if may_flip else [])
        return None
    r=search(avail,tuple(map(int,d+1)),b,1)
    print('states',search.cache_info().currsize,flush=True)
    if r is not None:return dict(result='tree',subset=r[0],suffix=r[1])
    return dict(result='no_tree')
def weighted(p,d,b,rev):
    S=cover(p,d,1,b-1)
    if S is None:return {}
    def guard(q):
        a=p[q]
        return np.all(a.sum(0)-a.max(0)>=d)
    # Start with the last truthful query. A constrained replacement need not be the next truthful query.
    result=[];back=[];pre=list(S)
    while pre:
        made=False
        for i in pre[::-1]:
            sub=[j for j in pre if j!=i]
            gain=np.vstack([p[sub],rev[i]])
            free=np.ones(len(p),bool);free[pre]=False
            total=gain.sum(0);high=gain.max(0)
            spare=np.flatnonzero(free & ((total+p-np.maximum(high,p))>=d).all(1))
            if len(spare):suffix=[int(spare[0])]
            elif len(pre)<len(S):continue
            else:
                gap=rev[i]+p[0]*0
                ix=np.flatnonzero(free)
                dd=d+np.maximum(high,p[ix].max(0))-total
                res=milp(np.ones(len(ix)),integrality=1,bounds=Bounds(0,1),constraints=LinearConstraint(p[ix].T,dd,np.inf))
                if not res.success or res.fun>b-len(pre)+.01:continue
                suffix=ix[res.x>.5].tolist()
            assert len(pre)+len(suffix)<=b
            result.append(i);back.append(suffix);pre=sub;made=True;break
        if not made:
            print('stuck',len(pre),len(S),b,flush=True)
            return {}
    return dict(result='tree',subset=result[::-1],suffix=back[::-1])
def close():
    ll=json.loads((out/'witnesses.json').read_bytes())
    for row in ll:
        if row['result']!='open':continue
        a=data[row['id']];x=np.array(a['x'],int);u=np.array(a['u'],int);b=row['cap']
        o=list(range(x.shape[1]))
        if row['rule']=='H':
            h=int(x.sum(0).argmax());o.remove(h);o.insert(0,h)
        w=max(o,key=(u@x).__getitem__)
        g=x[:,[w]]-x
        d=(-np.minimum(0,g).sum(0)+(np.argsort(o)<o.index(w)))
        v=(2*u-1)[:,None]*g[:,d>0];p=np.maximum(0,v);d=d[d>0]
        if abs(v).max()<=1:
            assert not np.any((v.min(1)<0)&(v.max(1)>0))
            row.update(binary(p,d,b))
        else:row.update(weighted(p,d,b,np.maximum(0,-v)))
        print(row['rule'],row['id'],row['result'],len(row.get('subset',[])),flush=True)
    print(Counter((a['rule'],a['result']) for a in ll))
    (out/'answers.json').write_bytes(json.dumps(ll,sort_keys=True,separators=(',',':')).encode())
if __name__=='__main__':close()
