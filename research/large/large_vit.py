"""Fine-tune pretrained DINOv2 ViT-S/14 on matched Flowers panels."""
from pathlib import Path
import os,sys,copy
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'transfer'))
os.environ["XFORMERS_DISABLED"]="1"
from transfer import torch,torchvision,np,nn,F,fresh,digest,json,argparse,time

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--hub',type=Path,default=Path(torch.hub.get_dir()))
    ap.add_argument('--data',type=Path,default=BASE.parent/'transfer/data')
    ap.add_argument('--reference',type=Path,default=BASE.parent/'transfer/results')
    ap.add_argument('--out',type=Path,default=BASE/'runs')
    args=ap.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic=True
    torch.manual_seed(730000)
    repo=args.hub/'facebookresearch_dinov2_main'
    weights=args.hub/'checkpoints/dinov2_vits14_pretrain.pth'
    sha=digest(weights.read_bytes())
    assert sha=='b938bf1bc15cd2ec0feacfe3a1bb553fe8ea9ca46a7e1d8d00217f29aef60cd9'
    model=torch.hub.load(str(repo),'dinov2_vits14',source='local',pretrained=False)
    model.load_state_dict(torch.load(weights,map_location='cpu',weights_only=True))
    assert len(model.blocks)==12
    model.mask_token.requires_grad_(False)
    meta={'model':sha,'torch':torch.__version__,'torchvision':torchvision.__version__,'gpu':torch.cuda.get_device_name(),
        'protocol':digest((BASE/'PROTOCOL.md').read_bytes().replace(b'\r\n',b'\n')),
        'script':digest(Path(__file__).read_bytes().replace(b'\r\n',b'\n')),
        'source':digest(b''.join(p.read_bytes().replace(b'\r\n',b'\n') for p in sorted((repo/'dinov2').rglob('*.py'))))}
    print(meta,flush=True)
    cy=torch.cat([torch.arange(5,device='cuda').repeat_interleave(k) for k in [30,15]])
    mu=torch.tensor([.485,.456,.406],device='cuda')[None,:,None,None]
    std=torch.tensor([.229,.224,.225],device='cuda')[None,:,None,None]
    for j,(im,ids,nc,removed) in enumerate(fresh('flowers',args.data,30,15)):
        spec=json.loads((args.reference/f'flowers_{j}.json').read_bytes())['spec']
        assert spec['images']==digest(im.tobytes()) and spec['source']==ids and nc==5
        x=torch.tensor(im,device='cuda').permute(0,3,1,2).float()/255
        x=(F.interpolate(x,(84,84),mode='bilinear',align_corners=False,antialias=True)-mu)/std
        group=torch.arange(75,device='cuda')%15//5
        for arm in (0,1):
            dest=args.out/f'flowers_{j}_{arm}.json'
            seed=730000+j
            if dest.exists():
                assert json.loads(dest.read_bytes())['meta']==meta
                continue
            torch.cuda.reset_peak_memory_stats()
            start=time.monotonic()
            torch.manual_seed(seed)
            net=copy.deepcopy(model)
            net.head=nn.Linear(384,5)
            net.cuda()
            original=[b.attn.qkv.weight.detach().clone() for b in net.blocks]
            count=sum(p.numel() for p in net.parameters() if p.requires_grad)
            opt=torch.optim.AdamW([dict(params=[p for k,p in net.named_parameters() if p.requires_grad and not k.startswith('head.')],lr=2e-5),dict(params=net.head.parameters(),lr=.002)],weight_decay=.01,fused=True)
            order=torch.Generator(device='cuda').manual_seed(seed)
            idx=torch.arange(225,device='cuda')
            idx[150:]+=(group==arm)*75
            assert idx.max()<300 and torch.equal(torch.cat([cy,cy[150:]])[idx],cy)
            assert not (set(idx.tolist())&set((225+torch.where(group==2)[0]).tolist()))
            pred={};losses=[]
            for epoch in range(1,7):
                net.train()
                history=[]
                for k in torch.randperm(225,generator=order,device='cuda').split(45):
                    opt.zero_grad(set_to_none=True)
                    with torch.autocast('cuda',dtype=torch.bfloat16):
                        loss=F.cross_entropy(net(x[idx[k]]),cy[k])
                    loss.backward()
                    opt.step()
                    history.append(loss.detach())
                losses.append(float(torch.stack(history).mean()))
                if epoch in (1,3,6):
                    net.eval()
                    with torch.no_grad(),torch.autocast('cuda',dtype=torch.bfloat16):
                        logits=torch.cat([net(b) for b in x[300:].split(45)])
                        assert logits.shape==(75,5) and torch.isfinite(logits).all()
                        pred[str(epoch)]=logits.argmax(1).cpu().tolist()
            change=[float((b.attn.qkv.weight.detach()-w).norm()) for b,w in zip(net.blocks,original)]
            assert np.isfinite(losses+change).all() and min(change)>0
            record=dict(meta=meta,images=spec['images'],panel=j,arm=arm,seed=seed,parameters=count,loss=losses,updates=change,pred=pred,seconds=time.monotonic()-start,peak_bytes=torch.cuda.max_memory_allocated())
            tmp=dest.with_suffix('.tmp')
            tmp.write_text(json.dumps(record,allow_nan=False))
            tmp.replace(dest)
            print('panel',j,'arm',arm,'seconds',round(record['seconds'],2),'peak MB',record['peak_bytes']//10**6,'params',count,flush=True)
            del net,opt,original,loss,logits
if __name__=='__main__':main()
