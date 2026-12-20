"""Exploratory version sensitivity on the final GTSRB development archive."""
from pathlib import Path
import sys,json,os,csv,hashlib,zipfile,time,io,argparse
from collections import Counter
from PIL import Image
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'tracks'))
from design import blocks,sha
def load(base):
 target=root/'signversion.npz'
 if target.exists():raise FileExistsError(target)
 src=json.loads((root.parent/'tracks/runs/source.json').read_bytes())
 files=[root/'GTSRB_Final_Training_Images.zip',base/'Images_full.zip',base/'GT.zip',base/'train_full.zip']
 assert [sha(k) for k in files[1:]]==[src[k] for k in ['Images','GT','train']]
 def keys(z):return sorted(n for n in z.namelist() if n.lower().endswith('.ppm'))
 def content(z):return {hashlib.sha256(z.read(n)).digest() for n in keys(z)}
 with zipfile.ZipFile(files[3]) as z:prior=content(z)
 with zipfile.ZipFile(files[2]) as z:rows=list(csv.DictReader(io.StringIO(z.read('GT-final_test.csv').decode('ascii')),delimiter=';'))
 t=time.monotonic()
 sig=[]
 with zipfile.ZipFile(files[0]) as z:
    names=keys(z);info=np.array([[int(Path(n).parent.name),*map(int,Path(n).stem.split('_'))] for n in names])
    assert len(info)==39209 and len(set(map(tuple,info)))==len(info)
    shared=len(prior&content(z))
    print('shared',shared,len(prior),Counter(Counter(map(tuple,info[:,:2])).values()),flush=True)
 y=np.r_[info[:,0],[int(r['ClassId']) for r in rows]]
 assert len(y)==51839
 path=root/'signchecked.npy'
 x=np.lib.format.open_memmap(path,mode='w+',shape=(len(y),112,112,3),dtype='uint8')
 for j,f in enumerate(files[:2]):
    with zipfile.ZipFile(f) as z:
        names=keys(z)
        if j:assert [Path(n).name for n in names]==[r['Filename'] for r in rows]
        for l,n in enumerate(names):
            i=l+j*39209
            with Image.open(io.BytesIO(z.read(n))) as im:x[i]=np.array(im.convert('RGB').resize((112,112),Image.Resampling.BILINEAR))
            sig.append(hashlib.sha256(x[i].tobytes()).digest())
 overlap=set(sig[:39209])&set(sig[39209:])
 train={h:i for i,h in enumerate(sig[:39209]) if h in overlap}
 test={h:j for j,h in enumerate(sig[39209:]) if h in overlap}
 assert len(train)==len(test)==8 and sum(h in overlap for h in sig)==16
 with zipfile.ZipFile(files[0]) as z,zipfile.ZipFile(files[1]) as w:
    srcnames=keys(z);dstnames=keys(w)
    with (root/'overlap.csv').open('w',newline='') as f:
        out=csv.writer(f);out.writerow(['fit_file','test_file','raw_sha256','input_sha256','fit_label','test_label'])
        for h in sorted(overlap):
            i,j=train[h],test[h]
            raw=z.read(srcnames[i]);assert raw==w.read(dstnames[j])
            out.writerow([srcnames[i],dstnames[j],hashlib.sha256(raw).hexdigest(),h.hex(),y[i],y[39209+j]])
 assert {tuple(info[i,:2]) for i in train.values()}=={(14,23)}
 banned=(info[:,0]==14)&(info[:,1]==23)
 assert not {sig[i] for i in np.flatnonzero(~banned)} & set(sig[39209:])
 print('Excluded training frames',banned.sum(),flush=True)
 info[banned,0]=-1  # blocks iterates only over classes 0 through 42
 x.flush()
 np.savez_compressed(target,info=info,y=y,shared=shared,hashes=list(map(sha,files)),cache=sha(path),elapsed=time.monotonic()-t)
 print('prepared',time.monotonic()-t,flush=True)
def fit(args):
 from train import model,forward,rules,torch,nn,F
 h=np.load(root/'signversion.npz')
 info,y=h['info'],h['y']
 path=root/'signchecked.npy';assert sha(path)==str(h['cache'])
 x=np.load(path,mmap_mode='c')
 torch.set_num_threads(2)
 torch.backends.cudnn.deterministic=True
 torch.backends.cuda.matmul.allow_tf32=False
 for name in ['resnet','mobile']:
    out=root/(name+'_v2.npz')
    if out.exists():continue
    start=time.monotonic();torch.cuda.reset_peak_memory_stats()
    net,_,w=model(name,43,args)
    if name=='resnet':net.fc=nn.Identity()
    else:net.classifier=nn.Identity()
    net.eval().cuda().to(memory_format=torch.channels_last)
    z=F.normalize(forward(net,x),dim=1)
    pred=[]
    for seed in range(941001,941011):
        a=blocks(info,seed)
        assert np.min(info[a,0])>=0
        val=np.r_[a[:,:,:6].ravel(),np.arange(len(info),len(y))]
        pred.append([rules(z,a[i,:,6:12].ravel(),val,y) for i in range(3)])
        print(name,seed,time.monotonic()-start,flush=True)
    np.savez_compressed(out,pred=np.array(pred),weight=w,peak=torch.cuda.max_memory_allocated(),elapsed=time.monotonic()-start)
    del z,net
def score():
 h=np.load(root/'signversion.npz')
 info,y=h['info'],h['y']
 model=np.concatenate([np.load(root/(n+'_v2.npz'))['pred'] for n in ('resnet','mobile')],2)
 results=[]
 for rep in range(10):
    a=blocks(info,941001+rep);n=a.shape[1]*6
    val=np.r_[a[:,:,:6].ravel(),np.arange(len(info),len(y))]
    for arm in range(3):
        hit=model[rep,arm]==y[val]
        v=hit[:,:3*n].reshape(10,3,n).sum(2)
        te=hit[:,3*n:].mean(1)*100
        for label,ids in [('all',np.arange(10)),('ridge',np.array([2,3,4,7,8,9])),('local',np.array([0,1,5,6]))]:
            wins=[ids[v[ids,j]==v[ids,j].max()] for j in range(3)]
            score=np.array([te[w].mean() for w in wins])
            cl=score[np.arange(3)!=arm].mean();ex=score[arm]
            results.append(dict(pool=label,rep=rep,arm=arm,tracks=n//6,clean=cl,exposed=ex,cost=cl-ex))
 for key in ['all','ridge','local']:
    rows=[r for r in results if r['pool']==key]
    print(key,n//6,np.mean([[r['clean'],r['exposed'],r['cost']] for r in rows],0),flush=True)
 with (root/'signversion.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('action',choices=['prepare','fit','score']);p.add_argument('--base',type=Path);p.add_argument('--data',type=Path)
 a=p.parse_args()
 if a.action=='prepare':load(a.base)
 elif a.action=='fit':fit(a)
 else:score()
