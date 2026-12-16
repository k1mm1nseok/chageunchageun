"""Check whether a guide actually states the few operative facts of a
source, as opposed to merely citing them. Questions have addresses, not
pre-filled answers. They are included in the existing last review.
"""
from collections import Counter,defaultdict
import re
from functools import lru_cache
from fact_checks import normalize,dates
from action_reconcile import enough,labels
from term_matching import lexical_text
from notice_relations import flat

def marks(text):
    t=normalize(text)
    # Candidates for finding misses, never a reason for accepting a claim.
    from source_duties import windows
    out={('day',m,d) for _,m,d in dates(t)}
    out.update(('months',*v)for v in windows(t))
    out.update(('clock',int(a),int(b))for a,b in re.findall(r'(?<!\d)(\d{1,2}):(\d{2})(?!\d)',t))
    # A range may omit the month at its second endpoint. Retain the
    # bound only if the day does not run backwards.
    out.update(('day',int(m),int(b))for m,a,b in re.findall(r'(\d{1,2})월\s*(\d{1,2})일\s*[~∼～]\s*(\d{1,2})일',t)if int(a)<=int(b)<=31)
    numbers=re.sub(r'(?<=\d),(?=\d)','',t)
    out.update(('count',a.lstrip('0')or '0',b)for a,b in re.findall(r'(?<![\d.:])(\d+(?:\.\d+)?)\s*(개월|세|원|만원|천원|일|주|점|회|년|명|장|%|시간)(?=[^\d]|$)',numbers))
    # Distinguish participation and outcome caps even if they use the same
    # number and count unit. These are review cues, never additive limits.
    for phrase in re.split(r'[.!?。\n;]|(?:또는|그리고|다만|반면)',numbers):
        for m in re.finditer(r'(\d+)\s*(점|회|명|개|장|팀|작품|건|만원|원|시간)',phrase):
            vicinity=phrase[max(m.start()-20,0):m.end()+23]
            for label,rx in [('award','입상|수상|시상|상을 받'),('enter','신청|접수|내거나|출품|낼 수|응모|참가'),('pay','지급|환급|받아요|감면|보조'),('cost','납부|내야|부담|요금')]:
                if re.search(rx,vicinity):out.add(('action',label,int(m[1]),m[2]))
    out.update(('route',a)for a in labels(text))
    return out

