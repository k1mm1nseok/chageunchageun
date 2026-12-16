"""A reader's independent path through the print.
Closed questions about the reader's decisions prevent the second pass
from spending the entire answer budget retelling the introduction.
Routing is a *prompt*, not a content filter or a source of facts.
Any text, including evidence outside the example positions, is usable.
None of these drafts can bypass source reconciliation.
"""
import re
from itertools import zip_longest

# Gate, concrete clue, what the audience must be able to decide. Use
# only observable patterns, no filename, agency, fixed date or threshold.
_GROUPS=[
 ('대상과범위',r'자격|대상|거주|연령|주소지|한정|해당자|입주|경력|학력|인원|우선|요건|신분|세대|가구|자녀|부양|근로|지원규모|지원내용|제공내용',
  r'기준일|미만|이하|이상|이전|이후|초과|제외|불가|외국인|비율|명중|한정|순위|인당|여부|한하여|주민등록|지원대상|해야|동시|[0-9]+[명세호회인]|%|거주자',
  '누가 어떤 혜택이나 의무에 해당하나요? 공통 조건, 기준일, 자격별 예외와 숫자, 적용 단위를 구별한다.'),
 ('준비와작성',r'첨부|발급|서류|원본|사본|구비|작성|서명|날인|기재|양식|신분증|지참|준비물|작품|구비|응모',
  r'간주|다운|교부|공개|열람|통째|포함|부수|상세|이내|직인|서명|날인|[0-9][부개통매장]|원본|면제|생략|미제출|필수|지참|마스킹|가림|서식|대리|첨부|작성|자필|규격|유효|항목|□|란에',
  '어디서 무엇을 받아 어느 칸에 쓰고 무엇을 가져가나요? 공통 서류와 사람별 면제, 유효기간, 표시 방법을 연결한다.'),
 ('방법과마감',r'신청|접수|응모|제출|입력|예약|전송|우편|신고|발송|제시|청약|등록|납부|참여|결제|수령|인증|발급',
  r'까지|부터|사전|로그인|선착순|기간|단계|방문|인터넷|온라인|비대면|마감|시스템|직접|대리|본인|계좌|현장|등기|도착|서버|소인|전자|누리집|홈페이지|우편|주소|기관|접수처|제출처|모바일|메일|팩스|기한|오전|오후|[0-9]시|@|https?://|→',
  '무엇을 언제 어디로 어떤 순서로 보내나요? 가능한 경로와 제한, 마감 시각, 발송일과 도착일, 본인 확인, 별도로 낼 원본을 확인한다.'),
 ('비용과환불',r'수수료|요금|비용|결제|급여|환급|환불|지원금|보증금|분납|사용료|입금|대출|이자|수당|과태료|세율|납세|부담|납입|납부|임대료|소득|재산|장학|보조금|부과|금액',
  r'원[이을씩은,당/월.]|[0-9](?:원|천원|만원|억원)|제외|각각|%|최대|매월|한도|상한|매년|구간|기준|회차|수단|연간|개월|가구|기준일|연체|부담|분할|지급일|취소|유료|무료|감면|횟수|일시|면제|납기|차감|빼고|공제',
  '누가 어떤 항목의 돈을 얼마씩 언제 내거나 받나요? 회차, 산정 단위, 감면과 돌려받는 조건을 구별한다.'),
 ('당일과일정',r'예약|운영|행사|이용|운행|활동|교육|시간표|정리|체험|이동|탑승|관람|입장|개방|휴관|진행|도착|종료|집결|준비|휴식|발표|검사|시험|면접|식사|대기|오전|오후|[0-9]{1,2}:[0-9]{2}',
  r'요일|시간|[0-9][시월분일회]|[0-9]{1,2}:[0-9]{2}|기간|휴관|개방|시작|전까지|도착|까지|하루|일정|단위|당일',
  '언제 어디서 무엇을 하나요? 일정표가 주제면 준비부터 마지막까지 시각, 활동, 준비물과 변동 조건을 짝짓고 소요 시간과 시각의 충돌을 밝힌다.'),
 ('제한과안전',r'유의|주의|제한|피해|경보|위험|통제|안전|금지|미납|제외|불이익|취소|중단|할수없|불가|신고|불인정|반려|위반|우회|무효|보호|부정|대피|위기|통행|감점|자제',
  r'의무|이용|출입|행동|하시|하면|착용|도로|안전|사고|조치|제출|제외|무효|기간|불가|제한|초과|중복|반드시|필수|제재|허위|할것|신청|대상|선정|권고|해제|취소|시에는|위반|무단|금지|반환',
  '어떤 장소나 상황에서 무엇을 피하고 대신 어떻게 하나요? 금지와 권고, 꼭 해야 할 일과 불이익, 위험을 피할 경로를 함께 읽는다.'),
 ('그다음행동',r'완료|통지|발표|접수후|선정|합격|납부후|수령|확인서|결제후|이의|변경|신고|보완|영수증|발급|반환|수료|납부|결정|취소|계약|문의|해지|처리|연장|정산|재신청|갱신|신청후|결과',
  r'이내|내에|직접|추가|별도|부터|받은날|기한|기간|해야|경우|한하여|필요|재신청|변경|본인|다시|하지않|확인|불가|까지|서류|절차|신청|납부|필수|경과|하지못|이후|반드시|인정|처리전|불복',
  '신청이나 이용만 하면 끝인가요? 이후 직접 확인, 수령, 납부, 신고, 이의 제기, 재신청처럼 남은 일과 조건 및 효력을 빠뜨리지 않는다.')]
