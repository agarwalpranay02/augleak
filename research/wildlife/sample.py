from inspect_meta import *
import numpy as np
from hashlib import sha256
rng=np.random.default_rng(751176)
pool={}
for y,b in blocks.items():
 byloc={}
 for site,events in sorted(b.items(),key=lambda pair:-len(pair[1])):
    if len(events)>=20:byloc.setdefault(site[0],site)
 if len(byloc)>=4:pool[y]=list(byloc.values())[:4]
classes=sorted(pool,key=lambda x:(-sum(map(len,blocks[x].values())),x))[:10]
assert len(classes)==10
sites={k[0] for y in classes for k in pool[y]}
selected=[]
for c,y in enumerate(classes):
 b=blocks[y]
 extra=[s for s in sorted(b) if s[0] not in sites for _ in [1] if len(b[s])>=10]
 assert extra,(y,names[y])
 testsite=sorted(extra,key=lambda s:-len(b[s]))[0]
 print(y,names[y],pool[y],testsite,flush=True)
 for h,site in enumerate(pool[y]+[testsite]):
    for key in rng.choice(b[site],20 if h<4 else 10,replace=False):
        L=seq[key]; a=L[0];v=L[-1]
        selected.append(dict(label=c,category=y,event=key,camera=list(site),slot=h,frames=[a['file_name'],v['file_name']] if h<4 else [v['file_name']]))
Path('cohort.json').write_text(json.dumps(selected,indent=1))
print(len(selected),len(sites))