SKIP=re.compile(r'보도시점|별도참조|사진자료|관련문의|수상자명단|기관소개|부서장|참고자료|참고문헌|발행일|배포일|제공받는자|정보보유기간|의원|성명공개|총사업비|일반현황|기관부담|입법근거|취재문의|법률제|입찰공고번호|보도자료|copyright',re.I)
DATE=re.compile(r'(?:접수|신청|지원|납부|입금|제출|예약|통제|이용|모집|등록|참가|시행|적용|마감|신고|운행|출품|공모|참여|배부|관람|운영|결제|교육|방문|대회|면접|시험|접종|응모|입장|대피|시작|접속|이행|선정|결과|열람|영업|대관|의견|구매|환불|환급|휴관|중단|전형|사업|행사)(?:가능|받는|서류|방법|을받는|개시)?(?:기간|일시|시간|기한|마감|시기|종료일|시작일|일정|하는날|요일)|유효기간|(?:일시|언제|기한|일정|기간)[:：]')
OFFER=re.compile(r'예산소진|선착순|도착(?:분|한|기준|해야)|소인(?:분|이|기준)|접수순|사전예약|접수완료순|조기마감|마감후|방문전|기한내|유효기간')
DEADLINE=re.compile(r'(?:제출|접수|신청|공고|발급|입금|반납|도착|예약|납부|신고|의견|반환|마감|현장|방문|등록|사전|시작|이용|수령|출생|의무).{0,63}(?:까지|이전|이후|이내|전날|기한|유효|기준일|마감)|(?:전까지|전날|이내|기한내|유효|전일|부터|까지).{0,55}(?:제출|신청|접수|내야|소인|도착|수령|납부|발급|취소|인정|서류)')
WHO=re.compile(r'신청자격|지원자격|응시자격|응모자격|응시조건|신청요건|자격요건|입주요건|참가자격|지원요건|대상자격|대상연령|신청대상|대상자[:：]|이용대상|선발대상|참가대상|모집대상|지원대상[:：]|지급대상|접종대상|대상제외|신청제한|결격사유|응시제한|지원제한|제외대상|아동에한함')
WHERE=re.compile('서비스신청|원서접수|보내실곳|제출방법|우편접수|메일접수|제출처|제출안내|제출서류|등록방법|제출장소|접수처|접수방법|청구방법|신청방법|신청경로|신청서제출|신청접수|방문신청|신청장소|신고방법|인터넷접수|구비서류|제출이필요|제출필수|접수여부|신청서류|필수서류|제출서류|신청서식')
RISK=re.compile(r'안전|불가|제한|금지|불참|미납|없음|이상|미만|초과|이하|면제|제외|포기|인정|필수|에한함|취소|의무|해야|환불|환급|종료|선착순|등록후|사전|신청전|미제출')
LIMIT=re.compile('이상|이하|미만|초과|한도|미납|전액|지급|자부담|나이|연령|연간|최대|최소|한사람|한명당|인당|가구당|장당')
CONTEXT=re.compile('신청|지원|대상|방문|신고|받을|환불|취소|자격|지급|입장|가입|수상|참가|제출|지원자|등록|신청자|인정|의무|할인|가구|공제|요금|제외|이용|비용|미만|소지')
COST=re.compile('납부금액|지원금액|지급금액|이용료|입장료|사용료|지원한도|지급한도|이자율|지원비율|자부담금|할인율|공제율|금액[:：]|부담비율|수강료|수수료|지원내용|참가비')
SITUATION=re.compile(r'정차하지|정차안|무정차|미운행|운행중단|통제구간|변경구간|긴급대피|응급조치|즉시신고|즉시중단|작성하지|작성금지|쓰지않|적지않|적지마|미기재|공란|비워|기재하지|신청인이아닌|대리신청시|수령시지참|지참필수')
def important(s,unseen):
    v=flat(s)
    if SKIP.search(v):return
    from source_duties import quantitative,brief_month
    if any(p[0]=='months'for p in unseen) and brief_month(s):return 0,'시작하는 달과 끝나는 달을 포함한 활동 기간'
    if any(p[0]=='count'for p in unseen) and quantitative(s):return 0,'자격과 소득의 기준 수치 및 적용 대상' 
    tags={p[0] for p in unseen}
    if tags&{'day','clock','count'} and (DATE.search(v)or DEADLINE.search(v)):
        return 0,'언제 신청하거나 이용하는지와 놓치면 안 되는 기한'
    if 'route'in tags and re.search(r'신청|접수|제출|다운로드|송부|발송|보내|신고|예약|신청서|출품',v):
        return 0,'실제로 신청서를 보내는 곳이나 연락해 확인하는 방법'
    if tags&{'count','action'} and (COST.search(v)or (LIMIT.search(v) and CONTEXT.search(v))):
        return 1,'누구에게 얼마까지인지와 최소 또는 최대 기준'
    if WHO.search(v):return 1,'자격과 제외 대상에 따라 달라지는 결정'
    if SITUATION.search(v):return 0,'이용이나 작성 때 지켜야 할 제한과 대신 할 행동'
    if WHERE.search(v) and re.search('방문|이메일|온라인|우편|신분증|신청서|필수|제출|증명서|면접|접수후|불가|유선|전화|지참|구비|의무|서식',v):return 2,'할 일과 준비물'
    if OFFER.search(v) and CONTEXT.search(v) or RISK.search(v) and re.search('미납|미제출|자격상실|무효|자동취소|참여제한|환불불가|입장불가|지원불가|제외대상',v):return 2,'기한을 지키지 않을 때의 결과와 예외'
def gaps(result,book,keys):
    if not result or not result.get('lines'):return {}
    ignore=set(book.payload.get('lower_confidence',[]))
    special=book.payload.get('table_row_ids',[])
    freq=defaultdict(int)
    for i in special:freq[flat(book.labels[i].split(':')[0])]+=1
    active=defaultdict(list);seen=set()
    for x in result['lines']:
        for s in x['spans']:active[s['id']].append((flat(s['quote']),x['text']))
    visible='\n'.join(x['text'] for x in result['lines'])
    present=marks(visible);todo=[]
    for i,q in book.labels.items():
        if i in ignore or not 6<=len(flat(q))<=680:continue
        k=keys[book.raw[i]['i']-1]
        if not re.search('기간|시간|접수|제출|등록|기준|신청|대상|필수|지원|의무|제외|이용|납부|운행|금지|작성|조건|임대|금액|이상|이하|까지|이내|미만|세|부터|자격|[0-9]|공란|신고|미제출|불가|제한|예외|선착순|변경',flat(q)):continue
        if i in special and freq[flat(q.split(':')[0])]>12:continue
        if flat(q)in seen:continue
        unseen=marks(q)-present
        hit=important(q,unseen)
        if not hit:continue
        rank,purpose=hit
        cited=any(flat(q)in body or body in flat(q) for body,t in active[k])
        if cited and not unseen:continue
        if cited and not {p for p in unseen if p[0]in ['clock','day','route','count']} and not re.search('최대|인당|한도|합계|연간|까지|초과|요금|수상|시상',q):continue
        if not unseen:
            if active[k] and len(book.index[book.raw[i]['i']])==1:continue
            if rank==1 and any(a['role'] in ['대상','조건']for a in result['lines']) and len(flat(q))<14:continue
            if len(flat(q))<12 and not SITUATION.search(flat(q)):continue
            if flat(q).rstrip('다.')in flat(visible):continue
        seen.add(flat(q));todo.append((rank+(1 if not unseen else 0),i,purpose))
    return {str(i):purpose for _,i,purpose in sorted(todo)[:7]}

