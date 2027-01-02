"""Refit both bike targets with centred least squares and check one-error outcomes."""
import numpy as np,io,csv,sys,zipfile,json
from pathlib import Path
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.')
out=root/'output/v12';out.mkdir(parents=True,exist_ok=True)
def read(p):return list(csv.DictReader((root/'output/v11'/p).open(encoding='utf-8-sig')))
with zipfile.ZipFile(root/'v11/bike.zip') as z:src=list(csv.DictReader(io.StringIO(z.read('hour.csv').decode())))
dates=np.array([r['dteday'] for r in src],dtype='datetime64[D]')
hr=np.array([int(r['hr']) for r in src]);cnt=np.array([int(r['cnt']) for r in src])
z=np.array([[float(s[k]) for k in 'yr mnth weekday holiday workingday hr weathersit temp atemp hum windspeed'.split()] for s in src])
old={r['day']:r for r in read('bike_details.csv')}
checks={(r['id'],r['rule'],r['policy'],r['budget']):r for r in read('bike_results.csv')}
def test(X,u,rule,wide,cap,nonempty):
    n=len(u);priority=list(range(4))
    if rule=='H':
        k=int(X.sum(0).argmax());priority.remove(k);priority.insert(0,k)
    rank=np.argsort(priority)
    true=max(priority,key=(u@X).__getitem__)
    def path(bad):
        used=[];report=[];s=X.sum(0);free=np.ones(n,bool)
        for step in range(cap+1):
            m=max(priority,key=s.__getitem__);v=X[:,[m]]-X
            floor=np.minimum(v[free],0).sum(0)-(rank<rank[m])
            def bound(a):
                b=floor+a@v[used]
                if nonempty and not a.any():b=b+np.maximum(v[free].min(0),0)
                return b
            bits=np.array(report,int)
            g=bound(bits)
            if g.min()>=0:
                for i in range(step):
                    alt=bits.copy();alt[i]^=1
                    g=np.minimum(g,bound(alt))
                if g.min()>=0:
                    assert m==true
                    return step
            if step==cap:return None
            gain=np.minimum(np.maximum(v,0),np.maximum(-g,0)).sum(1)*free
            if not gain.max():gain=np.minimum(abs(v),np.maximum(-g,0)).sum(1)*free
            if not gain.max():return None
            if wide:gain=5*gain+(v!=0).sum(1)
            i=int(gain.argmax());assert free[i];free[i]=False
            val=int(u[i])^int(bad==step);used.append(i);report.append(val)
            if not val:s-=X[i]
    a=path(-1)
    ok=a is not None and all(path(t) is not None for t in range(a))
    return a,int(ok)
results=[];audit=[];pred=[];dev=0
for matched in (False,True):
 for q in range(1,8):
    lo=np.datetime64('2011-01')+3*q;hi=lo+3;tag=str(lo)[:4]+'Q'+str(q%4+1)
    past=dates<lo;active=(~past)&(dates<hi)
    train=past|(active&(hr==8)&(((dates-lo.astype('datetime64[D]')).astype(int)%4)==0))
    testset=active&(hr==17);u=(~np.isin(dates[testset],dates[train])).astype(int)
    threshold=np.median(cnt[past&(hr==17)] if matched else cnt[past])
    y=(cnt>threshold).astype(int)
    a=(z-z[train].mean(0))/z[train].std(0).clip(1e-9)
    j,k=np.triu_indices(a.shape[1]);scores=[]
    for mat in (a[:,:6],a[:,6:],a,np.c_[a,a[:,j]*a[:,k]]):
        f=mat-mat[train].mean(0);mu=y[train].mean()
        w=np.linalg.lstsq(np.vstack([f[train],np.eye(f.shape[1])]),np.r_[y[train]-mu,np.zeros(f.shape[1])],rcond=None)[0]
        scores.append(f[testset]@w+mu)
    P=np.array(scores).T;truth=y[testset];X=((P>=.5)==truth[:,None]).astype(int)
    mode='matched' if matched else 'original'
    for date,t,l,s in zip(dates[testset],truth,u,P):
        pred.append([mode,tag,str(date),int(t),int(l),*np.round(s,8).tolist()])
        if not matched:
            r=old[str(date)];assert int(r['truth'])==t and int(r['eligible'])==l
            dev=max(dev,max(abs(s[i]-float(r['p'+str(i)])) for i in range(4)))
            assert all((s[i]>=.5)==(float(r['p'+str(i)])>=.5) for i in range(4))
    results.append([mode,tag,threshold,len(u),sum(truth),sum(u),u@truth,sum(P[:,0]>=.5),sum(X.ptp(axis=1)>0) if hasattr(X,'ptp') else sum(np.ptp(X,axis=1)>0),len(set(map(tuple,(P>=.5).T)))])
    for rule in 'CH':
     for policy in ['row','wide']:
      for name,b in [('10%',len(u)//10),('20%',len(u)//5),('30%',3*len(u)//10),('30 calls',30)]:
        x=test(X,u,rule,policy=='wide',b,False)
        exact=test(X,u,rule,policy=='wide',b,True)
        audit.append([mode,tag,rule,policy,name,*x,*exact])
        if not matched:
            r=checks.pop((tag,rule,policy,name));assert (int(x[0]!=None),x[1])==(int(r['honest']),int(r['passed']))
assert not checks and dev<5.1e-9
for name,header,rr in [('bike12','target quarter median n positive eligible eligible_positive calendar_positive disagreements unique_models',results),('audit12','target quarter rule query budget calls passed exact_calls exact_passed',audit),('scores12','target quarter date positive eligible calendar weather both polynomial',pred)]:
    with (out/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(header.split());w.writerows(rr)
print('Maximum score error',dev,'differences',sum(t[5:7]!=t[7:] for t in audit))
for mode in ['original','matched']:
    print(mode,np.array([t[3:] for t in results if t[0]==mode]).sum(0))
    for rule in 'CH':
        print(rule,[sum(t[8] for t in audit if t[0]==mode and t[2:5]==[rule,p,'10%']) for p in ['row','wide']])
