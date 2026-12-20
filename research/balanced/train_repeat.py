"""Matched training. No accuracy on the evaluation rows is computed here."""
import sys,os,time,json,argparse,platform,subprocess
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['XFORMERS_DISABLED']='1'
import torch,torchvision
from torch.nn import functional as F
from get_sites import root,np,sha
tracks=next(p/'tracks' for p in root.parents if (p/'tracks'/'train.py').exists())
sys.path.insert(0,str(tracks))
from train import model,convert
models=['resnet','mobile','dino']
def fit(name,arm,fold,seed,tr,yt,ev,opts):
 torch.manual_seed(seed)
 start=time.monotonic()
 net,head,weight=model(name,3,opts)
 net.cuda()
 if name!='dino':net.to(memory_format=torch.channels_last)
 bb=[p for p in net.parameters() if p.requires_grad and all(p is not x for x in head.parameters())]
 original=max(bb,key=lambda v:v.numel());v0=original.detach().clone();v1=head.weight.detach().clone()
 opt=torch.optim.AdamW([dict(params=bb,lr=.00002 if name=='dino' else .0001),dict(params=head.parameters(),lr=.002)],weight_decay=.01,fused=True)
 sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,8)
 g=torch.Generator(device='cuda').manual_seed(seed)
 torch.cuda.reset_peak_memory_stats()
 preds=[];losses=[]
 for epoch in range(8):
    net.train()
    losslist=[]
    for k in torch.randperm(450,generator=g,device='cuda').split(75):
        z=tr[k]
        flip=torch.rand((75,1,1,1),generator=g,device='cuda')<.5
        z=torch.where(flip,z.flip(-1),z).contiguous(memory_format=torch.channels_last)
        opt.zero_grad(set_to_none=True)
        with torch.autocast('cuda',dtype=torch.bfloat16):
            loss=F.cross_entropy(net(z),yt[k])
        loss.backward()
        opt.step()
        losslist.append(loss.detach())
    sched.step()
    losses.append(torch.stack(losslist).mean())
    if epoch in (3,7):
        net.eval()
        with torch.no_grad(),torch.autocast('cuda',dtype=torch.bfloat16):
            preds.append(torch.cat([net(z).float() for z in ev.split(100)]))
 assert all(p.grad is not None for p in bb)
 logits=torch.stack(preds).cpu().numpy()
 assert logits.shape==(2,630,3) and np.isfinite(logits).all()
 loss=torch.stack(losses).cpu().numpy()
 change=[float((original.detach()-v0).abs().max()),float((head.weight.detach()-v1).abs().max())]
 assert np.isfinite(loss).all() and min(change)>0
 return dict(fold=fold,seed=seed,arm=arm,model=name,weight=weight,logits=logits,loss=loss,change=change,
    params=sum(p.numel() for p in net.parameters() if p.requires_grad),peak=torch.cuda.max_memory_allocated(),seconds=time.monotonic()-start)
def temp():
 try:return int(subprocess.check_output(['nvidia-smi','--query-gpu=temperature.gpu','--format=csv,noheader,nounits'],timeout=10).splitlines()[0])
 except Exception:return -1
def main():
 p=argparse.ArgumentParser()
 p.add_argument('data',type=Path)
 p.add_argument('--hub',type=Path,default=Path(torch.hub.get_dir()))
 args=p.parse_args()
 torch.set_num_threads(2)
 assert torch.cuda.is_available() and torch.cuda.is_bf16_supported()
 folder=root/'repeat';folder.mkdir(exist_ok=True)
 meta=json.loads((root/'manifest.json').read_bytes())
 assert sha(root/'DESIGN.md')==meta['design'] and sha(root/'pixels.npy')==meta['image_sha']
 h=dict(plan=sha(root/'REPEAT.md'),script=sha(__file__),util=sha(tracks/'train.py'),manifest=sha(root/'manifest.json'),torch=torch.__version__,vision=torchvision.__version__,hardware=torch.cuda.get_device_name(),python=platform.python_version(),cuda=torch.version.cuda)
 file=folder/'lock.json'
 if file.exists():assert json.loads(file.read_bytes())==h
 else:file.write_bytes(json.dumps(h).encode())
 print(h,flush=True)
 token=sha(file)
 x=np.load(root/'pixels.npy')
 images=convert(x)
 y=torch.tensor([r['label'] for r in meta['records']],device='cuda')
 t=time.monotonic()
 for fold in range(1):
    for seed in range(18454,18457):
        for arm in range(3):
            roles=[['DA','DB'],['A','DB'],['DA','B']][arm]+['C']
            records=meta['records']
            ids=[i for i,r in enumerate(records) if r['role'] in roles]
            tr=images[[records[i]['first_index'] for i in ids]]
            yt=y[ids]
            ev=images[[r['last_index'] for role in 'ABTU' for r in records if r['role']==role]]
            assert len(ev)==630 and len(tr)==450
            for mi,name in enumerate(models):
                pos=fold*27+(seed-18454)*9+arm*3+mi
                target=folder/f'fit{pos:03}.npz'
                if target.exists():
                    with np.load(target) as v:assert str(v['token'])==token and v['logits'].shape==(2,630,3)
                    continue
                if pos%3==0:
                    heat=temp()
                    if heat>=85:
                        print('Cooling at',heat,flush=True)
                        while heat>79:time.sleep(20);heat=temp()
                data=fit(name,arm,fold,seed,tr,yt,ev,args)
                tmp=folder/(target.stem+'_'+str(time.time_ns())+'.part')
                with tmp.open('xb') as out:np.savez_compressed(out,token=token,**data)
                tmp.rename(target)
                print(pos+1,'of 27',fold,seed,arm,name,'seconds',round(data['seconds'],2),'peak MiB',round(data['peak']/2**20),'elapsed',round(time.monotonic()-t),flush=True)
 print('All 27 fits complete',flush=True)
if __name__=='__main__':main()
