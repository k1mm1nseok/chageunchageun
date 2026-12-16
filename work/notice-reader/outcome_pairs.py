"""Carry conditional consequences through an edit.

Use only named triggers and actual printed outcomes. Failed or partial
alignments never authorize an edit. Any suggested split goes through the
same independent source review and local checks as a new sentence.
"""
import re
def flat(t):return ''.join(t.split())
_EFFECT={
 '중단':r'중단|정지|멈출|중지|끊길|끊겨',
 '반환':r'반납|반환|환수|회수|돌려(?:주|줘|내|보내|드려)|되돌려',
 '취소':r'취소|철회|무효',
 '탈락':r'박탈|제외|탈락|불합격|취소처리',
 '해지':r'해지|해제|계약을?끝',
 '부담':r'변상|배상|징수|부과|가산금|과태료',
 '제한':r'제한|참여불가|참가불가|참여할수없|신청할수없'
}
_TERMS=[(key,re.compile(regex))for key,regex in _EFFECT.items()]
_TRIGGER=re.compile('에따라|에따른|의경우|않은경우|않을경우|한경우|할경우|인경우|을경우|하였을때|경우에는|했을때|한때|이면|하면|않으면|하지않|할때|시에는|미(?:이행|준수|완료|제출|참여|출석|확인|수료|납부|등록|사용)시|위반시|불참시')
def outcomes(s):
    return frozenset(k for k,p in _TERMS if p.search(s))
def clauses(s):
    return [p.strip()for p in re.split(r'(?<=[요다음임함][.。!])|(?<=[요다])(?=[.。!]?\s*[\n\u2029])|(?=[✓※-]{1}\s)|(?=[✧❍○□▶●■⚫◆✿✔➊-➓])',s) if p.strip()]
def arms(s):
    rows=[]
    for p in clauses(s):
        # Prevent leading punctuation from joining two detached captions.
        c=flat(p).lstrip('.,。• *-✓※')
        if len(c)<9 or not (test:=_TRIGGER.search(c)):continue
        effects=outcomes(c[test.end():])
        if not effects:continue
        prefix=re.split(r"하며[,，]|하고[,，]|하여[,，]",c[:test.start()])[-1]
        if len(prefix)<2:continue
        n=3 if len(prefix)>3 else 2
        words=set(prefix[i:i+n]for i in range(len(prefix)-n+1)if prefix[i:i+n].isalnum())
        rows.append((prefix,effects,words,p))
    return rows
def association(s,t):
    """Two different antecedents in the source each have an outcome.
    A first version groups both with the *union* of possible outcomes.
    Require one independent lexical witness for each antecedent."""
    folded=flat(t)
    if len(outcomes(folded))<2:return
    src=arms(s)
    if not 2<=len(src)<=12:return
    anchors=[]
    for a in range(len(src)):
        for b in range(a+1,len(src)):
            x,A,xx,orig=src[a];y,B,yy,other=src[b]
            if A==B or not A&B or not (A<B or B<A):continue
            if x in y or y in x:continue
            first,second=xx-yy,yy-xx
            def included(words,text):return any(w in text for w in words)
            for item in clauses(t):
                c=flat(item)
                if outcomes(c)!=A|B:continue
                if not re.search('이나|거나|또는|및|이든|혹은|나(?=[가-힣])|각경우|[와과]',c):continue
                # Both antecedents must precede the first consequence.
                before=min(match.start() for key,p in _TERMS if (match:=p.search(c)))
                prefix=c[:before]
                if not included(first,prefix) or not included(second,prefix):continue
                anchors.append((item,first,A,second,B))
    if len(anchors)==1:return anchors[0]

def restored(s,old,new):
    prior=association(s,old)
    if not prior or association(s,new):return False
    merged,xx,A,yy,B=prior
    pieces=clauses(new)
    for words,effects,ban in ((xx,A,yy),(yy,B,xx)):
        if not any(outcomes(v)==effects and any(w in v for w in words)
          and not any(b in v for b in ban) for v in map(flat,pieces)):return False
    return True

