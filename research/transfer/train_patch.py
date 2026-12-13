"""Budget-matched small patch models. Requires transfer.py and the same data."""
from transfer import BASE,digest,torch,nn,F,np,time,json,argparse,Path,fresh,torchvision
class Block(nn.Module):
    def __init__(self,kind):
        super().__init__()
        self.kind=kind
        self.norm=nn.LayerNorm(64)
        if kind=='vit':
            self.qkv=nn.Linear(64,192)
            self.out=nn.Linear(64,64)
        else:self.mix=nn.Sequential(nn.Linear(16,32),nn.GELU(),nn.Linear(32,16))
        self.ff=nn.Sequential(nn.LayerNorm(64),nn.Linear(64,128),nn.GELU(),nn.Linear(128,64))
    def forward(self,x):
        z=self.norm(x)
        if self.kind=='vit':
            q,k,v=self.qkv(z).reshape(len(x),16,3,4,16).permute(2,0,3,1,4).unbind()
            a=F.scaled_dot_product_attention(q,k,v)
            h=self.out(a.transpose(1,2).reshape(len(x),16,64))
        else:h=self.mix(z.transpose(1,2)).transpose(1,2)
        x=x+h
        return x+self.ff(x)

class Patch(nn.Module):
    def __init__(self,kind,nc):
        super().__init__()
        self.emb=nn.Linear(192,64)
        self.pos=nn.Parameter(.02*torch.randn(1,16,64)) if kind=='vit' else 0.
        self.net=nn.Sequential(Block(kind),Block(kind),nn.LayerNorm(64))
        self.head=nn.Linear(64,nc)
    def forward(self,x):
        return self.head(self.net(self.emb(x)+self.pos).mean(1))

def fit(x,y,test,seed,kind,nc):
    torch.manual_seed(seed+int(kind=='mixer')*10000)
    net=Patch(kind,nc).cuda()
    gen=torch.Generator(device='cuda').manual_seed(seed)
    opt=torch.optim.AdamW(net.parameters(),lr=.003,weight_decay=.01,fused=True)
    pred={};losses=[]
    for epoch in range(1,13):
        net.train()
        vals=[]
        for k in torch.randperm(len(y),generator=gen,device='cuda').chunk(5):
            opt.zero_grad(set_to_none=True)
            with torch.autocast('cuda',dtype=torch.bfloat16):
                loss=F.cross_entropy(net(x[k]),y[k])
            loss.backward()
            opt.step()
            vals.append(loss.detach())
        losses.append(float(torch.stack(vals).mean()))
        if epoch in (4,8,12):
            with torch.no_grad():
                net.eval()
                logits=net(test)
                assert torch.isfinite(logits).all()
                pred[kind+str(epoch)]=logits.argmax(1).cpu().tolist()
    return pred,losses
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('datasets',nargs='+')
    ap.add_argument('--data',type=Path,default=BASE/'data')
    ap.add_argument('--frozen',type=Path,default=BASE/'results')
    ap.add_argument('--out',type=Path,default=BASE/'patch')
    args=ap.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic=True
    print(torch.cuda.get_device_name(),torch.__version__,torchvision.__version__,flush=True)
    sig={p.name:digest(p.read_bytes().replace(b'\r\n',b'\n')) for p in (BASE/'TRAIN_PLAN.md',Path(__file__))}
    for ds in args.datasets:
        nb,nq=(30,15) if ds=='flowers' else (120,30)
        for j,(z,idx,nc,repeats) in enumerate(fresh(ds,args.data,nb,nq)):
            start=time.monotonic()
            name=f'{ds}_{j}.json'
            dest=args.out/name
            spec=json.loads((args.frozen/name).read_bytes())['spec']
            assert spec['source']==idx and spec['images']==digest(z.tobytes())
            seed=273151+j+100*['fashion','digit','flowers','svhn','path','kmnist'].index(ds)
            spec.update(seed=seed,train_hashes=sig)
            if dest.exists():
                assert json.loads(dest.read_bytes())['spec']==spec
                continue
            x=torch.tensor(z,device='cuda').permute(0,3,1,2).float()/255
            if x.shape[-1]!=32:x=F.interpolate(x,(32,32),mode='area')
            x=((x-.5)/.25).reshape(len(x),3,4,8,4,8).permute(0,2,4,1,3,5).reshape(len(x),16,192)
            test=x[-nc*nq:]
            y=torch.cat([torch.arange(nc,device='cuda').repeat_interleave(k) for k in (nb,nq)])
            preds=[];logs=[]
            for arm in (0,1):
                pick=torch.arange(len(y),device='cuda')
                pick[nb*nc:]+=((torch.arange(nc*nq,device='cuda')%nq//(nq//3))==arm)*nc*nq
                assert pick.max()<len(x)-nc*nq
                pred={};hist={}
                for kind in ['vit','mixer']:
                    p,h=fit(x[pick],y,test,seed,kind,nc)
                    pred.update(p);hist[kind]=h
                preds.append(pred);logs.append(hist)
            row=dict(spec=spec,pred=preds,history=logs,device=torch.cuda.get_device_name(),torch=torch.__version__,seconds=time.monotonic()-start)
            tmp=dest.with_suffix('.tmp')
            tmp.write_text(json.dumps(row,allow_nan=False))
            tmp.replace(dest)
            print(ds,j+1,'/10',round(row['seconds'],2),'s',flush=True)
if __name__=='__main__':main()
