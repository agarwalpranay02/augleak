"""Audit a naturally occurring benchmark ranking from archived aggregate counts."""
from pathlib import Path
import json,csv,sys
root=Path(sys.argv[1])/'results';out=Path(sys.argv[2])
r=json.loads((root/'plantdoc_confirmed_probes.json').read_bytes())
pairs=json.loads((root/'plantdoc_manual.json').read_bytes())['pairs']
audit=json.loads((root/'audit_plantdoc.json').read_bytes())
n=audit['n_test']; m=len({p['test'] for p in pairs if p['same_photo']})
assert (len(pairs),m,n)==(40,17,236)
records=[]
for name,values in r.items():
 for rule in ['lp','nn']:
  row=dict(encoder=name,rule=rule)
  for subset,count in [('all',n),('dup',m),('rest',n-m)]:
   hits=count*values[rule+'_'+subset]
   assert abs(hits-round(hits))<1e-9 and values['n_dup']==m
   row[subset]=round(hits)
  assert row['all']==row['dup']+row['rest']
  row['shift']=100*(row['all']/n-row['rest']/(n-m))
  records.append(row)
assert len(records)==6
with (out/'plantdoc.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=records[0]);w.writeheader();w.writerows(records)
for r in records:print(r)
