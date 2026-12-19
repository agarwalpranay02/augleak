"""Apply table display conventions to upstream generated inputs, preserving full precision calculations."""
import csv,sys,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
dst=Path(sys.argv[1])
def read(k):return list(csv.DictReader((root/k).open()))
def save(file,lines):(dst/file).write_text('\n'.join(lines)+'\n',encoding='ascii')
def lines(file):return (dst/file).read_text('ascii').splitlines()
# Use exact cost already computed from all panels, without subtracting rounded levels.
l=lines('patches.tex')
if 'Estimate' not in l[2]:
    d={z.split(' & ')[0]:z.split(' & ')[-1].split()[0] for z in lines('domains.tex') if ' & ' in z}
    l[0]=l[0].replace('lrrr','lrrrr')
    l[2]=l[2].replace('Cost 95\\% interval','Estimate & 95\\% interval')
    for i in range(4,9):
        vals=l[i].split(' & ');vals.insert(4,d[vals[0]]);l[i]=' & '.join(vals)
    save('patches.tex',l)
l=lines('bounded.tex');orders=read('review/orders.csv')
if 'Coverage' not in l[2]:
    l[2]=r'$b$ & Sets & Coverage & Greedy & Margin & Random & Focus \\'
    for i in range(4,8):
        cells=l[i].split(' & ')
        def total(p):return sum(int(r['used']) for r in orders if r['b']==cells[0] and r['policy']==p)
        assert f"{total('greedy'):,}"==cells[3]
        l[i]=' & '.join([cells[0],cells[1]+'/140',f'{int(cells[1])/1.4:.1f}'+r'\%',*cells[3:5],f"{total('random'):,}",f"{total('focus'):,}"])+r' \\'
    save('bounded.tex',l)
l=lines('tracks.tex')
if l.count(r'\midrule')==1:
    l.insert(8,r'\midrule');save('tracks.tex',l)
l=lines('trackseeds.tex')
if not any('Mean' in x for x in l):
    q={r['pool']:r for r in read('tracks/summary.csv')}
    l[-2:-2]=[r'\midrule','Mean & '+' & '.join([f"{float(q[k]['cost']):.2f}" for k in ('all6','ridge6','nn6','all24')])+r' & 0.00 \\']
    save('trackseeds.tex',l)
for name in ('policies.tex','trackrules.tex','repeats.tex','refits.tex','redraw.tex','newarch.tex'):
    l=lines(name)
    save(name,[re.sub(r'(?<=& )-(\d+\.\d+)(?= )',r'$-\1$',x.replace('-0.00 ','0.00 ')) for x in l])
data=read('review/scale.csv')
lines_out=[r'\begin{tabular}{@{}rrrrrrrr@{}}',r'\toprule',r'Tracks & Views & Images & Clean & Exposed & Cost & Range & Balanced \\',r'\midrule']
for n,v in [(71,6),(283,6),(566,3),(566,6),(746,6)]:
    sub=[r for r in data if (int(r['tracks']),int(r['views']))==(n,v)]
    assert len(sub)==30
    mean=lambda k:sum(float(r[k]) for r in sub)/30
    a=[sum(float(r['cost']) for r in sub if int(r['seed'])==j)/3 for j in range(942001,942011)]
    lines_out.append(f"{n} & {v} & {n*v:,} & {mean('clean'):.2f} & {mean('exposed'):.2f} & {mean('cost'):.2f} & [{min(a):.2f}, {max(a):.2f}] & {mean('balanced'):.2f} "+r'\\')
save('diversity.tex',lines_out+[r'\bottomrule',r'\end{tabular}'])
