"""Identify *questions* to ask a source reviewer. None of these signals
can by itself reject, insert, or confirm facts. Use the same checks after
an edit and show the original wording of any surviving issue to the judge.
"""
import re
from collections import Counter

_LIMIT=re.compile(r'(?:제?\d{1,5}(?:[.,:]\d+)?(?:[천만억]?원|학점|시간|개월|주|세|일|년|월|명|회|건|분|시|%|㎡|가구|학기|차례|개))(?:(?:이상|이하|이내|초과|미만|전까지|이전|이후|전|후|부터|까지|내|당))')
_LAW=re.compile(r'(?:법|령|규칙|조례|지침|규정|규약|기준)[」』》”]?(?:제?)\d+(?:조|항|호)|(?:법|령|규칙|조례|지침)[」』》”]?에(?:서정한|따른|의한)|법정(?:지원|대상|복지|급여|보호|한부모|요건)')
_OUT=re.compile(r'취소|제외|반환|징수|제한|정지|해지|불가|불인정|박탈|무효|중단|감면|환수|환급|폐지|탈락|불합격|거부|처분|말소|회수|철회|보류|취하|처벌|불이익|당첨|결격|지급하지|처리하지|손해|계약해제|대상에서|연장안')
_OPTION=re.compile(r'하거나|또는|거나[, ·ㆍ]|중(?:어느)?(?:하나|택\s*1|한가지)|[택중]일신청')
_BOTH=re.compile(r'(?:하세요|주세요|예정이에요|해야해요|해요|됩니다|내야해요|알려주세요|해두세요|있어야해요|보내세요|쓰세요|가세요|아야해요|어야해요)[.。!]')
_IF=re.compile(r'(?:할때|경우|다만|단[,，]|제외|이내|이상|초과|한해|만해당|만가능|이후|부터|없는|없을|하지않|않는|등록된|제출한|응한|신청한|미이행|미참여|끝나면|달하는|정하는|해당하는)')
_TERM=re.compile(r'제출|참여|신청|등록|입력|방문|신고|승인|선정|납부|입금|발급|조회|전화|전송|확인|이용|등록|이체|의뢰|접수|상담|응모|접종|취소|처리|결제')
_BEFORE=re.compile(r'(?:에서|기관이|자가아닌|자가|부서가|기관의|기관에서)(?:[가-힣]{0,10}?)(처리|접수|신청|신고|등록|승인|발급|발표|통지|납부|제출|배정|심사|검사|지급|선정)(?:하기)?(?:이?전|이?후|이?후에|되기전|한후|하기전|완료후|완료된후|되기이전)(?:상태|에|[,.()ㆍ]|부터|까지|만|은|는|에한|이[므어]|시|$)')
_XCASE=re.compile(r'(?:한정|대상|자격|요건|경우|제외|지원|증명|수급|차상위|해당|세대|청소년|가구|보호|신청|장애|인정|등급)')
_IMPLY=re.compile(r'(?:있을경우|있는경우|경우에는|경우또는|경우와|경우및|경우에한|경우그리고|해당하는|없는경우|없을경우)')
_ADDED=re.compile(r'할필요없|않아도|없어도|아니어도|관계없이|해도|했어도|한경우에도|한경우도|할경우에도|없더라도|않더라도|경우라도|경우까지')
_DIRECT=re.compile(r'하면돼요|시면돼요|[하가주오세]세요|해두세요|해야해요|내야해요|해야돼요|해야합니다|신청하세요|필요해요')
_NOT_APPLY=re.compile(r'(?:정당한|타당한|특별한|불가피한|불가항력|합당한)(?:별도|부득이한)?(?:사유|이유|사정)|예외규정|단[,，]|불문|단서규정|이외의경우|이외에는')
_SCOPE=re.compile(r'정당한|타당한|이유|사유|사정|피할수없|예외|특별한|불가피|어쩔수없|아무런|정당하게')
_PAIR=re.compile(r'(\d{1,4}(?:[.,]\d+)?(?:월|일|년|위|명|차|회|가구|주|년생|%|만원|세|번째|호|개|건|개월))')
_CLAUSE=re.compile(r'(?:했더라도|않더라도|같더라도|라하더라도|또는|거나|한명이라도|한사람이라도|한세대라도|하나라도|건이라도|각각|전원|동시에|중복|한쪽|세대당|가구당|인당|개소당|인원당|명당)')
_SURE=re.compile(r'수도?있|수도?없|가능|일수도|지도몰라|할수도|수도있|바뀔수|달라질수')
_STOP=re.compile(r'(?:소진|예산|정원|선착순|모집인원).{0,10}(?:마감|종료|접수중단|중단|까지만|조기종료|조기마감)')
_STILL=re.compile(r'부터(?:순차|역순|순서|차례|감면|공제|면제|차감|우선|지급|정산|적용|제외)|(?:매월|매년|매회|매주|회차|횟수|[월일주회차])별|(?:경과|선정|접수|수령|입금|승인|합격|도착|지급|등록|발표|신청|기한)(?:일|날)?(?:로)?부터|(?:순서대|역순으)로')
_TRANS=re.compile(r'(?:접수|종료|끝나|끝날|끝내|서명|통보|면제|납입|감면|반환|지급|사유|부과|안내|부담|필요|신청|제출|선정|확인|지정|지원|발급|승인|기간|이용|납부|조건|입력|취소|서명|대리|선택|기준|신고|받을|내야|해요|하세요|제외|대상|금액|기한|자격|도착|이전|이후|마감|때|경우)')
def tight(s):return re.sub(r'\s+','',s)
def inspect(s,t):
    s=tight(s);t=tight(t)
    if not s or not t or not _TRANS.search(t):return []
    risks=[]
    if agency_switch(s,t)or _BEFORE.search(s):
        if re.search(r'에서.{0,10}?(?:한|하는|하셨|했|받은|받는|낸|한경우|할때|한분|신청|직접|방문)',t):
            risks.append('상태와주체')
    if _NOT_APPLY.search(s)and not _SCOPE.search(t)and _OUT.search(t) and re.search(r'정당한|타당한|특별한|불가피한|불가항력|합당한|예외규정',s):
        risks.append('예외의전제')
    if _IMPLY.search(s)and _OPTION.search(s)and _ADDED.search(t):risks.append('선택한쪽에조건추가')
    ot=_OPTION.search(t)or re.search(r'(?:내|받|가|주|보내|붙이|누르|쓰|찾|빌리|하|고르|사|찍|이용하|적|넣|놓)거나(?=\s*[가-힣])',t)
    if _OPTION.search(s)and _BOTH.search(t) and (ot or not re.search(r'방법중|택[일1]|한가지|하나만|하나를|중에서|다음중',t)):
        if ot:
            a=ot
            if _DIRECT.search(t[:a.start()])and _DIRECT.search(t[a.end():]):risks.append('한쪽을먼저지시')
        elif len(_TERM.findall(t))>1:risks.append('선택여부')
    # Keep the parenthetical restriction with the action it limits.
    # A number found once elsewhere in the text is not a proof for both.
    limits=Counter(_LIMIT.findall(s))
    if any(c>=2 and t.count(x)<c for x,c in limits.items()) and re.search('(?:또는|경우|에도|라도|이나|로인|에따|에대해|[.。]).{5}',t):risks.append('여러대상에같은제한')
    elif re.search('[(（][^()（）]{2,110}(?:이내|이상|이하|미만|초과|인경우|제외|한해|한함|기간중|에만)[^()（）]{0,42}[)）]',s) and len(_IF.findall(t))<len(set(_IF.findall(s))):risks.append('괄호속제한')
    if _LAW.search(s) and _XCASE.search(t)and not re.search(r'정한|기준을|요건을|법에|법률|법정|법령|규정한|법에서|법으로|따른|제\d+조|법의|로인정|에해당하|에해당해',t):
        if not re.search('조세|법정이율|근거법규|관계법령|근거법령|관련규정|관계규정|세법에따라|의거하여|준용하여|명시되지',s):risks.append('자격제한')
    if _STOP.search(s)and not _SURE.search(s)and _SURE.search(t):risks.append('확정과가능')
    if _STILL.search(s) and not re.search(r'부터|차례|순서|별로|먼저|매[월년회주]|기준일|지난날|시작해|이후|순차|역순',t):risks.append('시작과끝')
    if (_OUT.search(t)or _OUT.search(s))and re.search(r'중복|세대당|가구당|모두|당첨|인당|한도|전체|전원',t):
        if (re.search('이상|이라도|중에서|각각|중복|전원|모두|세대당|가구당|두명|그중',s)and
          (set(_PAIR.findall(t))!=set(_PAIR.findall(s))or set(_CLAUSE.findall(s))-set(_CLAUSE.findall(t)))):
            risks.append('행위자수와결과')
    if re.search('비대면|인터넷|방문조사|미참여|미응답|불참자',s) and re.search(r'직접|참여하지않|오지않|받지않|하지않|조사하지않|하지못',t)and not re.search('인터넷|비대면|온라인|누리집|대면조사',t):risks.append('참여방식')
    return list(dict.fromkeys(risks))
