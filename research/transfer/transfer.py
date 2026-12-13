"""Counterbalanced transfer experiment. See PLAN.md for analysis scope."""
import argparse,os
os.environ["OPENBLAS_NUM_THREADS"]="2"
os.environ["MKL_NUM_THREADS"]="2"
import time,gzip,io,tarfile,json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageEnhance
import torch,torchvision
from torch import nn
import torch.nn.functional as F

BASE=Path(__file__).resolve().parent
def digest(b):return hashlib.sha256(b).hexdigest()
def checked(path,h):
    raw=path.read_bytes()
    assert (hashlib.md5(raw).hexdigest() if len(h)==32 else digest(raw))==h,path
    return raw
def load(ds,d):
    if ds=='flowers':
        data=[];labels=[]
        tgz=checked(d/'flower_photos.tgz','4c54ace7911aaffe13a365c34f650e71dd5bf1be0a58b464e5a7183e3e595d9c')
        with tarfile.open(fileobj=io.BytesIO(tgz),mode='r:gz') as f:
            for item in f:
                if item.isfile() and item.name.endswith('.jpg'):
                    data.append(f.extractfile(item).read());labels.append(item.name.split('/')[-2])
        assert len(data)==3670
        return data,np.unique(labels,return_inverse=True)[1].ravel()
    if ds=='svhn':
        from scipy.io import loadmat
        z=loadmat(io.BytesIO(checked(d/'train_32x32.mat','e26dedcc434d2e4c54c9b2d4a06d8373')))
        return z['X'].transpose(3,0,1,2),z['y'].ravel()%10
    if ds=='path':
        z=np.load(io.BytesIO(checked(d/'pathmnist.npz','a8b06965200029087d5bd730944a56c1')))
        return z['train_images'],z['train_labels'].ravel()
    hx,hy=dict(fashion=('8d4fb7e6c68d591d4c3dfef9ec88bf0d','25c81989df183df01b3e8a0aad5dffbe'),
               digit=('f68b3c2dcbeaaa9fbdd348bbdeb94873','d53e105ee54ea40749a09fcbcd1e9432'),
               kmnist=('bdb82020997e1d708af4cf47b453dcf7','e144d726b3acfaa3e44228e80efcd344'))[ds]
    x=np.frombuffer(gzip.decompress(checked(d/(ds+'-x.gz'),hx)),np.uint8,offset=16).reshape(-1,28,28)
    y=np.frombuffer(gzip.decompress(checked(d/(ds+'-y.gz'),hy)),np.uint8,offset=8)
    return x,y

def rgb(x):
    return (Image.open(io.BytesIO(x)) if isinstance(x,bytes) else Image.fromarray(x)).convert('RGB')

def fresh(ds,d,nbase,nq):
    x,y=load(ds,d)
    nc=len(np.unique(y))
    assert np.array_equal(np.unique(y),np.arange(nc))
    groups=[[] for _ in range(nc)]
    seen=set()
    for i,t in enumerate(y):
        raw=x[i]
        if isinstance(raw,bytes):
            im=rgb(raw);key=digest(str(im.size).encode()+im.tobytes())
        else:key=digest(raw.tobytes())
        if key not in seen:
            seen.add(key);groups[t].append(i)
    per=nbase+2*nq
    rng=np.random.default_rng(41762)
    chosen=np.stack([rng.choice(g,per*10,replace=False).reshape(10,per) for g in groups])
    assert np.unique(chosen).size==chosen.size
    print(ds,'classes',nc,'repeated arrays removed',len(y)-len(seen),flush=True)
    for j in range(10):
        a=chosen[:,j]
        idx=np.r_[a[:,:nbase].ravel(),a[:,nbase:-nq].ravel(),a[:,-nq:].ravel()]
        size=224 if ds=='flowers' else 32
        raw=[rgb(x[i]).resize((size,size),Image.Resampling.BILINEAR) for i in idx]
        def edited(im,i):
            r=np.random.default_rng(9000000+2000*j+i)
            angle=r.uniform(-12,12)
            bright=r.uniform(.8,1.2)
            return ImageEnhance.Brightness(im.rotate(angle,Image.Resampling.BILINEAR)).enhance(bright)
        nr=nc*nq
        z=[edited(im,i if i<len(idx)-nr else i-nr) for i,im in enumerate(raw)]
        yield np.stack([np.asarray(v) for v in z+raw[-nr:]]),idx.tolist(),nc,len(y)-len(seen)
def bridge(ds,args):
    if ds=='cifar':
        from replicate import make_panels,load_panel
        paths=make_panels(args.cifar)
    for j in range(10):
        z=load_panel(args.cifar,paths[j],9000000+2000*j) if ds=='cifar' else np.load(args.euro/f'images_{j}.npy')
        assert len(z)==2100
        yield z,[],10,None

