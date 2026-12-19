from score import *
from collections import Counter
for pool in ['all6','all24']:
 winners=[]; counts=[]; ranks=[]
 for args in sets(False):
  if args[0]!=pool:continue
  r,t=compare(*args);winners.extend([r['clean1_pick'],r['clean2_pick']]);counts.append(r['exp_pick'])
  ranks.append(sorted([c['test'] for c in t])[-1]-r['clean'])
 print(pool,Counter(winners),Counter(counts),'clean shortfall',np.mean(ranks))
 print(np.array([float(v['test']) for v in t]))
print(json.loads((here/'runs/source.json').read_bytes()))
