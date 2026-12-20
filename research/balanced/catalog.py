from pathlib import Path
import hashlib,zipfile,json,itertools,collections
root=Path(__file__).resolve().parent
archive=root/'meta.zip'
def main(j=1):
 global archive
 archive=root/('meta.zip' if j==1 else f's{j}.zip')
 if not archive.exists():
    import requests
    r=requests.get("https://lilawildlife.blob.core.windows.net/lila-wildlife/snapshotserengeti-v-2-0/SnapshotSerengetiS01.json.zip",timeout=180)
    r.raise_for_status(); archive.write_bytes(r.content)
 if j==1:assert hashlib.sha256(archive.read_bytes()).hexdigest()=='5b0b004c58e05f97cc23d0b572bfd3e63b6d52c9297cb031ef81eb700f762c29'
 def objects(section):
    with zipfile.ZipFile(archive) as z,z.open('SnapshotSerengetiS%02d.json'%j) as f:
        for line in f:
            if line.strip()==b'"'+section+b'": [':break
        else:raise ValueError(section)
        lines=[]
        for line in f:
            if line.startswith(b' ]'):return
            lines.append(line)
            if line.startswith(b'  }'):
                yield json.loads(b''.join(lines).rstrip(b',\r\n ')); lines=[]
 names={r['id']:r['name'] for r in objects(b'categories')}
 labels={}
 for a in objects(b'annotations'):
    key=a['image_id']
    labels[key]=-1 if key in labels else a['category_id']
 print(len(labels),flush=True)
 q=collections.defaultdict(list)
 for v in objects(b'images'):
    y=labels.get(v['id'],-1)
    if y>1 and not v['corrupt'] and v.get('datetime') and v['seq_num_frames']==3:
        q[v['seq_id']].append((v['frame_num'],v['location'],y,v['datetime'][:10],v['file_name']))
 cells=collections.defaultdict(list)
 for key,L in sorted(q.items()):
    if sorted(t[0] for t in L)!=[1,2,3] or len({v[1:4] for v in L})!=1:continue
    a,b,c=sorted(L)
    cells[a[1],a[2]].append([key,a[3],a[4],c[4]])
 out=[dict(site=s,category=y,name=names[y],events=rows) for (s,y),rows in sorted(cells.items())]
 (root/('eligible.json' if j==1 else f'eligible{j}.json')).write_bytes(json.dumps(out).encode())
 print(len(out),sum(len(t['events']) for t in out))
 for n in [5,7,10,12]:
    for distinct in [True,False]:
        sites={y:{r['site'] for r in out if r['category']==y and (len(set(k[1] for k in r['events'])) if distinct else len(r['events']))>=n} for y in names}
        ids=[i for i in names if len(sites[i])>=7]
        for k in [3,4]:
            print(n,distinct,k,max(((len(set.intersection(*(sites[x] for x in z))),z) for z in itertools.combinations(ids,k)),default=None))
if __name__=='__main__':main()
