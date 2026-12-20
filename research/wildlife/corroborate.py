"""Alternate integer-based sign scorer plus accuracy checks for camera traps."""
import csv,hashlib,json
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
import numpy as np
root=Path(__file__).resolve().parent
def read(name):return list(csv.DictReader((root/name).open()))
def main():
 h=np.load(root/'signversion.npz')
 y=h['y'];data=h['info']
 assert len(data)==39209 and (data[:,0]==-1).sum()==30 and int(h['shared'])==26640
 assert str(h['hashes'][0])=='d32ac4b5fa9a1cbd1994768413902e8193599d9434cf0a8eb9cfd00a6d3a290c'
 assert len(set(a['raw_sha256'] for a in read('overlap.csv')))==8
 pred=[np.load(root/(name+'_v2.npz'))['pred'] for name in ['resnet','mobile']]
 val=[]
 for c in range(43):
    lengths=Counter(data[data[:,0]==c,1])
    val.extend([c]*(6*(sum(k==30 for k in lengths.values())//3)))
 assert len(val)==419*6
 truth=y[-12630:];classes=np.bincount(truth)
 weights=100/(43*classes[truth])
 labels=np.r_[np.tile(val,3),truth]
 costs=read('signversion.csv')
 balanced=[];avg=[];clean=[];local=[]
 for rep in range(10):
    for a in range(3):
        hit=np.vstack([p[rep,a] for p in pred])==labels
        scores=np.stack([z.sum(1) for z in np.split(hit[:,:-12630],3,axis=1)])
        counts=hit[:,-12630:].sum(1)
        for tag,ix in [('all',range(10)),('ridge',[2,3,4,7,8,9]),('local',[0,1,5,6])]:
            def top(v):return [i for i in ix if v[i]==max(v[j] for j in ix)]
            w=[top(v) for v in scores]
            def gap(z):return (sum(z)-3*z[a])/2
            q=[F(int(counts[t].sum())*100,len(t)*12630) for t in w]
            e=next(r for r in costs if r['pool']==tag and int(r['rep'])==rep and int(r['arm'])==a)
            assert abs(float(gap(q))-float(e['cost']))<1e-10
            if tag=='all':
                clean.extend([t for j,t in enumerate(w) if j!=a]);local.append(w[a])
                balanced.append(gap([(hit[t,-12630:]@weights).mean() for t in w]))
                avg.append(float(gap(q)))
 print('mixed and balanced',np.mean(avg),np.mean(balanced),'clean/exposed',Counter(map(tuple,clean)),Counter(map(tuple,local)))
 assert round(float(np.mean(avg)),2)==17.47
 expected={('final','event'):[82.81,82.60,.21,10.73],('final','camera'):[32.175,31.9,.275,10.729]}
 for k,values in expected.items():
    r=next(r for r in read('summary.csv') if k==(r['menu'],r['domain']))
    assert all(abs(float(r[u])-v)<.005 for u,v in zip(('clean','exposed','cost','lift'),values))
 assert np.allclose(json.loads((root/'variation.json').read_bytes())['interval'],[-.13541667,.55208333])
 for mode,valid,err,fail in [('image',56,6408,2040),('random',55,9540,3001),('reverse',54,19200,3840)]:
    z=[r for r in read('eventaudit.csv') if r['mode']==mode]
    assert [sum(int(r[k]) for r in z) for k in ['valid','errors','fallback','wrong']]==[valid,err,fail,0]
 print('Verified sign results, wildlife summary and audit counts.')
if __name__=='__main__':main()