def add_verified(result,extras,tasks,keys,units,book,core):
    """Reject unsolicited additions, duplicate votes, wrong references,
    long overlaps and repairs lacking the required local anchor."""
    accepted=result['lines'];audit=[]
    if not isinstance(extras,list):extras=[]
    counts=Counter(x['i'] for x in extras if isinstance(x,dict)and type(x.get('i'))==int)
    visible='\n'.join(x['text']for x in accepted)
    for x in extras:
        if not isinstance(x,dict) or type(x.get('i'))!=int:continue
        i=x['i']
        if str(i) not in tasks or counts[i]!=1 or not isinstance(x.get('line'),dict):continue
        audit.append(dict(i=i,status='held'));note=audit[-1]
        if i not in x['line'].get('ids',[]):continue
        line,issues=core.inspect(book.convert(x['line']),keys,units)
        if not line or issues:note['issues']=issues;continue
        t=line['text'];ref=keys[book.raw[i]['i']-1];q=book.labels[i]
        if not any(s['id']==ref and flat(q) in flat(s['quote'])for s in line['spans']):continue
        if not 10<=len(t)<=290 or enough(t,visible):continue
        features=marks(q)-marks(visible)
        anchor={v for v in features if v[0] in ['day','clock','route','months']}
        if anchor and not anchor&marks(t):continue
        if features and not features&marks(t):continue
        if not features:
            if any(s['id']==ref for y in accepted for s in y['spans']):continue
            if not re.search('제외|면제|신청|기한|예약|접수|대상|준비|신분증|자격|지원|제출|불가|작성|쓰지|적지|비워|하세|해야|가져|서명|내세요|받을|미리|취소|입장|납부|할수없|환불|정차|운행|지나|신고|자격|효력|인정|확인|등록',flat(t)):continue
        if re.search('이외에도|이외에는|적혀 있지|안내문에 없|유의해|다른 안내|적절하게|정확하게 처리|아래 표|없으니 확인',t):continue
        idx={k:j+1 for j,k in enumerate(keys)}
        p=next((j for j,v in enumerate(accepted)if v['role']=='문의' or
                    min(idx[s['id']]for s in v['spans'])>book.raw[i]['i'] and j>0),len(accepted))
        accepted.insert(p,dict(line,review='coverage'));note['status']='added';visible+='\n'+t
    result['counts']['accepted']=len(accepted)
    result['coverage_review']=dict(questions=tasks,decisions=audit)

PROMPT="""
누락점검에서 요청한 원문 번호 i만 complete의 i로 쓴다. 한 문장이 원칙과 예외 때문에 함께 보류됐다면 예외를 해당 조건에 꼭 붙인다. 소득이나 기간 등 독립된 필수 조건은 그 조건을 입증하는 번호로 따로 적어도 된다. 표의 같은 준비물이라도 한 업무에 썼다고 다른 업무에서 생략하지 않는다. 같은 대상을 가리키는 이름과 수치 근거, 행 주석은 ids에 함께 쓴다.
한 번 더 확인할 원문 주소가 누락점검에 있다. retained가 지금 독자에게 보이는 전부다. 누락점검은 참고 위치일 뿐이다. 행동이나 자격, 비용, 날짜, 중요한 예외가 실제로 빠진 경우만 complete에 보충한다. 같은 요청의 fix에서 이미 복구한 경우, 관련 없는 다른 시기, 서식 작성 예시, 이미 표현된 내용과 반복, 사소한 사무 처리와 연락처는 추가하지 않는다. 여러 단서가 같은 행동이면 하나로 묶고 대표 i 하나만 선택한다. 문장마다 주체와 해당 사업을 밝히고 원문에 있는 i를 ids에 넣어라. 근거 없는 말은 쓰지 말고 비워 둔다. 조건이 많으면 누가 어떤 경우에 무엇을 해야 하는지 문장으로 풀어 쓴다. 숫자는 원문에서 같은 기간이나 사람에 해당할 때만 사용한다.
"""
