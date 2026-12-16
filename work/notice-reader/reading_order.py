"""Presentation only. No rewriting, factual approval or suppression here.

Index the editor's output by proposal id, not by the position after fixes.
Only display the final verified version. The order cannot introduce text,
open a new proof or promote a rejected explanation.
"""
from collections import Counter
import re

# Navigation titles are neutral. Each specific topic has to be present in
# the verified text. No model-generated headings carrying a new condition.
TOPICS={
    '신청할 때':'신청|접수|등록|응모|참여',
    '서류를 준비할 때':'서류|사본|원본|증명|서명|동의서|제출|서식',
    '신청한 뒤':'당첨|선정|발표|추첨|결과|면접|합격|심사|심의|등록|발급|접수후|신청후|통보|통지|대기',
    '이용할 때':'이용|수업|방문|이동|착용|사용|운동|운영|입장|교육|금지|타면|주차',
    '장소와 이동 방법':'찾아|방문|교통|운행|위치|주차|정류|차량|주소|가는길|가는곳|경로',
    '내는 돈':'수수료|이용료|사용료|금액|요금|비용|부담|납부|납입|낼돈|내는돈|내야',
    '비용을 줄이려면':'할인|감면|면제|요금을깎|요금을줄|무료|덜내|깎아|비용을줄|우대',
    '취소하거나 바꿀 때':'취소|바꾸|변경|돌려|환급|환불|반환|반려|철회|수정|연기|중단|연장|포기|정정',
    '받을 수 있는 지원':'지원|지급|도움|대출|보상|금액|제공|혜택',
    '대상에 따라 다른 점':'경우|대상|자격|요건|유형|해당|가구|이상|미만|따라|제외|사람',
    '계산할 때':'계산|비율|공제|세액|기준|산정|합산|더하|금리|소득|빼',
    '작성할 때':'입력|기입|기재|작성|적어|쓰세|쓰면|써야|써주|칸|서명',
    '안전을 위해':'안전|대피|금지|위험|위급|주의|경보|사고|경고|보호|신고',
    '연락할 곳':'문의|전화|연락|상담|콜센터|고객센터',
    '예시':'예를들|예시|가령|예로',
    '근무 조건':'근무|급여|채용|월급|근로|임금',
    '심사와 결과':'심사|확정|선정|시험|발표|면접|서류전형|점수',
    '기간과 기한':'일정|마감|기간|시작|접수일|신청일|날짜|기한',
    '더 알아둘 내용':'.'
}
PROMPT="""
마지막에 읽을 순서를 정한다. 이 순서가 앞의 문장 판단을 바꾸면 안 된다. 문장의 실제 번호 n을 쓴다. 채택한 targets, checks 번호를 통틀어 한 번씩 쓴다. 처음부터 끝까지 모두 같은 무게로 나열하면 읽기 어렵다.
채용은 어떤 일을 몇 명이 어디서 어떤 기간과 조건으로 하는지, 돈을 빌리는 안내는 이자와 상환 기간, 신청은 편의 지원 신청과 접수 중단, 유형별 다른 조건과 실제 시점이 행동을 바꿀 수 있다. 일을 구하는 사람에게 이용할 때처럼 어울리지 않는 분류를 붙이지 말 것.
first에는 이 문서에서 지금 결정해야 하는 일, 그 사람의 조건과 예외, 날짜와 마감 시각, 실제 장소와 경로, 돈과 준비할 것, 해야 할 일을 빠짐없이 번호로만 넣는다. 보통 4~9가지지만 꼭 필요하면 더 쓴다. 직접 행동하려고 찾는 내용부터 쓴다. 날짜와 장소를 본문에 미루거나 예외만 뒤로 보내면 안 된다. 공통 요건은 처음에, 별개 사업은 같은 사업끼리, 그 안에서는 실제 행동할 순서로 놓는다. 여러 갈래 중 하나만 선택해야 하면 갈래마다 중요한 조건을 모두 남긴다. 위험을 피하려는 행동이나 반드시 해야 하는 일은 전부 먼저 보여준다.
situations에는 주된 일에 곁들인 선택 사항, 다른 시설이나 별도 상황에만 해당하는 세부 정보, 이후 단계의 참고, 계산 사례를 주제별로 묶어 가까운 것끼리 넣는다. 그 자체가 문서의 주제이면 first다. 같은 주제는 한 덩어리로 묶는다. 세부 내용이 없으면 빈 목록이다. 본문의 화살표나 숫자, 기관명은 출력하지 말고 번호만 사용한다. 빠지면 신분이나 금액, 기한, 해야 할 일이 달라지는 예외는 관련 절차와 함께 둔다. 근거 없는 문장, 내부 결재 과정, 평가와 무관한 수상 소감, 이미 온전히 반영된 반복을 살리기 위해 이 목록을 쓰지 않는다.
"""

def add_order(schema):
    from service import obj,array
    numbers=array({'type':'integer'})
    props=dict(schema['properties'])
    props['reading_order']=obj(dict(
        first=numbers,
        situations=array(obj(dict(topic={'type':'string','enum':list(TOPICS)},items=numbers)))
    ))
    return dict(schema,**obj(props))

