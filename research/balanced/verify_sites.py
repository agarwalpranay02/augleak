"""Alternative replay using per-item decisions and integer correct counts."""
from pathlib import Path
import csv,json
from collections import Counter
from statistics import mean
import numpy as np
from scipy.stats import t
base=Path(__file__).resolve().parent
def check(repeated=False):
    folder='repeat' if repeated else 'fits'
    first=18454 if repeated else 18451
    prefix='repeat_' if repeated else ''
    rec=json.loads((base/'manifest.json').read_bytes())['records']
    assert Counter(r['role'] for r in rec)==dict(C=270,U=360,A=90,B=90,DA=90,DB=90,T=90)
    assert len({r[k] for r in rec for k in ['first_sha','last_sha'] if k in r})==1260
    val=[r for c in 'AB' for r in rec if r['role']==c]
    test=[r for r in rec if r['role']=='U']
    rows=list(csv.DictReader((base/(prefix+'decisions.csv')).open()))
    costs=[]
    for idx in range(9):
        data=[]
        for f in range(idx*3,idx*3+3):
            with np.load(base/folder/f'fit{f:03}.npz') as a:
                data.extend([z.tolist() for z in a['logits']])
        def correct(p,i,y):
            return int(max(range(3),key=p[i].__getitem__)==y)
        scores=[[sum(correct(p,i,val[i]['label']) for i in range(j,j+90)) for p in data] for j in (0,90)]
        if idx%3==1:scores.reverse()
        for menu,ids in [('all',range(6)),('final',[1,3,5])]:
            a,b=[max(ids,key=sc.__getitem__) for sc in scores]
            r,=[z for z in rows if z['menu']==menu and z['tie']=='first' and int(z['arm'])==idx%3 and int(z['seed'])==first+idx//3]
            assert (a,b)==(int(r['a']),int(r['b']))
            assert abs((scores[1][b]-scores[0][a])*100/90-float(r['lift']))<1e-8
            diff=[correct(data[a],270+i,o['label'])-correct(data[b],270+i,o['label']) for i,o in enumerate(test)]
            assert abs(100*mean(diff)-float(r['new']))<1e-8
            if menu=='all' and idx%3:costs.append(diff)
    for r in csv.DictReader((base/(prefix+'sites.csv')).open()):
        assert abs(float(r['cost'])-100*mean(v[i] for v in costs for i,e in enumerate(test) if e['site']==r['site']))<1e-8
    print('All 18 ordered selections and site contrasts agree')
    other=next(x/'wildlife' for x in base.parents if (x/'wildlife/signversion.csv').exists())
    g=list(csv.DictReader((other/'signversion.csv').open()))
    j=[mean(float(v['cost']) for v in g if v['pool']=='all' and int(v['rep'])==i) for i in range(10)]
    print('GTSRB',mean(j),t.interval(.95,9,loc=mean(j),scale=np.std(j,ddof=1)/np.sqrt(10)))
if __name__=='__main__':check();check(True)
