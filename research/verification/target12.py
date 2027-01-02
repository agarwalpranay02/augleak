from limits12 import *
from itertools import product
def branch(p,d,b):
    # Unit payments. Choose a padded truthful prefix and one completion for each loss.
    U,I,c=np.unique(p,axis=0,return_inverse=True,return_counts=True)
    I=I.reshape(-1)
    t=b-1;h=len(c)
    mats=[];lo=[];hi=[]
    def add(a,l,u):
        mats.append(a.ravel());lo.append(l);hi.append(u)
    zero=np.zeros((2,t,h))
    for i in range(t):
        q=zero.copy();q[0,i,:]=1;add(q,1,1)
        q=zero.copy();q[1,i,:]=1;add(q,t,t)
        for j in range(h):
            q=zero.copy();q[1,i,j]=1;q[0,:i,j]=-1;add(q,0,np.inf)
            q=zero.copy();q[1,i,j]=1;q[0,i,j]=1;add(q,0,c[j])
        for v,need in zip(U.T,d+1):
            q=zero.copy();q[1,i,:]=v;add(q,need,np.inf)
    for j in range(h):
        q=zero.copy();q[0,:,j]=1;add(q,0,c[j])
    for v,need in zip(U.T,d+1):
        q=zero.copy();q[0,:,:]=v;add(q,need,np.inf)
    top=zero.copy();top[0]=1;top[1]=c
    z=milp(np.zeros(zero.size),integrality=1,bounds=Bounds(0,top.ravel()),constraints=LinearConstraint(np.array(mats),lo,hi),options={'time_limit':15})
    print(z.message,flush=True)
    if z.x is None:return {}
    x,y=np.rint(z.x).astype(int).reshape(zero.shape)
    a=[];back=[]
    for i,j in enumerate(x.argmax(1)):
        a.append(next(int(v) for v in np.flatnonzero(I==j) if v not in a))
        remaining=y[i]-x[:i].sum(0)
        back.append([int(hh) for r,n in enumerate(remaining) for hh in [v for v in np.flatnonzero(I==r) if v not in a][:n]])
    return dict(result='tree',subset=a,suffix=back)
def generate():
    rr=json.loads((out/'final.json').read_bytes())
    for r in rr:
        if r['result'] not in ['no_tree','open']:continue
        a=data[r['id']];x=np.array(a['x'],int);u=np.array(a['u'],int)
        o=list(range(x.shape[1]))
        if r['rule']=='H':
            h=int(x.sum(0).argmax());o.remove(h);o.insert(0,h)
        w=max(o,key=(u@x).__getitem__)
        g=x[:,[w]]-x
        d=(-np.minimum(0,g).sum(0)+(np.argsort(o)<o.index(w)))
        v=(2*u-1)[:,None]*g[:,d>0];p=np.maximum(0,v);d=d[d>0];k=r['cap']-1
        ww=np.array(r['weights'])
        for bad in np.argsort(-(p@ww))[:min(32,len(x))]:
            if v[bad].min()<0:continue
            cost=ww
            pool=np.delete(p,bad,axis=0)
            if p.max()==1:
                U,c=np.unique(pool,axis=0,return_counts=True)
                res=linprog(np.r_[-(d+1),c],A_ub=np.c_[U,-np.eye(len(c))],b_ub=np.ones(len(c)),method='highs')
                if res.success:cost=np.maximum(np.rint(res.x[:len(d)]*10**6),0).astype(int)
                elif res.status==3:
                    cost=(pool.sum(0)<d+1).astype(int)
            jj=np.flatnonzero(cost)
            if not len(jj):continue
            if max(np.sort(np.minimum(pool[:,jj],t)@cost[jj])[-k:].sum()-(d[jj]+t)@cost[jj]
                for t in product(*[range(1,max(p[:,j])+1) for j in jj]))<0:
                r.update(result='critical',key=int(bad),prices=cost.tolist());break
        if r['result']=='open' and k==11:
            assert abs(v).max()==1 and not ((v.min(1)<0)&(v.max(1)>0)).any()
            r.update(branch(p,d,k+1))
        if r['result']=='no_tree':
            from unit12 import exact
            r.update(exact(p.tolist(),(d+1).tolist(),k+1))
        print(r['id'],r['rule'],r['result'],r.get('key'),flush=True)
    (out/'checked.json').write_bytes(json.dumps(rr,sort_keys=True,separators=(',',':')).encode())
if __name__=='__main__':generate()
