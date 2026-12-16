"""Readability is independent of factual approval. Hints are never facts."""
import re
import json
from expression_bank import PROTECTED
from term_matching import matches_term

DRAFT = """
행정 용어를 나열하지 말고 독자가 할 일이나 실제로 달라지는 일을 문장 속에서 바로 설명한다. hints는 같은 번호에서만 뜻을 참고한다. 용어 뒤에 괄호로 풀이만 붙이지 않는다. 먼저 누가 무엇을 하는지, 다음에 조건과 결과를 짧은 문장으로 쓴다. 문서의 제안과 확정, 허용과 의무를 구별한다."""
REVIEW = """
다시쓰기 항목은 ok로 답할 수 없다. 원문과 초안을 대조해 어려운 문장 전체를 fix의 t에 새로 쓴다. 딱딱한 명사를 일상적인 동작으로 풀고 여러 행동은 짧게 나눈다. 어미만 바꾸거나 단어 풀이를 덧붙이지 않는다. 필요한 공식 이름은 보존한다. 누가 무엇을 할 수 있고 반드시 해야 하는지, 목적과 예외가 무엇인지 빠뜨리지 않는다. 정보가 부족하면 unclear로 돌린다."""

# These are prompts for a writer, never direct find-and-replace rules.
PHRASES = [
 ('무신고 가산세',r'신고|납세','신고하지 않아서 추가로 내는 세금'),
 ('납세 협력 비용',r'세금|신고|납세자','세금 신고나 납부 절차에 드는 시간과 비용'),
 ('부과·징수',r'세금|세액|납세|주민세|지방세','세금을 매기는 쪽에서 금액을 정해 걷다'),
 ('신고·납부',r'세금|세액|납세|주민세|지방세','세금을 내는 사람이 직접 신고하고 내다'),
 ('선택적 신고',r'세금|납세|징수','원하면 직접 신고할 수 있다'),
 ('납부 유예',r'요금|세금|보험료|세액|신청','내야 할 돈을 나중에 내도록 기한을 늦추다'),
 ('분할 납부',r'요금|세금|보험료|금액|신청','돈을 여러 번에 나누어 내다'),
 ('원천징수',r'소득|급여|세금|수당','돈을 주는 쪽이 세금을 미리 떼어 내다'),
 ('소명 자료',r'제출|요청|심사','사실이나 사정을 설명하고 뒷받침하는 자료'),
 ('증빙서류',r'제출|신청|준비|확인','신청 내용이나 사실을 확인할 수 있는 서류'),
 ('결격 사유',r'자격|지원|채용|응시|선발','자격을 얻을 수 없게 하는 사유'),
 ('부정 수급',r'지원|급여|수당|보조|환수','거짓이나 부당한 방법으로 지원을 받다'),
 ('환수',r'지원금|보조금|급여|지급액|수당','이미 준 돈을 다시 거두다. 반환 주체와 금액을 확인한다'),
 ('자부담금',r'사업|지원|신청|비용','비용 중 본인이 직접 내는 돈'),
 ('서류 미비',r'접수|신청|제출|보완','필요한 서류가 빠졌거나 내용이 부족하다'),
 ('소인',r'우편|우체국|등기','우체국에서 찍은 도장의 날짜. 도착일과 다르다'),
 ('대리 신청',r'본인|위임|가족|신청인','다른 사람이 본인을 대신해 신청하다'),
 ('기한 경과',r'신청|접수|제출|납부','정해진 날짜가 지나다'),
 ('수급 자격 상실',r'급여|수당|지원|지급','더 이상 지원을 받을 자격이 없다'),
 ('사전 승인',r'신청|사용|변경|제출','먼저 허락을 받다'),
 ('계약 해지',r'임대|계약서|위반|해지','계약을 중간에 끝내다'),
]
# Concatenated nominal heads in PDFs: normalize for lookup, never for evidence.
def for_search(text):
    text=re.sub(r'(?<=\w)[ㆍ∙‧](?=\w)','·',text)
    return re.sub(r'(징수|납부|신고|유예|환수|해지|신청|수급|승인|상실)(?=방식|절차|대상|여부|사유|제도|기한|기간|금액)',r'\1 ',text)

