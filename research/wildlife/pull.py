from remote import *
import json
from PIL import Image
import numpy as np, hashlib
frames=home/'frames';frames.mkdir(exist_ok=True)
rows=json.loads((home/'cohort.json').read_bytes())
names=[x for r in rows for x in r['frames']]
assert len(names)==len(set(names))==1700
def pull(name):
 f=frames/name
 key='iwildcam-2022/train/'+name
 if f.exists():
    import zlib
    assert zlib.crc32(f.read_bytes())==z.getinfo(key).CRC
    return
 data=original(z,key)
 with Image.open(io.BytesIO(data)) as im: im.verify()
 f.write_bytes(data)
if __name__=='__main__':
 t=time.time()
 with openzip() as z:
    print('Total bytes',sum(z.getinfo('iwildcam-2022/train/'+k).compress_size for k in names),flush=True)
    with cf.ThreadPoolExecutor(10) as ex:
        jobs={ex.submit(pull,k):k for k in names}
        for i,j in enumerate(cf.as_completed(jobs)):
            if j.exception():print('ERR',jobs[j],str(j.exception())[:180],flush=True)
            if i%50==0:print(i+1,'elapsed',round(time.time()-t),flush=True)
 assert all((frames/k).exists() for k in names)
 print('all frames verified',flush=True)
