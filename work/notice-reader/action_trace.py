"""Track what a person must do, even when a review replaces an entire topic.

There are three sources of leads. An action in an initial reading may have
vanished during editing. A very specific sentence on the original page may
have been passed over by both readings. A cited paragraph may include a
second, uncited event. Leads *only* ask for a fresh reading of the address.
No earlier text, answer key or source fragment can publish an addition.
"""
from collections import defaultdict
import re
from notice_relations import flat
from required_actions import marks, SKIP


# Short questions, never executable instructions or a replacement dictionary.
# Only the reader answering with the document can determine the actor, order,
# scope and exceptions. The detector is intentionally blind to institution,
# document title, region, and the values at a particular address.
_STEPS={
'언제부터 바꾸거나 취소할 수 없는지':r'(?:취소|변경|철회|수정|정정|번복|돌이키|고칠|바꿀|바꾸|취하).{0,16}?(?:절대|불가|불허|금지|못[해하]|안되|안돼|할수없|수없|어렵|않[아는])|되돌릴수없',
'중복하면 어떻게 되는지':r'(?:중복|이중|여러번|두번이상|두곳|둘이상|여러곳|한곳이상).{0,30}?(?:제외|무효|불이익|취소|부적격|탈락|박탈|안돼|않|없|금지|안됨|불가|환수|빠져)',
'늦거나 생략할 때의 결과':r'(?:(?:미(?:신청|등록|제출|수령|입금|납부|납|구매|계약|결제|입력|이행|신고|확인|응시)|않으?면|않은경우|못하면|늦으?면|기한내|안하면|지나면|넘기면|초과시).{0,40}(?:취소|무효|인정|상실|제외|못[해하]|잃|없어|자격|포기|탈락|실효|지연|연기|가산|부과|반려|다음|넘어|접수불가|박탈|폐기|불이익))',
'다음으로 넘어가기 전에 저장할 내용':r'저장(?:버튼|을누|하|해|후|완료|한|했|및|해야|하지|한다음|$)|임시저장|저장과',
'동일한 제한을 받는 다른 행동':r'[가-힣]{1,9}(?:학|용|행|입|직|급|약|청|결|매|료|부|공|납|소|급|단|근|록|여|탁|정|의|락|차|람|송|지|수|장|퇴)(?:·|ㆍ|및|와|과|이나|또는|과함께|,)[가-힣]{1,9}(?:학|용|행|입|직|급|약|청|결|매|료|부|공|납|소|급|단|근|록|여|탁|정|의|락|차|람|송|지|수|장|퇴).{0,12}(?:후|때|뒤|하면|시).{0,19}(?:취소|변경|불가|금지|못해|수없|무효|철회)',
'처리가 끝났는지 확인하는 단계':r'(?:신청|접수|결제|납부|예약|구매|등록|신고|발급|승인|제출)(?:이|을|되었는지|됐는지|여부|의|단계|상태|내역|결과|완료|내용|현황|진행|정보|후|정상처리|번호){1,5}.{0,12}?(?:확인|조회|살펴|확실|꼭보|적어|기억|보관)|(?:완료[된될]|정상처리|정상적으로처리).{0,14}?(?:확인|조회)|(?:신청|접수|제출|구매|신고|예약)(?:이|을)?(?:완료되|완료[했해]|끝나|끝났)',
'이어서 따로 받아야 하는 승인이나 상담':r'(?:상담|면담|협의|승인|허락|동의|허가|확인).{0,10}(?:필수|반드시|후에만|받아야|받은뒤|받은후|해야|하세요|꼭|받으세)|(?:미리|먼저|사전|신청후|접수후|반드시|필히|꼭).{0,14}(?:승인|허락|상담|면담|동의|협의|허가)',
'낸 돈이 나중에 어떻게 처리되는지':r'(?:대금|납부액|수강료|지원금|학비|비용|내는돈|낸돈|낸금액|이용료|납입금|등록금|보증금|이월|차감|보험료).{0,14}(?:대체|차감|갈음|이월|나중에|인정|충당|소멸|돌려|공제|대신|넘겨|옮겨|빼고)',
'어떤 단계 뒤에 돈을 주고받는지':r'(?:완료|끝난|마친|승인|선정|확인|심사|검사|정산|수료|출석|청구|지급신청|계약)(?:된|이|을|한|을한|을받은|을마친|되면|했|하면|받아야|이후|시|후|뒤|다음|때).{0,30}(?:지급|지불|지급신청|내야|내세|입금|수령|보조금|잔금|지원금|지원을받|받을수|송금|납부|돈을받|보내줘)',
'신청과 별도로 마쳐야 하는 절차':r'(?:별도|별개|추가로|다시|따로|또한번|그뒤|그다음|등록후|선정후|추천후|당첨후).{0,16}(?:신청|접수|청약|신고|제출|결제|구입|수령|등록|납부)(?:후|하세|해야|해요|필요|필수|하여야|절차|기한|기간|방법|서류|을|이|가능|하시|$)',
'확인 후 원본을 어디에 보내거나 보관할지':r'(?:원본|원부|영수증|접수증|수령증|확인증).{0,25}(?:보관|보존|동봉|붙이|첨부|내야|버리지|제출|간직|가지고있|챙겨|우송|제시)',
'인쇄하거나 다시 받을 수 있는 횟수':r'(?:출력|발급|재발급|인쇄|다시받|뽑을).{0,16}(?:1회|한번|제한|불가|수없|안돼)|(?:1회|한번|재차).{0,8}(?:인쇄|출력|발급)',
'돈을 직접 내지 않는 대상과 별도 비용':r'(?:무료|무상|면제|공짜|내지않아도|안내도|내지않는|돈을안|돈이들지).{0,26}(?:대상|별도|본인|한해|한하|제외|이상|이하|세|부담|재료|따로|사람|만해당|장애|할수|신청)|(?:명당|사람당|대상|어르신|아동|장애|세|만|별도|재료비).{0,16}(?:무료|면제|안내도|내지않아도|내지않아요)',
'등록하거나 신청할 수 있는 개수':r'(?:1인|한사람|개인|한명|1명|가구|업체|세대|팀|참가자|한번)(?:당|별로|마다|에|기준|은|이|최대|까지|에한해|당최대|에최대)?(?:[0-9]{1,3}|하나|한|두|세)(?:건|개|회|번|매|강좌|과목|수업|점|팀|작품|프로그램|과정|종목|자리|곳|대|부|강의|구좌|종|장)',
'시작 전에 준비하거나 없애야 하는 위험':r'(?:작업|운행|운전|착수|시작|진입|출입|착용|조작|시공|가동|시동)(?:하기|시작|을시작하기|개시|하기에|직)?전(?:에|에는|까지|날|확인|조치|점검|준비)|(?:미리|사전|먼저|작업전|운행전).{0,24}(?:제거|점검|대피|치우|예방|차단|환기)',
'누가 지켜보거나 막아야 하는지':r'(?:감시자|감독자|지켜보|살피는사람|지키는사람|감시할|감시인|신호수|유도자|안전요원|안전관리자).{0,18}(?:배치|지정|세우|두어|두세|둡니|둬야|지켜보|입회|함께|참관|서야|배정|지켜봐|배치|요청|담당)',
'차단하거나 치워야 하는 위험':r'(?:전원|가스|온도|밸브|불티|불꽃|가연성|인화성|타기쉬운|불이붙|유해|가연물|출입|화재|가림막|보호구|가스통|불씨|전기(?:를|스위치|차단기)|안전장치|화기|위험물).{0,28}(?:차단|제거|치우|막아|막는|잠그|설치|갖추|꺼야|끄고|금지|덮어|방지|환기|측정|치워|착용|가려|튀지|끄세요|점검|열어|준비)',
'다른 곳에 넘기는 정보와 그 용도':r'(?:위탁|수탁|처리목적|이용목적|제공목적|제공받|정보파기|정보폐기|정보를받|정보를쓰|정보를사용).{0,20}(?:목적|내역|내용|출력|인쇄|발송|이용|업무|제공|쓰|사용|한다|요|기간|파기|처리)',
}
_FORM={
'누구와 어떤 관계인지':r'와의관계|과의관계|어떤관계|어떤사이|신청인과|신청인대신|소속기관|참여자격',
'빌리거나 가져갈 물건':r'장비|기자재|비품|시설물|준비물|물품|가져갈|가져올|사용할물건|사용할물품',
'전체 인원과 그중 해당하는 사람 수':r'참석인원|참여인원|총인원|사람수|이용인원|명수|참가인원|사용인원|인원수|몇명|인원|사람의수',
'쓰는 이유나 사용할 내용':r'사용내용|사용용도|활동내용|이용목적|신청사유|사용사유|신청이유|사용목적|신청목적|무엇을할|어떻게쓸|쓰는목적|쓰려는이유|신청하는이유|어떤일',
'총인원 외에 따로 적는 인원':r'(?:인원|총|모두|참여인원|전체|명|사람수|참가자수|몇명).{0,30}(?:등록자|지역주민|거주자|여성|남성|어린이|장애인|노인|관내|사는사람|소재|관외|외국인|아동|학생|학생수|미성년|유아|그중|따로|나눠|나누어).{0,17}(?:명|수|몇|얼마|인원|사람|따로|적|쓰)',
'필수와 선택, 비워 둘 칸':r'기재하지|쓰지않|비우|비워|빈칸|공란|작성금지|작성하지|선택항목|선택사항|미기재|적지않|적지마|쓰지마|안써|안적어',
}
_PAT={k: re.compile(x) for k,x in {**_STEPS,**_FORM}.items()}
_STAKES={k for k in _PAT if k.startswith(('언제부터','중복','늦거나','동일한','신청과','등록하거나','시작 전','누가 지켜','차단','필수','총인원'))}