def locate(body):
    refs=body['sources']
    out={}
    for row in body['기존안내']:
        if row.get('표유지'):continue
        issues=inspect(' '.join(refs[i]for i in row['ids']),row['t'])
        import outcome_pairs
        if outcome_pairs.association('\n'.join(refs[i]for i in row['ids']),row['t']):issues.append('조건별결과')
        if issues:out[row['n']]=issues
    return out

def describe():
    return """
조건별결과는 두 사유가 일부 결과만 공유하는지 확인하라는 뜻이다. 두 사유를 하나로 묶어 한쪽에만 적용할 결과를 양쪽에 붙이지 않는다. 원문대로 각 사유와 적용할 결과를 독립한 문장으로 쓴다.\n관계확인은 원문과 쓴 문장을 비교할 위치다. 단서가 잘못 잡혔을 수도 있다. 반드시 원문부터 읽고 각 항목 번호마다 점검 결과를 표시한다. 각 항목의 검토대상은 실제 오해가 나올 수 있는 부분이다. 바로 그 내용을 고쳐라.
상태와주체는 기관이 특정 행동을 한 시점을 말하는지 그곳에서 신청한 사람을 말하는지 문장 구조부터 가려라. 해당 시점에만 달린 조건을 신청 장소로 해석할 수 없다. 한쪽을먼저지시는 한 방법을 먼저 명령했다가 바로 다음 문장에서 다른 방법도 된다고 해 혼란을 주는 것이다. 선택 한쪽에 조건을 더했다면 나머지 쪽이 원문에서 독립한 조건임을 밝혀라. 자격제한이면 근거로 든 법에서 인정해야 하는 사람임을 밝히되 원문에 없는 예시나 목록을 추가하지 않는다. 각 호를 법 상식으로 임의로 풀어내지 않는다. 신분이나 자격, 대상 인원, 행동 주체와 시점이 하나라도 다르면 '수정'이다. 원문에서 행위를 하는 기관을 신청 장소로 바꾸지 않는다. A나 B 중 하나만 해도 되면 한 가지만 먼저 필수로 시키지 말고 어느 쪽을 선택할 수 있는지 분명히 한다. 두 경우를 나란히 썼을 때 한쪽 요건을 다른 쪽에 새로 붙이지 않는다. 같은 기한이 두 대상에게 붙으면 둘 모두에 적용됨을 밝힌다. 정당한 사유 없이, 일정 요건을 충족한, 같은 가구에서 한 명이라도 등의 제한을 일반화하지 않는다. 법령 번호를 읽기 쉽게 줄일 때 어떤 자격을 그 기준에 따라 인정받는지 남긴다. 확정된 일과 가능성을 구별한다.
수정이면 changes에 그 항목 n을 target으로 하여 바로잡은 안내 전체를 쓴다. 틀린 조건을 고치느라 원래 문장의 잘못된 표현까지 유지하지 않는다. 맞는 내용, 메뉴, 이름, 숫자와 근거 번호는 모두 유지하고 이전 ids에 빠진 근거 번호만 더한다. 근거가 애매하면 '보류'이며 추측하지 않는다. 원문에 없는 행동을 시키거나 맞는 문장을 꾸미기만 하지 않는다. 각 anchor는 그 원문의 한 줄에 연속해 실제로 적힌 구절을 옮긴다. 이 항목 외에도 처음 읽은 사람이 해야 할 일과 놓치면 불이익을 받을 조건을 보완한다."""
def prepare(task,schema,initial):
    req=initial.get('관계확인')
    if not req:return task,schema
    from service import obj
    statuses=obj({str(n):dict(type='string',enum=['맞음','수정','보류'])for n in req})
    if initial.get('수정전분리된안내'):
        task+='수정전분리된안내는 처음 작성한 대안이다. 근거와 대조해 기존안내가 잘못됐고 이 대안으로 바로잡을 수 있으면 scope는 수정으로 하고 같은 번호를 changes에 쓰지 않는다. 대안도 틀리면 직접 고쳐 changes에 넣는다.\n'
    return task+describe(),obj(dict(scope=statuses,**schema['properties']))

