"""Exact sensitivity of the full-provenance winner to one membership error."""
from pathlib import Path
import numpy as np,json,csv
def check(root):
    rows=[]
    for ds in ('fashion','digit','svhn','path','flowers','cifar','euro'):
        for j in range(10):
            z=json.loads((root/'results'/f'{ds}_{j}.json').read_bytes())
            c,q=z['spec']['nc'],z['spec']['nq']
            group=np.tile(np.repeat([0,1,2],q//3),c)
            keep=group!=2
            for arm in (0,1):
                pred=z['pred'][arm]
                x=np.array([p for k,p in sorted(pred.items()) if 'knn' in k or 'ridge' in k])[:,keep]==np.repeat(np.arange(c),q)[keep]
                clean=(group[keep]!=arm).astype(int)
                original=x@clean
                target=original==original.max()
                single=original[:,None]+x*(1-2*clean)
                changed=np.any((single==single.max(0))!=target[:,None],axis=0)
                # Independent direct enumeration of every membership vector one flip away.
                for i in range(len(clean)):
                    alt=clean.copy();alt[i]=1-alt[i]
                    count=x@alt
                    assert bool(changed[i])!=np.array_equal(target,count==count.max())
                rows.append(dict(dataset=ds,panel=j,arm=arm,total=len(clean),flips_changing_winners=int(changed.sum()),stable=int(not changed.any())))
    with (root/'summary'/'stress.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
    for d in list(dict.fromkeys(r['dataset'] for r in rows))+['all']:
        print(d,*[sum(r[k] for r in rows if d in (r['dataset'],'all')) for k in ('stable','flips_changing_winners','total')])
if __name__=='__main__':check(Path(__file__).resolve().parent)
