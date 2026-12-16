"""Balance an existing reading job without removing references or context.

An assigned identifier incurs its own return fields even for a short table
cell. A character-only limit can put 50 tiny lines on one worker and 8
paragraphs on another. Treat the output skeleton and typed cells as work.
No features fitted on the evaluation corpus, no change to call count.
"""
from collections import defaultdict
from math import ceil

def tokens(u):
    n=len(u['text'])
    cells=u.get('table_cells',{}).get('cells',[])
    return 54+n+(min(8,len(cells))*5 if cells else 0)

def distribute(original,units,runs=(),context=None):
    """Minimise longest piece under contiguous order and hard group constraints."""
    count=len(original)
    if count<2:return original
    keys=[x for group in original for x in group]
    if len(keys)!=len(units) or len(set(keys))!=len(keys) or keys!=list(units):return original
    by_block=defaultdict(list);indices={}
    for i,k in enumerate(keys):
        by_block[units[k].get('source',k)].append(i)
        indices[k]=i
    no_end=set()
    def join(positions):
        if len(positions)>1:no_end.update(range(min(positions),max(positions)))
    for positions in by_block.values():join(positions)
    for r in runs:join([indices[k]for k in r if k in indices])
    # The document as well as the heading index remains visible in every
    # request. Preserve lists and their lead-ins when already kept together.
    owners={k:i for i,g in enumerate(original) for k in g}
    for k,v in (context or {}).items():
        if k in indices and v in indices and owners[k]==owners[v]:join([indices[k],indices[v]])
    groups=[];weights=[];start=0
    for i in range(len(keys)):
        if i in no_end:continue
        part=keys[start:i+1];groups.append(part)
        weights.append(sum(tokens(units[x]) for x in part))
        start=i+1
    if len(groups)<count:return original
    def cut(cap):
        pieces=[];s=0;row=[]
        for w,g in zip(weights,groups):
            if s+w>cap:
                if not row:return None
                pieces.append(row);row=[];s=0
            row+=g;s+=w
        return pieces+[row]
    lo,hi=max(max(weights),ceil(sum(weights)/count)),sum(weights)
    while lo<hi:
        mid=(lo+hi)//2
        if len(cut(mid))>count:lo=mid+1
        else:hi=mid
    best=cut(lo)
    # Smaller batches must be justified. Never split the source just to
    # fill idle workers, or increase cost compared with the first partition.
    if len(best)!=count:return original
    score=lambda out:max(sum(tokens(units[x])for x in g)for g in out)
    if score(best)>.93*score(original):return original
    if max(map(len,best))>max(map(len,original)) and max(map(len,best))>45:return original
    assert [k for g in best for k in g]==keys
    return best
