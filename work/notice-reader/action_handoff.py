"""Check for a second action hiding behind an apparently complete step.

The first reading and the longer explanation have independent evidence.
This module compares them by actor/topic and by complete sentence, never
by the union of words on the screen. The final decision is still a
source-checked selection, not a generated action.
"""
from collections import Counter
import re
from added_value import numbers,signals,roots,tight,overlap

# A distinctive term present verbatim in both the print and a body
# sentence can warrant *review* in an otherwise familiar-looking line.
_ANCHOR=re.compile(
 r'상담|동의|기명|자필|서명|날인|날짜기입|도장|확인서|결정문|접수증|자격증|수료증|증명서|계약서|'
 r'분할|일시납|일괄|한번에|나눠|잔금|중도금|대금|자부담|본인부담|입금|대출|카드|계좌|모바일|창구|실적|환수|처리|통행|'
 r'마감|기한|발송|도달|소인|도착|등록|실행|예약|인증|제출|방문|신고|교재|교육|본인|보호자|대리|'
 r'심사|수령|본인확인|우편|우대|가점|배송|교환|취소|이의|반환|삭제|폐기|납부|결제|사용료|연체|'
 r'체납|제한|처분|이내|소득|시작|전까지|전날|환급|연장|한정|해지|서류|제외|추가|실물|원본|반납|'
 r'직접|신청서|대표자|반드시|먼저|전자|주제|크기|형태|규격|형식|분야|신청일|별도|회신|상환|발급|전용|실행|공용|서식|저작|분납|시작|무료|대면|반환|반려|지원자|기한|사전|예금주|'
 r'원작|표절|저작권|창작|이용권|무효|벌금|과태료|공제|완료|점검|해제|출입|우회|철수|착용|정지|대피')
def maybe(t,previous,source):
    """Require a missing concrete link, not merely a different ending."""
    if not previous:return True
    clean=tight(t);s=tight(source)
    if len(clean)<5 or not s:return False
    if any(clean in tight(v)for v in previous):return False
    earlier=' '.join(previous);known=tight(earlier)
    fresh=set(_ANCHOR.findall(clean))|signals(t)
    if any(a in s and a not in known for a in fresh):return True
    if numbers(t)-numbers(earlier):return True
    if len(fresh)<2:return False
    # An action ('직접 제출') may be mentioned for a different object in
    # another paragraph. Two cues found apart do not cover a relationship.
    base={v for v in roots(t)if v in s and len(v)>=3}
    claims={w for w in fresh if w in s}
    if len(claims)>=3 and not any(all(w in tight(old)for w in claims)for old in previous):return True
    if not base or not fresh:return False
    if len(base)>=1 and all(not (any(b in tight(old) for b in base)and all(a in tight(old)for a in fresh if a in s))for old in previous):
        return True
    return False