_GROUPS=[(k,re.compile(g),re.compile(h),ask)for k,g,h,ask in _GROUPS]
_STAFF=re.compile('보도[시일자]|보도참고|담당부서|담당공무원|담당자연락처|담당직원|홍보담당|작성예시|양식예시|가상사례|예시로|배포일|처리기관|관련법령|목차|시행규칙제|접수번호란')
_CUE=re.compile('별도|유효|직인|당일|본인|사전|예외|조건|기준일|영수증|여부|마감|직접|신청방법|신청기간|접수기간|신청자격|신청대상|미이행|접수처|등록기간|지참|대리|이후|까지|도착|소인|첨부|우편|이내|후에는|해당자|먼저|금지|방문|내야|해야|위험|초과|공제|창구|경우')
# A repeated list of documents containing the word "apply" should not
# outrank the actual method, duration, address and receipt rule. Seek
# distinct decisions for the same reader before choosing a second example.
_AXES={
 '대상과범위':('신청대상|지원대상|응시자격|지원자격|신청자격|요건을|참여대상|이용대상','거주|소득|나이|연령|세대|주소지|이하|이상|미만|대리|신분|중복','수혜|지원규모|지원내용|운영횟수|선정인원|모집인원|모집규모|공급|대상인원','우대|우선|한정|동시에|제외|[0-9]순위'),
 '준비와작성':('제출서류|준비물|구비서류|신청서류|첨부서류|공통서류|필수서류|제출목록','발급일|직인|가림|마스킹|상세|유효기간|[0-9]+개월|부수|서명|지참','제외|제출하지|면제|생략|경우|대리|해당자','기재|작성방법|발급방법|교부|서식|다운로드|발급처|기입|열람|규격'),
 '방법과마감':('신청방법|접수방법|납부방법|참여방법|제출방법|예약방법|신고방법|응모방법|발급방법|등록방법|수령방법|신청절차|진행절차|→','소인|도착분|마감|접수기간|등록기간|제출기간|신청기간|도착해야|선착순|접수기한|제출기한','https?://|@|우편제출처|신청장소|제출처|접수처|접수장소|신청기관|제출장소|입금계좌|발송처|예약사이트','안되|어려|불가|다만|단,|또는|아니|별도|한함|방문시|가족|대리|오프라인|온라인'),
 '비용과환불':('수수료|수당|부담액|납입금|금액|일시금','[0-9]+[억천만]?원|%|지급액|한도|지원액|단가|산정','면제|제외|감면|환불|반환|공제|제한','분납|분할|회차|기간|단계|선납|후불|대출|연체|지급일'),
 '당일과일정':('시작|집결|준비|입장|개강|개장|도착|오전|소개','활동|회차|운영시간|교육내용|진행순서|[0-9]분|교시|모둠|실습|출발','오후|종료|정리|마감|퇴실|마무리|마지막|폐장|해산','예외|휴일|휴무|변경|이전|이후|현장|지참|조정|사정|협의|다만'),
 '제한과안전':('금지|안전|위험|불가|행동|주의|제한','대피|해제|우회|준수|대신|자제|권고|반드시|이용시','선정제외|취소|불이익|실격|무효|위반','예외|경우에|일부|구간|통제|기간|까지|대상'),
 '그다음행동':('결과|발표|확인방법|통보|완료|선정후|합격자|지급일','이의|불복|취소|환불|재신청|갱신|변경시|연장','수령|신고의무|등록후|납부후|추가제출|기간내|별도|정산|다시|직접|영수증','제한|불가|기한|제외|미납|하지않|초과|미이행|이후')}
