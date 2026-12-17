# Independent direct enumeration of all one- and two-record reversals under full inspection.
import numpy as np
from pathlib import Path
import csv,json,sys
p=Path(sys.argv[1]);output=Path(sys.argv[2] if len(sys.argv)>2 else 'analysis')
def get(path):
 with path.open() as f:return {(r['dataset'],int(r['panel']),int(r['arm'])):r for r in csv.DictReader(f)}
logged=get(p/'transfer/summary/stress.csv')
target=get(output/'robustness.csv')
one=two=0
for (d,j,a),r in target.items():
 rec=json.loads((p/'transfer/results'/f'{d}_{j}.json').read_bytes())
 c=rec['spec']['nc'];q=rec['spec']['nq']
 pred=rec['pred'][a]; names=[k for k in pred if 'ridge' in k or 'knn' in k]
 x=np.array([[int(v==i//q) for i,v in enumerate(pred[k]) if i%q<2*q//3] for k in names],dtype=int).T
 clean=np.arange(len(x))%(2*q//3)//(q//3)!=a
 scores=x[clean].sum(axis=0); win=scores==scores.max()
 diff=x.copy();diff[clean]*=-1
 def changes(z):return np.any((z==z.max(axis=1,keepdims=True))!=win,axis=1).sum()
 b=changes(scores+diff);i,h=np.triu_indices(len(x),1);k=changes(scores+diff[i]+diff[h])
 assert b==int(logged[(d,j,a)]['flips_changing_winners'])
 assert (b==0)==bool(int(r['stable_1']))
 assert (k+b==0)==bool(int(r['stable_2']))
 one+=len(x);two+=len(i)
print('Verified one and two flips for',len(target),'fits:',one,two)
