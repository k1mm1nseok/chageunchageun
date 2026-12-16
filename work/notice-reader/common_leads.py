"""Join overlapping *approved* assertions only. Purely presentational.
A repeated passage belongs to both questions unless its proof and scope
are the same. No edit distance threshold, token-overlap or bag of words.
"""
import re
from verified_lists import points,identity,equivalent_words
def parts(s):
    return re.split(r'(?<=[요다][.?!])\s+',s.strip())
def norm(s):
    s=equivalent_words(s)
    if re.search(r'[‘’“”"「」『』]|명칭|단어|검색|경로|버튼|문구',s):return s
    # Only exemption *from a requirement*, never a person being excluded.
    s=re.sub(r' (요건|의무)(?:에서 제외돼요|를? 갖추지 않아도 돼요|을 갖추지 않아도 돼요)\.$',r' \1 면제.',s)
    s=re.sub(r'([가-힣]{2,}(?:증명서|확인서|신고서|신분증))(?:도|를|을) (?=(?:제시|제출|지참)해야 해요[.]$)',r'\1 ',s)
    s=re.sub(r'(시설|설비|건물|건축물|기계|공장|장비|장치|공간|도로)(?:을|를) (수리|교체|보수|개보수|설치|개선|신축|보강)하는 데 (?=직접 )',r'\1 \2에 ',s)
    return s
def owner_match(a,b):
    """The subject can precede a specific exclusion spanning two lines."""
    if len(a)!=2 or len(b)<2:return False
    marker=re.match(r'^([가-힣0-9 ]{2,38}(?:사업|과정|공사|서비스|강좌|학과|지역|유형|분야|공모|지원))에서는 ',a[0])
    if not marker or not b[0].startswith(marker[0]):return False
    if not a[1].startswith('하지만 ') or not re.search(r'(?:하지 않아요|할 수 없어요|제외돼요)[.]$',a[1]):return False
    # Removing the first unit must expose an explicit, different subject,
    # not a bare exception or a dependent clause of the old subject.
    nxt=re.match(r'^([가-힣0-9 ]{2,38}(?:사업|과정|공사|서비스|강좌|학과|지역|유형|분야|공모|지원))에서는 ',b[1])
    return bool(nxt and nxt[0]!=marker[0] and norm(b[0][len(marker[0]):])==norm(a[1][4:]))
def stronger(a,b):
    """Restatement followed by an explicit additional restriction."""
    if len(a)<2 or len(a)!=len(b) or a[:-1]!=b[:-1]:return False
    s=a[-1]
    return (len(s)>21 and s.endswith('할 수 있어요.') and b[-1].startswith(s[:-len('있어요.')]+'있지만, ')
            and bool(re.search('없어요[.]$|않아요[.]$|해야 해요[.]$',b[-1])))
def general(row):
    return not(row.get('schedule_note')or row.get('source_note')or row.get('time_bands')or row.get('calendar_rows'))
def related(a,b):
    if a['role']==b['role']:return True
    return any({a['role'],b['role']}<=r for r in (
        {'조건','대상','예외','주의할 점'}, {'준비물','주의할 점','작성할 칸','제출 방법'},
        {'결과','신청 후','주의할 점','선정 방법'}))
def candidate(p,q):
    if not general(p)or not general(q)or identity(p)!=identity(q)or not related(p,q):return
    lp,rp=points(p),points(q)
    if not(lp&rp):return
    if p.get('when_needed') and p.get('when_needed')!=q.get('when_needed'):return
    a,b=parts(p['text']),parts(q['text'])
    x,y=[norm(s)for s in a],[norm(s)for s in b]
    if rp<=lp and (x==y or len(y)<len(x) and y==x[:len(y)]):return 'same_lead',p
    if lp<=rp and p.get('when_needed')==q.get('when_needed')and p['role']==q['role']:
        if (len(x)<len(y) and x==y[:len(x)]) or stronger(a,b):return 'fuller_restatement',q
    if rp<=lp and len(y)==1 and len(x)>1 and y[0]==x[-1] and len(y[0])>=18:
        if re.match(r'^[가-힣]{2,12}(?:은|는|가|이) ',y[0]) and not re.match(r'(?:이|그|다만|더|다른|또|나머지|위|아래|해당)',y[0]):
            return 'named_restated_ending',p
    if p.get('when_needed')!=q.get('when_needed')or len(lp&rp)<2:return
    shared=0
    for u,w in zip(x,y):
        if u!=w:break
        shared+=1
    if owner_match(a,b):shared=1
    elif not (shared>=2 and shared<min(len(a),len(b)) and len(' '.join(x[:shared]))>=40):return
    if re.match(r'^(?:그|이때|당시|해당|이런|또는|다만|단[, ]|위 |아래 |이 경우|나머지|대신|따라서|또한|이에|다음|이를|이와|그중|이후|따로|하지만|반면|따라|즉,|이 날)',b[shared]):return
    if a[shared:]==b[shared:]:return
    # Both branches have been checked. Only combine if independently
    # named new branches or compatible, explicitly parallel restrictions.
    if not owner_match(a,b) and not (lp<=rp or rp<=lp or a[-1].endswith('할 수 없어요.') and b[-1].endswith('할 수 없어요.')):return
    s=' '.join(a+b[shared:])
    if len(s)>550:return
    merged=list(p['spans'])+[s for s in q['spans']if s not in p['spans']]
    return 'common_lead',dict(p,text=s,spans=merged)
def join(rows,keys,units,core):
    slots=[];log=[];index={k:i for i,k in enumerate(keys,1)}
    for j,row in enumerate(rows,1):
        done=False
        for i in range(len(slots)-1,-1,-1):
            before=slots[i];found=candidate(before,row)
            if not found:continue
            act,z=found
            if z is not before and z is not row:
                proof=[dict(i=index[s['id']],q=s['quote'])for s in z['spans']]
                accepted,errors=core.inspect(dict(t=z['text'],role=z['role'],support=proof),keys,units)
                if errors or not accepted or accepted['text']!=z['text'] or points(accepted)!=points(z):continue
            if points(z)!=(points(before)|points(row)):continue
            log.append(dict(occurrence=j,retained_index=i+1,reason=act,alternate=row['text'],prior=before['text'],after=z['text'],label=row['role']))
            slots[i]=z;done=True;break
        if not done:slots.append(row)
    return slots,log