def review_plan(plan,initial,checked,log):
    risks=initial.get('관계확인')
    if not risks:return checked
    decisions=(plan or {}).get('scope') if isinstance(plan,dict)else None
    if not isinstance(decisions,dict)or set(decisions)!={str(i)for i in risks}or not all(
        v in ('맞음','수정','보류')for v in decisions.values()):
        log.append(dict(id=0,state='incomplete_scope'))
        return []
    chosen=[]
    for args in checked:
        i,v,row=args;n=v['target']
        if n in risks and decisions[str(n)]=='보류':
            log.append(dict(id=i,state='ambiguous_relation',target=n));continue
        chosen.append(args)
    return chosen
def separate_limit(s,old,new):
    """A repeated qualifier is material only when it belongs to distinct
    subject/action pairs in both the paper and the proposed rendering."""
    def checks(t,src=False):
        parts=re.split(r'[.。!?](?!\d)|\u2029' if src else r'[.。!?](?!\d)',t)
        return Counter(q for line in set(tight(p) for p in parts if p.strip())for q in set(_LIMIT.findall(line)))
    after=checks(new)
    before=checks(old)
    return any(c>=2 and 0<before[q]<c and after[q]==c for q,c in checks(s,True).items())
def integrity(s,old,new):
    """Only names from the paper may supply a statute's beneficiaries.
    A law's number does not prove a list of benefits the law might cover.
    Retain the explicitly qualified case in each action sentence.
    """
    import outcome_pairs
    if outcome_pairs.association(s,new):return 'outcomes_merged'
    source=tight(s)
    if _LAW.search(source):
        for m in re.finditer(r'(?<![가-힣])(?:[가-힣]{2,14}(?:\s*[,·ㆍ/]\s*|\s+및\s+)){1,8}[가-힣]{2,16}',new):
            nouns=[re.sub('(?:의|로|과|와|을|를|이|가|에|만|은|는|등)$','',p)for p in re.split(r'\s*[,·ㆍ/]\s*|\s+및\s+',m[0])]
            if len([q for q in nouns if len(q)>1 and q not in source])>=2:return 'invented_categories'
    if agency_switch(source,new):return 'event_became_channel'
    return None

