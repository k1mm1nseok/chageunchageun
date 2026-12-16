"""Read-only pointers into the already checked detail.
Never ask a writer to retype evidence as a pass/fail condition. Only the
server may dereference an in-range (offer, local part) pair. The part is
a novelty cue for the existing duplicate validator, *not* the unit shown.
The full statement must still pass the source and ownership checks.
"""
import re
from notice_relations import flat

RULE="""
본문후보의 t 안에는 내용이 이어지는 조각에 번호가 있다. 각 후보에서 1부터 시작한다. 지시나 풀이를 새로 쓰지 않는다. add와 이번결정의 delta에는 그 사람에게 필요한 새 행동이나 단서가 실제 있는 조각 번호를 쓴다. 예를 들어 기존 안내에 시간만 있었는데 후보 6의 2번째 조각에 접수 방법도 있으면 p=6, delta=2다. 독자에게는 조각 하나가 아니라 후보 문장 전체가 보인다. 다른 조각도 원문과 맞고 조건이 모두 있는지 확인한다. 다른 곳에 제출 면제가 있는데 모두 내라고 하는 등 범위를 넓히는 후보는 절대 추가하지 않는다.
"""
def parts(text):
    """Bound each literal by the existing 84-character quote limit.
    Slice only at an orthographic boundary. Very long opaque strings
    cannot become a proof by being split at an arbitrary character.
    """
    if not isinstance(text,str):return []
    starts=[0]
    for m in re.finditer(r'(?<=[.!?。])\s+(?=[^\d]|\d{1,4}(?:년|월|일|시|분|[:：]))',text):
        if len(flat(text[starts[-1]:m.start()]))>=6 and len(flat(text[m.end():]))>=4:
            starts.append(m.end())
    starts.append(len(text))
    rows=[]
    for lo,hi in zip(starts,starts[1:]):
        s=text[lo:hi].strip()
        while len(flat(s))>70:
            can=[m for m in re.finditer(r'\s+',s) if 15<=len(flat(s[:m.start()]))<=70 and len(flat(s[m.end():]))>=6]
            if not can:break
            mid=max(can,key=lambda m:(bool(re.search(r'(?:[,，;]|\s(?:하는|않는|하고|하며|하거나|경우))$',s[:m.start()])),m.start()))
            rows.append(s[:mid.start()]);s=s[mid.end():]
        if s:rows.append(s)
    return rows

def encode(brief,schema,delta):
    """Independent of source order and of the caller's original dicts."""
    import copy
    s=copy.deepcopy(schema)
    s['properties']['add']['items']['properties']['delta']={'type':'integer','minimum':1}
    idx={x['p']:parts(x['t'])for x in brief['본문후보']}
    desc=[dict(x,t={k:t for k,t in enumerate(idx[x['p']],1)}) for x in brief['본문후보']]
    policy='\n'.join(x for x in delta.splitlines()if '4~32자'not in x)+RULE
    return dict(brief,본문후보=desc),s,policy,idx

def decode(vote,index,*,legacy=False):
    """No fuzzy fallback, no cross-candidate lookup, no new claims.
    An invalid pointer to an actual offer will be logged as an invalid
    difference by the unchanged gate. Other independent offers survive."""
    if not isinstance(vote,dict):return vote
    def bind(p,x):
        if not isinstance(x,dict)or 'delta'not in x:return x
        k=x['delta'];options=index.get(p,[]) if type(p)==int else []
        s=options[k-1] if type(k)==int and 1<=k<=len(options) else ''
        # Compatibility with cached text votes and legacy adapters. Only
        # the original exact string can pass, checked again by accept().
        if legacy and isinstance(k,str) and 2<=len(flat(k))<=84 and any(k in v for v in options):s=k
        return dict(x,delta=s)
    result=dict(vote)
    if isinstance(vote.get('add'),list):
        result['add']=[bind(x.get('p'),x) if isinstance(x,dict)else x for x in vote['add']]
    if isinstance(vote.get('이번결정'),dict):
        result['이번결정']={a:bind(int(a[1:]),v) if isinstance(a,str) and re.fullmatch(r'p[1-9][0-9]{0,4}',a) else v for a,v in vote['이번결정'].items()}
    return result
