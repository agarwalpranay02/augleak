"""Rebuild choices without test labels, then score paired predictions by held-out site."""
import csv,json,hashlib
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()
def run(repeated=False):
    folder=root/('repeat' if repeated else 'fits')
    first=18454 if repeated else 18451
    meta=json.loads((root/'manifest.json').read_bytes()); rec=meta['records']
    lock=json.loads((folder/'lock.json').read_bytes())
    assert lock['manifest']==sha(root/'manifest.json') and meta['design']==sha(root/'DESIGN.md')
    assert lock['script']==sha(root/('train_repeat.py' if repeated else 'train_sites.py'))
    if repeated:assert lock['plan']==sha(root/'REPEAT.md')
    assert len(rec)==len(set(r['event'] for r in rec))==1080
    assert len(set(r['site'] for r in rec))==60
    by=lambda key:[r for r in rec if r['role']==key]
    for s in set(r['site'] for r in rec):
        for y in range(3):
            c=[r for r in rec if r['site']==s and r['label']==y]
            assert len(c)==len(set(r['date'] for r in c))
            assert sorted(r['role'] for r in c) in [sorted(['A','B','DA','DB','C','C','C','T']),['U']*4]
    assert set(r['site'] for r in by('U')).isdisjoint(r['site'] for r in rec if r['role']!='U')
    rows=sum([by(c) for c in 'ABTU'],[])
    assert len(rows)==630
    tim=[];peak=[];choices=[]
    for i in range(9):
        pred=[]
        for m,name in enumerate(['resnet','mobile','dino']):
            with np.load(folder/f'fit{3*i+m:03}.npz') as z:
                assert str(z['token'])==sha(folder/'lock.json') and str(z['model'])==name
                assert z['seed']==first+i//3 and z['arm']==i%3
                assert min(z['change'])>0 and np.isfinite(z['logits']).all()
                pred.extend(z['logits'].argmax(-1))
                tim.append(float(z['seconds']));peak.append(float(z['peak'])/2**20)
        pred=np.array(pred)
        for menu,ids in [('all',[0,1,2,3,4,5]),('final',[1,3,5])]:
            scores=(pred[ids,:180]==[r['label'] for r in rows[:180]]).reshape(len(ids),2,90).sum(-1)
            for policy in ['first','average']:
                choose=lambda j:np.array(ids)[np.flatnonzero(scores[:,j]==scores[:,j].max())[:1 if policy=='first' else None]]
                a,b=choose(0),choose(1)
                if i%3==1:a,b=b,a
                lift=(scores.max(0)[int(i%3!=1)]-scores.max(0)[int(i%3==1)])*100/90
                choices.append((menu,policy,i,a,b,lift,pred[:,180:]))
    out=[];sitecost=[]
    for menu,policy,i,a,b,lift,pred in choices:
        hit=(pred==[r['label'] for r in rows[180:]])*100.
        diff=hit[a].mean(0)-hit[b].mean(0)
        sites=list(dict.fromkeys(r['site'] for r in by('U')))
        costs=np.array([diff[90:][[r['site']==s for r in by('U')]].mean() for s in sites])
        if menu=='all' and policy=='first' and i%3:sitecost.append(costs)
        out.append(dict(menu=menu,tie=policy,seed=first+i//3,arm=i%3,a='/'.join(map(str,a)),b='/'.join(map(str,b)),switch=int(not np.array_equal(a,b)),lift=lift,same=diff[:90].mean(),new=diff[90:].mean(),clean=hit[a,90:].mean(),exposed=hit[b,90:].mean()))
    for m in ['all','final']:
        for p in ['first','average']:
            sel=[x for x in out if x['menu']==m and x['tie']==p]
            for ctrl in [False,True]:
                sub=[x for x in sel if (x['arm']==0)==ctrl]
                print(m,p,'control' if ctrl else 'swap',sum(x['switch'] for x in sub),*[round(np.mean([x[k] for x in sub]),4) for k in ['lift','same','new','clean','exposed']],round(np.mean([abs(x['new']) for x in sub]),4))
    v=np.mean(sitecost,0)
    print('site interval',np.percentile(np.random.default_rng(601).choice(v,(10000,len(v))).mean(1),[2.5,97.5]),'loo',min((sum(v)-v)/29),max((sum(v)-v)/29),'seed',np.array(sitecost).reshape(3,-1).mean(1))
    print('seconds',np.array(tim).reshape(-1,3).sum(0),'peak MiB',np.array(peak).reshape(-1,3).max(0))
    print('individual',[(r['a'],r['b'],round(r['new'],3)) for r in out if r['menu']=='all' and r['tie']=='first'])
    for file,data in [('decisions',out),('sites',[dict(site=s,cost=d) for s,d in zip(sites,v)])]:
        with (root/(('repeat_' if repeated else '')+file+'.csv')).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
if __name__=='__main__':
    run()
    if (root/'repeat').exists():run(True)
