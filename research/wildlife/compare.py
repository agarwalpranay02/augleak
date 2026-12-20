"""Policy comparisons and machine-readable TeX tables. Uses no images or tests to choose."""
from pathlib import Path
import sys,csv,itertools,numpy as np
from decimal import Decimal,ROUND_HALF_UP
def fmt(z):
    return str(Decimal(str(round(float(z),10))).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP))
root=Path(__file__).resolve().parent
base=root.parent if (root.parent/'risk/risk.py').exists() else root.parent/'next'
sys.path.insert(0,str(base/'risk'))
from risk import sets
def rows(name):return list(csv.DictReader((root/name).open()))
def avg(r,k):return np.mean([float(x[k]) for x in r])
def table(folder,name,head,rows):
    a=[r'\begin{tabular}{@{}l'+'r'*(len(head)-1)+'@{}}',r'\toprule',' & '.join(head)+r' \\',r'\midrule']
    for r in rows:
        assert len(r)==len(head)
        a.append(' & '.join(r)+r' \\')
    (folder/(name+'.tex')).write_text('\n'.join(a+[r'\bottomrule',r'\end{tabular}'])+'\n',encoding='ascii',newline='\n')
def main(folder):
    folder.mkdir(parents=True,exist_ok=True)
    saved=rows('summary.csv')
    out=[]
    for key,name in [('final','Final networks'),('ce','Cross-entropy'),('cnn','CNNs only'),('all','Six checkpoints'),('resnet','ResNet-18'),('mobile','MobileNet'),('dino','DINOv2')]:
        a,b=[r for r in saved if r['menu']==key]
        assert a['domain']=='event' and b['domain']=='camera'
        out.append([name]+[fmt(z) for z in [a['clean'],a['exposed'],a['cost'],a['lift'],b['clean'],b['exposed'],b['cost']]]+[a['switches']])
    table(folder,'eventresults',['Candidates','Clean','Exp.','Cost','Lift','Clean','Exp.','Cost','Sw.'],out)
    def group(name,s):
        p=folder/(name+'.tex')
        p.write_text(p.read_text().replace(r'\toprule',r'\toprule'+'\n'+s+r' \\'),encoding='ascii',newline='\n')
    group('eventresults',r'& \multicolumn{4}{c}{Held-out events} & \multicolumn{3}{c}{New locations} &')
    costs=rows('signversion.csv')
    for key in ['all','ridge','local']:
        s=[a for a in costs if a['pool']==key]
        print(key,len(s),s[0]['tracks'],[avg(s,k) for k in ['clean','exposed','cost']],np.mean([float(a['cost']) for a in s]).round(3),np.array([float(a['cost']) for a in s]).reshape(-1,3).mean(1).round(3))
    sign=rows('trials.csv');wild=rows('eventaudit.csv')
    counts={}
    for pool,rep,arm,names,p,y in sets(False):
        if pool!='all6':continue
        x=(p[:,:5094]==y[:5094]).reshape(10,849,6).sum(-1).T
        counts[rep,arm]=int((np.ptp(x,axis=1)>0).sum())
    assert len(counts)==30
    out=[]
    for mode,key in [('image','Image'),('placebo','Random'),('reversed','Reversed')]:
        a=[r for r in sign if r['mode']==mode]
        b=[r for r in wild if r['mode']=={'image':'image','placebo':'random','reversed':'reverse'}[mode]]
        assert len(a)==3840 and len(b)==60
        v=[]
        for div in ['20','600']:
            z=[r for r in a if r['divisor']==div]
            m=[counts[int(r['rep']),int(r['arm'])] for r in z]
            n=[int(r['used']) if r['fallback']=='0' else d for r,d in zip(z,m)]
            assert all(k<=d for k,d in zip(n,m))
            print('sign',mode,div,'raw/cap/range',avg(z,'used')/8.49,np.mean(n)/8.49,np.percentile([int(r['used'])/8.49 for r in z],[10,50,90,100]))
            v.extend([avg(z,'used')/8.49,np.mean(n)/8.49])
        capped=[float(r['mean'])-int(r['fallback'])*(320-int(r['allsep']))/64 for r in b]
        assert all(k<=int(r['allsep']) for r,k in zip(b,capped))
        print('events',mode,'raw/cap/exact',avg(b,'mean')/3.2,np.mean(capped)/3.2,avg(b,'exact')/3.2)
        out.append([key]+['%.2f'%x for x in v+[avg(b,'mean')/3.2,np.mean(capped)/3.2,avg(b,'exact')/3.2]])
    print('all disagreements, signs/events',np.mean(list(counts.values()))/8.49,avg(b,'allsep')/3.2)
    table(folder,'auditcaps',['Report','Full','Cap','Full','Cap','Full','Cap','Exact'],out)
    group('auditcaps',r'& \multicolumn{2}{c}{Signs, single} & \multicolumn{2}{c}{Signs, family} & \multicolumn{3}{c}{Events, single}')
if __name__=='__main__':main(Path(sys.argv[1]))
