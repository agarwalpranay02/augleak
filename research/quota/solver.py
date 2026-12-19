"""Integer margin oracle. Status codes -1 unknown, 0/1 fallible, 2/3 trusted out/in."""
import numpy as np
INF=2**58

def oracle(d,status,strata,limits,b):
 """Minimum of z @ d for each column independently. None means infeasible.
 Columns can encode q*(x_m-x_j) + p*n for tolerance p/q.
 """
 d=np.asarray(d)
 s=np.asarray(status);g=np.asarray(strata)
 if d.ndim==1:d=d[:,None]
 if (d.ndim!=2 or not np.issubdtype(d.dtype,np.signedinteger) or not len(d)
     or s.shape!=g.shape or s.shape!=(len(d),) or not np.isin(s,[-1,0,1,2,3]).all()
     or not np.isin(g,np.arange(len(limits))).all() or not isinstance(b,(int,np.integer)) or b<0):
    raise ValueError('invalid integer scores, statuses, stratum or budget')
 if int(d.max())*len(d)>=INF//4 or int(d.min())*len(d)<=-INF//4:raise OverflowError
 d=d.astype(np.int64)
 b=min(b,int(np.isin(s,[0,1]).sum()))
 M=d.shape[1]
 # Index by whether at least one group is included and by exact mismatch count.
 dp=np.full((2,b+1,M),INF,dtype=np.int64);dp[0,0]=0
 for h,(lo,hi) in enumerate(limits):
    mask=g==h
    if not (isinstance(lo,(int,np.integer)) and isinstance(hi,(int,np.integer)) and 0<=lo<=hi<=mask.sum()):raise ValueError('bad limits')
    fixed=mask&(s==3);n=int(fixed.sum())
    def prefix(v):
        a=np.sort(d[mask&(s==v)],axis=0)
        return np.vstack((np.zeros((1,M),np.int64),a.cumsum(axis=0)))
    u,p,q=map(prefix,[-1,1,0])
    best=np.full_like(dp,INF)
    base=d[fixed].sum(0)
    free=((d<0)&(mask&(s==-1))[:,None]).sum(0)
    for drop in range(min(len(p),b+1)):
        keep=len(p)-1-drop
        for add in range(min(len(q),b+1-drop)):
            count=n+keep+add;err=drop+add
            val=base+p[keep]+q[add]
            if count==0 and lo==0:best[0,err]=np.minimum(best[0,err],val)
            a=max(0,lo-count,1-count);z=min(hi-count,len(u)-1)
            if a<=z:
                k=np.clip(free,a,z)
                best[1,err]=np.minimum(best[1,err],val+u[k,np.arange(M)])
    new=np.full_like(dp,INF)
    for r in range(b+1):
        for i,j in [(0,0),(0,1),(1,0),(1,1)]:
            x=dp[i,:b+1-r];y=best[j,r]
            z=np.where((x==INF)|(y==INF),INF,x+y)
            np.minimum(new[i|j,r:],z,out=new[i|j,r:])
    dp=new
 m=dp[1].min(0)
 if (m==INF).any():
    assert (m==INF).all()
    return None
 return m

def assess(x,n,s,g,limits,b,p=0,q=1):
 """For each candidate give worst scaled lead, and whether the entire top set is fixed."""
 x=np.asarray(x);n=np.asarray(n)
 if not (isinstance(p,int) and isinstance(q,int) and 0<=p<=q and n.shape==(len(x),)
    and np.issubdtype(n.dtype,np.signedinteger) and np.issubdtype(x.dtype,np.signedinteger)
    and (n>0).all() and (x>=0).all() and (x<=n[:,None]).all()):raise ValueError
 if 2*q*int(n.max())*len(n)>=INF//4:raise OverflowError
 x=x.astype(np.int64);n=n.astype(np.int64)
 m=x.shape[1]
 d=(x[:,:,None]-x[:,None,:]).reshape(len(x),m*m)
 v=oracle(np.column_stack((d,q*d+p*n[:,None])) if p else d,s,g,limits,b)
 if v is None:return None
 l=v[:m*m].reshape(m,m)
 w=l.min(1)>=0
 fixed=bool(w.any() and np.all(l[w][:,~w]>0))
 return dict(margin=l,winners=np.flatnonzero(w),fixed=fixed,acceptable=np.flatnonzero(v[-m*m:].reshape(m,m).min(1)>=0))
