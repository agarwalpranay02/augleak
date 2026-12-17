from pathlib import Path
import argparse,os,sys,json,hashlib,csv,time,copy,io
os.environ['XFORMERS_DISABLED']='1'
import numpy as np
from PIL import Image,ImageEnhance
import torch,torchvision
from torch import nn
from torch.nn import functional as F
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'transfer'))
from transfer import load,rgb,digest
def data(ds,arg):
 r=np.random.default_rng(741230+arg.repeat)
 if ds=='brinjal':
  meta=list(csv.DictReader((arg.leaf/'metadata.csv').open(encoding='utf-8-sig')))
  org={};versions={}
  for q in meta:
   k=q['original_image_id']
   if q['preprocessing_technique']=='Original':org[k]=q
   else:versions.setdefault(k,[]).append(q)
  assert len(org)==850 and len(meta)==13600
  classes=sorted(set(q['class_label'] for q in meta))
  im={};v={};label={}
  for k in sorted(org):
   assert len(versions[k])==15 and all(all(z[t]==org[k][t] for t in ['class_label','data_split']) for z in versions[k])
   fn=org[k]['filename']; raw=arg.leaf/fn
   if not raw.is_file():raw=arg.raw/Path(fn).relative_to('Raw')
   im[k]=raw;v[k]=arg.leaf/sorted(versions[k],key=lambda x:x['filename'])[r.integers(15)]['filename']
   label[k]=classes.index(org[k]['class_label'])
  def pick(c,s):return sorted(k for k in org if label[k]==c and org[k]['data_split']==s)
  def read(k,aug):
   with Image.open(v[k] if aug else im[k]) as f:return f.convert('RGB')
 else:
  raw,y=load('flowers',arg.data)
  label={};seen=set()
  for i,x in enumerate(raw):
   f=rgb(x);h=digest(str(f.size).encode()+f.tobytes())
   if h not in seen:label[i]=int(y[i]);seen.add(h)
  assert len(label)==3667
  classes=range(5)
  def read(k,aug):return rgb(raw[k])
 common=[];a=[];b=[];test=[]
 for c in range(len(classes)):
  if ds=='brinjal':
   tr=r.permutation(pick(c,'train')).tolist();val=pick(c,'val');m=len(val)
   common+=tr[m:];a+=tr[:m];b+=val;test+=pick(c,'test')
  else:
   keys=r.permutation([k for k in label if label[k]==c]).tolist()
   test+=keys[:200];a+=keys[200:300];b+=keys[300:400];common+=keys[400:]
 ids=common+a+b+test
 assert len(set(ids))==len(ids)==len(label)
 assert [label[k] for k in a]==[label[k] for k in b]
 assert (len(common+a),len(a),len(test))==((595,127,128) if ds=='brinjal' else (2167,500,1000))
 def make(keys,aug):
  imgs=[];gen=np.random.default_rng(63780+arg.repeat)
  for k in keys:
   f=read(k,aug)
   if ds=='flowers' and aug:
    f=f.resize((128,128),Image.Resampling.BILINEAR)
    i,j=gen.integers(17,size=2);f=f.crop((i,j,i+112,j+112))
    if gen.random()<.5:f=f.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    f=ImageEnhance.Brightness(f).enhance(gen.uniform(.8,1.2))
   imgs.append(np.asarray(f.resize((112,112),Image.Resampling.BILINEAR)))
  return np.stack(imgs)
 ca=make(common+a,True);cb=make(common+b,True);val=make(a+b+test,False)
 assert np.array_equal(ca[:len(common)],cb[:len(common)])
 assert not set(map(lambda z:digest(z.tobytes()),val[2*len(a):]))&set(digest(z.tobytes()) for z in np.concatenate([ca,cb,val[:2*len(a)]]))
 manifest=dict(common=common,A=a,B=b,T=test,classes=list(classes),arrays=[digest(z.tobytes()) for z in (ca,cb,val)])
 if ds=='brinjal':manifest['versions']={k:v[k].name for k in common+a+b}
 return ca,cb,val,[label[k] for k in common+a],[label[k] for k in a+b+test],len(a),manifest
