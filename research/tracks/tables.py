"""Regenerate three LaTeX tables. Supply an output directory."""
import csv,sys,numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent
dst=Path(sys.argv[1]);dst.mkdir(exist_ok=True,parents=True)
def rows(f):return list(csv.DictReader((here/(f+'.csv')).open()))
def fmt(f):return f'{float(f):.2f}' if abs(float(f))>.000001 else '0.00'
def table(file,align,cols,body):
 t=[r'\begin{tabular}{@{}'+align+r'@{}}',r'\toprule',' & '.join(cols)+r' \\',r'\midrule']
 for z in body:
  assert len(z)==len(cols)
  t.append(' & '.join(z)+r' \\')
 (dst/(file+'.tex')).write_text('\n'.join(t+[r'\bottomrule',r'\end{tabular}'])+'\n',encoding='ascii')
labels={'all6':'R+M','ridge6':'Ridge','nn6':'Neighbours','all24':'R+M','ridge24':'Ridge','nn24':'Neighbours','final':'Networks','epochs':'Checkpoints'}
x={r['pool']:r for r in rows('summary')}
def tag(k):return [labels[k],'24' if k.endswith('24') else '6']
table('tracks','lrrrrrr',['Pool','Frames','Lift','Clean','Exposed','Cost','Clean gap'],[tag(k)+[fmt(x[k][f]) for f in ['lift','clean','exposed','cost','sham']] for k in ['all6','ridge6','nn6','all24','final','epochs']])
table('trackrules','lrrrrrrr',['Pool','Frames','Cost','First','Last','Bal. test','Bal. pick','Both'],[tag(k)+[fmt(x[k][f]) for f in ['cost','first','last','balanced_test','balanced_pick','balanced_both']] for k in labels])
a=rows('partitions');b=rows('choices')
body=[]
for rep in range(941001,941011):
 u=[next(r['cost'] for r in a if int(r['seed'])==rep and r['pool']==k) for k in ['all6','ridge6','nn6','all24']]
 v=[r for r in b if int(r['seed'])==rep and r['pool']=='all6']
 body.append([str(rep)]+[fmt(z) for z in u]+[fmt(np.mean([float(t['sham']) for t in v]))])
table('trackseeds','lrrrrr',['Seed','R+M','Ridge','Neighbours','Dense','Clean gap'],body)
