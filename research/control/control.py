"""End-to-end training. No test score is computed in this program."""
from pathlib import Path
import numpy as np, tarfile, hashlib, io, time, json, sys, re
from PIL import Image
root=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def make_split(y,obj):
 rng=np.random.default_rng(184703)
 order=[rng.permutation(np.unique(obj[y==i])) for i in range(8)]
 splits=[]
 for k in range(5):
    if k==0:drawrng=np.random.default_rng(441792)
    blocks=[[],[],[],[]];t=[]
    for arr in order:
        q=arr[2*k:2*k+2]; t.extend(q)
        r=drawrng.permutation(arr[~np.isin(arr,q)])
        for block,pair in zip(blocks,r.reshape(4,2)):
            for i in pair:block.append(drawrng.permutation(np.flatnonzero(obj==i)))
    a,b,da,db=map(np.array,blocks)
    test=np.flatnonzero(np.isin(obj,t))
    for i,(left,right) in enumerate([(da,db),(a,db),(da,b)]):
        tr=np.r_[left[:,:20],right[:,:20]].ravel()
        x=a[:,20:].ravel();v=b[:,20:].ravel()
        assert len(np.unique(np.r_[tr,x,v,test]))==1968
        assert not set(obj[tr]) & set(obj[test])
        assert np.all(np.bincount(y[tr])==80)
        for n,block in enumerate([x,v],1):
            assert np.all(np.isin(obj[block],obj[tr])==(i==n))
        splits.append(dict(train=tr.tolist(),A=x.tolist(),B=v.tolist(),test=test.tolist()))
 return splits
def read(archive):
 records={}
 with tarfile.open(archive,'r|gz') as tf:
    for f in tf:
        if not f.isfile() or not re.fullmatch(r'[^/]+/[a-z]+\d+/[a-z]+\d+-\d+-\d+\.png',f.name):continue
        assert f.size<500000 and f.name not in records
        with Image.open(io.BytesIO(tf.extractfile(f).read())) as im:
            assert im.size==(128,128)
            records[f.name]=np.array(im.convert('RGB'))
 names=sorted(records)
 print('images',len(names),flush=True)
 x=np.stack([records[p] for p in names])
 o=np.array([p.split('/')[1] for p in names])
 c=np.array([re.sub('[0-9]+','',s) for s in o])
 classes,y=np.unique(c,return_inverse=True)
 ids,obj=np.unique(o,return_inverse=True)
 assert len(ids)==80 and len(classes)==8 and (np.bincount(obj)==41).all()
 h=[hashlib.sha256(a.tobytes()).hexdigest() for a in x]
 print('distinct pixels',len(set(h)),flush=True)
 assert len(set(h))==3280
 return x,y,dict(source=sha(archive),names=names,digests=h,y=y.tolist(),objects=obj.tolist(),classes=classes.tolist(),splits=make_split(y,obj))
def main():
 import torch,torchvision
 from torch import nn
 from torch.nn import functional as F
 torch.set_num_threads(2)
 torch.backends.cudnn.deterministic=True
 torch.backends.cuda.matmul.allow_tf32=False
 print(torch.cuda.get_device_name(),torch.__version__,flush=True)
 data,w,out=map(Path,sys.argv[1:])
 assert sha(w)=='f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec'
 x,y,record=read(data)
 out.mkdir(exist_ok=True,parents=True)
 record.update(driver=sha(Path(__file__)),plan=sha(root/'PLAN.md'),weight=sha(w),torch=str(torch.__version__),vision=str(torchvision.__version__),device=torch.cuda.get_device_name())
 manifest=out/'manifest.json'
 enc=json.dumps(record,sort_keys=True).encode()
 if manifest.exists():assert manifest.read_bytes()==enc
 else:manifest.write_bytes(enc)
 token=sha(manifest)
 X=torch.tensor(x,device='cuda').permute(0,3,1,2).float()/255
 X=(X-X.new_tensor([.485,.456,.406])[None,:,None,None])/X.new_tensor([.229,.224,.225])[None,:,None,None]
 Y=torch.tensor(y,dtype=torch.long,device='cuda')
 for arm,r in enumerate(record['splits']):
    tr=torch.tensor(r['train'],device='cuda')
    ev=torch.tensor(r['A']+r['B']+r['test'],device='cuda')
    for recipe in ('scratch','tune','augment'):
        file=out/f'{arm}_{recipe}.npz'
        if file.exists():
            assert str(np.load(file)['token'])==token
            continue
        seed=81200+arm//3
        torch.manual_seed(seed)
        net=torchvision.models.resnet18()
        if recipe!='scratch':net.load_state_dict(torch.load(w,map_location='cpu',weights_only=True))
        net.fc=nn.Linear(512,8)
        net.to(device='cuda',memory_format=torch.channels_last)
        base=[v for n,v in net.named_parameters() if not n.startswith('fc.')]
        opt=torch.optim.AdamW([dict(params=base,lr=.001 if recipe=='scratch' else .0001),dict(params=net.fc.parameters(),lr=.001 if recipe=='scratch' else .002)],weight_decay=.01,fused=True)
        gen=torch.Generator(device='cuda').manual_seed(seed)
        aug=torch.Generator(device='cuda').manual_seed(seed+100)
        sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,16)
        origin=base[0].detach().clone()
        losses=[];pred=[]
        torch.cuda.reset_peak_memory_stats()
        start=time.perf_counter()
        for ep in range(1,17):
            net.train();ls=[]
            for ix in tr[torch.randperm(len(tr),generator=gen,device='cuda')].split(64):
                batch=X[ix]
                if recipe=='augment':
                    rand=torch.rand(len(ix),3,generator=aug,device='cuda')
                    mat=X.new_zeros((len(ix),2,3))
                    mat[:,0,0]=torch.where(rand[:,0]<.5,-1.,1.)
                    mat[:,1,1]=1
                    mat[:,:,2]=(rand[:,1:]*2-1)*.125
                    grid=F.affine_grid(mat,batch.shape,align_corners=False)
                    batch=F.grid_sample(batch,grid,padding_mode='reflection',align_corners=False)
                opt.zero_grad(set_to_none=True)
                with torch.autocast('cuda',dtype=torch.bfloat16):
                    loss=F.cross_entropy(net(batch.contiguous(memory_format=torch.channels_last)),Y[ix])
                loss.backward();opt.step()
                ls.append(loss.detach())
            sched.step()
            losses.append(float(torch.stack(ls).mean()))
            if ep in [8,16]:
                net.eval()
                with torch.no_grad(),torch.autocast('cuda',dtype=torch.bfloat16):
                    pred.append(torch.cat([net(X[i].contiguous(memory_format=torch.channels_last)).float() for i in ev.split(64)]).cpu().numpy())
                print(arm,recipe,ep,'train loss',round(losses[-1],4),round(time.perf_counter()-start,1),flush=True)
        ch=float((origin-base[0].detach()).abs().max())
        assert all(v.grad is not None for v in net.parameters()) and ch>0
        assert np.isfinite(pred).all() and np.isfinite(losses).all() and np.shape(pred)==(2,1328,8)
        tmp=file.with_suffix('.tmp.npz')
        np.savez_compressed(tmp,token=token,loss=losses,logits=pred,change=ch,seed=seed,arm=arm,recipe=recipe,seconds=time.perf_counter()-start,peak=torch.cuda.max_memory_allocated())
        tmp.replace(file)
        del opt,net,base,sched
 print('Training complete.',flush=True)
if __name__=='__main__':main()
