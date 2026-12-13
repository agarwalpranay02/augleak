from pathlib import Path
import numpy as np,json,csv
from scipy.stats import t
from statistics import mean
e=Path(__file__).resolve().parent
rows=list(csv.DictReader((e/'statistics/panels.csv').open()))
for ds,folder,nc in [('flowers','runs',5),('svhn','street',10)]:
    dif=[]
    for j in range(10):
        scores=[]
        for i in [0,1]:
            z=json.loads((e/folder/f'{ds}_{j}_{i}.json').read_bytes())
            pred=np.array(list(z['pred'].values())).reshape(3,nc,3,-1)
            rates=(pred==np.arange(nc)[None,:,None,None]).mean((1,3))*100
            win=rates[:,:2]==rates[:,:2].max(0)
            choice=win.T@rates[:,2]/win.sum(0)
            scores.append([choice[1-i],choice[i],np.diff(choice)[0]*(1-2*i),(rates[:,i]-rates[:,1-i]).mean(),int(not win.all(1).any()),int(win.sum(0).max()>1)])
        result=np.mean(scores,axis=0);result[-2:]*=2
        row=next(r for r in rows if r['dataset']==ds and int(r['panel'])==j and r['model']=='pretrained')
        assert np.allclose([float(row[k]) for k in ['clean','exposed','cost','lift','switches','ties']],result)
        dif.append(result[2])
    samples=np.array(dif)
    print(ds,samples,mean(dif),t.ppf(.975,9)*np.std(dif,ddof=1)/np.sqrt(10))
print('Verified 4,500 Flowers and 18,000 SVHN decisions from model predictions')
