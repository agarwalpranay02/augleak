"""Plot per-decision verification costs with common census and disagreement fallbacks."""
from pathlib import Path
import csv,sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from compare import rows,sets
root=Path(__file__).resolve().parent
def main(dst):
    plt.rcParams.update({'pdf.fonttype':42,'font.size':8.4,'font.family':'DejaVu Sans','axes.linewidth':.65})
    t=rows('trials.csv')
    q=[v for v in rows('eventaudit.csv') if v['mode']=='image']
    fig,axs=plt.subplots(1,2,figsize=(5.45,2.12),sharey=True)
    style=[('#116964','-','Image reports'),('#b04a19','--','Random reports')]
    for a,title,archive,n in zip(axs,['Traffic signs','Camera events'],[0,1],[30,60]):
        for k,(color,ls,label) in enumerate(style):
            if archive==0:
                data=[int(r['used'])/8.49 for r in t if r['mode']==['image','placebo'][k] and r['divisor']=='20']
                v=np.array(data).reshape(30,64).mean(1)
            else:
                v=np.array([float(r['mean'])/3.2 for r in rows('eventaudit.csv') if r['mode']==['image','random'][k]])
            assert len(v)==n and np.isclose(v.mean(),[[9.24893,74.02612],[55.74276,79.62695]][archive][k])
            xs,counts=np.unique(np.round(v,9),return_counts=True)
            a.step(np.r_[0,xs,102],np.r_[0,np.cumsum(counts)*100/n,100],where='post',lw=1.55,c=color,ls=ls,label=label)
        a.set_xlim(0,102);a.set_ylim(-2,103);a.set_xticks(np.arange(0,101,25));a.set_yticks(np.arange(0,101,25))
        a.set_title(title,loc='left',fontsize=9.4,weight='bold',pad=4)
        a.spines[['top','right']].set_visible(False)
        a.set_axisbelow(True);a.grid(axis='y',color='#d5dde1',linewidth=.55)
        a.tick_params(length=2,pad=2)
    axs[0].set_ylabel('Decisions covered (%)')
    fig.text(.535,.035,'Mean share of groups checked per decision (%)',ha='center',fontsize=8.5)
    fig.legend(*axs[0].get_legend_handles_labels(),ncol=2,loc='upper center',frameon=False,bbox_to_anchor=(.54,1.04))
    fig.subplots_adjust(left=.111,bottom=.24,right=.967,top=.736,wspace=.18)
    fig.savefig(dst/'workload.pdf',metadata={'CreationDate':None,'ModDate':None})
if __name__=='__main__':main(Path(sys.argv[1]))
