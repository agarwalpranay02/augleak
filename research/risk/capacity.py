"""Synthetic cost benchmark for auditing one proposed model, not estimating model quality."""
from pathlib import Path
import time, numpy as np, csv, platform, sys
from risk import audit
out=Path(__file__).resolve().parent
def run():
 rng=np.random.default_rng(41802)
 rows=[]
 for n in (1000,10000):
    truth=rng.binomial(1,.75,n)
    reports=np.bitwise_xor(truth,rng.binomial(1,.05,n))
    # One clean leader and correlated challengers.
    difficulty=rng.uniform(-.15,.15,(n,1))
    z=rng.uniform(size=(n,256))
    rates=np.linspace(.69,.76,256);rates[0]=.85
    x=(z<np.clip(rates+difficulty,0,1)).astype(int)
    for m in (10,64,256):
        xs=x[:,:m]
        for trial in range(3):
            start=time.perf_counter()
            j,count,full,ok=audit(xs,reports,truth,rng,R=1)
            elapsed=time.perf_counter()-start
            rows.append(dict(n=n,models=m,trial=trial,leader=j,correct=int(ok),queries=int(count[0]),fallback=int(full[0]),seconds=elapsed))
        print(n,m,'median',np.median([r['seconds'] for r in rows[-3:]]),'queries',[r['queries'] for r in rows[-3:]],flush=True)
 with (out/'capacity.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 print(sys.version.split()[0],platform.processor(),np.__version__)
if __name__=='__main__':run()
