from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib,requests,zipfile,json
from catalog import root
def pull(j):
 u='https://lilawildlife.blob.core.windows.net/lila-wildlife/snapshotserengeti-v-2-0/SnapshotSerengetiS%02d.json.zip'%j
 p=root/('s%d.zip'%j)
 if not p.exists():
    n=int(requests.head(u,timeout=30).headers['Content-Length'])
    def part(i):
        end=min(i+4000000,n)-1
        for t in range(4):
            try:
                r=requests.get(u,headers={'Range':f'bytes={i}-{end}'},timeout=70)
                assert r.status_code==206 and len(r.content)==end-i+1
                return r.content
            except Exception:
                if t==3:raise
    with ThreadPoolExecutor(4) as pool:data=b''.join(pool.map(part,range(0,n,4000000)))
    p.write_bytes(data)
 print(p.name,hashlib.sha256(p.read_bytes()).hexdigest(),flush=True)
if __name__=='__main__':
 for j in [2,3,4]:
    pull(j)
    from catalog import main
    main(j)
