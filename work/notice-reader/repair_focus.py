"""Reopen a decision, rather than blindly reproducing the whole paragraph.
A shared source can support unrelated instructions, opposites or alternatives.
All hints are verbatim source fragments. They never count as a proof,
a duplicate verdict, or a reason to release a rejected sentence.
"""
import re
from collections import defaultdict

PROMPT="""
복구할 때는 retained의 번호가 1부터 시작한다. 같은근거에 든 번호는 그 문단을 인용해 이미 남긴 설명이다. 같은 근거에 서로 다른 행동, 대상, 시기나 제한이 있을 수 있다. 각 targets의 원문실마리는 다시 읽을 위치다. 뜻이나 옳고 그름은 반드시 출처 전체로 판단한다. 하나의 번호에 딸린 모든 문장을 그대로 재생하지 마라.
먼저 누구의 어떤 선택에 대한 설명이 비었는지 찾는다. 빠진 대상과 행동, 예외나 기한을 그 조건까지 스스로 이해되는 문장으로 복구한다. 하나의 문단에 금지와 권고, 해야 할 일이 나란히 있어도 각각의 강도를 구별한다. 같은 문단에 대한 판단을 앞의 answers나 retained가 조건까지 이미 온전히 전달하면 다시 만들지 말고 unclear로 비워 둔다. 다른 사람이나 다른 시기의 조건이 남았으면 따로 복구한다. 중복이라는 이유로 의무의 예외나 예외의 예외를 생략하지 마라. 보도용 인사, 기관 자체의 준비 일정, 점검과 의전, 담당자의 내부 처리만 있고 독자의 행동이나 권리에 영향이 없으면 unclear. 행사나 시설을 이용할 수 있는 날짜, 행정 처리 기한과 이의 신청처럼 독자에게 직접 중요한 정보는 구별한다.
"""

def tokens(text):
    return re.findall(r'[0-9]+(?:[.,][0-9]+)*[가-힣%]*|[가-힣a-zA-Z]+',text)

def marks(source,line,existing):
    """Retain complete printed words only. No partial negation or numbers."""
    if not line:return []
    e=''.join(existing)
    words=[]
    for i in sorted(source):
        for w in tokens(source[i]):
            if len(w)<2 or len(w)>23 or w in words:continue
            # Require a shared lexical head but always copy the source
            # spelling and suffix. A generated date is never a lexical head.
            if not re.fullmatch('[가-힣]{2,23}',w):continue
            head=re.sub(r'(?:을|를|의|와|과|에|도|은|는|이|가|으로|에서|부터|까지|하고|해야|하기|하세요|으로는|이나|이거나|한다|하며|되는|하는)$','',w)
            if len(head)<2 or head in ('가능','경우','제외','다음','해당','모두','사항','대한','원칙','기간','또는','있다','하여','이상','이하','이내','등을'):continue
            if head not in line or head in e:continue
            words.append(w)
            if len(words)==5:return words
    return words

def retained(book,keys,lines):
    idx={k:i for i,k in enumerate(keys,1)}
    refs=defaultdict(set)
    for n,row in enumerate(lines,1):
        for span in row.get('spans',[]):
            i=idx.get(span.get('id'))
            if not i:continue
            hits=book.index.get(i,[])
            q=re.sub(r'\s+','',span['quote'])
            for m in hits:
                # Child addresses of the same physical table block are
                # different claims. Never treat all children as occupied.
                if q and q==re.sub(r'\s+','',book.labels[m]):refs[m].add(n)
    return refs

def prepare(data,tasks,jobs,book,keys,result):
    if not any('style'not in j for j in jobs):return ''
    rows=result['lines']
    refs=retained(book,keys,rows)
    history=[r['text']for r in rows]
    index={j['n']:j for j in jobs if 'style'not in j}
    memo=[]
    for ask in tasks:
        job=index.get(ask.get('n'))
        if not job:continue
        printed={i:book.labels[i]for i in (ask.get('read_again') or ask.get('line') or {}).get('ids',[]) if i in book.labels}
        if not printed:continue
        neighbours=sorted({r for i in printed for r in refs[i]})
        if neighbours:
            data['retained']=history
            ask['같은근거']=neighbours
        if 'read_again' in ask:
            located=marks(printed,job['line'].get('t',''),[history[n-1]for n in neighbours])
            if located:ask['원문실마리']=located
        memo.append(dict(n=job['n'],same=neighbours,addresses=list(printed),locators=len(ask.get('원문실마리',[]))))
    if not memo:return ''
    result['repair_focus']=memo
    return PROMPT
