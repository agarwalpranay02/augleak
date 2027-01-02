"""Find error-specific repair schedules. No branch may name a winner without the universal guard."""
from close12 import binary
from limits12 import *
def schedule(p,d,b,rev):
    S=cover(p,d,1,b-1)
    if S is None:return {}
    a=[];back=[];difficult=[]
    for i in S:
        sub=[j for j in S if j!=i]
        gain=np.vstack([p[sub],rev[i]])
        free=np.ones(len(p),bool);free[S]=False
        total=gain.sum(0);high=gain.max(0)
        spare=np.flatnonzero(free & ((total+p-np.maximum(high,p))>=d).all(1))
        if not len(spare):difficult.append(i)
    # Put difficult queries first. If a reply differs, replace the remaining path with a new certificate.
    print('truthful',len(S),'hard',len(difficult),flush=True)
    easy=[x for x in S if x not in difficult]
    for i in difficult+easy:
        gain=np.vstack([p[a],rev[i]])
        free=np.ones(len(p),bool);free[a+[i]]=False
        total=gain.sum(0);high=gain.max(0)
        if i in easy:
            suffix=[j for j in S if j not in a+[i]]
            gain=np.vstack([gain,p[suffix]])
            free[suffix]=False
            spare=np.flatnonzero(free & ((gain.sum(0)+p-np.maximum(gain.max(0),p))>=d).all(1))
            suffix.append(int(spare[0]))
        else:
            ix=np.flatnonzero(free)
            dd=d+np.maximum(high,p[ix].max(0))-total
            cost=b-len(a)-1
            res=milp(np.zeros(len(ix)),integrality=1,bounds=Bounds(0,1),
                        constraints=LinearConstraint(np.vstack([p[ix].T,-np.ones(len(ix))]),np.r_[dd,-cost],np.inf),
                        options={'time_limit':2.0})
            if res.x is None:return {}
            suffix=ix[res.x>.5].tolist()
        a.append(i);back.append(suffix)
    return dict(result='tree',subset=a,suffix=back)
def refine():
    ll=json.loads((out/'witnesses.json').read_bytes())
    for row in sorted(ll,key=lambda r:r['cap']):
        if row['result']!='open':continue
        a=data[row['id']];x=np.array(a['x'],int);u=np.array(a['u'],int);b=row['cap']
        o=list(range(x.shape[1]))
        if row['rule']=='H':
            h=int(x.sum(0).argmax());o.remove(h);o.insert(0,h)
        w=max(o,key=(u@x).__getitem__)
        g=x[:,[w]]-x
        d=(-np.minimum(0,g).sum(0)+(np.argsort(o)<o.index(w)))
        v=(2*u-1)[:,None]*g[:,d>0];p=np.maximum(0,v);d=d[d>0]
        if b==5:
            assert abs(v).max()<=1 and not np.any((v.min(1)<0)&(v.max(1)>0))
            row.update(binary(p,d,b))
        else:row.update(schedule(p,d,b,np.maximum(0,-v)))
        print(row['rule'],row['id'],row['result'],len(row.get('subset',[])),flush=True)
    print(Counter((a['rule'],a['result']) for a in ll))
    (out/'final.json').write_bytes(json.dumps(ll,sort_keys=True,separators=(',',':')).encode())
if __name__=='__main__':refine()
