"""Exploratory decomposition of the primary cost, holding the selected rules fixed."""
from score import sets, write, here
import numpy as np

def decompose():
    rows=[]
    for pool,rep,arm,names,p,y in sets(False):
        if pool!='all6':
            continue
        hit=p==y
        val=hit[:,:5094].reshape(len(names),3,1698).sum(axis=2)
        selected=val==val.max(axis=0)
        weights=selected/selected.sum(axis=0)
        delta=(weights.sum(axis=1)-3*weights[:,arm])/2
        diff=100*(delta@hit[:,5094:].astype(float))
        labels=y[5094:]
        n=np.bincount(labels)
        assert len(n)==43 and min(n)>0
        cost=np.bincount(labels,weights=diff)/n
        assert abs(cost@n/len(labels)-diff.mean())<1e-9
        rows.append(cost)
    assert len(rows)==30
    costs=np.array(rows).mean(axis=0)
    raw=n*costs/n.sum()
    drop=(raw.sum()-raw)/(1-n/n.sum())
    write(here/'classes.csv',[dict(label=i,n=int(n[i]),cost=costs[i],
         weighted_contribution=raw[i],uniform_contribution=costs[i]/43,
         cost_without_class=drop[i]) for i in range(43)])
    print('weighted, uniform',raw.sum(),costs.mean())
    print('positive, zero, negative',sum(costs>0),sum(costs==0),sum(costs<0))
    print('omitting one class',drop.min(),drop.max())
    print('5 most frequent',n[np.argsort(-n)[:5]],raw[np.argsort(-n)[:5]].sum())

if __name__=='__main__':
    decompose()
