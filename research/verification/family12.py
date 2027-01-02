"""Check shared obligations using the historical greedy implementation and a direct report census."""
import sys,csv,itertools
from pathlib import Path
import numpy as np
root=Path(sys.argv[1] if len(sys.argv)>1 else '.').resolve()
sys.path.insert(0,str(root/'v10'))
from engine import Engine
out=root/'output/v12';out.mkdir(exist_ok=True,parents=True)
records=[]
for label,e in [('remove',1),('create',1),('remove',2)]:
    strings=['001']*(2*e+2)+['010']*(2*e)+['011','110'] if label=='remove' else '010 010 011 011 100 100 101 110'.split()
    X=np.array([list(map(int,s)) for s in strings])
    n=len(X);U=np.arange(2**n)
    bits=((U[:,None]>>np.arange(n))&1).astype(int);scores=bits@X
    incumbent=int(scores[-1].argmax())
    orders=[(0,1,2),(incumbent,*[j for j in range(3) if j!=incumbent])]
    winners=[];good=[]
    def masks(d):return [sum(1<<i for i in ix) for count in range(d+1) for ix in itertools.combinations(range(n),count)]
    for order in orders:
        f=np.array(order)[scores[:,order].argmax(1)]
        valid=np.ones(len(f),bool)
        for z in masks(2*e):valid &= f[U^z]==f
        winners.append(f);good.append(valid)
    common=good[0]&good[1];assert np.all(winners[0][common]==winners[1][common])
    for i,order in enumerate(orders):
        greedy=None;count=0;maximum=0
        if e==1:
            greedy=0
            for u in U[common]:
                g=Engine(np.vstack([X,[0,0,0]]),np.r_[bits[u],1],order)
                for k in range(n+1):
                    w,p,b=g.single(True,g.D,k,cap=n)
                    assert w==winners[i][u]
                    greedy=max(greedy,len(p))
        if label=='remove' and i==0:
            shared=list(range(2*e+2,4*e+2));one=n-2
            seq=shared+list(range(2*e+2))+[n-1]
            response=np.full(len(bits),-1,int);cost=np.full(len(bits),n-1,int)
            for h,y in enumerate(bits):
                votes=0
                for j,l in enumerate(seq,1):
                    votes+=int(y[l]==X[l,2])
                    if votes>=3*e+2:response[h]=2;cost[h]=j;break
                    if j-votes>=3*e+2:
                        s=sum(y[l] for l in shared)
                        extra=int(s<e+1 and j<n-1)
                        if s+extra*y[one]>=e+1:response[h]=1
                        cost[h]=j+extra;break
            for z in masks(e):
                answers=response[U^z]
                assert ((answers<0)|(answers==winners[i])).all() and (answers[common]>=0).all()
                count+=len(U);maximum=max(maximum,int(cost[(U^z)[common]].max()))
            assert maximum==n-1
        records.append([label,e,''.join('ABC'[j] for j in order),int(good[i].sum()),int(common.sum()),greedy,count,maximum if count else None])
print(records)
with (out/'family12.csv').open('w',encoding='utf8',newline='') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow('menu e order own common greedy general_policy_pairs max_required'.split());w.writerows(records)
