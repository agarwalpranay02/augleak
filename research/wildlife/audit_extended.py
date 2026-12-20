"""Paired sensitivity to the family size, exact finite-population boundary checks."""
from pathlib import Path
import sys,csv,math,itertools
import numpy as np
root=Path(__file__).resolve().parent
base=root.parent if (root.parent/'risk/risk.py').exists() else root.parent/'next'
sys.path.insert(0,str(base/'risk'))
import risk
from math import comb
from fractions import Fraction as F
def cross(n,k,divisor):
 # Prefix probability at h = C(n-a-b,h-a)/C(n,h).
 H=sorted(set([0,k//4,k//2,3*k//4,9*k//10]))
 mult=math.lcm(*(comb(n,h) for h in H+[k]))
 factors={h:mult//comb(n,h) for h in H+[k]}
 paths={(0,0):1};count=0
 for t in range(1,n+1):
    new={}
    for (a,b),num in paths.items():
        for i,j in ((a+1,b),(a,b+1)):
            if i>=k or j>n-k:continue
            den=comb(n-t,k-i)*factors[k]
            nume=sum(comb(n-t,h-i)*factors[h] for h in H if h>=i)
            if nume>divisor*len(H)*den:count+=num*comb(n-t,k-i)
            else:new[i,j]=new.get((i,j),0)+num
    paths=new
 return F(count,comb(n,k))
def main():
 out=[];rng=np.random.default_rng(130941)
 proxy=np.load(base/'risk/similarity.npy')
 for pool,rep,arm,names,p,y in risk.sets(False):
    if pool!='all6':continue
    truth=(np.arange(849)//283!=arm).astype(int)
    x=(p[:,:5094]==y[:5094]).reshape(10,849,6).sum(-1).T
    cls=y[:5094:6]
    for mode in ['image','placebo','reversed']:
        score=proxy[3*rep+arm] if mode=='image' else rng.random(849)
        reported=np.ones(849,int)
        for c in range(43):
            ix=rng.permutation(np.flatnonzero(cls==c))
            reported[ix[(-score[ix]).argsort()[:len(ix)//3]]]=0
        if mode=='reversed':reported=1-truth
        state=rng.bit_generator.state
        for div in [20,600]:
            rng.bit_generator.state=state
            m,used,full,ok=risk.audit(x,reported,truth,rng,alpha=1/div)
            for draw,(u,census) in enumerate(zip(used,full)):
                out.append([rep,arm,mode,div,draw,int(u),int(census),int(ok)])
        rng.permutation(849)
 assert len(out)==11520
 old=list(csv.DictReader((base/'risk/risk.csv').open()))
 for row in old:
    match=[e for e in out if (e[0],e[1],e[2],e[3])==(int(row['rep']),int(row['arm']),row['mode'],20)]
    assert len(match)==64 and np.mean([t[5] for t in match])==float(row['mean']) and sum(t[6] for t in match)==int(row['fallback'])
 with (root/'trials.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['rep','arm','mode','divisor','draw','used','fallback','correct']);w.writerows(out)
 for mode,div in itertools.product(['image','placebo','reversed'],[20,600]):
    z=[v for v in out if v[2]==mode and v[3]==div]
    a=np.array([v[5] for v in z])*100/849
    print(mode,div,a.mean(),np.percentile(a,[10,50,90]),sum(v[6] for v in z),np.percentile(a.reshape(30,64).mean(1),[10,50,90]),flush=True)
 for div in [20,600]:
    m,n,k=max((cross(n,k,div),n,k) for n in range(1,81) for k in range(1,n+1))
    assert m*div<=1
    print('exact',div,float(m),m,n,k,flush=True)
if __name__=='__main__':main()
