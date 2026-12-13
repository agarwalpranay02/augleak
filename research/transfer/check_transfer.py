"""Independent calculations using the Python standard library and integer counts."""
from pathlib import Path
from fractions import Fraction
import csv,math,json,statistics as st,sys,hashlib
def read(path):
    with path.open(newline='') as f:return list(csv.DictReader(f))
def near(a,b):
    assert abs(float(a)-float(b))<1.e-8,(a,b)
def probability(stat):
    # Student(9) two-sided tail by integrating cos(theta)^8, t=3 tan(theta).
    angle=math.atan(abs(stat)/3)
    def mass(x):
        m=x
        for k in (2,4,6,8):m=(math.sin(x)*math.cos(x)**(k-1)+(k-1)*m)/k
        return m
    return max(0.,1.-mass(angle)/mass(math.pi/2))
def select(scores,names,col):
    best=max(int(scores[n][col]) for n in names)
    top={n for n in names if int(scores[n][col])==best}
    acc=sum(Fraction(100*int(scores[n]['T']),int(scores[n]['n'])) for n in top)/len(top)
    return top,acc
def run(root):
    summary=read(root/'summary.csv');panels=read(root/'panels.csv')
    counts=read(root/'counts.csv')
    arms={}
    for r in counts:
        k=r['dataset'],int(r['panel']),int(r['arm'])
        pool=arms.setdefault(k,{})
        assert r['model'] not in pool
        assert int(r['mix1'])+int(r['mix2'])==int(r['A'])+int(r['B'])
        assert all(0<=int(r[x])<=int(r['n']) for x in ('A','B','T','mix1','mix2'))
        pool[r['model']]=r
    ds={r['dataset'] for r in summary}
    n=sum(int(r['n'])*3 for r in counts)
    assert n==sum(item['predictions'] for item in json.loads((root/'audit.json').read_bytes()).values())
    fresh=ds-{'cifar','euro'}
    assert len(summary)==6*len(ds)+3*len(fresh)
    assert len(panels)==10*len(summary) and len(arms)==30*len(ds)
    pvals=[]
    for r in summary:
        d,g=r['dataset'],r['menu']
        if g in ('vit','mixer','patch'):
            names=[arch+str(ep) for arch in (['vit','mixer'] if g=='patch' else [g]) for ep in (4,8,12)]
        else:
            heads=['knn1','knn5','ridge0.1','ridge1','ridge10']+(['centroid','rbf'] if g=='expanded' else [])
            names=[a+'_'+b for a in ['mobile','resnet'] for b in heads if g in ('main','expanded') or g==a or b.startswith(g)]
        rows=[x for x in panels if x['dataset']==d and x['menu']==g]
        assert sorted(int(x['panel']) for x in rows)==list(range(10))
        changes=[]
        for row in rows:
            j=int(row['panel'])
            clean=expo=partial=lift=switch=tie=0
            for arm in (0,1):
                a=arms[d,j,arm]
                e,te=select(a,names,'AB'[arm])
                c,tc=select(a,names,'BA'[arm])
                clean+=tc/2;expo+=te/2
                switch+=int(not(c&e));tie+=int(max(len(e),len(c))>1)
                for col in ('mix1','mix2'):partial+=select(a,names,col)[1]/4
                for name in names:
                    u=a[name]
                    lift+=Fraction(50*(1-2*arm)*(int(u['A'])-int(u['B'])),len(names)*int(u['n']))
            for key,value in dict(clean=clean,exposed=expo,partial=clean-partial,cost=clean-expo,gain=lift,switch=switch,tie=tie).items():near(row[key],value)
            if g not in ('vit','mixer','patch'):
                a=arms[d,j,2]
                x,tx=select(a,names,'A');y,ty=select(a,names,'B')
                near(row['sham_abs'],abs(tx-ty));near(row['sham_switch'],int(not (x&y)))
            changes.append(float(clean-expo))
        for key in ['clean','exposed','partial','gain','switch','tie','sham_abs','sham_switch']:
            if r[key]!='':near(r[key],sum(float(x[key]) for x in rows)/(1 if key in ('switch','tie','sham_switch') else 10))
        m=st.mean(changes);se=st.stdev(changes)/math.sqrt(10);delta=se*2.2621571628540993
        near(r['cost'],m);near(r['lo'],m-delta);near(r['hi'],m+delta)
        p=probability(m/se) if se else float(m==0)
        near(r['p'],p)
        if d in fresh and g=='main':pvals.append((p,float(r['holm'])))
    last=0
    for i,(p,h) in enumerate(sorted(pvals)):
        last=min(1,max(last,(len(pvals)-i)*p));near(h,last)
    print('Verified',len(summary),'comparisons,',len(panels),'panel contrasts,',len(counts),'count rows and',n,'decisions represented by counts.')
if __name__=='__main__':run(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/'summary')
