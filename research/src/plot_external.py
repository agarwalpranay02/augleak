"""Rebuild the matched two-corpus figure from aggregate panel counts."""
from pathlib import Path
import json,argparse
from statistics import mean,stdev
import numpy as np
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import MultipleLocator

def plot(cifar,external,target):
    plt.rcParams.update({"font.size":8.2,"pdf.fonttype":42,"axes.spines.top":False,
                         "axes.spines.right":False,"axes.spines.left":False,"axes.spines.bottom":False})
    fig,axs=plt.subplots(1,2,sharey=True,figsize=(5.48,2.14))
    limits=[0,0]
    levels=[0,20,40,60,80,100]
    for panel,(name,folder) in enumerate([("CIFAR-10",cifar),("EuroSAT RGB",external)]):
        ax=axs[panel]
        a,b=[json.loads((folder/f"replication_{n}.json").read_bytes())["panels"] for n in ("sscd","dinov2_s14")]
        ax.set_axisbelow(True)
        ax.grid(axis='y',color='#dde2e6',lw=.5)
        ax.axhline(0,color="#344450",lw=.9)
        for k,colour,shape,ls,label in [(1,"#006563","o","-","1 neighbour"),(5,"#a54113","s","--","5 neighbours")]:
            means=[];ci=[]
            for f in levels:
                key=f"k{k}_{f}"
                vals=[(s[key]-d[key])/3 for s,d in zip(a,b)]
                means.append(mean(vals)); ci.append(stdev(vals)*2.26215716/np.sqrt(len(vals)))
                limits[0]=min(limits[0],means[-1]-ci[-1]);limits[1]=max(limits[1],means[-1]+ci[-1])
            ax.errorbar(levels,means,yerr=ci,fmt=shape,ls=ls,linewidth=1.2,elinewidth=.8,
                        markersize=3.2,capsize=1.7,color=colour,label=label)
        ax.set_title(name,loc="left",fontsize=9.1,fontweight="bold",pad=4)
        ax.set_xlim(-4,104)
        ax.set_xticks(levels)
        ax.tick_params(length=0,pad=3,labelsize=7.6)
    axs[0].set_ylim(5*np.floor((limits[0]-2)/5),5*np.ceil((limits[1]+2)/5))
    axs[0].yaxis.set_major_locator(MultipleLocator(10))
    axs[0].set_ylabel("SSCD − DINOv2 (points)",fontsize=8)
    fig.text(.545,.045,"Queries with an edited copy in the gallery (%)",ha="center",fontsize=8.1)
    fig.legend(*axs[0].get_legend_handles_labels(),loc="upper center",bbox_to_anchor=(.53,1.025),frameon=False,ncol=2)
    fig.subplots_adjust(left=.122,right=.976,bottom=.231,top=.772,wspace=.135)
    fig.savefig(target,metadata={"CreationDate":None})
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("cifar",type=Path)
    p.add_argument("eurosat",type=Path)
    p.add_argument("target",type=Path)
    args=p.parse_args()
    plot(args.cifar,args.eurosat,args.target)

