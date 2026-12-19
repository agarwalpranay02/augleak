"""Check the frozen candidates from feature caches via SVD and Euclidean distances."""
import argparse,os,json,csv,hashlib
os.environ['OPENBLAS_NUM_THREADS']='2'
from pathlib import Path
import numpy as np
from scipy.spatial.distance import cdist
from collections import Counter

def check(cifar,euro,records):
    total=0
    for ds,src in [('cifar',cifar),('euro',euro)]:
        for panel in range(10):
            raw=json.loads((records/f'{ds}_{panel}.json').read_bytes())
            for model in ('clip_b32','dinov2_s14'):
                key=json.loads((src/(f'replication_{model}.json' if ds=='cifar' else f'features_{model}.json')).read_bytes())['manifest']
                assert raw['spec']['manifest']==key
                x=np.load(src/f'{key[:16]}_{model}_{panel}.npy',allow_pickle=False).astype('d')
                x=x/np.sqrt(np.einsum('ij,ij->i',x,x))[:,None]
                Y=np.vstack([np.eye(10).repeat(120,0),np.eye(10).repeat(30,0)])
                query=x[-300:]
                for arm in raw['arms']:
                    a=arm['exposed']
                    train=x[:1500].copy()
                    group_ids=list(range(1500))
                    for label in range(10):
                        start=1200+30*label+10*a
                        train[start:start+10]=x[start+300:start+310]
                        group_ids[start:start+10]=range(start+300,start+310)
                    assert len(set(group_ids))==1500
                    for split in (0,1,2):
                        seen={1500+i*30+split*10+b for i in range(10) for b in range(10)}
                        assert len(seen.intersection(group_ids))==(100 if split==a else 0)
                    def verify(tag,pred):
                        nonlocal total
                        assert np.array_equal(pred,arm['predictions'][model+'_'+tag]),(panel,model,tag)
                        total+=len(pred)
                    mean=train.mean(0)
                    u,s,v=np.linalg.svd(train-mean,full_matrices=False)
                    projection=(query-mean)@v.T
                    rhs=u.T@(Y-.1)
                    for l in (.1,1,10):
                        verify('r'+str(l),((projection*(s/(s*s+l)))@rhs).argmax(1))
                    labels=Y.argmax(1)[cdist(query,train,metric='sqeuclidean').argsort(axis=1,kind='stable')[:,:5]]
                    verify('k1',labels[:,0])
                    verify('k5',[Counter(seq).most_common(1)[0][0] for seq in labels])
            print(ds,panel+1,total,flush=True)
    assert total==120000
    print('All frozen class decisions matched independently.')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for f in ['cifar','euro','records']:p.add_argument(f,type=Path)
    args=p.parse_args()
    check(args.cifar,args.euro,args.records)
