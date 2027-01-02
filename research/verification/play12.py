"""Emit the public paths for the interactive tutorial. No historical data needed."""
from profiles12 import compute,EXAMPLES
from pathlib import Path
import json,sys
def examples():
    result=[]
    for profile in EXAMPLES:
        rows=profile.split()
        r,strategies=compute(rows,True)
        m=r['incumbent']
        game=dict(rows=rows,common=r['common'],variants=[])
        for side,order in [('C','ABC'),('H',m+'ABC'.replace(m,''))]:
            policy=strategies[side]
            winners=[]
            for truth in range(256):
                score={c:sum(int(h['ABC'.index(c)]) for j,h in enumerate(rows) if truth>>j&1) for c in order}
                winners.append(max(order,key=score.get))
            possible={}
            def visit(node,word,seen,yes):
                compatible=[truth for truth in range(256) if ((truth^yes)&seen).bit_count()<=1]
                labels=''.join(sorted({winners[u] for u in compatible}))
                need=sum(u in policy['required'] for u in compatible)
                z=policy['nodes'].get(str(node))
                possible[word]=[z['ask']+1 if z else 0,labels,need,len(compatible)]
                if not z:
                    assert len(labels)==1 or not need
                    return
                i=1<<z['ask']
                assert not seen&i
                for ans,child in enumerate(z['children']):visit(child,word+str(ans),seen|i,yes|ans*i)
            visit(policy['root'],'',0,0)
            assert max(map(len,possible))==r[side+'T']
            game['variants'].append(dict(order=order,batch=r[side+'F'],tree=r[side+'T'],steps=possible))
        result.append(game)
    return result
if __name__=='__main__':
    Path(sys.argv[1]).write_bytes((json.dumps(examples(),separators=(',',':'))+'\n').encode())
