"""Independent enumeration and HiGHS integrality checks of the constrained oracle."""
import itertools, numpy as np
from scipy.optimize import milp,Bounds,LinearConstraint
from solver import oracle,assess
rng=np.random.default_rng(709022)
feasible=cases=fixed=0
for i in range(1000):
 n=int(rng.integers(1,12));m=3
 s=rng.integers(-1,4,n);k=int(rng.integers(1,min(n,4)+1));g=rng.permutation(np.arange(n)%k)
 if i%7==0:s[:]=-1
 if i%11==0:s[:]=rng.integers(0,2,n)
 b=int(rng.integers(0,4))
 limits=[tuple(sorted(map(int,rng.integers(0,r+1,2)))) for r in np.bincount(g)]
 w=rng.integers(1,9,n);x=rng.integers(0,w[:,None]+1,(n,m))
 if i%3==0:x[:,1]=x[:,0]
 p=int(rng.integers(0,5))
 z=np.array(list(itertools.product([0,1],repeat=n)))
 ok=np.all((s<2)|(z==s-2),1)&(z.sum(1)>0)&(((z!=s)&((s==0)|(s==1))).sum(1)<=b)
 for h,(lo,hi) in enumerate(limits):
    v=z[:,g==h].sum(1)
    ok&=(v>=lo)&(v<=hi)
 a=assess(x,w,s,g,limits,b,p,4)
 assert (a is not None)==ok.any()
 d=4*(x[:,0]-x[:,1])+p*w
 low=oracle(d,s,g,limits,b)
 if ok.any():
    feasible+=1
    t=z[ok]@x;best=t.max(1)[:,None]
    assert low[0]==(z[ok]@d).min()
    assert np.array_equal(a['margin'],(t[:,:,None]-t[:,None,:]).min(0))
    assert np.array_equal(a['acceptable'],np.flatnonzero((4*(best-t)<=p*(z[ok]@w)[:,None]).all(0)))
    assert a['fixed']==np.all((t==best)==(t==best)[0])
    fixed+=int(a['fixed'])
    assert oracle(d,s,g,[(0,int(r)) for r in np.bincount(g)],b)[0]<=low[0]
 if i<200:
    mat=np.vstack([np.ones(n),np.where(s==0,1,np.where(s==1,-1,0))]+[g==h for h in range(k)])
    lb=[1,-np.inf]+[l for l,u in limits];ub=[n,b-(s==1).sum()]+[u for l,u in limits]
    sol=milp(d,integrality=np.ones(n),bounds=Bounds((s==3).astype(float),(s!=2).astype(float)),constraints=LinearConstraint(mat,lb,ub))
    assert (sol.status==2 and not ok.any()) or (sol.success and ok.any() and abs(sol.fun-low[0])<1e-7 and np.any((z[ok]==np.rint(sol.x)).all(1)))
    cases+=int(sol.success)
print('1000 cases, feasible',feasible,'invariant',fixed,'200 MILPs feasible',cases)
