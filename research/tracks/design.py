"""GTSRB matched-track design. NumPy-only scoring is in score.py."""
from pathlib import Path
import hashlib,io,zipfile,csv,json
import numpy as np
here=Path(__file__).resolve().parent
def sha(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def get_file(base,name):
 expected={'train':'513f3c79a4c5141765e10e952eaa2478','Images':'c7e4e6327067d32654124b0fe9e82185','GT':'fe31e9c9270bbcd7b84b7f21a9d9d9e5'}[name]
 for f in [base/(name+s+'.zip') for s in ['_full','']]:
  if f.exists() and hashlib.md5(f.read_bytes()).hexdigest()==expected:return f
 raise RuntimeError('missing or invalid '+name)
def prepare(base,cache):
 from PIL import Image
 cache.mkdir(parents=True,exist_ok=True)
 files={k:get_file(base,k) for k in ['train','Images','GT']}
 with zipfile.ZipFile(files['train']) as z:
  tr=sorted(k for k in z.namelist() if k.lower().endswith('.ppm'))
 with zipfile.ZipFile(files['GT']) as z:
  rows=list(csv.DictReader(io.StringIO(z.read('GT-final_test.csv').decode('ascii')),delimiter=';'))
 with zipfile.ZipFile(files['Images']) as z:
  te=sorted(k for k in z.namelist() if k.lower().endswith('.ppm'))
 assert len(te)==len(rows)==12630 and len(tr)==26640
 assert all(Path(k).name==r['Filename'] for k,r in zip(te,rows))
 y=np.array([int(Path(k).parent.name) for k in tr]+[int(r['ClassId']) for r in rows],np.uint8)
 info=np.array([[int(Path(k).parent.name),*map(int,Path(k).stem.split('_'))] for k in tr],np.int32)
 assert info.shape==(26640,3) and len(np.unique(info,axis=0))==26640
 np.savez_compressed(cache/'index.npz',info=info,y=y)
 sig={k:sha(f) for k,f in files.items()}
 for size in [84,112]:
  out=np.lib.format.open_memmap(cache/f'x{size}.npy',mode='w+',dtype=np.uint8,shape=(len(y),size,size,3))
  hashes=set();overlap=0
  for key,paths,offset in [('train',tr,0),('Images',te,len(tr))]:
   with zipfile.ZipFile(files[key]) as z:
    for i,k in enumerate(paths):
     with Image.open(io.BytesIO(z.read(k))) as im:
      b=np.asarray(im.convert('RGB').resize((size,size),Image.Resampling.BILINEAR))
     h=hashlib.sha256(b.tobytes()).digest()
     if key=='train':hashes.add(h)
     else:overlap+=int(h in hashes)
     out[offset+i]=b
  out.flush();del out
  sig[str(size)]=dict(intersection=overlap,train_unique=len(hashes),sha=sha(cache/f'x{size}.npy'))
  print(size,sig[str(size)],flush=True)
 (cache/'source.json').write_text(json.dumps(sig,sort_keys=True))
def blocks(info,seed):
 g=np.random.default_rng(seed)
 out=[[] for _ in range(3)]
 for c in range(43):
  pool=[]
  for t in np.unique(info[info[:,0]==c,1]):
   idx=np.flatnonzero((info[:,0]==c)&(info[:,1]==t))
   assert 0<len(idx)<=30
   if len(idx)==30:pool.append(idx)
  n=len(pool)//3;assert n>0
  for j,t in enumerate(g.permutation(len(pool))[:3*n]):
   out[j%3].append(g.permutation(pool[t]))
 a=np.asarray(out)
 assert np.unique(a).size==a.size and np.all(info[a,0]==info[a[0],0])
 return a
def layout(a,arm,dense=6):
 train=a[arm,:,6:6+dense].reshape(-1)
 val=a[:,:,:6].reshape(-1)
 assert len(np.intersect1d(train,val))==0
 return train,np.r_[val,np.arange(26640,39270)]
if __name__=='__main__':
 import sys
 prepare(Path(sys.argv[1]),Path(sys.argv[2]))
