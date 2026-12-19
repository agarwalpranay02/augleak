from design import *
import os,sys,time,argparse,shutil
os.environ['XFORMERS_DISABLED']='1'
os.environ['OPENBLAS_NUM_THREADS']='2'
import torch,torchvision
from torch import nn
from torch.nn import functional as F
def model(name,c,arg):
 if name=='dino':
  w=arg.hub/'checkpoints/dinov2_vits14_pretrain.pth'
  assert sha(w)=='b938bf1bc15cd2ec0feacfe3a1bb553fe8ea9ca46a7e1d8d00217f29aef60cd9'
  net=torch.hub.load(str(arg.hub/'facebookresearch_dinov2_main'),'dinov2_vits14',source='local',pretrained=False)
  net.load_state_dict(torch.load(w,map_location='cpu',weights_only=True))
  net.mask_token.requires_grad_(False)
  net.head=head=nn.Linear(384,c)
 else:
  if name=='resnet':
   w=arg.data/'resnet18-f37072fd.pth';net=torchvision.models.resnet18()
   assert sha(w)=='f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec'
  else:
   w=arg.data/'mobilenet_v3_small-047dcff4.pth';net=torchvision.models.mobilenet_v3_small()
   assert sha(w)=='047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f'
  net.load_state_dict(torch.load(w,map_location='cpu',weights_only=True))
  if name=='resnet':net.fc=head=nn.Linear(net.fc.in_features,c)
  else:net.classifier[-1]=head=nn.Linear(net.classifier[-1].in_features,c)
 return net,head,sha(w)
def convert(z):
 x=torch.as_tensor(z,device='cuda').permute(0,3,1,2).float()/255
 return (x-x.new_tensor([.485,.456,.406])[None,:,None,None])/x.new_tensor([.229,.224,.225])[None,:,None,None]
@torch.no_grad()
def forward(net,x):
 out=[]
 with torch.autocast('cuda',dtype=torch.bfloat16):
  for a in range(0,len(x),96):out.append(net(convert(x[a:a+96])).float())
 v=torch.cat(out)
 assert torch.isfinite(v).all()
 return v
def save(f,**kw):
 tmp=f.with_suffix('.tmp.npz')
 np.savez_compressed(tmp,**kw)
 tmp.replace(f)
def tune(name,arm,train,evaluate,x,y,args):
 seed=84291;torch.manual_seed(seed)
 net,head,weight=model(name,43,args);net.cuda()
 if name!='dino':net.to(memory_format=torch.channels_last)
 bb=[p for p in net.parameters() if p.requires_grad and all(p is not v for v in head.parameters())]
 opt=torch.optim.AdamW([dict(params=bb,lr=.00002 if name=='dino' else .0001),dict(params=head.parameters(),lr=.002)],weight_decay=.01,fused=True)
 sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,8)
 gen=torch.Generator(device='cuda').manual_seed(seed)
 tr=torch.tensor(x[train],device='cuda');target=torch.tensor(y[train],device='cuda',dtype=torch.long)
 val=x[evaluate]
 torch.cuda.reset_peak_memory_stats();start=time.monotonic();losses=[];pred=[]
 for epoch in range(1,9):
  net.train();items=[]
  for k in torch.randperm(len(tr),generator=gen,device='cuda').split(64):
   z=convert(tr[k]);opt.zero_grad(set_to_none=True)
   with torch.autocast('cuda',dtype=torch.bfloat16):loss=F.cross_entropy(net(z),target[k])
   loss.backward();opt.step();items.append(loss.detach()*len(k))
  sched.step();losses.append(float(sum(items)/len(tr)));assert np.isfinite(losses[-1])
  if epoch in [2,4,8]:
   net.eval();pred.append(forward(net,val).argmax(1).byte().cpu().numpy())
  print(name,arm,epoch,'elapsed',int(time.monotonic()-start),flush=True)
 return dict(pred=np.stack(pred),loss=losses,weight=weight,seconds=time.monotonic()-start,peak=torch.cuda.max_memory_allocated())
