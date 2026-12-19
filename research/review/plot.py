"""Four-panel conditional sensitivity figure, plus the complete point summaries."""
from pathlib import Path
import numpy as np, csv, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
def rows(k):return list(csv.DictReader((root/k).open()))
def col(z,k):return np.array([float(r[k]) for r in z])
dose=rows('tracks/dose.csv')
x=sorted({int(r['k']) for r in dose})
xx=np.array(x)*100/283
groups=[[[r for r in dose if int(r['k'])==k and int(r['seed'])==s] for k in x] for s in range(941001,941011)]
assert all(len(z)==6 for g in groups for z in g)
curves=[np.array([[col(z,f).mean() for z in g] for g in groups]) for f in ('cost','switch')]
assert abs(curves[0][:,-1].mean()-16.53576141462127)<1e-9
plt.rcParams.update({'font.family':'DejaVu Sans','pdf.fonttype':42,'font.size':8,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.linewidth':.55,'ytick.major.size':0,'xtick.major.size':2})
fig,ax=plt.subplots(2,2,figsize=(5.49,4.08))
fig.subplots_adjust(left=.085,right=.966,top=.898,bottom=.105,hspace=.70,wspace=.32)
ink='#1a303e';teal='#006966';clay='#ad4918'
for a,title in zip(ax.flat,['a   Cost (pp)','b   Weight off clean winner (%)','c   Cost by test class (pp)','d   Full winner set certified (%)']):
    a.grid(axis='y',color='#d5dee1',lw=.5);a.set_axisbelow(True)
    a.set_title(title,fontsize=8.3,weight='bold',loc='left',pad=5,color=ink)
for j,z in enumerate(curves):
    a=ax[0,j];v=z*(100 if j else 1)
    a.fill_between(xx,v.min(0),v.max(0),color=teal,alpha=.18,lw=0)
    a.plot(xx,v.mean(0),'-o',color=teal,lw=1.1,markersize=3)
    a.set(xticks=[0,20,40,60,80,100],xlabel='Exposed signs (%)',yticks=[0,25,50,75,100] if j else [0,4,8,12,16])
z=rows('tracks/classes.csv');a=ax[1,0]
assert len(z)==43
a.axhline(0,color=ink,lw=.65)
a.scatter(col(z,'n'),col(z,'cost'),s=12,c=teal,alpha=.8,edgecolors='none')
a.set(xlabel='Test frames in class',xticks=[0,200,400,600,800])
a=ax[1,1];z=rows('review/groups.csv')
for metric,c,style,label in [('raw',teal,'-o','Equal'),('fixed',clay,'--s','Inverse frequency')]:
    b=[0,1,2,5,10,20]
    y=[100*col([r for r in z if r['metric']==metric and int(r['budget'])==t],'certified').mean() for t in b]
    a.plot(b,y,style,color=c,label=label,lw=1.05,markersize=3.3,markerfacecolor='white' if metric=='raw' else c)
a.set(xlabel='Allowed wrong track records',xticks=[0,5,10,15,20],ylim=(-5,106),yticks=[0,25,50,75,100])
a.legend(loc='lower left',frameon=False,fontsize=7.2,handlelength=1.7)
fig.savefig(out/'track_diagnostics.pdf',metadata={'CreationDate':None})