# Two cues must occur in the same, source-approved paragraph.
# The descriptors are questions, never facts to project into an answer.
def rx(q):return re.compile(q)
_LINKS=[
 ('선행과 후속',rx('먼저|미리|사전|전에|후에?|뒤|기간에|반드시|순서|완료|매회|다음|신청할때'),rx('상담|연락|확인|실행|제출|납부|입금|예약|결제|등록|갱신|통보|발급|수령|잔금|보고|전화|인증|요청|교재|기한|신고|전송|반납|변경|검사|신청|체결|챙겨|준비')),
 ('조건이 붙는 행동',rx('경우|해야|必|만가능|수없|할수없|진행|원칙|확인|불가|제외|못하|한해|안돼|않으면|한번에|일괄|의무|필수|대신'),rx('본인|대리|직접|신분|발급|선정|출생|거주|살아야|입주|입금|명의|서명|수령|제출|지급|잔금|대출|승인|나눠|납부|신청|도착|기한|상환|동의|보호자|생년월일|정지|면제|이용|학력|소득|예약')),
 ('준비와 경로',rx('작성|어디서|확인|마감|안내|선택|기입|내야|내세요|받아|신청|방문|이용|첨부|등록|표시|반납|보내|교육|제출|발급|먼저|필요'),rx('교재|서명|장소|교부|도장|약정|증명|원본|공동|우편|웹사이트|주소|문의처|필수|인증|로그인|방문|자료실|접수처|서류|담당|서식|증빙|사본|전자|결정문|준비물|계약서|신분|동의서|지참|창구|신고서|모바일|첨부파일|시스템|동봉|센터|제출처')),
 ('자격과 금지',rx('응모|참여|참가|지원|대상|자격|해당|명의|주택|거주|제출|이용|작품|수상|작성|작업|미성년|공동|감면|이용자|실격|공모|지원자|시행|운영자'),rx('제외|표절|도용|창작|본인이|직접만든|불가|아니|하지않|수없|필요|동시|금지|해요|까지만|우선|먼저|범위|모두|중복|한해|해야|계속|이상|미만|나이|소득|부양|지역|세대|기준일|감점|완료|자체|후순위|동의')),
 ('일시와 방법',rx('부터|까지|마감|기한|기간|당일|예정|일시|등록일|신청일|시각|연장|예약|통제|예외|제한|요일|후에|이전|이후'),rx('접수|이용|은행|온라인|모바일|방문|시간|운영|인터넷|결제|창구|우편|휴관|도착|사용|인증|우회|발표|등록|신청|결제|제출|도달|열려|이메일|현장|받을|입장|서명|기한|차량')),
 ('비용과 범위',rx('수수료|요금|임금|비용|부담|상환|이자|세금|과세|미납|가격|공제|예산|지원금|원씩|금액|과태료|금리|지급|보증금|입금|환불|대출|예금주|잔금|지급액|단가|사용료'),rx(r'[%원]|한도|면제|한번|각각|등록|기준|동안|최대|최소|선납|겹|중복|지급|월|할인|무상|먼저|일시|입금|제한|일정|감면|보호자|없|납부|확인|제외|미납|달라|줄어|거쳐|본인|나눠')),
 ('이용과 안전',rx('교통|도로|구간|출입|이동|안전|작업|대피|위험|행동|막아|안내|현장|신고|신호|공사|대응|피해|경보|운행|주차|통행|통제|확인|운전|장비'),rx('금지|우회|보호|절대|말아|탈출|피하세요|지나|착용|준비|안돼|점검|조치|제한|사용|통로|멈춰|반드시|마세요|바로|하세요|신고|비상|사전|운행|주의|거리|방향|지정|중단')),
 ('목적과 형식',rx('주제|제목|공모|복지|대상|형식|규격|내용|강의|범위|활동|소재|종목|분야|사업|주요|목적'),rx('참여|기록|담아|제작|만들|선택|만드세요|포함|방식|구성|교재|수강|모집|필요|디자인|실천|가르|배워|가능|이어야|공모|증명|작성|제출')),
]
_AVOID=rx('예를들|예시|조례제|규칙제|법제[0-9]|문의사항|홈페이지바로가기|문서에있|나와있|의미해요|뜻이에요|법적책임|부서에서|채점|심사위원|내부보고|접수대장|소관부서|다운로드바로가기|영수증예')
_STRONG=rx('하지않으면|기한|반드시|먼저|원본|발급|내야|해야|마세요|제외|거주|자격|직접|함께|방문|이내|필수|이후|전까지|위험|창작|동의|한해서|주의|서명|상담|지원받|기준일|기간에만|명의|확인한뒤|입금하기전|사전|조건|한꺼번에|한번에|주제|준비물|교재')