def rules(features,tr,ev,labels):
 f=features
 a=f[tr];b=f[ev]
 # Stable smallest row index for exact cosine ties. Repeated max avoids an unstable top-k tie.
 y=torch.tensor(labels[tr],device='cuda',dtype=torch.long)
 neighbours=[]
 for part in b.split(1024):
  sim=part@a.T;top=[]
  for _ in range(5):
   idx=sim.max(1).indices;top.append(y[idx]);sim.scatter_(1,idx[:,None],-torch.inf)
  neighbours.append(torch.stack(top,1))
 v=torch.cat(neighbours)
 counts=(v[:,:,None]==v[:,None,:]).sum(2)
 out=[v[:,0],v.gather(1,counts.argmax(1)[:,None])[:,0]]
 # Solve centred normal equations in double precision.
 a=a.double();b=b.double()
 one=F.one_hot(y,43).double()
 m=a.mean(0);p=one.mean(0);a=a-m;b=b-m
 gram=a.T@a;rhs=a.T@(one-p)
 for lam in [.1,1.,10.]:
  w=torch.linalg.solve(gram+lam*torch.eye(gram.shape[0],device='cuda',dtype=torch.float64),rhs)
  score=b@w+p;assert torch.isfinite(score).all()
  out.append(score.argmax(1))
 return torch.stack(out).byte().cpu().numpy()
def frozen(info,y,args,meta):
 x=np.load(args.cache/'x112.npy',mmap_mode='c')
 for name in ['resnet','mobile']:
  f=args.out/f'{name}_fixed.npz'
  if f.exists():
   assert str(np.load(f)['meta'])==meta
   continue
  torch.cuda.reset_peak_memory_stats();start=time.monotonic()
  net,_,weight=model(name,43,args)
  if name=='resnet':net.fc=nn.Identity()
  else:net.classifier=nn.Identity()
  net.eval().cuda().to(memory_format=torch.channels_last)
  z=forward(net,x)
  assert z.norm(dim=1).min()>0
  features=F.normalize(z,dim=1)
  del net,z
  print(name,'features ready',int(time.monotonic()-start),flush=True)
  part=[]
  for seed in range(941001,941011):
   a=blocks(info,seed);rot=[]
   for arm in range(3):
    rot.append([rules(features,*layout(a,arm,n),y) for n in [6,24]])
   part.append(rot)
   print(name,'frozen',seed,int(time.monotonic()-start),flush=True)
  save(f,pred=np.array(part),weight=weight,meta=meta,seconds=time.monotonic()-start,peak=torch.cuda.max_memory_allocated())
  del features
if __name__=='__main__':
 ap=argparse.ArgumentParser()
 ap.add_argument('--cache',type=Path,required=True);ap.add_argument('--data',type=Path,required=True)
 ap.add_argument('--hub',type=Path,default=Path(torch.hub.get_dir()))
 ap.add_argument('--out',type=Path,default=here/'runs');arg=ap.parse_args()
 arg.out.mkdir(exist_ok=True,parents=True)
 torch.set_num_threads(2);torch.backends.cudnn.deterministic=True
 torch.backends.cuda.matmul.allow_tf32=False
 for k in ['source.json','index.npz']:
  src=arg.cache/k;dst=arg.out/k
  if dst.exists():assert sha(src)==sha(dst) or (k=='index.npz' and all(np.array_equal(np.load(src)[v],np.load(dst)[v]) for v in ['info','y']))
  else:shutil.copyfile(src,dst)
 src=json.loads((arg.out/'source.json').read_bytes())
 for k in [84,112]:assert sha(arg.cache/f'x{k}.npy')==src[str(k)]['sha']
 idx=np.load(arg.out/'index.npz');info=idx['info'];y=idx['y']
 meta=json.dumps(dict(plan=sha(here/'PLAN.md'),design=sha(here/'design.py'),script=sha(Path(__file__)),source=sha(arg.out/'source.json'),index=sha(arg.out/'index.npz'),torch=torch.__version__,vision=torchvision.__version__,device=torch.cuda.get_device_name()),sort_keys=True)
 print(meta,flush=True)
 frozen(info,y,arg,meta)
 torch.cuda.empty_cache()
 x=np.load(arg.cache/'x84.npy',mmap_mode='c')
 a=blocks(info,941001)
 for arm in range(3):
  for name in ['resnet','mobile','dino']:
   f=arg.out/f'{name}_{arm}.npz'
   if f.exists():
    assert str(np.load(f)['meta'])==meta
    continue
   save(f,meta=meta,**tune(name,arm,*layout(a,arm),x,y,arg))
   torch.cuda.empty_cache()
 print('DONE',flush=True)

