"""Render the three transfer tables from the checked inference summaries."""
from pathlib import Path
from decimal import Decimal,ROUND_HALF_UP
import csv,sys
LABEL={'fashion':'Fashion-MNIST','digit':'MNIST','svhn':'SVHN','path':'PathMNIST','flowers':'Flowers','cifar':'CIFAR-10','euro':'EuroSAT'}
def fmt(x):
    v=Decimal(str(round(float(x),9))).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
    return '$'+format(v if v else abs(v),'f')+'$'
def table(out,name,headers,rows):
    body=[r'\begin{tabular}{@{}l'+'r'*(len(headers)-1)+r'@{}}',r'\toprule',' & '.join(headers)+r' \\',r'\midrule']
    for row in rows:
        assert len(row)==len(headers)
        body.append(' & '.join(map(str,row))+r' \\')
    body.extend([r'\bottomrule',r'\end{tabular}'])
    (out/(name+'.tex')).write_text('\n'.join(body)+'\n',encoding='utf8',newline='\n')
def render(summary,out):
    out.mkdir(parents=True,exist_ok=True)
    with (summary/'summary.csv').open(newline='') as f:data={(r['dataset'],r['menu']):r for r in csv.DictReader(f)}
    import statistics
    with (summary/'certificate.csv').open(newline='') as f:checks=list(csv.DictReader(f))
    cert=[]
    for d,name in LABEL.items():
        rows=[x for x in checks if x["dataset"]==d]
        assert len(rows)==20
        def percent(r,k):return float(r[k])*100/int(r["total"])
        delta=[statistics.mean(percent(r,'pruned')-percent(r,'adaptive') for r in rows if int(r['panel'])==j) for j in range(10)]
        effect=statistics.mean(delta)
        hw=2.26215716285*statistics.stdev(delta)/(10**.5)
        cert.append([name,rows[0]['total']]+[fmt(statistics.mean(percent(r,k) for r in rows)) for k in ('disagreement','random','pruned','adaptive')]+[fmt(effect),'['+fmt(effect-hw)+', '+fmt(effect+hw)+']'])
    table(out,'auditor',['Data','N','Disagree','Random','Pruned','Greedy','Saved',r'95\% interval'],cert)
    main=[];var=[];diag=[]
    def ci(r):return '['+fmt(r['lo'])+', '+fmt(r['hi'])+']'
    for d,name in LABEL.items():
        a=data[d,'main']
        def val(g):return fmt(data[d,g]['cost'])
        if d not in ('cifar','euro'):
            p=float(a['holm'])
            b=data[d,'patch']
            main.append([name,fmt(a['gain']),fmt(a['clean']),fmt(a['exposed']),val('main'),ci(a),r'$<0.001$' if p<.001 else f'{p:.3f}',val('patch')])
            diag.append([name,fmt(b['gain']),fmt(b['clean']),fmt(b['exposed']),ci(b),val('vit'),val('mixer'),int(float(b['switch']))])
        var.append([name,val('main'),val('ridge'),val('knn'),val('resnet'),val('mobile'),val('expanded'),fmt(a['partial']),int(float(a['switch'])),fmt(a['sham_abs'])])
    table(out,'domains',['Data','Lift','Clean','Exposed','Cost',r'95\% interval',r'$p_{\rm adj}$','Patch'],main)
    table(out,'domains_detail',['Data','Full','Ridge','NN','RN','MN','Plus','Half','Sw.','Sham'],var)
    table(out,'patches',['Data','Lift','Clean','Exposed',r'Cost 95\% interval','ViT','Mixer','Sw.'],diag)
if __name__=='__main__':render(Path(sys.argv[1]),Path(sys.argv[2]))



