"""Editor-only intersections. Never remove, alter or score a statement here.

A region in the PDF can support several independent decisions. Tell the
reviewer where two candidates share substantial evidence. All outcomes
still have to pass the normal scope checks and post-edit comparison.
"""
import re
from collections import defaultdict

COMPARE="""
shared_passages는 초안 번호 두 개와 두 문장이 함께 인용하는 원문 번호다. 한 사람이 같은 일을 하면서 같은 말이나 목록을 두 번 읽어야 하는지 살펴라. 주제나 원문 번호가 같아도 대상, 조건, 단계, 사업, 금액의 기준, 예외, 준비물이 다를 수 있다. 각각 따로 해야 하는 일은 둘 다 남긴다.
같은 일을 두 번 썼다면 공통 조건과 그 예외를 첫 안내에 함께 적고, 다음 안내는 새로 하는 일과 그 일에만 붙는 조건을 주어까지 갖춰 쓴다. 두 설명이 완전히 같을 때에만 한쪽에서 모두 다루었음(covered, same)을 표시한다. 합칠 때는 합친 문장의 모든 원문 번호를 rewrite에 넣고, 빼면 안 되는 차이와 기준을 다시 읽어라. 첫 문장에 조건을 적어도 독자가 어느 대상인지 알 수 없게 주어나 조건을 생략해서는 안 된다. 서로 다른 대상에게 같은 일이 필요하면 둘 다 해당한다는 것이 명확해야 한다. 원문 번호로만 판단하지 마라.
"""

def pairs(items,initial):
    buckets=defaultdict(list)
    candidates=[]
    for a in items:
        n=a['n'];row=a['line'];ids={i for i in row.get('ids',[]) if type(i)==int and i>0}
        if not ids:continue
        text=re.sub(r'\s','',row['t'])
        grams={text[i:i+3] for i in range(len(text)-2)}
        earlier={v[0]:v for i in ids for v in buckets[i]}
        for k,(old,role,refs,words) in earlier.items():
            # Cross-readings have their own compulsory comparisons. Draw
            # attention to partial overlap where the other facts differ.
            cross=(n<=initial)!=(k<=initial)
            if cross and refs==ids:continue
            same=ids & refs
            common=len(words&grams); short=min(len(words),len(grams))
            if common<4 or short<5:continue
            exact=ids==refs
            ratio=common/short
            if ratio<.19 and not (len(same)>=2 and ratio>=.10):continue
            if not exact and row['role']!=role and common<7:continue
            candidates.append((ratio+.08*min(3,len(same))+.12*exact+.17*cross,k,n,sorted(same)))
        for i in ids:buckets[i].append((n,row['role'],ids,grams))
    return [[k,n,shared] for _,k,n,shared in sorted(candidates,key=lambda z:(-z[0],z[1],z[2]))[:16]]

_DEPENDENT=re.compile(r'다만|이때|그밖|그외|단,|이경우|대신|그중|이날|앞서|또는|나머지|이기간|그러나|예외로|해당|이들|그때|만약|다음|위의|아래|그렇|또한|그리고|아울러|이런|이외|이후|그후')
def anchored_order(top,unassigned):
    """Rejoin standalone additions to their original PDF section.

    Keep independently approved items in full. Avoid moving dependencies,
    subject changes, safety instructions and temporal sequences. Anchors
    require a unique run for the same role and physical source paragraph.
    This only moves additions between primary rows, never into a footnote.
    """
    if len(top)<8 or not unassigned:return top
    def paragraphs(x):
        return {(s.get('page'),s['id'].split(':',1)[0])for s in x.get('spans',[])if ':' in s.get('id','')and s.get('page')}
    def independent(x):
        return bool(x['text']) and not (_DEPENDENT.match(''.join(x['text'].split()))or x.get('source_note') or x.get('schedule_note'))
    def owner(x):return tuple(str(x.get(k,''))for k in ('subject','subject_key','subject_title','programmes'))
    if len({owner(x)for x in top})!=1:return top
    after=defaultdict(list);moved=set()
    for i,line in enumerate(top):
        if id(line) not in unassigned or i<3 or not independent(line):continue
        if i+1<len(top) and not independent(top[i+1]):continue
        if line['role']not in {'대상','조건','준비물','지원 내용','작성할 칸','작성 방법','비용'}:continue
        matches=[j for j,existing in enumerate(top[:i])if id(existing)not in unassigned
             and existing['role']==line['role'] and paragraphs(line)&paragraphs(existing)]
        if not matches or matches!=list(range(matches[0],matches[-1]+1)):continue
        j=matches[-1]
        if j+1>=i or not independent(top[j+1]):continue
        after[j].append(line);moved.add(i)
    if not moved:return top
    return [x for j,a in enumerate(top)if j not in moved for x in (a,*after.get(j,()))]
