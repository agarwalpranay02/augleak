"""Independent reconstruction of the primary estimand from class indices and exact tie weights."""
from pathlib import Path
import numpy as np,csv,json,hashlib
from collections import Counter,defaultdict
from fractions import Fraction as F
from statistics import mean
root=Path(__file__).resolve().parent
def sha(q):return hashlib.sha256(q.read_bytes()).hexdigest()
def read(k):return list(csv.DictReader((root/k).open()))
def avg(s):return mean(list(s))
def winners(h):return [m for m in h if h[m]==max(h.values())]
def lookup(train,test,rec):
 dist=defaultdict(Counter)
 for i in train:dist[rec[i]['camera'][0]][rec[i]['label']]+=1
 return avg(F(int(rec[i]['label'] in w),len(w))*100 for i in test for w in [winners(dist[rec[i]['camera'][0]]) or list(range(10))])
def main():
 meta=json.loads((root/'manifest.json').read_bytes())
 lock=json.loads((root/'fits/lock.json').read_bytes())
 assert sha(root.parent/'tracks/train.py')==lock['util']
 for script,key in [('sample.py','selector'),('cohort.json','cohort')]:assert sha(root/script)==meta[key]
 rec=meta['records']
 assert len(set(x['event'] for x in rec))==900
 assert len(set(x for v in rec for x in v['frames']))==1700
 assert all(v['label']==i//80 for i,v in enumerate(rec[:800]))
 observed={(int(r['pool']),r['block']):list(map(int,r['winners'])) for r in read('choices.csv') if r['menu']=='final'}
 signed=[];shifted=[];lift=[];gaps=[];site=[];outcomes=Counter();frequencies=Counter();agree=0
 for i in range(90):
    f=i//9;arm=i%3;s=meta['split'][3*f+arm]
    a,b,t,r=[set(s[k]) for k in ('A','B','test','train')]
    assert not a&b and not t&(a|b|r) and (a|b)&r==[set(),a,b][arm]
    assert t=={j for j in range(800) if (j%20)//2==f}
    for block,k in [(a,4),(b,4),(t,2),(r,10)]:
        assert Counter((rec[v]['label'],tuple(rec[v]['camera'])) for v in block)==Counter({(rec[j]['label'],tuple(rec[j]['camera'])):k for j in range(0,800,20)})
    for j,k in zip(s['train'],meta['split'][3*f]['train']):
        assert rec[j]['camera']==rec[k]['camera'] and rec[j]['label']==rec[k]['label']
    site.append(lookup(r,t,rec))
    y=[rec[v]['label'] for v in s['A']+s['B']+s['test']+list(range(800,900))]
    hits={}
    for j in range(3):
        with np.load(root/'fits'/f'fit{3*i+j:03}.npz') as z:
            raw=z['logits'][-1].tolist()
            hits[j+3]=[v.index(max(v))==truth for v,truth in zip(raw,y)]
    vals=[{j:sum(v[p:p+160]) for j,v in hits.items()} for p in [0,160]]
    w=[winners(v) for v in vals]
    assert w==[observed[i,u] for u in 'AB']
    def acc(h,lo,hi):return avg(F(100*sum(hits[j][lo:hi]),hi-lo) for j in w[h])
    if not arm:
        gaps.append(acc(0,320,400)-acc(1,320,400));continue
    c,e=2-arm,arm-1
    lift.append(F(100*(max(vals[e].values())-max(vals[c].values())),160))
    signed.append(acc(c,320,400)-acc(e,320,400))
    shifted.append(acc(c,400,500)-acc(e,400,500))
    agree+=w[c]==w[e]
    for h,role in [(c,'clean'),(e,'exposed')]:
        for j in w[h]:frequencies[role,j]+=F(1,len(w[h]))
    outcomes['loss' if signed[-1]>0 else 'gain' if signed[-1]<0 else 'zero']+=1
 for k,x in [('cost',signed),('lift',lift),('absolute',list(map(abs,gaps))),('gap',gaps)]:
    assert abs(float(avg(x))-float(read('summary.csv')[0][k]))<1e-11
 assert abs(float(avg(shifted))-float(read('summary.csv')[1]['cost']))<1e-11
 print('primary',avg(signed),'lift',avg(lift),'other sites',avg(shifted))
 print('site only',min(site),max(site),'dev/shift locations',*[len(set(v['camera'][0] for v in rec[t])) for t in (slice(800),slice(800,None))])
 print('signs',outcomes,'same',agree,'weights',frequencies)
 times=read('timing.csv')
 for name in ['resnet','mobile','dino']:
    rows=[x for x in times if x['model']==name]
    print(name,len(rows),sum(float(x['seconds']) for x in rows),max(int(x['memory']) for x in rows)/2**20,rows[0]['parameters'])
if __name__=='__main__':main()
