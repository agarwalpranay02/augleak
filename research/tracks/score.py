"""Rebuild comparisons from class decisions, including uniform tie-breaking."""
from design import *
import csv,itertools,sys
def write(path,rows):
 with path.open('w',newline='',encoding='ascii') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def testdata():
 idx=np.load(here/'runs/index.npz');info=idx['info'];y=idx['y']
 assert len(y)==39270 and np.array_equal(y[:26640],info[:,0])
 assert (np.unique(info[:,:2],axis=0,return_counts=True)[1]==30).all()
 return info,y
def read(name):
 r=here/'runs'
 f=np.load(r/(name+'.npz'),allow_pickle=False)
 m=json.loads(str(f['meta']))
 for k,path in [('script',here/'train.py'),('plan',here/'PLAN.md'),('design',here/'design.py'),('source',r/'source.json'),('index',r/'index.npz')]:assert m[k]==sha(path),k
 p=f['pred'];assert p.min()>=0 and p.max()<43
 if 'loss' in f.files:assert len(f['loss'])==8 and np.isfinite(f['loss']).all()
 return p
def sets(tuned=True):
 info,y=testdata()
 frozen=np.concatenate([read(k+'_fixed') for k in ['resnet','mobile']],axis=3)
 assert frozen.shape==(10,3,2,10,17724)
 names=[k+'-'+s for k in ['R','M'] for s in ['1NN','5NN','L0.1','L1','L10']]
 for rep in range(10):
  a=blocks(info,941001+rep);assert a.shape==(3,283,30)
  for arm in range(3):
   tr,ev=layout(a,arm);z=y[ev]
   assert np.array_equal(z[:1698],z[1698:3396]) and np.array_equal(z[:1698],z[3396:5094])
   for n,k in enumerate([6,24]):
    for s,ii in [('all',list(range(10))),('ridge',[2,3,4,7,8,9]),('nn',[0,1,5,6])]:
     yield s+str(k),rep,arm,[names[i] for i in ii],frozen[rep,arm,n,ii],z
   if rep==0 and tuned:
    preds=np.concatenate([read(f'{k}_{arm}') for k in ['resnet','mobile','dino']])
    tags=[k+str(ep) for k in 'RMD' for ep in [2,4,8]]
    for s,ii in [('final',[2,5,8]),('epochs',list(range(9)))]:
     yield s,rep,arm,[tags[i] for i in ii],preds[ii],z
def compare(pool,rep,arm,names,p,y):
 hit=p==y
 ids=[arm,(arm+1)%3,(arm+2)%3,3];m=1698
 acc=[];bal=[]
 for j in ids:
  sl=slice(j*m,(j+1)*m if j<3 else None)
  v=hit[:,sl];labels=y[sl];acc.append(100*v.mean(1))
  bal.append(100*(v@(1/np.bincount(labels)[labels]))/43)
 acc,bal=np.array(acc),np.array(bal)
 win=[np.flatnonzero(t==t.max()) for t in acc[:3]]
 bwin=[np.flatnonzero(abs(t-t.max())<1e-9) for t in bal[:3]]
 def scores(w=win,out=acc):return [out[-1,ids].mean() for ids in w]
 def cost(z):return (z[1]+z[2])/2-z[0]
 def join(w):return '+'.join(names[i] for i in w)
 v=scores();ex=v[0];clean=np.mean(v[1:])
 result=dict(pool=pool,seed=941001+rep,arm=arm,exposed=ex,clean=clean,cost=cost(v),sham=abs(v[1]-v[2]),
  lift=(acc[0]-acc[1:3].mean(0)).mean(),same=np.mean([np.array_equal(win[0],a) for a in win[1:]]),
  disjoint=np.mean([len(np.intersect1d(win[0],a))==0 for a in win[1:]]),first=cost(scores([a[:1] for a in win])),last=cost(scores([a[-1:] for a in win])),
  balanced_test=cost(scores(out=bal)),balanced_pick=cost(scores(bwin)),balanced_both=cost(scores(bwin,bal)),
  exp_pick=join(win[0]),clean1_pick=join(win[1]),clean2_pick=join(win[2]),clean1_test=v[1],clean2_test=v[2])
 part=[dict(pool=pool,seed=941001+rep,arm=arm,name=n,exposed=acc[0,i],clean1=acc[1,i],clean2=acc[2,i],test=acc[3,i]) for i,n in enumerate(names)]
 return result,part
def run(tuned):
 rows=[];candidates=[]
 for args in sets(tuned):
  r,cs=compare(*args)
  rows.append(r);candidates.extend(cs)
 summary=[];means=[]
 for pool in dict.fromkeys(r['pool'] for r in rows):
  group=[r for r in rows if r['pool']==pool]
  per=[dict(pool=pool,seed=t,cost=np.mean([r['cost'] for r in group if r['seed']==t])) for t in sorted(set(r['seed'] for r in group))]
  means.extend(per)
  a=[q['cost'] for q in per]
  margin=2.262157163*np.std(a,ddof=1)/np.sqrt(len(a)) if len(a)==10 else None
  result=dict(pool=pool,**{k:np.mean([r[k] for r in group]) for k in list(group[0])[3:15]})
  result.update(low=min(a),high=max(a),halfwidth=margin,positive=sum(x>1e-9 for x in a))
  summary.append(result)
  print(pool,' '.join(f'{k}={v:.3f}' for k,v in list(result.items())[1:] if v is not None))
 if tuned:
  assert len(rows)==186
  for name,part in [('choices',rows),('scores',candidates),('partitions',means),('summary',summary)]:write(here/(name+'.csv'),part)
if __name__=='__main__':run('--frozen' not in sys.argv)
