"""Leave-one-panel-out estimates, timing reconciliation and Flowers replication curves."""
from pathlib import Path
import json,csv,numpy as np
here=Path(__file__).resolve().parent
root=here.parent
def read(f):return list(csv.DictReader((root/f).open()))
def write(name,rows):
 with (here/name).open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
for folder in ['transfer/patch','transfer/results','large/runs','large/street','finalstudy/runs','repeat/runs1','repeat/runs2']:
 times=[r['seconds'] for p in sorted((root/folder).glob('*.json')) if 'seconds' in (r:=json.loads(p.read_bytes()))]
 print(folder,len(times),round(sum(times),3),round(max(times),3))
rows=read('sensitivity/individual.csv')
out=[]
for ep in read('sensitivity/endpoints.csv'):
 r=[a for a in rows if (a['dataset'],a['pool'])==(ep['dataset'],ep['pool'])]
 assert len(r)==20
 costs=np.array([np.mean([float(a['cost']) for a in r if int(a['panel'])==i]) for i in range(10)])
 assert abs(costs.mean()-float(ep['cost']))<1e-8
 v=(costs.sum()-costs)/9
 out.append(dict(dataset=ep['dataset'],pool=ep['pool'],mean=costs.mean(),min_leave_out=v.min(),max_leave_out=v.max(),median=np.median(costs)))
 if ep['dataset']=='cifar': print(out[-1])
write('jackknife.csv',out)
base=read('finalstudy/architecture_mixtures.csv')
records=read('repeat/outcomes.csv')
result=[]
for run in range(3):
 rng=np.random.default_rng(510287+run)
 orders=rng.random((4096,500)).argsort(1)
 for arm in (0,1):
    folder=root/'repeat'/f'runs{run}' if run else root/'finalstudy/runs'
    columns=[]
    for model in ['dino','resnet','mobile']:
        obj=json.loads((folder/f'flowers_{model}_{arm}.json').read_bytes())
        y=np.array(obj['labels'])
        assert (y[:500]==y[500:1000]).all()
        columns.append(np.array(obj['logits']['8']).argmax(1)==y)
    a,b,t=np.split(np.array(columns,int).T,[500,1000])
    cl,ex=(a,b) if arm else (b,a)
    def score(x):
        mask=x==x.max(-1,keepdims=True)
        return mask@(100*t.mean(0))/mask.sum(-1)
    d=(ex-cl)[orders].cumsum(1,dtype=np.int16)
    r=[u for u in base if u['pool']=='final' and u['dataset']=='flowers' and int(u['arm'])==arm]
    for u in r:
        k=int(u['k']);s=cl.sum(0)
        mean=float((score(s)-score(s+d[:,k-1])).mean()) if k else 0.
        if run==0:mean=float(u['cost'])
        if k==500:
            row,=[z for z in records if z['dataset']=='flowers' and z['criterion']=='accuracy' and int(z['pool'])==3 and int(z['run'])==run and z['arm']=='AB'[arm]]
            assert abs(float(row['cost'])-mean)<1e-8
        result.append(dict(run=run,arm=arm,percent=int(u['percent']),cost=mean))
assert len(result)==54
write('flowers.csv',result)
for x in (50,80,100):
 print(x,[np.mean([r['cost'] for r in result if r['percent']==x and r['run']==j]) for j in range(3)])
