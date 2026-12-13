"""Fetch public inputs only, after checking the terms in README.md."""
import argparse,hashlib,urllib.request,shutil
from pathlib import Path
D=Path(__file__).resolve().parent/'data'
files={
'resnet18-f37072fd.pth':('https://download.pytorch.org/models/resnet18-f37072fd.pth','f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec'),
'mobilenet_v3_small-047dcff4.pth':('https://download.pytorch.org/models/mobilenet_v3_small-047dcff4.pth','047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f'),
'pathmnist.npz':('https://zenodo.org/records/10519652/files/pathmnist.npz?download=1','a8b06965200029087d5bd730944a56c1'),
'train_32x32.mat':('https://ufldl.stanford.edu/housenumbers/train_32x32.mat','e26dedcc434d2e4c54c9b2d4a06d8373'),
'flower_photos.tgz':('https://storage.googleapis.com/download.tensorflow.org/example_images/flower_photos.tgz','4c54ace7911aaffe13a365c34f650e71dd5bf1be0a58b464e5a7183e3e595d9c')}
for name,url,hx,hy in [('fashion','https://raw.githubusercontent.com/zalandoresearch/fashion-mnist/master/data/fashion/','8d4fb7e6c68d591d4c3dfef9ec88bf0d','25c81989df183df01b3e8a0aad5dffbe'),('digit','https://storage.googleapis.com/cvdf-datasets/mnist/','f68b3c2dcbeaaa9fbdd348bbdeb94873','d53e105ee54ea40749a09fcbcd1e9432')]:
    files[name+'-x.gz']=url+'train-images-idx3-ubyte.gz',hx
    files[name+'-y.gz']=url+'train-labels-idx1-ubyte.gz',hy

def check(p,h):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'md5' if len(h)==32 else 'sha256').hexdigest()==h

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--fetch',action='store_true',help='Download missing files. Does not overwrite existing files.')
    args=ap.parse_args()
    D.mkdir(exist_ok=True)
    for name,(url,h) in files.items():
        p=D/name
        if not p.exists() and args.fetch:
            tmp=p.with_suffix('.part')
            with urllib.request.urlopen(url,timeout=300) as resp,tmp.open('wb') as f:
                shutil.copyfileobj(resp,f)
            if not check(tmp,h):raise ValueError('Incomplete or mismatched download: '+name)
            tmp.rename(p)
        if not p.exists() or not check(p,h):raise ValueError('Missing or mismatched input: '+name)
        print('OK',name)