def traits(t,form=False):
    a=flat(t)
    return {k for k,v in _PAT.items() if (form or k not in _FORM) and v.search(a)}

def numbers(t):
    # Multi-value dates get parsed as a unit. They are a comparison cue
    # even if another programme happens to use the same year or currency.
    values=marks(t)
    for m in re.finditer(r'(?<!\d)(오전|오후|낮|저녁|밤|아침)?\s*(\d{1,2})\s*시(?!간)(?:\s*(\d{1,2})\s*분|[ ]*(반))?', t):
        day,h,mi,half=m.groups();h=int(h);mi=30 if half else int(mi or 0)
        if mi>59 or h>24 or (h==24 and mi):continue
        if day in ('오후','저녁','밤','낮') and h<12:h+=12
        if day=='오전' and h==12:h=0
        values.add(('clock',h,mi))
    return {q for q in values if q[0] in ('day','clock','route') or
            q[0]=='count'and q[-1] not in ('년','일','주','점','장')}

def questions(result,book,proposals,existing=(),limit=6):
    rows=result.get('lines')or[]
    if not rows or not book.labels or limit<1:return []
    form=result.get('purpose')=='서식'
    visible='\n'.join(z['text'] for z in rows)
    got=set().union(*(traits(z['text'],form)for z in rows))
    have=numbers(visible)
    avoided=set(map(int,existing)) | set(book.payload.get('lower_confidence',[]))
    # Only examine printed cues, never the imagined values of a failed draft.
    by_addr=defaultdict(list)
    for t in proposals:
        if not isinstance(t,dict):continue
        p=t.get('line')or{}
        if not p.get('t') or not p.get('ids'):continue
        if p['t'] in visible:continue
        for i in p['ids']:
            if i in book.labels:by_addr[i].append((t['n'],p))
    selected=[];seen=set()
    for i,q in book.labels.items():
        if i in avoided or not 4<=len(flat(q))<=700 or SKIP.search(flat(q)):continue
        compact=flat(q)
        if compact in seen:continue
        seen.add(compact)
        import reader_intent
        main=result.get('title')or{}
        if reader_intent.event_staff(result.get('purpose'),main.get('text','')if isinstance(main,dict)else str(main),visible,q):continue
        apparent=traits(q,form)-got
        if result.get('purpose')!='안전' and not re.search('안전|가연|질식|위험|소화기|화재|사고|화상|폭발|유해|감전|가스누출|주의사항|금지',compact):
            apparent={k for k in apparent if not k.startswith(('차단하','누가 지켜','시작 전'))}
        if form and len(compact)<=18 and '사유' in compact and '쓰는 이유나 사용할 내용' not in got:
            apparent.add('쓰는 이유나 사용할 내용')
        suggested=by_addr.get(i,[])
        gaps=numbers(q)-have if suggested else set()
        if not apparent and not gaps:continue
        if flat(q).strip('.')in flat(visible):continue
        if len(q)<12 and not(form or apparent&_STAKES):continue
        # An explicit instruction can survive in a span that is already
        # cited for a different reason. Always check the words themselves.
        claim=None;neighbours=[];confirmed=set();mv=set()
        for n,p in suggested:
            matches=numbers(p['t'])&gaps
            overlap=apparent&traits(p['t'],form)
            if not matches and not overlap:continue
            if len(matches)+len(overlap)>len(mv)+len(confirmed):
                claim=n;mv=matches;confirmed=overlap
                neighbours=[k for k in p['ids'] if k in book.labels]
        if not apparent and not mv:continue
        if not (confirmed or mv or apparent&_STAKES) and not form and not re.search(r'반드시|필수|해야|확인|하여야|미이행|미제출|지참|요건|신청후|별도|제출|없음|금지|일부|본인|신청시|경우|위탁|^.{0,8}제공목적',flat(q)):continue
        if mv and not apparent and not re.search(r'부터|까지|시작|마감|신청|지급|대상|자격|발급|기한|청약|등록|기간|이용|반드시|제출|계약|신고|접수|장소|시간|일시|제한|예외|방문|납부|휴관|경로|방법|문의|발표|선발|입장|추첨|기준|연락|지원|시행|연장|출발|지정|운영|횟수|언제',flat(q)):continue
        if re.search(r'문의|전화|상담|상담처|고객센터|민원실',flat(q))and all(v[0]=='route'for v in mv) and not apparent:continue
        priority=0 if apparent&_STAKES or confirmed else 1 if mv else 2
        selected.append((priority,i,dict(anchor=[i],read_with=list(dict.fromkeys([i]+neighbours))[:10],
               focus=sorted(apparent),values=sorted(mv),previous=claim or 0,origin='source_step')))
    return bundle(selected,limit)

