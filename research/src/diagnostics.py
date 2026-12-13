"""Post-plan candidate restrictions and selection frequencies, using aggregate integer counts."""
from analyze_crossover import *
from collections import Counter
def diagnostics(data):
    out={}
    for ds in DATASETS:
        out[ds]={}
        for label,names in {
           'all frozen':FROZEN,'DINOv2':FROZEN[:5],'CLIP':FROZEN[5:],
           'ridge only':[m for m in FROZEN if '_r' in m],
           'neighbours only':[m for m in FROZEN if '_k' in m],
           '1NN only':[m for m in FROZEN if '_k1' in m]}.items():
            values=[]
            votes=[Counter(),Counter()]
            for j in range(10):
                costs=[]
                for a in [0,1]:
                    obs=data[ds,j,a]
                    costs.append(metrics(obs,names)['cost'])
                    for side in [0,1]:
                        ids=winners({m:obs[m][side] for m in names})
                        for m in ids:votes[side][m]+=1/len(ids)
                values.append(mean(costs))
            out[ds][label]=dict(cost=interval(values),weights=votes)
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('counts',type=Path)
    p.add_argument('--save',type=Path)
    args=p.parse_args()
    out=diagnostics(read_aggregate(args.counts))
    if args.save:args.save.write_text(json.dumps(out,indent=2))
    for ds in out:
        for label,r in out[ds].items():
            print(ds,label,[round(v,3) for v in r['cost']])
            if label=='all frozen':print(r['weights'])
