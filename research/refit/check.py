"""Second score calculation using counts and explicit per-class recall. Does not import score.py."""
import numpy as np
from pathlib import Path
import csv, math
from fractions import Fraction
root=Path(__file__).resolve().parent

def check():
    idx=np.load(root.parent/'tracks/runs/index.npz')
    t=idx['info'];lab=idx['y']
    test=lab[26640:]
    byclass=np.bincount(t[:,0])//30//3
    assert len(byclass)==43 and sum(byclass)==283
    y=np.repeat(np.arange(43),6*byclass)
    records=list(csv.DictReader((root/'choices.csv').open()))
    rows=list(csv.DictReader((root/'candidates.csv').open()))
    assert len(records)==len(rows)==90
    n=0;out=0
    for part,seed in [(941001,84292),(941001,84293),(941001,84294),(941011,84291),(941012,84291),(941013,84291)]:
        fits=[]
        for name in ['resnet','mobile','dino']:
            f=np.load(root/'runs'/f'{part}_{seed}_{name}.npz')
            z=f['valid'].astype(float).reshape(4,3,1698,43)
            assert np.array_equal(z.argmax(-1).ravel(),f['pred'][:-12630])
            tacc=Fraction(100*int(sum(f['pred'][-12630:]==test)),12630)
            fits.append((z,tacc))
        for v,tag in enumerate(['initial','extra1','extra2','extra3','pooled']):
            def current(r):
                return int(r['part'])==part and int(r['seed'])==seed and r['view']==tag
            candidates=[r for r in rows if current(r)]
            assert len(candidates)==3
            val=[[],[],[]]
            for (z,a),line in zip(fits,candidates):
                assert abs(float(a)-float(line['test']))<1e-10
                for b in range(3):
                    scores=z[v,b] if v!=4 else np.concatenate([arr[b] for arr in z])
                    target=np.tile(y,len(scores)//len(y))
                    hit=scores.argmax(1)==target
                    balanced=sum(Fraction(int(hit[target==c].sum()),int((target==c).sum())) for c in range(43))*100/43
                    u=scores-scores.max(1,keepdims=True)
                    ll=(np.log(np.exp(u).sum(1))-u[np.arange(len(u)),target]).mean()
                    assert int(hit.sum())==int(line[f'correct{b}'])
                    assert abs(float(balanced)-float(line[f'balanced{b}']))<1e-10
                    assert abs(ll-float(line[f'logloss{b}']))<1e-10
                    val[b].append((int(hit.sum()),balanced,-ll))
                    out+=1
            for m,metric in enumerate(['accuracy','balanced','logloss']):
                r,=[r for r in records if current(r) and r['metric']==metric]
                acc=[]
                for b,k in enumerate(['exposed','clean1','clean2']):
                    crit=[q[m] for q in val[b]]
                    picks=[i for i in range(3) if crit[i]==max(crit)]
                    assert r[k]==''.join('RMD'[i] for i in picks)
                    acc.append(sum(fits[i][1] for i in picks)/len(picks))
                loss=(acc[1]+acc[2])/2-acc[0]
                assert abs(float(loss)-float(r['cost']))<1e-10
                assert abs(float(abs(acc[1]-acc[2]))-float(r['gap']))<1e-10
                assert abs(float(acc[0])-float(r['exposed_test']))<1e-10
                margin=sorted(q[m] for q in val[0])
                assert abs(float(margin[2]-margin[1])-float(r['margin']))<1e-10
                lift=sum(2*x[0]-y0[0]-y1[0] for x,y0,y1 in zip(*val))*100/(6*len(target))
                assert abs(lift-float(r['lift']))<1e-10
                n+=1
    assert n==90 and out==270
    print('Verified',out,'candidate-block results and',n,'selection contrasts.')
if __name__=='__main__':check()