def nuance(brief,limit=12):
    prior=brief['핵심']+brief['상황']
    if not prior:return {}
    facts=brief['원문']
    rows=[]
    for c in brief['본문후보']:
        other=[e['t']for e in prior if e.get('주제')==c.get('주제')]
        x=c['t'];t=tight(x)
        if _AVOID.search(t) or len(t)<8:continue
        if re.search('표시해요|표시돼요|적혀있어요|보고해|심사점수|배점은|문의는',t)and not re.search('본인|동의|연락|전까지|전날|신청자|신고자|신청인',t):continue
        src=' '.join(str(facts.get(i,facts.get(str(i),'')))for i in c['ids'])
        s=tight(src)
        if not s or not maybe(x,other,src):continue
        # The same distinctive next step in the same sentence carries
        # more evidence than all words found somewhere in the reading.
        words=set(_ANCHOR.findall(t))|signals(x)
        printed=[v for v in words if v in s]
        if not printed:continue
        fresh=[v for v in printed if all(v not in tight(z)for z in other)]
        if not fresh and any(overlap(x,[old])>=.67 and not numbers(x)-numbers(old)for old in other):continue
        for j,(act,l,r) in enumerate(_LINKS):
            if not l.search(t) or not r.search(t):continue
            if l.search(t).span()==r.search(t).span() and not r.search(t,l.search(t).end()):continue
            score=(3 if _STRONG.search(t)else 0)+min(3,len(fresh))+(2 if j<2 else 0)+min(2,len(printed)//2)
            if not other:score+=2
            if len(t)>170:score-=2
            if len(printed)==1 and not (_STRONG.search(t) or numbers(x)):score-=1
            if fresh and re.search("모바일|온라인|원본|주제|디자인|교재|창구|초과|점검|본인|순위|필요|규격",t):score+=2
            if score>1:rows.append((-score,j,c['p'],tuple(sorted(fresh)),act))
            break
    buckets=Counter();result={}
    for high in (True,False):
        for _,j,p,terms,a in sorted(rows):
            if high and buckets[j]>=2:continue
            if p in result or buckets[j]>=5:continue
            result[p]=a;buckets[j]+=1
            if len(result)>=limit:return result
    return result

ASK="""
독자가 지금 해야 할 일과 그 다음 할 일을 순서대로 따라가라. 빠질수있는연결은 기계적으로 찾은 본문후보 번호다. 이번결정에서 p별로 독립 판단한다. 신청했어도 직접 더 해야 하는 일, 지켜야 할 시각, 선택한 방법에서만 달라지는 요건, 본인 이름, 동의, 지급 전 확인이나 불이익처럼 선택과 행동에 꼭 필요한 정보가 핵심에 없으면 role, why, delta를 써라. 여러 문구가 핵심에 흩어져 있어도 관계까지 나와야 이미있음이다.
앞과 같은 안내는 이미있음, 필요한 사람이나 절차를 알 수 없는 문장과 출처가 맞지 않는 설명은 불명확, 독자의 준비와 행동을 바꾸지 않는 배경과 진행 상황, 내부 처리, 예시나 설명은 상세유지다. 같은 정보는 가장 분명한 하나에만 결정하고 나머지는 이미있음이다. 위에서 한번 판단한 p는 add에 다시 쓰지 않는다. add에는 나머지 후보에서 빠진 필수 행동만 넣는다.
"""
SIDE="""
놓치기쉬운상황은 이미 화면 아래에 있는 상황별 안내의 번호다. s별로 앞에 둘지 정한다. 실제 사용자 중 일부에게만 해당해도 그 행동이나 주의, 동의, 금지, 기간, 비용을 빼면 잘못할 수 있는 경우 앞으로, 부연설명이나 핵심에 이미 있는 정보는 그대로. 같은 문장을 add로 또 넣지 않는다. 나머지 상황은 앞 지시에 따라 ahead로 판단한다.
"""
def side(brief):
    active=[]
    for row in brief.get('상황',[]):
        t=tight(row['t'])
        if re.search(r'아니|없|금지|예외|주의|신청할때|신청하려면|신청한|신청자|할수|납부|인정|제한|환수|후에|처리|의무|반납|서류|미리|반드시|내야|해야|비용|면제|이후|기한|우회|전까지|시간|우선|한해|후순위|동의|지급|요금|사용료|이상|이하|연장|못할|선택|유료|무료|추가|환불|예약|허가',t):
            active.append(row['n'])
    return active[:14]

def plan(brief,schema):
    from service import obj
    selected=nuance(brief)
    conditional=side(brief)
    if not selected and not conditional:return brief,schema,''
    voters=schema['properties']['add']['items']['properties']
    move=obj({k:v for k,v in voters.items()if k!='p'})
    policy={'anyOf':[{'type':'string','enum':['이미있음','불명확','상세유지']},move]}
    choices={'p'+str(p):policy for p in selected}
    choices.update({'s'+str(n):{'type':'string','enum':['앞으로','그대로']}for n in conditional})
    desc=dict(brief)
    if selected:desc['빠질수있는연결']=selected
    if conditional:desc['놓치기쉬운상황']=conditional
    return desc,obj(dict(이번결정=obj(choices),**schema['properties'])),ASK+(SIDE if conditional else '')

def decisions(brief,report):
    """Invalid selections cannot transfer to another candidate on replay."""
    if not isinstance(report,dict)or '이번결정'not in report:return report
    if set(report)!={'이번결정','add','ahead'} or not isinstance(report.get('add'),list):return None
    allowed=nuance(brief)
    choices=report['이번결정']
    side_items=side(brief)
    if not isinstance(choices,dict) or set(choices)!=({'p'+str(p)for p in allowed}|{'s'+str(n)for n in side_items}):return None
    if not isinstance(report['ahead'],list)or not all(type(z)==int for z in report['ahead']):return None
    ahead=[n for n in report['ahead'] if n not in side_items]
    for n in side_items:
        verdict=choices['s'+str(n)]
        if verdict not in ('앞으로','그대로'):return None
        if verdict=='앞으로':ahead.append(n)
    extra=[]
    for p in allowed:
        row=choices['p'+str(p)]
        if isinstance(row,str)and row in ('이미있음','불명확','상세유지'):continue
        if not isinstance(row,dict)or set(row)!={'role','why','delta'}:return None
        extra.append(dict(p=p,**row))
    return dict(add=extra+[a for a in report['add']if isinstance(a,dict) and a.get('p') not in allowed],ahead=ahead)