def bundle(pairs,limit):
    """Associate neighbours inside one proposal. Do not pool distinct subjects."""
    output=[];used=set()
    for _,i,x in sorted(pairs):
        if i in used:continue
        for _,j,z in sorted(pairs):
            if j in used or j==i or not x['previous'] or x['previous']!=z['previous']:continue
            if i not in z['read_with'] or j not in x['read_with'] or len(x['anchor'])>=4:continue
            x['anchor'].append(j);used.add(j)
            x['values']=sorted(set(x['values'])|set(z['values']))
            x['focus']=sorted(set(x['focus'])|set(z['focus']))
        output.append(x);used.add(i)
        if len(output)==limit:break
    return output

def fresh(q,t,proof,rows,form):
    intersection=set(q['focus'])&traits(proof,form)&traits(t,form)
    if '쓰는 이유나 사용할 내용' in q['focus'] and form and '사유' in proof and re.search('사유|이유|목적',t):
        intersection.add('쓰는 이유나 사용할 내용')
    for z in rows:intersection-=traits(z['text'],form)
    values=set(map(tuple,q['values']))&numbers(proof)&numbers(t)
    for z in rows:values-=numbers(z['text'])
    if '동일한 제한을 받는 다른 행동' in q['focus'] and not intersection:return False
    # An entire release date or the count for another action cannot
    # substitute for a missing appointment, deadline or closing time.
    if values and not intersection:
        verbs=(r'신청|접수|청약|응모',r'납부|결제|지불|납입',r'등록|회원가입',r'발표|공개|공지',r'입장|참여|이용|운영',r'지원|보조|혜택',r'출발|도착|출입|운행',r'제출|제시|제출처|내야|내세',r'지급|입금|지불|받아',r'변경|바뀌|조정|바꿔',r'공모|모집|접수')
        source_verbs={v for v in verbs if re.search(v,flat(proof))}
        if source_verbs and not any(re.search(v,flat(t)) for v in source_verbs):return False
    return bool(intersection or values)