def model(name,c,arg):
 if name=='dino':
  w=arg.hub/'checkpoints/dinov2_vits14_pretrain.pth'
  assert digest(w.read_bytes())=='b938bf1bc15cd2ec0feacfe3a1bb553fe8ea9ca46a7e1d8d00217f29aef60cd9'
  net=torch.hub.load(str(arg.hub/'facebookresearch_dinov2_main'),'dinov2_vits14',source='local',pretrained=False)
  net.load_state_dict(torch.load(w,map_location='cpu',weights_only=True))
  net.mask_token.requires_grad_(False);net.head=nn.Linear(384,c);head=net.head
 else:
  if name=='resnet':
   w=arg.data/'resnet18-f37072fd.pth';net=torchvision.models.resnet18()
  else:
   w=arg.data/'mobilenet_v3_small-047dcff4.pth';net=torchvision.models.mobilenet_v3_small()
  assert digest(w.read_bytes()).startswith(w.stem.split('-')[-1])
  net.load_state_dict(torch.load(w,map_location='cpu',weights_only=True))
  if name=='resnet':net.fc=nn.Linear(net.fc.in_features,c);head=net.fc
  else:net.classifier[-1]=nn.Linear(net.classifier[-1].in_features,c);head=net.classifier[-1]
 return net,head,digest(w.read_bytes())
def fit(name,arm,ds,train,val,yt,yv,m,meta,arg):
 seed=71543+arg.repeat;torch.manual_seed(seed)
 net,head,sha=model(name,len(set(yt)),arg);net.cuda()
 backbone=[p for p in net.parameters() if p.requires_grad and all(p is not v for v in head.parameters())]
 lr=.00002 if name=='dino' else .0001
 opt=torch.optim.AdamW([dict(params=backbone,lr=lr),dict(params=head.parameters(),lr=.002)],weight_decay=.01,fused=True)
 sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,8)
 def image(x):
  z=torch.as_tensor(x,device='cuda').permute(0,3,1,2).float()/255
  return (z-z.new_tensor([.485,.456,.406])[None,:,None,None])/z.new_tensor([.229,.224,.225])[None,:,None,None]
 x=image(train);v=image(val);y=torch.tensor(yt,device='cuda')
 gen=torch.Generator(device='cuda').manual_seed(seed)
 torch.cuda.reset_peak_memory_stats();start=time.monotonic()
 log=dict(dataset=ds,model=name,arm=arm,validation_size=m,labels=yv,weights=sha,loss=[],logits={},meta=meta)
 for ep in range(1,9):
  net.train();ls=[]
  for k in torch.randperm(len(y),generator=gen,device='cuda').split(64):
   z=x[k];z=torch.where(torch.rand(len(k),1,1,1,generator=gen,device='cuda')<.5,z.flip(3),z)
   opt.zero_grad(set_to_none=True)
   with torch.autocast('cuda',dtype=torch.bfloat16):loss=F.cross_entropy(net(z),y[k])
   loss.backward();opt.step();ls.append(loss.detach()*len(k))
  sched.step();log['loss'].append(float(sum(ls)/len(y)))
  if ep in (2,4,8):
   net.eval()
   with torch.no_grad(),torch.autocast('cuda',dtype=torch.bfloat16):
    pred=torch.cat([net(b).float() for b in v.split(64)])
   assert torch.isfinite(pred).all()
   log['logits'][ep]=pred.cpu().tolist()
  print(ds,name,arm,ep,round(time.monotonic()-start,2),flush=True)
 log.update(seconds=time.monotonic()-start,peak=torch.cuda.max_memory_allocated())
 return log
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--repeat',type=int,choices=[1,2],required=True)
 ap.add_argument('--leaf',type=Path,required=True);ap.add_argument('--raw',type=Path,required=True)
 ap.add_argument('--data',type=Path,required=True);ap.add_argument('--hub',type=Path,default=Path(torch.hub.get_dir()))
 ap.add_argument('--out',type=Path,default=here/'runs');arg=ap.parse_args()
 arg.out.mkdir(exist_ok=True,parents=True)
 torch.set_num_threads(2);torch.backends.cudnn.deterministic=True
 for ds in ['brinjal','flowers']:
  print('preparing',ds,flush=True)
  ca,cb,val,yt,yv,m,manifest=data(ds,arg)
  raw=json.dumps(manifest,sort_keys=True).encode()
  meta=dict(repeat=arg.repeat,images=digest(raw),script=digest(Path(__file__).read_bytes()),plan=digest((here/'PLAN.md').read_bytes()),torch=torch.__version__,vision=torchvision.__version__,device=torch.cuda.get_device_name())
  (arg.out/(ds+'.json')).write_bytes(raw)
  for name in ['resnet','mobile','dino']:
   for arm in [0,1]:
    dest=arg.out/f'{ds}_{name}_{arm}.json'
    if dest.exists():
     assert json.loads(dest.read_bytes())['meta']==meta
     continue
    log=fit(name,arm,ds,[ca,cb][arm],val,yt,yv,m,meta,arg)
    dest.write_text(json.dumps(log,allow_nan=False))
    torch.cuda.empty_cache()

