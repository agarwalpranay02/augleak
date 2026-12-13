"""Rebuild the transfer study from local predictions, with uniform ties."""
from pathlib import Path
import argparse,csv,json,statistics as st,math,hashlib
import numpy as np
from scipy.stats import t
BASE=Path(__file__).resolve().parent
LABEL={'fashion':'Fashion-MNIST','digit':'MNIST','svhn':'SVHN','path':'PathMNIST','kmnist':'KMNIST','flowers':'Flowers','cifar':'CIFAR-10','euro':'EuroSAT'}
def menus(keys,patch):
    if patch:return {'patch':keys,'vit':[k for k in keys if k.startswith('vit')],'mixer':[k for k in keys if k.startswith('mixer')]}
    p=[k for k in keys if 'knn' in k or 'ridge' in k]
    return {'main':p,'ridge':[k for k in p if 'ridge' in k],'knn':[k for k in p if 'knn' in k],
            'resnet':[k for k in p if 'resnet' in k],'mobile':[k for k in p if 'mobile' in k],'expanded':keys}
def contrast(scores,arm,keys):
    clean,exposed,hold,mix1,mix2=scores[:,[1-arm,arm,2,3,4]].T
    def pick(x):
        ii=np.flatnonzero(x==x.max())
        return set(ii),float(hold[ii].mean()),float(np.mean(['knn' in keys[i] for i in ii]))
    c,tc,wc=pick(clean);e,te,we=pick(exposed)
    return dict(clean=tc,exposed=te,cost=tc-te,gain=float((exposed-clean).mean()),partial=tc-(pick(mix1)[1]+pick(mix2)[1])/2,
        switch=int(c.isdisjoint(e)),tie=int(len(c)>1 or len(e)>1),clean_knn=wc,exposed_knn=we)
def interval(vals):
    m=st.mean(vals);se=st.stdev(vals)/math.sqrt(10)
    r=t.ppf(.975,9)*se
    return m,m-r,m+r,2*t.sf(abs(m/se),9) if se else 1. if m==0 else 0.
def save(p,rows):
    with p.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
def analyze(base,out,datasets):
    out.mkdir(exist_ok=True,parents=True)
    counts=[];panels=[];summary=[];verify={}
    for ds in datasets:
        for patch in ([False] if ds in ('euro','cifar') else [False,True]):
            folder=base/('patch' if patch else 'results')
            seen=set();times=[];number=0
            for j in range(10):
                name=f'{ds}_{j}.json'
                z=json.loads((folder/name).read_bytes());s=z['spec']
                assert s['panel']==j and s['dataset']==ds
                for k,h in {**s['hashes'],**s.get('train_hashes',{})}.items():
                    assert hashlib.sha256((base/k).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h,k
                nc,nq=s['nc'],s['nq']
                if patch:
                    frozen=json.loads((base/'results'/name).read_bytes())['spec']
                    assert all(s[k]==v for k,v in frozen.items())
                    assert len(z['history'])==2 and all(len(a)==12 and np.isfinite(a).all() for g in z['history'] for a in g.values())
                if ds not in ['euro','cifar']:
                    assert len(set(s['source']))==nc*(s['nb']+2*nq) and seen.isdisjoint(s['source'])
                    seen.update(s['source'])
                lab=np.repeat(np.arange(nc),nq)
                q=np.arange(len(lab)).reshape(nc,3,-1).transpose(1,0,2).reshape(3,-1)
                a,b,tidx=q
                slices=[a,b,tidx,np.where(np.arange(len(a))%2,a,b),np.where(np.arange(len(a))%2,b,a)]
                assert len(np.unique(np.concatenate(slices[3:])))==2*len(a)
                assert len(z['pred'])==(2 if patch else 3)
                keys=sorted(z['pred'][0]);assert len(keys)==(6 if patch else 14)
                groups=menus(keys,patch)
                by_arm=[]
                for i,p in enumerate(z['pred']):
                    assert sorted(p)==keys
                    h=np.array([p[k] for k in keys])
                    assert h.shape==(len(keys),len(lab)) and 0<=h.min() and h.max()<nc
                    number+=h.size
                    scores=np.stack([(h[:,v]==lab[v]).sum(1) for v in slices],axis=1)
                    for k,r in zip(keys,scores):
                        counts.append(dict(dataset=ds,panel=j,arm=i,model=k,n=len(a),A=r[0],B=r[1],T=r[2],mix1=r[3],mix2=r[4]))
                    by_arm.append(scores*(100./len(a)))
                for group,sub in groups.items():
                    ix=[keys.index(k) for k in sub]
                    two=[contrast(by_arm[i][ix],i,sub) for i in range(2)]
                    row=dict(dataset=ds,menu=group,panel=j)
                    for key in two[0]:
                        row[key]=sum(r[key] for r in two)/(1 if key in ('switch','tie') else 2)
                    if not patch:
                        sham=contrast(by_arm[2][ix],0,sub)
                        row.update(sham_abs=abs(sham['cost']),sham_switch=sham['switch'])
                    else:row.update(sham_abs='',sham_switch='')
                    panels.append(row)
                times.append(z['seconds'])
            verify[ds+('_patch' if patch else '_frozen')]=dict(n_source=len(seen),discarded=s['removed'],seconds=sum(times),predictions=number,device=z['device'])
            for group in groups:
                rows=[r for r in panels if r['menu']==group and r['dataset']==ds]
                assert len(rows)==10
                def vals(k):return [r[k] for r in rows]
                cost,lo,hi,p=interval(vals('cost'))
                res=dict(dataset=ds,menu=group,cost=cost,lo=lo,hi=hi,p=p,holm='',positive=sum(v>1e-9 for v in vals('cost')))
                for key in rows[0]:
                    if key in ['dataset','menu','panel','cost']:continue
                    v=vals(key)
                    res[key]='' if v[0]=='' else sum(v) if key in ['switch','tie','sham_switch'] else st.mean(v)
                summary.append(res)
    test=sorted([r for r in summary if r['menu']=='main' and r['dataset'] not in ['cifar','euro']],key=lambda r:r['p'])
    last=0
    for i,r in enumerate(test):
        last=min(1.,max(last,(len(test)-i)*r['p']))
        r['holm']=last
    save(out/'counts.csv',counts);save(out/'panels.csv',panels);save(out/'summary.csv',summary)
    (out/'audit.json').write_text(json.dumps(verify,indent=2)+'\n')
    print('Decisions:',sum(a['predictions'] for a in verify.values()))
    for r in summary:
        if r['menu'] in ('main','patch'):print(r['dataset'],r['menu'],*[round(r[k],3) for k in ('gain','clean','exposed','cost','lo','hi','partial','switch')],r['holm'])
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('datasets',nargs='+',choices=LABEL)
    ap.add_argument('--out',type=Path,default=BASE/'summary')
    args=ap.parse_args()
    assert len(set(args.datasets))==len(args.datasets)
    analyze(BASE,args.out,args.datasets)
