"""Compute all contrasts and exact validation-mixture diagnostics from saved class decisions."""
import csv,json,math,hashlib,argparse
from fractions import Fraction
from itertools import combinations
from pathlib import Path
from statistics import mean,stdev

CNN=[s+str(n) for s in ('plain','aug') for n in (5,10,20)]
FROZEN=[s+'_'+k for s in ('dinov2_s14','clip_b32') for k in ('k1','k5','r0.1','r1','r10')]
FAMILIES={'CNN':CNN,'Frozen':FROZEN,'Combined':CNN+FROZEN}
DATASETS={'cifar':'CIFAR-10','euro':'EuroSAT'}
def hashfile(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
def interval(v):
    assert len(v)==10
    d=2.262157163*stdev(v)/math.sqrt(10)
    return [mean(v),mean(v)-d,mean(v)+d]
def winners(x):
    return [k for k in x if x[k]==max(x.values())]
def policy_score(w,t):
    return mean(t[m] for m in w)

def integrate(c,e,t):
    """Integrate the test score selected by a weighted validation criterion over the unit interval."""
    g={k:e[k]-c[k] for k in c}
    knots={Fraction(0),Fraction(1)}
    for i,j in combinations(c,2):
        if g[i]!=g[j]:
            q=Fraction(c[i]-c[j],g[j]-g[i])
            if 0<q<1:knots.add(q)
    knots=sorted(knots)
    total=Fraction(0)
    initial=winners(c)
    last=-1000
    for a,b in zip(knots,knots[1:]):
        q=(a+b)/2
        chosen=winners({k:c[k]+q*g[k] for k in c})
        assert len({g[k] for k in chosen})==1
        slope=g[chosen[0]]
        assert slope>=last
        last=slope
        total+=(b-a)*Fraction(sum(t[k] for k in chosen),len(chosen))
    return policy_score(initial,t)-float(total)
def metrics(scores,names):
    c,e,t=({k:scores[k][i] for k in names} for i in range(3))
    wc,we=winners(c),winners(e)
    a,b=[policy_score(w,t) for w in (wc,we)]
    gap={k:e[k]-c[k] for k in c}
    for i in wc:
        for j in we:
            assert 0<=c[i]-c[j]<=gap[j]-gap[i]
    return dict(clean=a,exposed=b,cost=a-b,gain=mean(gap.values()),disjoint=int(set(wc).isdisjoint(we)),
                tie_clean=int(len(wc)>1),tie_exposed=int(len(we)>1),mixed=integrate(c,e,t),
                clean_best=max(c.values()),exposed_best=max(e.values()))
def summarize(records):
    summary={}
    for ds in DATASETS:
        summary[ds]={}
        for label,names in FAMILIES.items():
            groups=[[metrics(records[(ds,j,a)],names) for a in (0,1)] for j in range(10)]
            fields=list(groups[0][0])
            both={k:[mean(r[k] for r in pair) for pair in groups] for k in fields}
            row={k:interval(both[k]) for k in fields if not k.startswith('tie') and k!='disjoint'}
            row.update({k:sum(r[k] for pair in groups for r in pair) for k in ('tie_clean','tie_exposed','disjoint')})
            row['signs']=[sum((v>1e-9)-(v< -1e-9)==s for v in both['cost']) for s in (-1,0,1)]
            row['panels']=both['cost']
            summary[ds][label]=row
    return summary
def parse(folder):
    records={}
    runtime=[]
    here=Path(__file__).resolve().parent
    manifests=set()
    for ds in DATASETS:
        for j in range(10):
            d=json.loads((folder/f'{ds}_{j}.json').read_bytes())
            s=d['spec']
            assert (s['dataset'],s['panel'],s['seed'])==(ds,j,164000+j+100*(ds=='euro'))
            assert s['plan']==hashfile(here/'PLAN.md') and s['code']==hashfile(here/'crossover.py')
            manifests.add((ds,s['manifest']))
            assert len(d['arms'])==2 and d['seconds']>0
            runtime.append(d['seconds'])
            for a,arm in enumerate(d['arms']):
                assert a==arm['exposed']
                assert set(arm['predictions'])==set(CNN+FROZEN)
                assert set(arm['losses'])=={'False','True'}
                for loss in arm['losses'].values():assert len(loss)==20 and all(math.isfinite(x) for x in loss)
                result={}
                for m,labels in arm['predictions'].items():
                    assert len(labels)==300 and all(type(k)==int and 0<=k<10 for k in labels)
                    result[m]=tuple(sum(k==i//30 for i,k in enumerate(labels) if i%30//10==g) for g in [1-a,a,2])
                records[(ds,j,a)]=result
    assert len(manifests)==2
    print('Verified 192,000 predictions for 80 CNN runs and 400 frozen-feature choices. Seconds',round(sum(runtime),1))
    return records
def read_aggregate(path):
    records={}
    with path.open(newline='') as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==640
    for r in rows:
        ds,j,a=r['dataset'],int(r['panel']),int(r['arm'])
        assert ds in DATASETS and 0<=j<10 and a in (0,1)
        k=(ds,j,a)
        rec=records.setdefault(k,{})
        name=r['classifier']
        assert name in CNN+FROZEN and name not in rec
        v=tuple(int(r[x]) for x in ('clean','exposed','test'))
        assert min(v)>=0 and max(v)<=100
        rec[name]=v
    return records
def main():
    p=argparse.ArgumentParser(description=__doc__)
    inp=p.add_mutually_exclusive_group(required=True)
    inp.add_argument('--predictions',type=Path)
    inp.add_argument('--counts',type=Path)
    p.add_argument('--save',type=Path)
    a=p.parse_args()
    data=parse(a.predictions) if a.predictions else read_aggregate(a.counts)
    summary=summarize(data)
    for ds in summary:
        for fam,r in summary[ds].items():
            print(ds,fam,*[k+' '+str([round(x,3) for x in r[k]]) for k in ('gain','cost','mixed')],r['signs'],r['disjoint'])
    if a.save:
        a.save.mkdir(exist_ok=True,parents=True)
        (a.save/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
        with (a.save/'counts.csv').open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['dataset','panel','arm','classifier','clean','exposed','test'])
            for k,record in data.items():
                for name in CNN+FROZEN:w.writerow([*k,name,*record[name]])
        assert read_aggregate(a.save/'counts.csv')==data
if __name__=='__main__':main()