def safe_alternative(refs,old,first):
    """Only transplant complete, already-written, paired sentences.
    No unrelated qualifier, name or number can be dropped silently."""
    if not (pair:=association(refs,old)) or not restored(refs,old,first):return
    merged,xx,A,yy,B=pair
    chunks=clauses(first)
    lines=[]
    for p in chunks:
        c=flat(p)
        if outcomes(c)not in (A,B):continue
        if not _TRIGGER.search(c):continue
        # Only strip a leading independent instruction if it is present
        # in the retained portion. The scope clause starts after a comma.
        cut=re.search(r'(?:해야\s*하며|해야\s*하고|해야\s*합니다)\s*,\s*',p)
        if cut:
            prefix,w=p[:cut.start()],p[cut.end():]
            if _TRIGGER.search(flat(prefix))or len(prefix)<7:continue
            words=set(re.findall('[가-힣a-zA-Z0-9]{2,}',prefix))
            if not any(len(u)>=4 and u[:-1]in flat(old.replace(merged,''))for u in words):continue
            if re.search('예외|다만|제외|않|특히|따라|등록시|[0-9]',prefix):continue
            p=w
        if re.match('(?:또는|다만|이때|그렇지|하며|경우|[,.])',p):continue
        lines.append(p)
    if len(lines)!=2 or any(not re.search(r'요[.。!]$',p)for p in lines):return
    after=old.replace(merged,' '.join(lines),1)
    if restored(refs,old,after)and len(after)<=380:return after

def carry(result,raw,units,keys,core):
    # The original suggestion is untrusted. Reuse only its exact source
    # alignment, not the model's free-text account of why it was changed.
    for row in result.get('lines',[]):
        n=row.get('proposal')
        if row.get('review')not in ('fix','style','repair')or type(n)!=int or not 1<=n<=len(raw['lines']):continue
        spans=row.get('spans',[])
        src='\n'.join(s['quote']for s in spans)
        if not association(src,row['text']):continue
        prior=raw['lines'][n-1]
        if not isinstance(prior,dict)or not isinstance(prior.get('t'),str):continue
        suggestion=safe_alternative(src,row['text'],prior['t'])
        if not suggestion:continue
        # Candidate only, not a displayable line. Tied to this revision.
        result.setdefault('retained_pairs',[]).append(dict(before=row['text'],after=suggestion))
def hints(labels):
    prev=[]
    for j,text in labels.items():
        line=flat(text);idx=_TRIGGER.search(line)
        if idx and len(line)<=300 and (fx:=outcomes(line[idx.end():])):
            prev.append((j,fx))
    return [[i,j]for i,A in prev for j,B in prev if i<j<=i+5 and A&B and (A<B or B<A)][:10]

NOTE="""
조건별결과 번호가 있다면 그 번호의 문장을 각각 읽어라. 두 사유가 같은 결과 하나를 공유해도 추가 불이익까지 같다는 뜻은 아니다. 각 조건이 어떤 결과를 낳는지 따로 한 문장씩 쓰고 원문에서 정한 가능성과 의무를 구분한다. 이미 조건을 올바르게 나눈 설명은 날짜를 보완하거나 다른 설명과 합칠 때도 그 문장들을 그대로 남겨라.
"""

def recovered(initial,guide):
    choices={}
    for prior in guide.get('retained_pairs',[]):
        if not isinstance(prior,dict):continue
        matched=[r for r in initial['기존안내']if r['t']==prior.get('before') and not r.get('표유지')]
        if len(matched)!=1:continue
        t=prior.get('after')
        if not isinstance(t,str):continue
        entry=matched[0];n=entry['n']
        cells=[initial['sources'][i] for i in entry['ids']]
        if not restored('\n'.join(cells),entry['t'],t):continue
        lines=[v for v in cells if _TRIGGER.search(flat(v)) and len(outcomes(flat(v)))>=2]
        if not lines:continue
        choices[n]=dict(target=n,role=entry['role'],ids=entry['ids'],problem='잘못된 범위',t=t,anchor=lines[-1][:56])
    return choices
def prepare(initial,guide):
    choices=recovered(initial,guide)
    if choices:initial['수정전분리된안내']={n:v['t']for n,v in choices.items()}
def append(plan,initial,choices):
    if not choices or not isinstance(plan,dict)or not isinstance(plan.get('changes'),list):return plan
    if not isinstance(plan.get('scope'),dict):return plan
    changes=list(plan['changes'])
    seen={v.get('target')for v in changes if isinstance(v,dict)and type(v.get('target'))==int}
    for n,row in choices.items():
        if n not in seen and plan['scope'].get(str(n))=='수정':changes.append(row)
    return dict(plan,changes=changes)
