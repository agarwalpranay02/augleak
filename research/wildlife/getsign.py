from pathlib import Path
import remote as r,zipfile,hashlib,concurrent.futures
base=Path(__file__).resolve().parent
r.url="https://sid.erda.dk/public/archives/daaeac0d7ce1152aea9b61d9f1e19370/GTSRB_Final_Training_Images.zip"
r.size=276294756
r.cache=base/'signparts';r.cache.mkdir(exist_ok=True)
pieces=[(i,min(i+4194304,r.size)) for i in range(0,r.size,4194304)]
with concurrent.futures.ThreadPoolExecutor(4) as e:
 for i,_ in enumerate(e.map(r.part,pieces)):
    if i%10==0:print(i,len(pieces),flush=True)
out=base/'GTSRB_Final_Training_Images.zip'
if not out.exists():
 with out.open('xb') as f:
    for a,b in pieces:f.write((r.cache/str(a)).read_bytes())
with out.open('rb') as f:print(hashlib.file_digest(f,'sha256').hexdigest(),flush=True)
with zipfile.ZipFile(out) as z:assert z.testzip() is None
print('ok')
