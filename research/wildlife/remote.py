from pathlib import Path
import io,struct,requests,zipfile,concurrent.futures as cf,time,threading,random
home=Path(__file__).resolve().parent
cache=home/'parts';cache.mkdir(exist_ok=True)
url='https://lilawildlife.blob.core.windows.net/lila-wildlife/iwildcam-2022/iwildcam-2022.zip'
size=151746413892
local=threading.local()
def fetch(a,b):
 if not hasattr(local,'ses'):local.ses=requests.Session()
 for t in range(6):
    try:
        with local.ses.get(url,headers={'Range':f'bytes={a}-{b-1}'},timeout=(15,70),stream=True) as r:
            if r.status_code!=206 or r.headers.get('Content-Range')!=f'bytes {a}-{b-1}/{size}':raise ValueError((r.status_code,a,b))
            x=r.content
            if len(x)!=b-a:raise ValueError(len(x))
            return x
    except Exception:
        if t==5:raise
        time.sleep(1+t*2)
def part(pair):
 a,b=pair; p=cache/str(a)
 if p.exists() and p.stat().st_size==b-a:return
 x=fetch(a,b);p.write_bytes(x)
def index():
 tail=fetch(size-512,size)
 start=struct.unpack_from('<Q',tail,tail.rindex(b'PK\x06\x06')+48)[0]
 print('Directory',start,size-start,flush=True)
 pieces=[(a,min(size,a+4194304)) for a in range(start,size,4194304)]
 with cf.ThreadPoolExecutor(6) as ex:list(ex.map(part,pieces))
 target=home/'directory.bin'
 with target.open('wb') as f:
    for a,b in pieces:f.write((cache/str(a)).read_bytes())
def openzip():
 return zipfile.ZipFile(home/'directory.bin')
def original(z,name):
 info=z.getinfo(name)
 start=info.header_offset+size-(home/'directory.bin').stat().st_size
 data=fetch(start,start+info.compress_size+512)
 assert data[:4]==b'PK\x03\x04'
 n,m=struct.unpack_from('<HH',data,26);offset=30+n+m
 assert data[30:30+n].decode()==name
 payload=data[offset:offset+info.compress_size]
 import zlib
 if info.compress_type==8:payload=zlib.decompress(payload,-15)
 assert len(payload)==info.file_size and zlib.crc32(payload)==info.CRC
 return payload
if __name__=='__main__':
 index()
 with openzip() as z:
    print(len(z.namelist()),z.namelist()[:3])
    names=[n for n in z.namelist() if n.endswith('train_annotations.json')]
    print(names,flush=True)
    for n in names:(home/'labels.json').write_bytes(original(z,n))