def read(order):
    if not isinstance(order,dict) or not isinstance(order.get('first'),list)or not isinstance(order.get('situations'),list):return {}
    if len(order['situations'])>65:return {}
    rows=[(n,'') for n in order['first']]
    for section in order['situations']:
        if not isinstance(section,dict) or not isinstance(section.get('items'),list):return {}
        tag=section.get('topic')
        if not isinstance(tag,str)or tag not in TOPICS:continue
        rows.extend((n,tag) for n in section['items'])
    counts=Counter(n for n,k in rows if type(n)==int and n>0)
    return {n:(i,k) for i,(n,k) in enumerate(rows) if type(n)==int and counts[n]==1}

def flat(t):return re.sub(r'\s+','',t)
def _ids(item):return {z['id']for z in item.get('spans',[])if z.get('id')}
def _adjunct(t):
    return re.search(r'(?:다만|예외|경우에만|제외|없으면|아니면|무효|취소돼|늦으면|탈락|기한을|넘기면|한함|필수|미제출|중복|한해|해당되지|하지않으면|해야만|먼저확인|확인해보|모순|서로달라|다르니)',t)

def link_order(guide,valid,presentation_slots=None):
    """Always return a permutation. Missing, corrected or ambiguous routes
    are kept up front; short guides remain one continuous block."""
    if not valid:return []
    order=read(guide.get('reading_order'))
    if not order:return valid
    presentation_slots=presentation_slots or {}
    sources={}
    for r in guide.get('lines',[]):
        n=r.get('proposal')
        if type(n)!=int:continue
        key=(r['text'],frozenset(_ids(r)))
        if key in sources and sources[key]!=n:sources[key]=None
        else:sources[key]=n
    def idx(line):
        if id(line) in presentation_slots:return presentation_slots[id(line)]
        return sources.get((line.get('text'),frozenset(_ids(line))))
    def route(line):
        n=idx(line)
        return order.get(n,(len(order)+1000,'')) if type(n)==int else (len(order)+1000,'')
    # The independent reviewer has specifically required this step. An
    # ordering signal may move it up, never silently back to an annex.
    essential={n for q in guide.get('reader_steps',[])if q.get('reader')=='essential'
               for n in q.get('matches',[])if type(n)==int}
    indexed=[(i,route(t),t) for i,t in enumerate(valid)]
    confirmed=[t for j,(p,k),t in indexed if not k and p<=len(order)+100]
    if len(confirmed)<min(3,len(valid)) or len(confirmed)<len(valid)*.075:return valid
    refs=set().union(*(_ids(t)for t in confirmed))
    roles={r['role']for r in confirmed}
    top=[];groups={}
    for i,(p,topic),item in sorted(indexed,key=lambda v:v[1][0]):
        t=flat(item['text'])
        if topic:
            # Subject, trigger and timing must still be together. A
            # dangling exception can cause harm even if available below.
            core_role=item['role'] in ('대상','신청 기간','제출 기한','내는 곳','내는 돈','예약 방법','제출 방법','신청 방법','준비물','할 일','신청 후')
            critical=re.search('근무지|주[0-9]+일|근로시간|월급|급여액|급여는|시급|일급|연봉|[0-9]+명(?:을|이내|까지)?(?:뽑|선발|채용|모집)|고용기간|계약기간|채용기간|편의제공|편의가필요|장애.{0,10}(?:적어|알려|요청|신청)|대출기간|상환기간|년(?:동안|간)(?:나눠)?갚|거치(?:기간|해요|하)|(?:운영|사용|이용|신청|접수|서비스).{0,12}(?:중단|정지|멈추|불가능|불가|할수없)',t)
            # A self-contained window for the actual service or occupancy
            # remains visible, even when the enrolment date is already given.
            if (item['role'] in ('기간','이용 시간','언제','일정','교육 기간')
                and re.search(r'(?:운영|수강|수업|이용|참여|입주|입소|거주|입사|거주가능|근무|교육|활동|접수|모집|지원|수행|시행|계약)기간(?:은|이|:|에는|으로|동안|\d)',t)
                and re.search(r'\d+(?:월|일|시|년).{1,28}부터.{1,34}(?:일|시|월|분|\d)까지',t)
                and not re.search('예시|예를들어|지난|지난해|종료된|작년|수료증|변경전|기존의',t)):
                critical=True
            if (critical or idx(item) in essential or (core_role and item['role'] not in roles and topic!='예시')
                or guide.get('purpose')=='안전' or item.get('source_note')
                or re.search('(?:같지않|서로달라|다르니|다르게적혀|모순)',t)
                or re.match('다만|이때|그밖|그외|단,|이경우|대신|그중|이날|나머지|이기간|그러나|예외로',t)
                or (refs&_ids(item) and (_adjunct(t) or item['role']=='예외'))):
                topic=''
        if not topic:top.append(item)
        else:groups.setdefault(topic,[]).append(item)
    if len(top)<3:return valid
    if guide.get('purpose')!='안전':
        from shared_reading import anchored_order
        top=anchored_order(top,{id(row) for _,(p,q),row in indexed if p>len(order)+100})
    if len(valid)<7 or not groups:return top+sum(groups.values(),[])
    result=top.copy()
    for topic,items in groups.items():
        if not any(re.search(TOPICS[topic],flat(t['text'])) for t in items):
            topic='더 알아둘 내용'
        for item in items:
            result.append(dict(item,when_needed=topic))
    assert len(valid)==len(result)
    return result
