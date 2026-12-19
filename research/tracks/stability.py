"""Delete one validation track at a time without refitting. Ordinary accuracy only."""
from score import sets, write, here
import numpy as np

def main():
    records=[]
    for pool,rep,arm,names,p,y in sets():
        if pool not in ('all6','final','epochs'):
            continue
        for block in range(3):
            sl=slice(block*1698,(block+1)*1698)
            hits=(p[:,sl]==y[sl]).reshape(len(names),283,6).sum(-1)
            total=hits.sum(axis=1)
            win=total==max(total)
            reduced=total[:,None]-hits
            chosen=reduced==reduced.max(axis=0)
            # Recompute by counting hits on the remaining frames directly.
            for j in range(283):
                keep=np.arange(1698)//6!=j
                raw=(p[:,sl][:,keep]==y[sl][keep]).sum(axis=1)
                assert np.array_equal(raw,reduced[:,j])
            top=np.sort(total)[-2:]
            records.append(dict(pool=pool,seed=941001+rep,arm=arm,block=block,
                exposed=int(arm==block),margin=int(top[1]-top[0]),
                winner='+'.join(n for i,n in enumerate(names) if win[i]),
                changed=int((chosen!=win[:,None]).any(axis=0).sum()),
                disjoint=int((~(chosen & win[:,None]).any(axis=0)).sum()),
                family_changed=int((chosen & np.array([('NN' in name)!=('NN' in names[np.flatnonzero(win)[0]]) for name in names])[:,None]).any(axis=0).sum()) if pool=='all6' else ''))
    assert len(records)==108
    write(here/'stability.csv',records)
    for pool in ['all6','final','epochs']:
        for e in (0,1):
            z=[r for r in records if r['pool']==pool and r['exposed']==e]
            print(pool,e,'deletions',len(z)*283,'changed',sum(r['changed'] for r in z),
                  'disjoint',sum(r['disjoint'] for r in z),'rule changes',sum(r['family_changed'] or 0 for r in z))
if __name__=='__main__':
    main()
