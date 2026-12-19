"""Exploratory GTSRB scaling. Hold validation tracks fixed, vary training diversity and density."""
from pathlib import Path
import numpy as np, sys, json, csv, time, argparse
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'tracks'))
from design import sha
src=here.parent/'tracks'/'runs'
sizes=[(71,6),(283,6),(566,3),(566,6),(746,6)]
def design(info,seed):
    rng=np.random.default_rng(seed)
    q=[[] for _ in range(3)];reserve=[]
    for c in range(43):
        t=np.unique(info[info[:,0]==c,1])
        k=max(1,len(t)//12)
        for j,p in enumerate(rng.permutation(t)):
            ix=np.flatnonzero((info[:,0]==c)&(info[:,1]==p))
            assert len(ix)==30
            (q[j%3] if j<3*k else reserve).append(rng.permutation(ix))
    a=np.array(q);r=rng.permutation(np.array(reserve))
    assert a.shape==(3,71,30) and r.shape==(675,30)
    assert np.unique(np.r_[a.reshape(-1),r.reshape(-1)]).size==26640
    assert (info[a,0]==info[a[0],0]).all()
    ev=np.r_[a[:,:,:6].ravel(),np.arange(26640,39270)]
    for arm in range(3):
        for n,v in sizes:
            tr=np.r_[a[arm],r[:n-71]][:,6:6+v].ravel()
            assert len(tr)==n*v and not np.intersect1d(ev,tr).size
            assert np.unique(info[tr,:2],axis=0).shape[0]==n
            yield arm,n,v,tr,ev
def train(arg):
    from train import torch,nn,model,forward,F,rules,save,torchvision
    torch.set_num_threads(2);torch.backends.cudnn.deterministic=True
    torch.backends.cuda.matmul.allow_tf32=False
    path=arg.cache/'x112.npy'
    assert sha(path)==json.loads((src/'source.json').read_bytes())['112']['sha']
    x=np.load(path,mmap_mode='c')
    idx=np.load(src/'index.npz')
    for name in ('resnet','mobile'):
        start=time.monotonic()
        net,_,weight=model(name,43,arg)
        if name=='resnet':net.fc=nn.Identity()
        else:net.classifier=nn.Identity()
        net.eval().cuda().to(memory_format=torch.channels_last)
        f=F.normalize(forward(net,x),dim=1)
        del net
        p=[]
        for seed in range(942001,942011):
            p.append([rules(f,t,e,idx['y']) for a,n,v,t,e in design(idx['info'],seed)])
            print(name,seed,time.monotonic()-start,flush=True)
        save(here/(name+'.npz'),pred=np.asarray(p),weight=weight,script=sha(Path(__file__)),seconds=time.monotonic()-start,torch=str(torch.__version__),vision=str(torchvision.__version__),train=sha(src.parent/'train.py'))
        del f
def score():
    idx=np.load(src/'index.npz')
    arrays=[]
    for name in ('resnet','mobile'):
        z=np.load(here/(name+'.npz'))
        assert str(z['script'])==sha(Path(__file__)) and str(z['train'])==sha(src.parent/'train.py')
        arrays.append(z['pred'])
        print(name,'elapsed',float(z['seconds']))
    pred=np.concatenate(arrays,2)
    assert pred.shape==(10,15,10,13908) and pred.max()<43
    rows=[]
    for i,seed in enumerate(range(942001,942011)):
        for j,(arm,n,v,tr,ev) in enumerate(design(idx['info'],seed)):
            h=(pred[i,j]==idx['y'][ev])
            val=h[:,:1278].reshape(10,3,426).sum(2)
            test=h[:,1278:].mean(1)*100
            bal=np.mean([h[:,1278:][:,idx['y'][26640:]==c].mean(1)*100 for c in range(43)],axis=0)
            w=val==val.max(0)
            weights=w/w.sum(0)
            d=weights.mean(1)*1.5-weights[:,arm]*1.5
            ex=test@weights[:,arm]
            cl=np.delete(test@weights,arm).mean()
            assert abs((cl-ex)-test@d)<1e-9
            nn=weights[[0,1,5,6]].sum(0)
            rows.append(dict(seed=seed,arm=arm,tracks=n,views=v,clean=cl,exposed=ex,cost=cl-ex,balanced=bal@d,nn_clean=np.delete(nn,arm).mean(),nn_exposed=nn[arm]))
    with (here/'scale.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    for n,v in sizes:
        z=[r for r in rows if (r['tracks'],r['views'])==(n,v)]
        costs=np.array([r['cost'] for r in z]).reshape(10,3).mean(1)
        print(n,v,*[round(np.mean([r[k] for r in z]),4) for k in list(rows[0])[4:]],'range',costs.min(),costs.max())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cache',type=Path);p.add_argument('--data',type=Path)
    a=p.parse_args()
    if a.cache:train(a)
    score()