_AXES={k:tuple(map(re.compile,q))for k,q in _AXES.items()}
def pick(name,choices):
    taken=[];left=list(choices)
    for j in range(4):
        exact=[x for x in left if j in x[2]]
        if not exact:continue
        # Prefer the shortest, most specific statement among tied anchors.
        row=min(exact,key=lambda x:(-x[0],x[3],x[1]))
        left.remove(row);taken.append(row[1])
    if len(taken)<2 and left:
        taken.extend(k for _,k,_,_ in sorted(left,key=lambda x:(-x[0],x[1]))[:2-len(taken)])
    return sorted(taken)

def routes(labels):
    rows=[(k,re.sub(r'\s+','',s))for k,s in labels.items() if isinstance(s,str)and type(k)==int]
    rows=[r for r in rows if 5<=len(r[1])<=800 and not _STAFF.search(r[1])]
    picked={};seen=set()
    for name,gate,condition,ask in _GROUPS:
        choices=[]
        for k,s in rows:
            g=set(gate.findall(s));cs=set(condition.findall(s))
            if not (g and cs):continue
            if g==cs and len(g)==1 and len(_CUE.findall(s))<2:continue
            cues=frozenset(j for j,r in enumerate(_AXES[name])if r.search(s))
            n=len(set(_CUE.findall(s)))
            if name=='그다음행동' and not (cues&{0,1,2}):continue
            if name=='비용과환불' and re.search('급여명세서|납부확인서|납부증명서',s) and not (cues&{1,2}):continue
            if name=='당일과일정' and not (cues or re.search('시각|[0-9]시|[0-9]:[0-9]|이용기간',s)):continue
            rating=2*min(2,len(g))+min(3,len(cs))+min(2,n)-int(k in seen)-2*(len(s)>330)
            if name=='방법과마감' and re.search(r'신청방법|접수방법|제출방법|발송방법|도착분|소인|마감시각|제출처|경로|어려|기한내|전용계좌|신청기간|기간내에|접수처|접수장소',s):rating+=4
            if re.search('서류목록|서류명|제출서류|발급처',s) and name not in ('준비와작성','제한과안전'):rating-=4
            choices.append((rating,k,cues,len(s)))
        if not choices:continue
        where=pick(name,choices)
        picked[name]=dict(결정=ask,원문위치=where)
        seen.update(where)
    return picked

DIRECT="""
행동순서의 각 질문은 이용자가 전체 원문을 읽지 않아도 판단할 수 있어야 할 일이다. 원문위치는 출발점일 뿐이다. 자료 전체에서 함께 읽어야 하는 예외와 다른 경로도 찾는다. 말 그대로 자료 안에 있는 결정만 각 배열에 설명한다. 질문이나 번호를 사용자에게 보여 주지 않는다. 해당되지 않거나 독자가 아닌 운영자만 할 일이면 빈 배열이다. 같은 내용은 필요한 곳 한 번만 쓴다. 각 갈래에 흩어진 전제, 시간과 방법이 만나야 한 행동이 되면 한 줄의 짧은 문장 몇 개로 묶어 해당하는 ids 전부를 포함한다. 일정 전체가 하나의 시간표인 경우 시각별로 온전한 역할을 남긴다. 나머지는 처음 보는 사람이 놓치기 쉬운 필수 행동, 기한, 자격, 금액, 예외에 집중한다. 독립된 사업이나 조건과 예외는 서로 섞지 마라. 남은판단은 앞의 갈래에 넣지 못한 필수 결정이다. 각 배열은 꼭 필요한 만큼만 작성한다. 같은 문장이나 정보를 여러 번 쓰지 않는다.
"""
def payload(book,line):
    from service import obj,array
    tasks=routes(book.labels)
    if not tasks or '행동순서'in book.payload:return
    request=dict(book.payload,행동순서=tasks)
    keys=list(tasks)+['남은판단']
    schema=obj({k:array({'$ref':'#/$defs/line'})for k in keys})
    schema['$defs']=dict(line=line)
    return request,schema,keys
def collect(answer,keys):
    """Interleave the questions. No preferencing the opening section
    of a long document at the expense of one late and decisive exception."""
    if not isinstance(answer,dict):return []
    xs=[v for k in keys if isinstance(v:=answer.get(k),list)]
    return [x for row in zip_longest(*xs) for x in row if isinstance(x,dict)]
