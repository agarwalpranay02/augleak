"""Check decisions with direct integer counts and a separate label aggregation."""
import numpy as np, csv, json, hashlib,statistics
from pathlib import Path
from fractions import Fraction
from design import blocks
base=Path(__file__).resolve().parent
r=base/'runs'
def check():
 t=np.load(r/'index.npz')
 y=t['y']; info=t['info']
 assert len(y)==39270 and len(info)==26640
 assert not any(json.loads((r/'source.json').read_bytes())[k]['intersection'] for k in ('84','112'))
 preds={f.stem:np.load(f)['pred'] for f in r.glob('*.npz') if f.stem!='index'}
 n=0; groups={}
 for row in csv.DictReader((base/'choices.csv').open()):
  idx=int(row['seed'])-941001; arm=int(row['arm']);pool=row['pool']
  A=blocks(info,941001+idx)
  val=A[:,:,:6].ravel();train=A[arm,:,6:].ravel()
  assert not set(train).intersection(val)
  for j,v in enumerate(A):
   sign_ids=lambda u:set(map(tuple,info[u.ravel(),:2]))
   expected=283 if arm==j else 0
   assert len(sign_ids(v[:,:6])&sign_ids(train))==expected
  labels=np.r_[y[val],y[26640:]]
  if pool in ['final','epochs']:
   rows=[preds[f'{model}_{arm}'][ep] for model in ['resnet','mobile','dino'] for ep in ([2] if pool=='final' else [0,1,2])]
  else:
   cols=range(5) if pool.startswith('all') else ([0,1] if pool.startswith('nn') else [2,3,4])
   rows=[preds[model+'_fixed'][idx,arm,int(pool.endswith('24')),col] for model in ['resnet','mobile'] for col in cols]
  c=np.array([[int((v[i:j]==labels[i:j]).sum()) for i,j in [(0,1698),(1698,3396),(3396,5094),(5094,17724)]] for v in rows])
  s=[]
  for k in range(3):
   winners=c[c[:,k]==max(c[:,k]),3]
   s.append(Fraction(int(sum(winners))*100,12630*len(winners)))
  exposed=s.pop(arm);cost=sum(s)/2-exposed
  results={'cost':cost,'clean':sum(s)/2,'exposed':exposed,'sham':abs(s[0]-s[1])}
  for name,expected in results.items():assert abs(float(row[name])-float(expected))<1e-10
  groups.setdefault((pool,idx),[]).append(float(cost))
  n+=1
 assert n==186 and all(len(x)==3 for x in groups.values())
 means=[statistics.mean(groups['all6',idx]) for idx in range(10)]
 print('Verified',n,'comparisons and',len(groups),'three-way rotations')
 print('Primary split means',means)
 print('Conditional mean and half-width',statistics.mean(means),2.262157163*statistics.stdev(means)/10**.5)
if __name__=='__main__':check()