def agency_switch(source,t):
    s=re.sub(r'[(（][^()（）]{1,24}[)）]','',tight(source))
    # Distinguish a clerk receiving a submission from the reader
    # applying at their desk. Never insert an extra channel.
    for q in re.finditer(r'([가-힣]{2,10})에서(?:서류를?|신청서를?|신고를?)?(접수|처리|확인|심사|승인|발급|등록|선정)(?:되기|하기)?(?:이?전|이?후)(?:상태|에한|까지|에만|후|부터|일|후에|후로|만|인경우)',s):
        who=q[1]
        for m in re.finditer(r'([가-힣]{2,10})에서(?:직접|방문)?(신청|신고|등록|제출|응모|접수)(?:한|하신|했|하셨|할경우|하더라도|해도|하세요)',tight(t)):
            if not (who.endswith(m[1])or m[1].endswith(who)):continue
            short=min([who,m[1]],key=len)
            if not re.search(re.escape(short)+'에서(?:직접|방문)?'+m[2],s):return True
    return False

def corrected_binding(source,old,new):
    import outcome_pairs
    if separate_limit(source,old,new) or outcome_pairs.restored(source,old,new):return True
    if not agency_switch(source,old)or agency_switch(source,new):return False
    s=re.sub(r'[(（][^()（）]{1,24}[)）]','',tight(source))
    t=tight(new)
    for m in re.finditer(r'([가-힣]{2,10})에서(접수|처리|확인|심사|승인|발급|등록|선정)(?:되기|하기)?(전|후)(?:상태)?(?:에한해|만|에만|에한하여|일때만)',s):
        who,action,direction=m.groups()
        stem=who[-4:]
        if not re.search(re.escape(stem)+r'(?:에서|이|가)'+action+r'(?:되기|하기|한|된)?'+direction+r'.{0,17}(?:만|한해)',t):continue
        if re.search(r'(?:상태|경우)(?:에도|도|까지)',t):continue
        return True
    return False
