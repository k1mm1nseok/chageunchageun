"""Distinguish the intended reader from newsroom and event staff.

These are negative controls for *promotion*. They do not remove a safety
instruction or a cost. The full source PDF is unaffected in all cases.
"""
import re
def squish(s):return re.sub(r'\s+','',s or '')
_TIMES=re.compile(r'(?:이보도(?:참고)?자료는|보도(?:참고)?자료|보도(?:일시|시간|시점|가능|일자)|배포(?:일시|일자|시간)?|조간용?|석간용?|온라인|인터넷|지면|브리핑후|보도할수있습니다|가능합니다|오전|오후|부터|이후|(?:\d{1,4}[년월일시분])|[(][월화수목금토일](?:요일)?[)]|[.·:○□,\-/~0-9])+')
_STAMP=re.compile('보도시점|보도일시|보도시간|보도할수있습니다|보도가능')
_LABEL=re.compile('보도(?:참고)?자료')
def metadata(pages,excluded,guarded):
    # A masthead alone, mixed cells, an unclear reading, or a genuine
    # reporting task (e.g. a call for press credentials) is not an embargo.
    first=pages.get(1,[])
    if len(first)<3:return
    head=first[:4]
    texts=[squish(p.get('text'))for k,p in head]
    if not any(_LABEL.search(t)for t in texts):return
    if not any(_STAMP.search(t)and _TIMES.fullmatch(t)and re.search(r'\d{1,2}[:시]',t)for t in texts):return
    if not any(len(squish(p.get('text')))>25 and re.search('신청|기준|기간|등록|납부|지원|시행|참가|진행|개최|참여|운영|변경|교통|이용|주의',p['text'])for k,p in first[1:]):return
    for (k,p),s in zip(head,texts):
        if k in guarded or p.get('ocr')or p.get('layout_cells')or p.get('incomplete_extraction'):continue
        if any(not('표' in w and '칸' in w)for w in p.get('extraction_warnings',[])):continue
        if _LABEL.fullmatch(s) or _STAMP.search(s)and _TIMES.fullmatch(s)and re.search(r'\d{1,2}[:시]',s):
            excluded[k]='press_release_time'
def headline(guide,key,s,role,visible):
    if role!='기간':return False
    printed=guide.get('title')or{}
    if not isinstance(printed,dict):return False
    if not any(v.get('id')==key for v in printed.get('spans',[])):return False
    h=squish(s)
    if h!=squish(printed.get('text'))or len(h)>56:return False
    # A general headline such as a change through the end of the
    # month is already visible. A specific day or hour remains primary.
    term=re.search(r'(\d{1,2})월(?:말|말일)(?:까지|로)?(?:변경|연장|늦춤)$',h)
    if not term or re.search(r'일부터|\d(?:년|일|시)|(?:까지|이후)만|제외|해당|특례|경우',h):return False
    if not re.search('신청|접수|등록|제출|납부|마감|기한',h):return False
    return any(re.search('마감|기한|연장|늦춰|바뀌',squish(t)) and re.search(r'(?<![0-9])0?'+str(int(term[1]))+r'월\d{1,2}일',squish(t))for t in visible.splitlines())
def event_staff(purpose,headline,shown,cue):
    if purpose not in ('안내','신청','행사','이용'):return False
    text=squish(cue);topic=squish(headline+shown[:780])
    if not re.search('축제|행사|공연|페스티벌|공연장|입장권|참가권|관람|걷기대회|체육대회|기념식|박람회',topic):return False
    if re.search(r'배치계획|행사운영계획|관리계획|안전수칙|모집공고|안전지침|관리지침|과업지시|제안요청|신청서|공모|용역|주최자|주관사가|안전관리|관리자가|준수사항',topic):return False
    if re.search(r'해야|하여야|하세요|하십시오|지켜|의무|요청|행동|필수|필요|미배치|미준수|신고|연락|문의|조건|대피|신청|이용|도움|금지|취소|기준|소지|착용|통제|우회|입장|줄을|지시|따라|대상|통행|제한|요금|대원에게|요원에게|감시자|요원안내|반드시|행사장내|전까지|위치|부스|([0-9]{1,2})시',text):return False
    return bool(re.search(r'(?:응급차량|구급차|구급요원|안전요원|진행요원|경호인력|현장요원|의료진).{0,30}배치(?!기준|계획|할것|할수)',text))
EDITORIAL="""
맨 먼저 이 문서에서 직접 행동하는 사람이 누구인지 확인한다. 독자의 절차와 운영진의 내부 준비를 구분한다. 언론의 보도 가능 시각이나 배포 일시는 행사일이나 신청 기한이 아니다. 시민 대상 행사 안내에서는 참가자가 따라야 할 안전수칙, 이용에 필요한 안내, 안전을 위해 달라지는 교통 정보를 지킨다. 주최 측 인력 배치나 기관장 소감은 그 자체가 독자에게 필요한 행동이 아니라면 상세 풀이에서 다룬다. 운영자용 업무 지침, 안전 계획과 의무를 다룬 문서는 담당자가 직접 할 일이 핵심이다.
"""