def models(d):
    for name,fn,expected in [('resnet','resnet18-f37072fd.pth','f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec'),
                             ('mobile','mobilenet_v3_small-047dcff4.pth','047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f')]:
        model=(torchvision.models.resnet18 if name=='resnet' else torchvision.models.mobilenet_v3_small)(weights=None)
        model.load_state_dict(torch.load(io.BytesIO(checked(d/fn,expected)),weights_only=True,map_location='cpu'))
        if name=='resnet':model.fc=nn.Identity()
        else:model.classifier=nn.Identity()
        yield name,model.eval().cuda().to(memory_format=torch.channels_last)

@torch.inference_mode()
def encode(net,z):
    arr=[]
    mu=torch.tensor([.485,.456,.406],device='cuda')[None,:,None,None]
    sd=torch.tensor([.229,.224,.225],device='cuda')[None,:,None,None]
    for b in torch.from_numpy(z).split(96 if z.shape[1]<224 else 48):
        x=b.cuda().permute(0,3,1,2).float()/255
        if x.shape[-1]!=224:x=F.interpolate(x,(112,112),mode='bilinear',align_corners=False)
        with torch.autocast('cuda',dtype=torch.float16):v=net((x-mu)/sd)
        arr.append(v.float().cpu().numpy())
    a=np.concatenate(arr).astype('d')
    assert np.isfinite(a).all() and np.min(np.linalg.norm(a,axis=1))>0
    return a/np.linalg.norm(a,axis=1,keepdims=True)
def heads(a,b,y,nc):
    res={}
    one=np.eye(nc)[y]
    sim=b@a.T
    top=np.argsort(-sim,axis=1,kind='stable')[:,:5]
    for k in (1,5):
        votes=y[top[:,:k]]
        counts=(votes[:,:,None]==votes[:,None,:]).sum(2)
        res['knn'+str(k)]=votes[np.arange(len(b)),counts.argmax(1)]
    centers=one.T@a
    res['centroid']=(b@(centers/np.linalg.norm(centers,axis=1,keepdims=True)).T).argmax(1)
    m=a.mean(0)
    gram=(a-m).T@(a-m)
    rhs=(a-m).T@(one-one.mean(0))
    for penalty in (.1,1,10):
        w=np.linalg.solve(gram+np.eye(len(m))*penalty,rhs)
        res['ridge'+str(penalty)]=((b-m)@w+one.mean(0)).argmax(1)
    ker=np.exp(4*(a@a.T-1))
    w=np.linalg.solve(ker+.1*np.eye(len(y)),one)
    res['rbf']=(np.exp(4*(sim-1))@w).argmax(1)
    return res
def run():
    ap=argparse.ArgumentParser()
    ap.add_argument('datasets',nargs='+')
    ap.add_argument('--data',type=Path,default=BASE/'data')
    ap.add_argument('--out',type=Path,default=BASE/'results')
    ap.add_argument('--cifar',type=Path)
    ap.add_argument('--euro',type=Path)
    args=ap.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic=True
    print(torch.cuda.get_device_name(),torch.__version__,torchvision.__version__,flush=True)
    nets=dict(models(args.data))
    sig={p.name:digest(p.read_bytes().replace(b'\r\n',b'\n')) for p in (BASE/'PLAN.md',Path(__file__))}
    for ds in args.datasets:
        nb,nq=(30,15) if ds=='flowers' else (120,30)
        panels=bridge(ds,args) if ds in ['cifar','euro'] else fresh(ds,args.data,nb,nq)
        for j,(z,idx,nc,repeats) in enumerate(panels):
            start=time.monotonic()
            dest=args.out/f'{ds}_{j}.json'
            spec=dict(dataset=ds,panel=j,nc=nc,nq=nq,nb=nb,source=idx,removed=repeats,hashes=sig,images=digest(z.tobytes()))
            if dest.exists():
                assert json.loads(dest.read_bytes())['spec']==spec
                continue
            assert len(z)==nc*(nb+3*nq)
            query=np.repeat(np.arange(nc),nq)
            y=np.r_[np.repeat(np.arange(nc),nb),query]
            group=np.arange(nc*nq)%nq//(nq//3)
            pred=[{} for _ in range(3)]
            for name,net in nets.items():
                emb=encode(net,z)
                for arm in (0,1,2):
                    ix=np.arange(len(y))
                    if arm!=2:ix[nb*nc+np.flatnonzero(group==arm)]+=len(query)
                    assert not (set(ix)&set(len(y)+np.flatnonzero(group==2)))
                    assert np.array_equal(np.r_[y,query][ix],y)
                    for key,h in heads(emb[ix],emb[-nc*nq:],y,nc).items():
                        pred[arm][name+'_'+key]=h.tolist()
            row=dict(spec=spec,pred=pred,device=torch.cuda.get_device_name(),torch=torch.__version__,torchvision=torchvision.__version__,seconds=time.monotonic()-start)
            tmp=dest.with_suffix('.tmp')
            tmp.write_text(json.dumps(row,allow_nan=False))
            tmp.replace(dest)
            print(ds,j+1,'/10',round(row['seconds'],2),'s',flush=True)
if __name__=='__main__':run()
