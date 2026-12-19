"""Build the crossover tables with the standard library."""
from analyze_crossover import parse,summarize,DATASETS,FAMILIES
from diagnostics import diagnostics
from decimal import Decimal,ROUND_HALF_UP
def num(x):
    return str(Decimal(str(round(x,8))).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP))
def ci(x):
    return '['+num(x[1])+', '+num(x[2])+']'
def render_all(base,folder,table):
    records=parse(base/'crossover')
    results=summarize(records)
    rows=[]
    for ds in DATASETS:
        for fam in FAMILIES:
            d=results[ds][fam]
            rows.append([DATASETS[ds],fam,num(d['gain'][0]),num(d['clean'][0]),num(d['exposed'][0]),num(d['cost'][0]),ci(d['cost']),d['disjoint']])
    table(folder,'crossover',['Dataset','Pool','Lift','Clean','Exposed','Cost','95\\% CI','Switch'],rows)
    rows=[]
    for ds in DATASETS:
        for fam in FAMILIES:
            d=results[ds][fam]
            rows.append([DATASETS[ds],fam,d['tie_clean'],d['tie_exposed'],'/'.join(map(str,d['signs'])),num(d['mixed'][0]),ci(d['mixed'])])
    table(folder,'mixture',['Dataset','Pool','Tie C','Tie E',r'$-/0/+$','Mean cost','95\\% CI'],rows)
    sub=diagnostics(records)
    rows=[]
    for key in sub['cifar']:
        rows.append([key]+[v for ds in DATASETS for v in [num(sub[ds][key]['cost'][0]),ci(sub[ds][key]['cost'])]])
    table(folder,'restrictions',['Pool','CIFAR cost','95\\% CI','EuroSAT cost','95\\% CI'],rows)
