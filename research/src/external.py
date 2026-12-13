"""Reproduce the fixed EuroSAT follow-up. No API keys or private data needed."""
import os
os.environ["OPENBLAS_NUM_THREADS"]="2"
import argparse, csv, gc, hashlib, io, json, platform, random, sys, time, urllib.request, zipfile
from pathlib import Path
import numpy as np
import PIL
from PIL import Image, ImageOps
from cifar_aug import photometric
from replicate import score

URL = "https://zenodo.org/records/7711810/files/EuroSAT_RGB.zip?download=1"
MD5 = "f46e308c4d50d4bf32fedad2d3d62f3b"
MODELS = ("sscd","dinov2_s14","clip_b32")
PLAN = "578fb47cc8300322865fb68d4337e08a2c8664a2639277fdc6b1d7094c496d2c"


def digest(p,algo="sha256"):
    with p.open("rb") as f:
        return hashlib.file_digest(f,algo).hexdigest()


def write_json(p,data):
    tmp=p.with_suffix(".tmp")
    tmp.write_bytes((json.dumps(data,indent=1)+"\n").encode())
    tmp.replace(p)


def fetch(p):
    p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists():
        tmp=p.with_suffix(".part")
        start=tmp.stat().st_size if tmp.exists() else 0
        req=urllib.request.Request(URL,headers={"Range":f"bytes={start}-"} if start else {})
        with urllib.request.urlopen(req,timeout=120) as stream:
            append=start and stream.status==206
            if append and not stream.headers.get("Content-Range","").startswith(f"bytes {start}-"):
                raise ValueError("Unexpected range response")
            with tmp.open("ab" if append else "wb") as dst:
                while chunk:=stream.read(1024**2):
                    dst.write(chunk)
                    print("Downloaded",dst.tell(),"bytes",flush=True)
        if digest(tmp,"md5")!=MD5:
            raise ValueError("Incomplete or incorrect EuroSAT archive. Check the .part file.")
        tmp.replace(p)
    if digest(p,"md5")!=MD5:
        raise ValueError("Expected the EuroSAT_RGB.zip from Zenodo record 7711810")


def edit(im,seed):
    r=random.Random(seed)
    if r.random()<.5:
        im=ImageOps.mirror(im)
    im=im.rotate(r.uniform(-20,20),resample=Image.BILINEAR,fillcolor=(0,0,0))
    assert im.width==im.height
    side=im.width
    w=round(side*r.uniform(.75,1))
    x,y=r.randint(0,side-w),r.randint(0,side-w)
    im=im.crop((x,y,x+w,y+w)).resize((side,side),Image.BILINEAR)
    return photometric(im,r,.3)


def prepare(archive,out):
    fetch(archive)
    rng=random.Random(13012027)
    with zipfile.ZipFile(archive) as z:
        names=sorted(n for n in z.namelist() if n.lower().endswith(".jpg") and "__MACOSX" not in n)
        labels=sorted({Path(n).parent.name for n in names})
        assert len(labels)==10 and len(names)==27000
        used=set()
        pools=[]
        repeats=0
        for l in labels:
            files=[n for n in names if Path(n).parent.name==l]
            rng.shuffle(files)
            pool=[]
            for n in files:
                with Image.open(io.BytesIO(z.read(n))) as im:
                    tile=im.convert("RGB")
                assert tile.size==(64,64)
                sha=hashlib.sha256(tile.tobytes()).hexdigest()
                if sha in used:
                    repeats+=1
                    continue
                used.add(sha)
                pool.append((n,sha,tile))
                if len(pool)==1800:
                    break
            assert len(pool)==1800
            pools.append(pool)
    assert len(used)==18000
    manifest=[]
    images=[]
    for j in range(10):
        tiles=[x for a,b in ((0,120),(120,150),(150,180)) for pool in pools for x in pool[180*j+a:180*j+b]]
        edited=[]
        for i,(name,sha,im) in enumerate(tiles):
            seed=9000000+2000*j+(i if i<1500 else i-300)
            manifest.append((j,i,name,sha,seed))
            edited.append(np.asarray(edit(im,seed)))
        arr=np.stack(edited+[np.asarray(t[-1]) for t in tiles[-300:]])
        p=out/f"images_{j}.npy"
        np.save(p,arr)
        images.append(digest(p))
    with (out/"panels.csv").open("w",encoding="utf8",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["panel","slot","file","decoded_sha256","seed"])
        writer.writerows(manifest)
    meta=dict(protocol=PLAN,archive=digest(archive),archive_md5=MD5,labels=labels,repeated_decoded=repeats,
              manifest=digest(out/"panels.csv"),images=images,pillow=PIL.__version__)
    write_json(out/"data.json",meta)
    print("Verified 18,000 unique files. Manifest",meta["manifest"],flush=True)
    return meta


