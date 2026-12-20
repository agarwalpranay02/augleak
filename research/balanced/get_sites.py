from pathlib import Path
import collections,json,random,hashlib,io,time,threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
import requests
root=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def cohort():
 rng=random.Random(607319)
 species=['gazellethomsons','wildebeest','zebra']
 d=collections.defaultdict(list)
 for f in ['eligible.json','eligible2.json','eligible3.json']:
    for row in json.loads((root/f).read_bytes()):d[row['site'],row['name']]+=row['events']
 sites=sorted({a for a,b in list(d) if all(len(set(x[1] for x in d[a,c]))>=8 for c in species)})
 assert len(sites)==61
 rng.shuffle(sites)
 records=[]
 for i,s in enumerate(sites[:60]):
    for y,c in enumerate(species):
        events=d[s,c]; rng.shuffle(events)
        selected={}
        for k,day,a,b in events:selected.setdefault(day,(k,a,b))
        roles=['A','B','DA','DB','C','C','C','T'] if i<30 else ['U']*4
        for (day,(k,a,b)),role in zip(selected.items(),roles):
            records.append(dict(site=s,label=y,event=k,date=day,role=role,first=a if role not in 'TU' else None,last=b if role in ['A','B','T','U'] else None))
 return records
tls=threading.local()
def retrieve(file):
 if not hasattr(tls,'session'):tls.session=requests.Session()
 path=root/'cache'/(file.split('/')[-1]+'.npz')
 if path.exists():
    with np.load(path) as z:return z['x'],str(z['raw'])
 for i in range(5):
    try:
        r=tls.session.get('https://lilawildlife.blob.core.windows.net/lila-wildlife/snapshotserengeti-unzipped/'+file,timeout=45)
        r.raise_for_status()
        x=np.asarray(Image.open(io.BytesIO(r.content)).convert('RGB').resize((112,112),Image.Resampling.BILINEAR))
        h=hashlib.sha256(r.content).hexdigest()
        np.savez(path,x=x,raw=h)
        return x,h
    except Exception as e:
        if i==4:
            print('failed',file,str(e)[:120],flush=True)
            return None
        time.sleep(2**i)
def main():
 (root/'cache').mkdir(exist_ok=True)
 records=cohort() if not (root/'manifest.json').exists() else json.loads((root/'manifest.json').read_bytes())['records']
 pairs=[(i,k,r[k]) for i,r in enumerate(records) for k in ('first','last') if r[k]]
 assert len({Path(f).name for i,k,f in pairs})==len(pairs)==1260
 t=time.time();data=[];seen={}
 with ThreadPoolExecutor(12) as pool:
    for j,((i,k,f),result) in enumerate(zip(pairs,pool.map(retrieve,[f for i,k,f in pairs]))):
        if result is None:continue
        x,h=result
        digest=hashlib.sha256(x.tobytes()).hexdigest()
        if seen.setdefault(digest,i)!=i:print('duplicate',i,seen[digest])
        records[i][k+'_sha']=h;records[i][k+'_index']=j
        data.append(x)
        if j%50==0: print(j,round(time.time()-t),flush=True)
 assert len(data)==len(pairs) and len(seen)==len(set(hashlib.sha256(x.tobytes()).hexdigest() for x in data))
 assert all(seen[hashlib.sha256(data[records[i][k+'_index']].tobytes()).hexdigest()]==i for i,k,f in pairs)
 np.save(root/'pixels.npy',np.stack(data))
 payload=dict(design=sha(root/'DESIGN.md'),image_sha=sha(root/'pixels.npy'),records=records)
 if (root/'manifest.json').exists():assert payload==json.loads((root/'manifest.json').read_bytes())
 else:(root/'manifest.json').write_bytes(json.dumps(payload).encode())
 print('complete',len(data),len(seen))
if __name__=='__main__':main()