HARD = {name.replace(' ','') for name,_,_ in PHRASES} | {
    '관내','관할','가산','가점','본인부담금','심의','감면','정산','실태조사','납부기한',
    '미납','수령','이의신청','별첨','개정','소명','수수','귀책사유','납부기간',
    '공시송달','폐문부재','수취인불명','내구연한','중복수혜','본세','체납','구비서류'}
# Also catch dense explanations outside the dictionary. Length alone isn't a fault.
STACK = re.compile(r'여부|이행|미이행|해소|징수|경감|교부|부과|환급|전환|최소화|산정|부담|유예|미제출|미충족|미납|제한|감면|지급|조치|통보|실시|부적격|일괄|신청|접수|이용|변경|대상|절차|협조|확인|제출|적용|해당|지원|제외')
OFFICIAL = re.compile(r'에\s*의거|에\s*의하여|에\s*한하여|에\s*갈음|하지\s*아니|하고자\s*하는|함에\s*따라|에\s*따른\s*.+여부|을\s*요함|하여야\s*함')
SPLIT = re.compile(r'[\n!?。]|(?<!\d)\.(?:\s|$)')
def issues(text, hints):
    if not text:return []
    plain=for_search(PROTECTED.sub(' ',text))
    from reader_language import difficult,explained
    found=difficult(text,[name for name,_ in hints])
    for name,gloss in hints:
        if explained(name,text):continue
        if name.replace(' ','') not in HARD or not matches_term(plain,[name]):continue
        # Retain an official name when the sentence already expresses its meaning.
        fragment=gloss.split('. ')[0].rstrip('.')
        if len(fragment)>8 and fragment in plain and not re.search(r'[（(]\s*'+re.escape(fragment),plain):
            continue
        found.append(name)
    for m in re.finditer(r'(?<![가-힣])(교부|준용|귀책사유|직권말소|추징|징구|해촉|기산|간주|영위|소급적용|상계처리|불인정|미이행|귀속|징수|위탁|상환|산정)(?=합|한|[가-힣]?해|하|되|돼|했|했을|을|를|대상|방식|\s|$)',plain):
        if not any(term.endswith(m[1]) for term in found):found.append(m[1])
    for sentence in SPLIT.split(plain):
        s=sentence.strip()
        if OFFICIAL.search(s) or (len(s)>=42 and len(set(STACK.findall(s)))>=4
                                  and re.search(r'여부|부담|등에|관련|방식|사항|시에는|경우|위해|따라|통해|대하여|필요|대상자|절차',s)):
            found.append('행정 문체를 누가 무엇을 하는지로 풀기')
        if len(s)>=78 and re.search(r'면서|거나|이며|하고|하며|경우|대해|으로|이지만|해서|하려면',s):
            found.append('긴 문장을 의미별로 나누기')
    return list(dict.fromkeys(found))

