"""Recreate refit appendix tables. Takes one output directory."""
from score import here, jobs, csv, sys, Path, np
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
def read(f):
    with (here/(f+'.csv')).open() as fp:return list(csv.DictReader(fp))
def fmt(v):
    return '0.00' if abs(float(v))<.000001 else f'{float(v):.2f}'
def table(name,headers,rows):
    lines=[r'\begin{tabular}{@{}l'+'r'*(len(headers)-1)+r'@{}}',r'\toprule',' & '.join(headers)+r' \\',r'\midrule']
    for j,r in enumerate(rows):
        assert len(r)==len(headers)
        if j==3:lines.append(r'\midrule')
        lines.append(' & '.join(map(str,r))+r' \\')
    lines.extend([r'\bottomrule',r'\end{tabular}'])
    (out/(name+'.tex')).write_text('\n'.join(lines)+'\n',encoding='ascii')
def getkey(r):return (int(r['part']),int(r['seed']))
a=read('choices');b=read('redraw')
all1=[];all2=[]
assert len(a)==90 and len(b)==18
for part,seed in jobs:
    tag='S'+str(seed-84291) if part==941001 else 'P'+str(part-941010)
    take={(q['view'],q['metric']):q for q in a if getkey(q)==(part,seed)}
    def get(v,m='accuracy'):return take[v,m]
    z=get('initial')
    picks='/'.join(z[k] for k in ['exposed','clean1','clean2'])
    all1.append([tag,picks,z['margin'],fmt(z['lift']),fmt(z['clean_test']),fmt(z['exposed_test']),fmt(z['cost'])]+[fmt(get(v)['cost']) for v in ['extra1','extra2','extra3','pooled']])
    w=sorted([r for r in b if getkey(r)==(part,seed)],key=lambda r:int(r['block']))
    assert [r['block'] for r in w]==['0','1','2']
    exp,c1,c2=[float(r['expected_test']) for r in w]
    cost=(c1+c2)/2-exp
    def pct(x):
        p=float(x)*100
        return r'$<0.01$' if 0<p<.005 else fmt(p)
    all2.append([tag]+[pct(w[0][k]) for k in ['resnet','mobile','dino','tie']]+[fmt((c1+c2)/2),fmt(exp),fmt(cost)]+[fmt(get('initial',m)['cost']) for m in ('balanced','logloss')])
table('refits',['Run','Picks','Lead','Lift','Clean','Exp.','Cost','B','C','D','Pool'],all1)
table('redraw',['Run','ResNet','Mobile','DINO','Tie','Clean','Exp.','Cost','Bal.','CE'],all2)
for rows in [all1,all2]:
    for x in rows:print(' '.join(str(i) for i in x))
