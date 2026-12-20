"""Prepare the exact, location-matched iWildCam 2022 event study."""
from pathlib import Path
from hashlib import sha256
from PIL import Image
import numpy as np,json,io,time
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
root=Path(__file__).resolve().parent
def sha(p):return sha256(Path(p).read_bytes()).hexdigest()
def split(q):
 base=np.arange(800).reshape(40,20)
 alljobs=[]
 for f in range(10):
    rng=np.random.default_rng(294103+f)
    te=base[:,2*f:2*f+2].reshape(-1)
    left=np.delete(base,[2*f,2*f+1],axis=1)
    z=np.stack([rng.permutation(v) for v in left])
    a,b,da,db,shared=np.split(z,[4,8,12,16],axis=1)
    for arm,(l,r) in enumerate([(da,db),(a,db),(da,b)]):
        train=np.hstack([shared,l,r]).ravel()
        assert len(set(train))==400 and not set(train)&set(te)
        assert [len(set(train)&set(t.ravel())) for t in [a,b]]==[[0,0],[160,0],[0,160]][arm]
        alljobs.append(dict(train=train.tolist(),A=a.ravel().tolist(),B=b.ravel().tolist(),test=te.tolist()))
 return alljobs
def read(n):
 raw=(root/'frames'/n).read_bytes()
 with Image.open(io.BytesIO(raw)) as im:
    pix=np.array(im.convert('RGB').resize((112,112),Image.Resampling.BILINEAR))
 return sha256(raw).hexdigest(),sha256(pix.tobytes()).hexdigest(),pix
def main():
 t=time.time()
 rows=json.loads((root/'cohort.json').read_bytes())
 q=[x for x in rows if x['slot']<4]+[x for x in rows if x['slot']==4]
 assert len(set(x['event'] for x in q))==900
 assert not {x['camera'][0] for x in q[:800]}&{x['camera'][0] for x in q[800:]}
 assert [x['label'] for x in q]==np.repeat(np.arange(10),80).tolist()+np.repeat(np.arange(10),10).tolist()
 names=[n for x in q for n in x['frames']]
 with ThreadPoolExecutor(4) as e: info=dict(zip(names,e.map(read,names)))
 seen={};images=[];clashes=[]
 for i,x in enumerate(q):
    x['digests']=[info[k][:2] for k in x['frames']]
    for raw,h in x['digests']:
        if seen.setdefault(h,i)!=i:clashes.append((i,seen[h]))
    images.append(np.stack([info[x['frames'][k]][2] for k in [0,-1]]))
 assert not clashes,clashes[:20]
 assert len(images)==900
 a=np.stack(images)
 np.save(root/'pixels.npy',a)
 meta=dict(records=q,split=split(q),image_sha=sha(root/'pixels.npy'),label_sha=sha(root/'labels.json'),
           design=sha(root/'DESIGN.md'),cohort=sha(root/'cohort.json'),prepare=sha(__file__),selector=sha(root/'sample.py'))
 p=root/'manifest.json'
 s=json.dumps(meta,separators=(',',':'))
 if p.exists():assert p.read_bytes()==s.encode()
 else:p.write_bytes(s.encode())
 print('Prepared',len(names),'unique inputs',len(seen),'sha',sha(p),'seconds',time.time()-t,flush=True)
if __name__=='__main__':main()
