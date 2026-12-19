"""Same fitted panels, fixed hidden membership. Budgets use synthetic time units."""
from pathlib import Path
import csv, json, numpy as np, time
from solver import assess
here=Path(__file__).resolve().parent
def panels():
 for ds in ('cifar','euro','fashion','digit','svhn','path','flowers'):
    for j in range(10):
        z=json.loads((here.parent/'transfer/results'/f'{ds}_{j}.json').read_bytes())
        c,q=z['spec']['nc'],z['spec']['nq']
        ix=np.arange(c*q);g=ix//q;group=ix%q//(q//3)
        preds=[]
        for arm in range(3):
            p=z['pred'][arm]
            keys=sorted(k for k in p if 'knn' in k or 'ridge' in k)
            assert len(keys)==10
            x=np.stack([np.array(p[k])==g for k in keys],1).astype(int)
            preds.append(x)
        yield ds,j,c,g,group,preds

def write(name,rows):
 with (here/(name+'.csv')).open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def neutral():
 rows=[]
 for ds,j,c,g,h,xx in panels():
    def scores(x):
        t=x[h==2].mean(0)*100
        def win(a):
            v=x[h==a].sum(0)
            return v==v.max()
        a,b=win(0),win(1)
        return t[a].mean(),t[b].mean(),int(not (a&b).any()),int(max(sum(a),sum(b))>1)
    u,v,w=map(scores,xx)
    gap=w[0]-w[1]
    rows.append(dict(ds=ds,panel=j,cost=(u[1]+v[0]-u[0]-v[1])/2,gap=gap,absolute=abs(gap),joint=(w[0]+w[1]-u[0]-v[1])/2,exposed_switch=u[2]+v[2],control_switch=w[2],exposed_tie=u[3]+v[3],control_tie=w[3]))
 write('neutral',rows)
 for d in dict.fromkeys(t['ds'] for t in rows):
    print(d,[round(np.mean([t[k] for t in rows if t['ds']==d]),4) for k in list(rows[0])[2:]],flush=True)

def run():
 t=time.perf_counter()
 rows=[]
 for ds,j,c,g,h,xx in panels():
    for i in (0,1):
        x=xx[i][h<2];y=(h[h<2]!=i).astype(int);s=g[h<2]
        a=y@x; m=len(x);k=m//(2*c)
        assert (np.bincount(s,weights=y)==k).all()
        rng=np.random.default_rng(77321+j*2+i+100*c+sum(map(ord,ds)))
        cost=rng.choice([1,2,4],size=m)
        priority=rng.random(m)
        u=x.sum(1);d=u*(x.shape[1]-u)
        for rule,score in [('random',u*0),('pairs',d),('price',d/cost)]:
            order=np.lexsort((priority,-score))
            for pct in (25,50,75,100):
                if pct==100 and rule!='price':continue
                q=order[4*np.cumsum(cost[order])<=pct//25*cost.sum()]
                report=np.full(m,-1);report[q]=y[q]
                for b in (1,2):
                    if b==2 and pct!=100:continue
                    last=np.array([-m,-m])
                    for mode,r in [('none',k),('loose',2),('total',0),('exact',0)]:
                        groups,limits=(np.zeros_like(s),[(m//2,m//2)]) if mode=='total' else (s,[(k-r,k+r)]*c)
                        res=assess(x,np.ones(m,int),report,groups,limits,b,1,100)
                        fixed=res['fixed'];one=len(res['winners'])>0;near=len(res['acceptable'])>0
                        assert (a[res['winners']]==a.max()).all()
                        assert (100*(a.max()-a[res['acceptable']])<=y.sum()).all()
                        assert not fixed or np.array_equal(res['winners'],np.flatnonzero(a==a.max()))
                        assert fixed<=one<=near
                        if mode!='loose':
                            assert np.all(np.array([fixed,one])>=last);last=np.array([fixed,one])
                        rows.append(dict(dataset=ds,panel=j,arm=i,policy=rule,budget=pct,mode=mode,b=b,checked=len(q),spent=cost[q].sum(),total=cost.sum(),fixed=int(fixed),one=int(one),near=int(near)))
    if j==9:print(ds,round(time.perf_counter()-t,2),flush=True)
 write('audit',rows)
 for b,pct in [(1,25),(1,50),(1,75),(1,100),(2,100)]:
    for rule in (['random','pairs','price'] if pct<100 else ['price']):
        print(b,pct,rule,[[sum(r[k] for r in rows if (r['b'],r['budget'],r['policy'],r['mode'])==(b,pct,rule,mode)) for k in ('fixed','one','near')] for mode in ('none','loose','total','exact')])
if __name__=='__main__':neutral();run()