def extract(args,meta):
    import torch
    os.environ["AUGLEAK_WEIGHTS"]=str(args.root/"weights")
    import backbones
    from extract import Src
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required for feature extraction. Analysis uses CPU only.")
    torch.set_num_threads(2)
    torch.backends.cudnn.benchmark=False
    for model in MODELS:
        t=time.monotonic()
        if model=="dinov2_s14":
            repo=Path(torch.hub.get_dir())/"facebookresearch_dinov2_main"
            checkpoint=Path(torch.hub.get_dir())/"checkpoints/dinov2_vits14_pretrain.pth"
            if not repo.exists() or not checkpoint.exists():
                raise FileNotFoundError("Use the prepared DINOv2 hub checkout and official ViT-S/14 checkpoint.")
        else:
            checkpoint=args.root/"weights"/("sscd_disc_mixup.torchscript.pt" if model=="sscd" else "vit_b_32-quickgelu-laion400m_e32.pt")
        checkpoint_hash=digest(checkpoint)
        info=dict(model=model,manifest=meta["manifest"],weight_sha256=checkpoint_hash,
                  device=torch.cuda.get_device_name(),torch=str(torch.__version__),pillow=PIL.__version__,
                  numpy=np.__version__,python=platform.python_version(),batch=args.batch,precision=args.precision,
                  protocol=PLAN)
        net=None
        hashes=[]
        for j in range(10):
            source=args.out/f"images_{j}.npy"
            if digest(source)!=meta["images"][j]:
                raise RuntimeError("Input cache mismatch. Run preparation again.")
            path=args.out/f"{meta['manifest'][:16]}_{model}_{j}.npy"
            stamp=path.with_suffix(".meta.json")
            spec={**info,"input_sha256":meta["images"][j]}
            if path.exists() and stamp.exists() and json.loads(stamp.read_bytes())==dict(spec,feature_sha256=digest(path)):
                print("Verified cache",path.name,flush=True)
            else:
                if net is None:
                    if model=="dinov2_s14":
                        tower=torch.hub.load(str(repo),"dinov2_vits14",source="local")
                        net=backbones.Wrapped(tower,backbones.IMAGENET_MEAN,backbones.IMAGENET_STD)
                        del tower
                    else:
                        net=backbones.load(model)
                    net=net.eval().cuda()
                raw=np.load(source,allow_pickle=False)
                ds=Src(raw,224,net.mean,net.std,True)
                loader=torch.utils.data.DataLoader(ds,batch_size=args.batch,num_workers=0)
                feats=[]
                with torch.inference_mode(),torch.autocast("cuda",dtype=torch.float16,enabled=args.precision=="amp"):
                    for i,x in enumerate(loader):
                        y=net(x.cuda()).float()
                        feats.append(y.half().cpu().numpy())
                        if i%33==0: print(model,j,i*args.batch,round(time.monotonic()-t,1),"s",flush=True)
                a=np.concatenate(feats)
                if len(a)!=2100 or not np.isfinite(a).all() or np.min(np.linalg.norm(a.astype('f'),axis=1))<=0:
                    raise ValueError(f"Invalid embeddings for {model}. Repeat with --precision fp32.")
                tmp=path.with_suffix(".tmp.npy")
                np.save(tmp,a)
                tmp.replace(path)
                write_json(stamp,dict(spec,feature_sha256=digest(path)))
            hashes.append(digest(path))
        del net
        gc.collect()
        torch.cuda.empty_cache()
        write_json(args.out/f"features_{model}.json",dict(info,feature_hashes=hashes,elapsed_invocation_s=time.monotonic()-t))


def analyze(out,meta):
    from selection import unit, measure, audit
    import torch
    import subprocess
    torch.set_num_threads(3)
    records=[]
    features={}
    for m in MODELS:
        info=json.loads((out/f"features_{m}.json").read_bytes())
        assert info["manifest"]==meta["manifest"]
        features[m]=[]
        rows=[]
        for j in range(10):
            p=out/f"{meta['manifest'][:16]}_{m}_{j}.npy"
            assert digest(p)==info["feature_hashes"][j]
            a=np.load(p,allow_pickle=False)
            rows.append(score(a))
            features[m].append(unit(a))
        write_json(out/f"replication_{m}.json",dict(info,panels=rows))
    subprocess.run([sys.executable,str(Path(__file__).with_name("ridge_panels.py")),"--out",str(out)],check=True)
    for j in range(10):
        p=out/f"images_{j}.npy"
        assert digest(p)==meta["images"][j]
        images=np.load(p,allow_pickle=False)
        def gray(i):
            return audit.D.gray64(Image.fromarray(images[i]))
        labels=np.r_[np.repeat(np.arange(10),120),np.tile(np.repeat(np.arange(10),30),3)]
        valid=np.where(np.arange(300)%30<15)[0]
        test=np.setdiff1d(np.arange(300),valid)
        panel=({m:rows[j] for m,rows in features.items()},labels,gray,np.r_[np.arange(1200),1200+test],
               1200+valid,1500+valid,1800+valid,1800+test)
        records.extend(measure(panel,j))
        print("Selection masks",j+1,"/ 10",flush=True)
    write_json(out/"selection_eurosat.json",records)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--archive",type=Path,default=Path("EuroSAT_RGB.zip"))
    p.add_argument("--out",type=Path,default=Path("external_run"))
    p.add_argument("--batch",type=int,default=32)
    p.add_argument("--precision",choices=("fp32","amp"),default="fp32")
    p.add_argument("--stage",choices=("prepare","embed","analyze","all"),default="all")
    args=p.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    if (args.out/"selection_cifar.json").exists():
        raise ValueError("Choose a new output folder. Never overwrite the CIFAR cache.")
    plan=Path(__file__).resolve().parents[1]/"PROTOCOL.md"
    assert hashlib.sha256(plan.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==PLAN
    if args.stage in ("prepare","all"):
        meta=prepare(args.archive,args.out)
    else:
        meta=json.loads((args.out/"data.json").read_bytes())
    if args.stage in ("embed","all"): extract(args,meta)
    if args.stage in ("analyze","all"): analyze(args.out,meta)


if __name__=="__main__":main()
