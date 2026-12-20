"""Exploratory location sensitivity for the previous iWildCam experiment."""
from pathlib import Path
import csv,numpy as np
here=Path(__file__).resolve().parent
other=next(x/'wildlife' for x in here.parents if (x/'wildlife/sourcecost.csv').exists())
rows=list(csv.DictReader((other/'sourcecost.csv').open()))
ids=sorted({int(r['site']) for r in rows})
z=np.array([[float(r['cost']),int(r['site'])] for r in rows])
assert len(z)==2400 and len(ids)==33
s=np.array([z[z[:,1]==i,0].sum() for i in ids])
n=np.array([(z[:,1]==i).sum() for i in ids])
k=np.random.default_rng(601).integers(0,len(ids),(10000,len(ids)))
for v in [s[k].sum(1)/n[k].sum(1),(s/n)[k].mean(1)]:
 print('CI',np.percentile(v,[2.5,97.5]))
print('event weighted',s.sum()/n.sum(),'site weighted',(s/n).mean(),'site counts +/-/0',sum(s>0),sum(s<0),sum(s==0))
