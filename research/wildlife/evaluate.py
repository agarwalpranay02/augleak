"""Score the fixed protocol from archived logits. No GPU or images needed."""
from prepare import root,np,sha,split
import csv,json,sys
models=['resnet','mobile','dino']
menu={'final':[3,4,5],'ce':[3,4,5],'cnn':[3,4],'all':[0,1,2,3,4,5],'resnet':[3],'mobile':[4],'dino':[5]}
folder=root/'fits'
meta=json.loads((root/'manifest.json').read_bytes())
rec=meta['records']
y=np.array([v['label'] for v in rec])
lock=json.loads((folder/'lock.json').read_bytes())
assert sha(root/'train270.py')==lock['script'] and sha(root/'manifest.json')==lock['manifest']
assert sha(root/'DESIGN.md')==meta['design'] and sha(root/'prepare.py')==meta['prepare']
assert meta['split']==split(rec)
assert sorted(t for x in meta['split'][::3] for t in x['test'])==list(range(800))
assert len(set(t['event'] for t in rec))==900
assert len(set(h[1] for v in rec for h in v['digests']))==1700
assert not {v['camera'][0] for v in rec[:800]}&{v['camera'][0] for v in rec[800:]}
def write(name,rows):
 p=root/(name+'.csv')
 with p.open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def logits(i):
 with np.load(folder/f'fit{i:03}.npz') as z:return z['logits'].astype(float)
def choose():
 rows=[];profiles=[]
 assert len(list(folder.glob('fit*.npz')))==270
 token=sha(folder/'lock.json')
 weights={}
 for i in range(90):
    f=i//9;s=meta['split'][3*f+i%3]
    arrays=[]
    for j in range(3):
        k=i*3+j
        with np.load(folder/f'fit{k:03}.npz') as z:
            assert str(z['token'])==token and int(z['fold'])==f and int(z['seed'])==18341+i//3%3 and int(z['arm'])==i%3 and str(z['model'])==models[j]
            assert str(z['weight'])==weights.setdefault(j,str(z['weight']))
            assert len(z['loss'])==8 and np.all(np.isfinite(z['loss'])) and np.min(z['change'])>0
            profiles.append(dict(index=k,fold=f,seed=18341+i//3%3,arm=i%3,model=models[j],seconds=float(z['seconds']),memory=int(z['peak']),parameters=int(z['params']),head=float(z['change'][1]),backbone=float(z['change'][0]),first=float(z['loss'][0]),last=float(z['loss'][-1])))
            v=z['logits'][:,:320].astype(float)
            assert v.shape==(2,320,10) and np.isfinite(v).all()
            arrays.append(v)
    v=np.stack(arrays,axis=1).reshape(6,320,10)
    for h,b in enumerate('AB'):
        a=v[:,h*160:(h+1)*160]
        t=y[s[b]]
        assert np.all(np.bincount(t)==16)
        hit=(a.argmax(2)==t).sum(1)
        ce=(np.logaddexp.reduce(a,axis=2)-a[:,np.arange(160),t]).mean(1)
        for key,ix in menu.items():
            score=-ce if key=='ce' else hit
            w=np.array(ix)[score[ix]==score[ix].max()]
            rows.append(dict(pool=i,menu=key,block=b,winners=''.join(map(str,w)),correct=hit[w].mean(),criteria=score[w[0]]))
 write('timing',profiles);write('choices',rows)
 print('Committed choices',sha(root/'choices.csv'),flush=True)
def basic(x):return np.round(np.mean(x),6)
def score():
 rows=list(csv.DictReader(open(root/'choices.csv')))
 assert len(rows)==1260
 ids={(int(r['pool']),r['menu'],r['block']):[int(x) for x in r['winners']] for r in rows}
 val={(int(r['pool']),r['menu'],r['block']):float(r['correct'])*100/160 for r in rows}
 totals=[];sources=[];est=[]
 for i in range(0,90,3):
    fold=i//9;seed=18341+i//3%3
    te=meta['split'][fold*3]['test']
    q=y[te+list(range(800,900))]
    assert np.all(np.bincount(q[:80])==8)
    hit={}
    for g in range(i,i+3):
        z=np.stack([logits(3*g+j)[:,320:] for j in range(3)],axis=1).reshape(6,180,10)
        assert np.isfinite(z).all()
        hit[g]=100.*(z.argmax(2)==q)
    for key in menu:
        win=lambda arm,b:ids[i+arm,key,b]
        pick=lambda arm,b:hit[i+arm][win(arm,b)].mean(0)
        cl=(pick(1,'B')+pick(2,'A'))/2
        ex=(pick(1,'A')+pick(2,'B'))/2
        zero=(pick(0,'A')+pick(0,'B'))/2
        gap=pick(0,'A')-pick(0,'B')
        lift=(val[i+1,key,'A']-val[i+1,key,'B']+val[i+2,key,'B']-val[i+2,key,'A'])/2
        switch=lambda a:int(not set(win(a,'A'))&set(win(a,'B')))
        ties=sum(len(win(g,b))>1 for g in [1,2] for b in 'AB')
        for domain,j in [('event',slice(0,80)),('camera',slice(80,None))]:
            totals.append(dict(menu=key,domain=domain,fold=fold,seed=seed,clean=cl[j].mean(),exposed=ex[j].mean(),cost=(cl-ex)[j].mean(),lift=lift,gap=gap[j].mean(),absolute=abs(gap[j].mean()),joint=(zero-ex)[j].mean(),switches=switch(1)+switch(2),ties=ties,control=switch(0)))
        if key=='final':
            for j,t in enumerate(te):
                sources.append(dict(event=t,fold=fold,seed=seed,label=int(y[t]),site=rec[t]['camera'][0],clean=cl[j],exposed=ex[j],cost=cl[j]-ex[j]))
 write('outcomes',totals);write('sourcecost',sources)
 for key in menu:
    for domain in ['event','camera']:
        a=[r for r in totals if r['menu']==key and r['domain']==domain]
        assert len(a)==30
        val={k:float(np.mean([r[k] for r in a])) for k in ['clean','exposed','cost','lift','gap','absolute','joint']}
        est.append(dict(menu=key,domain=domain,**val,**{k:sum(r[k] for r in a) for k in ('switches','ties','control')}))
        print(key,domain,{k:round(v,4) for k,v in val.items()},est[-1]['switches'],est[-1]['ties'])
 write('summary',est)
 a=np.array([r['cost'] for r in sorted(sources,key=lambda r:(r['event'],r['seed']))]).reshape(800,3)
 assert abs(a.mean()-est[0]['cost'])<1e-9
 rng=np.random.default_rng(418303)
 v=a.mean(1).reshape(10,80)
 boot=np.zeros(10000)
 for w in v:boot+=w[rng.integers(80,size=(10000,80))].mean(axis=1)/10
 sites=np.array([x['camera'][0] for x in rec[:800]])
 omit=np.array([a[sites!=t].mean() for t in np.unique(sites)])
 f=np.array([r['cost'] for r in totals if r['menu']=='final' and r['domain']=='event']).reshape(10,3)
 print('bootstrap',np.percentile(boot,[2.5,97.5]),'sites',len(omit),omit.min(),omit.max(),'seed',a.mean(0),'folds',f.mean(1))
 (root/'variation.json').write_text(json.dumps(dict(interval=np.percentile(boot,[2.5,97.5]).tolist(),sites=omit.tolist(),seed=a.mean(0).tolist(),folds=f.mean(1).tolist()),indent=2))
if __name__=='__main__':
 if sys.argv[-1]!='score':choose()
 if sys.argv[-1]!='choose':score()
