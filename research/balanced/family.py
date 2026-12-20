"""Post hoc fixed-candidate contrasts, in architecture then epoch order."""
from pathlib import Path
import numpy as np,json
root=Path(__file__).resolve().parent
rec=json.loads((root/'manifest.json').read_bytes())['records']
y=np.array([r['label'] for c in 'ABTU' for r in rec if r['role']==c])
def measure(folder):
    fits=[]
    for i in range(27):
        with np.load(root/folder/f'fit{i:03}.npz') as f:fits.append(f['logits'].argmax(-1))
    hit=(np.array(fits).reshape(3,3,6,630)==y)*100.
    a,b=hit[:,1:,:,:90].mean(-1),hit[:,1:,:,90:180].mean(-1)
    clean=np.stack([b[:,0],a[:,1]],1)
    exposed=np.stack([a[:,0],b[:,1]],1)
    same=hit[:,1:,:,180:270].mean(-1)
    new=hit[:,1:,:,270:].mean(-1)
    res=np.array([clean,exposed,exposed-clean,same,new]).mean((1,2)).T
    return res
if __name__=='__main__':
    a=measure('fits')
    print('Original: clean, exposed, lift, familiar, unseen');print(a.round(3))
    if (root/'repeat'/'fit026.npz').exists():
        b=measure('repeat');print('Repeat');print(b.round(3));print('Pooled');print(((a+b)/2).round(3))
