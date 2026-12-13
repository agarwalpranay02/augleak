"""Counterbalanced validation experiment. Input layouts are produced by replicate.py and external.py."""
import argparse, hashlib, json, os, sys, time
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='2'
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from replicate import make_panels,load_panel
from ridge_panels import classify

def sha(b): return hashlib.sha256(b).hexdigest()

def cpu_features(src, ds, key, j):
    feats={}
    for m in ['dinov2_s14','clip_b32']:
        a=np.load(src/f'{key[:16]}_{m}_{j}.npy',allow_pickle=False)
        assert a.shape[0]==2100 and np.isfinite(a).all()
        a=a.astype('d')
        feats[m]=a/np.linalg.norm(a,axis=1,keepdims=True)
    return feats

def model():
    layers=[]
    width=3
    for c in (32,64,128):
        layers.extend([nn.Conv2d(width,c,3,padding=1,bias=False),nn.BatchNorm2d(c),nn.ReLU(),
                       nn.MaxPool2d(2)])
        width=c
    return nn.Sequential(*layers,nn.AvgPool2d(2),nn.Flatten(),nn.Linear(512,10))

def cnn(x,y,train,seed,extra):
    torch.manual_seed(seed)
    order=torch.Generator(device='cuda').manual_seed(seed+10000)
    net=model().cuda().to(memory_format=torch.channels_last)
    opt=torch.optim.AdamW(net.parameters(),lr=.003,weight_decay=.01,fused=True)
    schedule=torch.optim.lr_scheduler.CosineAnnealingLR(opt,T_max=20)
    a=x[train]
    b=y[train]
    idx=torch.arange(32,device='cuda')
    rows=torch.arange(150,device='cuda')[:,None,None]
    if extra: padded=F.pad(a,(4,4,4,4),mode='reflect').permute(0,2,3,1)
    history=[]
    result={}
    for epoch in range(1,21):
        net.train()
        costs=[]
        for k in torch.randperm(1500,generator=order,device='cuda').split(150):
            if extra:
                offsets=torch.randint(0,9,(2,150,1,1),device='cuda')
                xx=torch.where(torch.rand(150,1,1,device='cuda')<.5,idx,31-idx)
                batch=padded[k[:,None,None],idx[None,:,None]+offsets[0],xx+offsets[1]].permute(0,3,1,2)
            else:batch=a[k]
            opt.zero_grad(set_to_none=True)
            with torch.autocast('cuda',dtype=torch.float16):
                logits=net(batch.contiguous(memory_format=torch.channels_last))
                loss=F.cross_entropy(logits,b[k])
            loss.backward()
            opt.step()
            costs.append(loss.detach())
        schedule.step()
        history.append(round(float(torch.stack(costs).mean()),7))
        if epoch in (5,10,20):
            net.eval()
            with torch.no_grad():
                logits=net(x[1800:].contiguous(memory_format=torch.channels_last))
                assert torch.isfinite(logits).all()
                result[('aug' if extra else 'plain')+str(epoch)]=logits.argmax(1).cpu().tolist()
    assert np.isfinite(history).all()
    return result,history

def run():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ['root','cifar','euro','out']:ap.add_argument('--'+k,type=Path,required=True)
    args=ap.parse_args()
    assert torch.cuda.is_available()
    torch.set_num_threads(2)
    torch.backends.cudnn.benchmark=False
    torch.backends.cudnn.deterministic=True
    args.out.mkdir(exist_ok=True,parents=True)
    plan=Path(__file__).with_name('PLAN.md')
    protocol=sha(plan.read_bytes().replace(b'\r\n',b'\n'))
    panels=make_panels(args.root)
    label=np.repeat(np.arange(10),30)
    y=np.r_[np.repeat(np.arange(10),120),np.tile(label,3)]
    cy=torch.tensor(y,dtype=torch.long,device='cuda')
    start=time.monotonic()
    print('GPU',torch.cuda.get_device_name(),torch.__version__,protocol,flush=True)
    for ds,src in [('cifar',args.cifar),('euro',args.euro)]:
        key=sha(json.dumps(panels).encode()) if ds=='cifar' else json.loads((src/'data.json').read_bytes())['manifest']
        for j in range(10):
            path=args.out/f'{ds}_{j}.json'
            seed=164000+j+100*(ds=='euro')
            spec=dict(dataset=ds,panel=j,seed=seed,manifest=key,plan=protocol,code=sha(Path(__file__).read_bytes().replace(b'\r\n',b'\n')))
            if path.exists():
                assert json.loads(path.read_bytes())['spec']==spec
                continue
            t=time.monotonic()
            imgs=load_panel(args.root,panels[j],9000000+2000*j) if ds=='cifar' else np.load(src/f'images_{j}.npy')
            assert len(imgs)==2100
            x=torch.tensor(imgs,device='cuda').permute(0,3,1,2).float()/255
            if x.shape[-1]==64:x=F.avg_pool2d(x,2)
            x=(x-.5)/.25
            feats=cpu_features(src,ds,key,j)
            arms=[]
            for arm in (0,1):
                replace=np.where((np.arange(300)%30)//10==arm)[0]
                train=np.arange(1500)
                train[1200+replace]=1500+replace
                assert np.array_equal(y[train],y[:1500])
                assert all(k%30<20 for k in replace)
                pred={}
                history={}
                for extra in (False,True):
                    p,h=cnn(x,cy,torch.tensor(train,device='cuda'),seed,extra)
                    pred.update(p)
                    history[str(extra)]=h
                for m,feat in feats.items():
                    a,b=feat[train],feat[1800:]
                    top=np.argsort(-(b@a.T),axis=1,kind='stable')[:,:5]
                    for k in (1,5):
                        vote=y[train][top[:,:k]]
                        n=(vote[:,:,None]==vote[:,None,:]).sum(2)
                        pred[f'{m}_k{k}']=vote[np.arange(300),n.argmax(1)].tolist()
                    for lam in (.1,1,10):
                        pred[f'{m}_r{lam}']=classify(a,b,y[train],lam).tolist()
                arms.append(dict(exposed=arm,predictions=pred,losses=history))
            out=dict(spec=spec,arms=arms,device=torch.cuda.get_device_name(),torch=torch.__version__,seconds=time.monotonic()-t)
            tmp=path.with_suffix('.part')
            tmp.write_text(json.dumps(out,allow_nan=False))
            tmp.replace(path)
            print(ds,j+1,'/10',round(out['seconds'],1),'seconds, elapsed',round(time.monotonic()-start,1),flush=True)
if __name__=='__main__':run()