# A readability-only edit must not weaken the previous explanation. Existing
# fact, scope, exception, date and entity tests run independently of these.
MARKS = [re.compile(x) for x in (
    r'선택|원하면|원할\s*경우|원하는\s*(?:사람|경우)|희망|[할낼볼갈쓸받줄될]\s*수\s*있|해도\s*돼|허용|(?<!불)가능(?!성)',
    r'예정|계획|추진|검토|제안|방안|개편안|하려고|바꾸려|하려는',
    r'해야|하여야|의무|필수|반드시', r'금지|불가(?!피)|안\s*돼|할\s*수\s*없|못해|않아야',
    r'다만|예외|제외|빼고|해당하지|그렇지만|제외한|단,',
    r'또는|거나|혹은|중\s*하나|택일',r'모두|전부|전원|모든',
    r'않|아니|없|못|미납|미제출|무신고|안\s*내|안\s*하',
)]
# Removing the words shouldn't remove the underlying action or its consequence.
# Only required for concepts present in the previous version and its source.
MEANING = {
    '납부유예':r'유예|나중에|미루|미뤄|늦추|늦춰|기한을?늘|기한연장',
    '무신고가산세':r'가산세|추가로|더내|더낼|더부담|덧붙',
    '납세협력비용':r'비용|비용부담|드는돈|드는시간',
    '부과·징수':r'징수|걷|거두|받아|받는|받아요',
    '분할납부':r'분할|나눠|나누|여러번',
    '원천징수':r'원천징수|미리떼|먼저떼|미리빼|먼저빼',
    '환수':r'환수|돌려|반환|거둬|거두|다시내',
    '대리신청':r'대신|대리',
    '결격사유':r'결격|자격|할수없|되지않|안되|탈락|제외',
    '소인':r'소인|도장|우체국에서찍',
}
def preserves(old,new,tips=()):
    from reader_language import keeps_names
    if not keeps_names(old,new):return False
    compact=re.sub(r'\s+','',for_search(new))
    for term,_ in tips:
        key=term.replace(' ','')
        if key in MEANING and matches_term(for_search(old),[term]) and not re.search(MEANING[key],compact):
            return False
    if re.search(r'신청할\s*수|신청이?\s*가능',old) and not re.search(r'신청|요청',new):return False
    if re.search(r'선택|원하면|허용',old) and re.search(r'해야|의무|반드시',new) and not re.search(r'해야|의무|반드시',old):return False
    # A full predicate may conceal a duty or a negative possibility
    # from a surface-form marker. Require the *same* construction when
    # either side uses one of these pairs. The marker matcher still runs.
    pairs=((r'미선정될\s*수\s*있',r'선정되지\s*않을\s*수\s*있'),
           (r'충족해야',r'갖(?:춰|추어)야'),
           (r'원상\s*복구해야',r'원래\s*상태로\s*돌려놓아야'))
    for left,right in pairs:
        if re.search(right,old) or re.search(right,new):
            if sum(len(re.findall(k,old))for k in (left,right))!=sum(len(re.findall(k,new))for k in (left,right)):return False
    if re.search(r'않을\s*수\s*있',new) and not re.search(r'않을\s*수\s*있|미선정될\s*수\s*있',old):return False
    for boundary in ('이상','이하','초과','미만','이내','까지','부터'):
        if re.search(r'\d\s*(?:세|명|일|년|개|개월|시간|분|원|만\s*원|%)?\s*'+boundary,old) and boundary not in new:
            return False
    if re.findall(r'\d+(?:[.,]\d+)*',old)!=re.findall(r'\d+(?:[.,]\d+)*',new):return False
    # Do not accept a polarity reversal in a second editorial pass.
    if MARKS[3].search(new) and not MARKS[3].search(old) and MARKS[0].search(old):return False
    for left,right in pairs:
        if re.search(left,old)and re.search(right,new):
            # Normalize the displayed equivalent for checking only.
            new=re.sub(right,lambda m:re.search(left,old)[0],new)
    return all(not p.search(old) or p.search(new) for p in MARKS)

def append_jobs(repair, pending, units, runs, contexts):
    """Use remaining room in the existing one-shot repair, after factual gaps."""
    groups={k:run for run in runs for k in run}
    picked={}
    def size(x):return len(json.dumps(x,ensure_ascii=False,separators=(',',':')))
    cost=size(repair)
    for i,(pos,row,why,tips) in pending.items():
        if len(repair['targets'])>=12:break
        if len(row['ids'])!=1 or i in repair['sources']:continue
        k=row['ids'][0];u=units[k]
        if u.get('kind')!='text' or any(u.get(f) for f in ('source_quality','table_cells','coordinate_reading_lines','unresolved_columns')):continue
        refs=list(groups.get(k,[]))
        if k in contexts:refs.append(contexts[k])
        meta=dict(title=u.get('article',''),context=[units[f]['text'] for f in refs if f!=k])
        t=dict(i=i,ids=[i],t=row['body'],problems=[],다시쓰기=why,hints=[x for x in tips if x[0] in why][:5])
        extra=size([meta,t,u['text']])+24
        if cost+extra>5200:continue
        cost+=extra
        repair['sources'][i]=u['text']
        repair['context_only'][i]=meta
        repair['targets'].append(t)
        picked[i]=pos
    return picked
