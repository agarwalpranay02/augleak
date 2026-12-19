"""Recompute all refit choices from predictions. Needs NumPy only."""
from pathlib import Path
import csv, json, sys
import numpy as np
here=Path(__file__).resolve().parent
tracks=here.parent/'tracks'
sys.path.insert(0,str(tracks))
from design import blocks,sha
jobs=[(941001,s) for s in range(84292,84295)]+[(p,84291) for p in range(941011,941014)]
models=('resnet','mobile','dino')
def load(part,seed):
    idx=np.load(tracks/'runs/index.npz')
    a=blocks(idx['info'],part)
    train=a[0,:,6:12].ravel()
    valid=np.stack([a[:,:,j:j+6] for j in (0,12,18,24)])
    assert not np.intersect1d(train,valid).size and np.unique(valid).size==20376
    labels=idx['y'][valid]
    assert (labels==labels[0,0,:,0][None,None,:,None]).all()
    assert set(labels.ravel())==set(range(43))
    count=np.bincount(labels[0,0,:,0])
    assert sum(count)==283
    preds=[];logits=[];runtime=[]
    for name in models:
        with np.load(here/'runs'/f'{part}_{seed}_{name}.npz',allow_pickle=False) as d:
            meta=json.loads(str(d['meta']))
            assert (meta['name'],meta['partition'],meta['seed'])==(name,part,seed)
            runner=here/'run.py'
            if part==941001 and seed==84292 and name!='dino' and meta['driver']==sha(here/'run_initial.py'):
                runner=here/'run_initial.py'
            for k,f in dict(driver=runner,plan=here/'PLAN.md',design=tracks/'design.py',train=tracks/'train.py',index=tracks/'runs/index.npz',source=tracks/'runs/source.json').items():
                assert meta[k]==sha(f),k
            assert d['change'].min()>0 and d['loss'].shape==(8,) and np.isfinite(d['loss']).all()
            assert d['pred'].shape==(33006,) and d['pred'].max()<43
            assert d['valid'].shape==(20376,43) and np.isfinite(d['valid']).all()
            assert np.array_equal(d['valid'].argmax(-1),d['pred'][:20376])
            assert str(d['weight'])==str(np.load(tracks/'runs'/f'{name}_0.npz')['weight'])
            preds.append(d['pred'])
            logits.append(d['valid'].astype(np.float64))
            runtime.append(dict(part=part,seed=seed,model=name,seconds=float(d['elapsed']),peak=int(d['peak']),params=int(d['nparams']),backbone_change=float(d['change'][0]),head_change=float(d['change'][1]),**{f'loss{i+1}':float(v) for i,v in enumerate(d['loss'])}))
    pred=np.stack(preds)
    hit=(pred[:,:20376].reshape(3,4,3,283,6)==labels)
    test=100*(pred[:,20376:]==idx['y'][26640:]).mean(1)
    log=np.stack(logits)
    nll=np.logaddexp.reduce(log,axis=-1)-log[:,np.arange(labels.size),labels.ravel()]
    return hit,nll.reshape(hit.shape),test,labels[0,0,:,0],runtime
def write(name,rows):
    with (here/(name+'.csv')).open('w',encoding='ascii',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def score():
    report=[];by_model=[];timing=[]
    for part,seed in jobs:
        hit,nll,test,classes,runtime=load(part,seed)
        timing+=runtime
        for j,view in enumerate(['initial','extra1','extra2','extra3','pooled']):
            sel=[j] if j<4 else list(range(4))
            h=hit[:,sel]
            counts=h.sum(axis=(1,3,4))
            acc=100*counts/(len(sel)*1698)
            bal=100*(h.mean(axis=(1,4))/np.bincount(classes)[classes]).sum(-1)/43
            ce=nll[:,sel].mean(axis=(1,3,4))
            label=dict(series='seed' if part==941001 else 'split',part=part,seed=seed,view=view)
            for i,m in enumerate(models):
                by_model.append(dict(**label,model=m,test=test[i],**{f'{metric}{b}':a[i,b] for metric,a in [('correct',counts),('accuracy',acc),('balanced',bal),('logloss',ce)] for b in range(3)}))
            for metric,crit in [('accuracy',counts),('balanced',bal),('logloss',-ce)]:
                w=abs(crit-crit.max(0))<1e-10
                v=(test[:,None]*w).sum(0)/w.sum(0)
                tag=lambda b:''.join(c for c,flag in zip('RMD',w[:,b]) if flag)
                rank=sorted(crit[:,0])
                report.append(dict(**label,metric=metric,exposed=tag(0),clean1=tag(1),clean2=tag(2),
                    margin=rank[2]-rank[1],disjoint1=int(not any(w[:,0]&w[:,1])),disjoint2=int(not any(w[:,0]&w[:,2])),
                    lift=(acc[:,0]-acc[:,1:].mean(1)).mean(),clean_test=v[1:].mean(),exposed_test=v[0],gap=abs(v[1]-v[2]),cost=v[1:].mean()-v[0]))
    assert len(report)==90 and len(by_model)==90 and len(timing)==18
    write('choices',report);write('candidates',by_model);write('timing',timing)
    for series in ['seed','split']:
        for metric in ['accuracy','balanced','logloss']:
            for view in ['initial','extra1','extra2','extra3','pooled']:
                rows=[r for r in report if (r['series'],r['view'],r['metric'])==(series,view,metric)]
                assert len(rows)==3
                if metric=='accuracy' or view in ('initial','pooled'):
                    print(series,metric,view,[r['exposed']+'/'+r['clean1']+'/'+r['clean2'] for r in rows],np.round([r['cost'] for r in rows],3),round(np.mean([r['cost'] for r in rows]),3))
if __name__=='__main__':score()
