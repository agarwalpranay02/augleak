"""Reproduce the endpoint study from the sibling tracks source and a prepared cache."""
from pathlib import Path
import sys, os, argparse, time, json
os.environ['OPENBLAS_NUM_THREADS']='1'
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'tracks'))
from train import model,convert,save,torch,torchvision,F
from design import sha,blocks,np
JOBS=[(941001,84292),(941011,84291),(941001,84293),(941012,84291),(941001,84294),(941013,84291)]
def fit(name,seed,train,ev,x,y,arg):
    torch.manual_seed(seed)
    net,head,weight=model(name,43,arg)
    net.cuda()
    if name!='dino':net.to(memory_format=torch.channels_last)
    bb=[p for p in net.parameters() if p.requires_grad and all(p is not v for v in head.parameters())]
    opt=torch.optim.AdamW([dict(params=bb,lr=.00002 if name=='dino' else .0001),dict(params=head.parameters(),lr=.002)],weight_decay=.01,fused=True)
    sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,8)
    gen=torch.Generator(device='cuda').manual_seed(seed)
    tr=torch.tensor(x[train],device='cuda')
    target=torch.tensor(y[train],device='cuda',dtype=torch.long)
    torch.cuda.reset_peak_memory_stats()
    t=time.monotonic()
    losses=[]
    probe=max(bb,key=lambda p:p.numel())
    orig=probe.detach().clone()
    head0=head.weight.detach().clone()
    for epoch in range(1,9):
        net.train()
        items=[]
        for k in torch.randperm(len(tr),generator=gen,device='cuda').split(64):
            z=convert(tr[k]);opt.zero_grad(set_to_none=True)
            with torch.autocast('cuda',dtype=torch.bfloat16):
                loss=F.cross_entropy(net(z),target[k])
            loss.backward();opt.step()
            items.append(loss.detach()*len(k))
        sched.step()
        losses.append(float(sum(items)/len(tr)))
        assert np.isfinite(losses[-1])
        print(name,epoch,round(losses[-1],5),int(time.monotonic()-t),flush=True)
    diffs=[float((v.detach()-w).abs().max()) for v,w in [(probe,orig),(head.weight,head0)]]
    assert min(diffs)>0
    assert all(p.grad is not None for p in bb)
    del opt,sched
    net.eval()
    vals=[]
    with torch.no_grad():
        for start in range(0,len(ev),1536):
            part=torch.as_tensor(x[ev[start:start+1536]],device='cuda')
            with torch.autocast('cuda',dtype=torch.bfloat16):
                vals.extend(net(convert(z)).float() for z in part.split(96))
        logits=torch.cat(vals)
        assert logits.shape==(33006,43) and torch.isfinite(logits).all()
        pred=logits.argmax(1).byte().cpu().numpy()
        # Loss is needed only on validation. Save all validation logits for independent checks.
        v=logits[:20376].cpu().numpy()
        assert np.array_equal(pred[:20376],v.argmax(1))
    return dict(loss=losses,pred=pred,valid=v,weight=weight,elapsed=time.monotonic()-t,peak=torch.cuda.max_memory_allocated(),change=diffs,nparams=sum(p.numel() for p in bb))
def main():
    p=argparse.ArgumentParser()
    for k in ['cache','data']:p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--hub',type=Path,default=Path(torch.hub.get_dir()))
    p.add_argument('--out',type=Path,default=here/'runs')
    arg=p.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic=True
    torch.backends.cuda.matmul.allow_tf32=False
    r=arg.out
    r.mkdir(exist_ok=True,parents=True)
    source=here.parent/'tracks/runs'
    assert sha(arg.cache/'x84.npy')==json.loads((source/'source.json').read_bytes())['84']['sha']
    idx=np.load(source/'index.npz')
    info,y=idx['info'],idx['y']
    x=np.load(arg.cache/'x84.npy',mmap_mode='r')
    meta=dict(plan=sha(here/'PLAN.md'),driver=sha(here/'run.py'),design=sha(source.parent/'design.py'),train=sha(source.parent/'train.py'),index=sha(source/'index.npz'),source=sha(source/'source.json'),torch=torch.__version__,vision=torchvision.__version__,gpu=torch.cuda.get_device_name())
    print(meta,flush=True)
    for part,seed in JOBS:
        a=blocks(info,part)
        train=a[0,:,6:12].ravel()
        ev=np.concatenate([a[:,:,j:j+6].ravel() for j in (0,12,18,24)]+[np.arange(26640,39270)])
        assert len(np.unique(np.r_[ev,train]))==len(train)+len(ev)==34704
        for name in ['resnet','mobile','dino']:
            path=r/f'{part}_{seed}_{name}.npz'
            m=json.dumps(dict(meta,partition=part,seed=seed,name=name),sort_keys=True)
            if path.exists():
                old=json.loads(str(np.load(path)['meta']))
                if part==941001 and seed==84292 and name!='dino' and old['driver']==sha(here/'run_initial.py'):
                    old['driver']=meta['driver']
                assert json.dumps(old,sort_keys=True)==m
                continue
            print('start',path.name,flush=True)
            save(path,meta=m,**fit(name,seed,train,ev,x,y,arg))
            print('saved',path.name,flush=True)
            torch.cuda.empty_cache()
    print('DONE',flush=True)
if __name__=='__main__':main()
