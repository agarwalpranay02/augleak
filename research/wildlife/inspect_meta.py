from collections import defaultdict,Counter
import json
from pathlib import Path
d=json.loads(Path('labels.json').read_bytes())
labels=defaultdict(list)
names={t['id']:t['name'] for t in d['categories']}
for a in d['annotations']:labels[a['image_id']].append(a['category_id'])
seq=defaultdict(list)
for x in d['images']:seq[x['seq_id']].append(x)
blocks=defaultdict(lambda:defaultdict(list))
ex=Counter()
for k,L in sorted(seq.items()):
 L.sort(key=lambda x:x['seq_frame_num'])
 lab={tuple(labels[x['id']]) for x in L}
 site={(x['location'],x.get('sub_location',-1)) for x in L}
 if len(L)<2:ex['short']+=1;continue
 if len(site)!=1 or len(L)!=L[0]['seq_num_frames'] or len(set(x['seq_frame_num'] for x in L))<len(L):ex['incomplete']+=1;continue
 if len(lab)!=1 or len(next(iter(lab)))!=1:ex['ambiguous']+=1;continue
 y=next(iter(lab))[0]
 if not y:ex['empty']+=1;continue
 blocks[y][next(iter(site))].append(k)
if __name__=='__main__':
 print(len(seq),ex)
 for y in sorted(blocks,key=lambda y:-sum(len(v)//10 for v in blocks[y].values()))[:28]:
    b=blocks[y];print(y,names[y],len(b),sum(map(len,b.values())),sorted(map(len,b.values()),reverse=True)[:6])
