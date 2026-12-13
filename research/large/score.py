"""Validate all fitted arms and reconstruct the paired t intervals. Python 3.10+."""
from pathlib import Path
from fractions import Fraction
from statistics import mean,stdev
from math import sqrt,isfinite
import argparse,csv,hashlib,json
BASE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
def save(p,rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader();w.writerows(rows)
def count(pred,nc,n):
    assert len(pred)==nc*3*n and all(type(x)==int and 0<=x<nc for x in pred)
    return [sum(y==i//(n*3) and i//n%3==b for i,y in enumerate(pred)) for b in range(3)]
def extract(root,ref,out):
    rows=[];metrics=[]
    for ds,script,protocol,folder,nc,n in [('flowers','large_vit.py','PROTOCOL.md','runs',5,5),('svhn','street_vit.py','SVHN.md','street',10,10)]:
        for j in range(10):
            small=json.loads((ref/f'{ds}_{j}.json').read_bytes())
            for arm in range(2):
                fit=json.loads((root/folder/f'{ds}_{j}_{arm}.json').read_bytes())
                assert (fit['arm'],fit['panel'])==(arm,j)
                assert len(fit['loss'])==6 and all(isfinite(v) for v in fit['loss'])
                assert len(fit['updates'])==12 and all(isfinite(v) and v>0 for v in fit['updates'])
                assert fit['parameters']==22056192+385*nc
                assert fit['images']==small['spec']['images']
                assert fit['meta']['protocol']==sha(root/protocol) and fit['meta']['script']==sha(root/script)
                metrics.append(dict(dataset=ds,panel=j,arm=arm,trainable=fit['parameters'],seconds=fit['seconds'],peak_bytes=fit['peak_bytes'],changed_blocks=len(fit['updates'])))
                for model,epochs,pred in [('pretrained',['1','3','6'],fit['pred']),('small',['vit4','vit8','vit12'],small['pred'][arm])]:
                    for ep in epochs:
                        a,b,t=count(pred[ep],nc,n)
                        rows.append(dict(dataset=ds,panel=j,arm=arm,model=model,epoch=ep.replace('vit',''),N=nc*n,A=a,B=b,T=t))
    save(out/'counts.csv',rows);save(out/'resources.csv',metrics)
    print('Total timed seconds',sum(r['seconds'] for r in metrics),'peak MB',max(r['peak_bytes'] for r in metrics)/1e6)
def analyze(folder):
    with (folder/'counts.csv').open(newline='') as f:rows=list(csv.DictReader(f))
    assert len(rows)==240
    panels=[];summary=[]
    for ds in ['flowers','svhn']:
        n=25 if ds=='flowers' else 100
        costs=[]
        for family in ['pretrained','small']:
            pool=[]
            for j in range(10):
                choices=[]
                for arm in range(2):
                    group=[r for r in rows if r['dataset']==ds and int(r['panel'])==j and int(r['arm'])==arm and r['model']==family]
                    assert sorted(int(r['epoch']) for r in group)==([1,3,6] if family=='pretrained' else [4,8,12])
                    assert all(int(r['N'])==n and all(0<=int(r[k])<=n for k in 'ABT') for r in group)
                    def pick(k):
                        high=max(int(r[k]) for r in group)
                        tops=[r for r in group if int(r[k])==high]
                        return {r['epoch'] for r in tops},Fraction(100*sum(int(r['T']) for r in tops),len(tops)*n)
                    a,ex=pick('AB'[arm]);b,cl=pick('BA'[arm])
                    lift=Fraction((1-2*arm)*100*sum(int(r['A'])-int(r['B']) for r in group),3*n)
                    choices.append([cl,ex,cl-ex,lift,int(a.isdisjoint(b)),int(max(len(a),len(b))>1)])
                rec=dict(dataset=ds,model=family,panel=j)
                for k,vals in zip(['clean','exposed','cost','lift','switches','ties'],zip(*choices)):
                    rec[k]=float(mean(vals)) if k not in ['switches','ties'] else sum(vals)
                panels.append(rec);pool.append(rec)
            def v(k):return [r[k] for r in pool]
            def interval(x):
                m=mean(x);rad=2.2621571628540993*stdev(x)/sqrt(10)
                return [m,m-rad,m+rad]
            costs.append(v('cost'))
            m,lo,hi=interval(v('cost'))
            summary.append(dict(dataset=ds,model=family,clean=mean(v('clean')),exposed=mean(v('exposed')),lift=mean(v('lift')),cost=m,lower=lo,upper=hi,switches=sum(v('switches')),ties=sum(v('ties'))))
            print(ds,family,summary[-1])
        print(ds,'paired cost difference',interval([x-y for x,y in zip(*costs)]))
    save(folder/'panels.csv',panels);save(folder/'summary.csv',summary)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--extract',action='store_true')
    ap.add_argument('--patch',type=Path,default=BASE.parent/'transfer/patch')
    ap.add_argument('--output',type=Path,default=BASE/'statistics')
    args=ap.parse_args()
    args.output.mkdir(exist_ok=True)
    if args.extract:extract(BASE,args.patch,args.output)
    analyze(args.output)
