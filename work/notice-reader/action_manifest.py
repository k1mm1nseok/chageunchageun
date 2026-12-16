"""Read before writing. A cited passage is not a completed task.

Make a checklist of printed operands for a reader, including embedded
subclauses in prose cells. The keys are local to a single upload. The
checklist only routes the independent reader and reviewer. A checklist
match itself never certifies meaning and never writes to a user's screen.
"""
import re
from collections import defaultdict
from reading_sources import compact as flat
from required_actions import marks
# Equivalences are for looking for a *missing* requirement. Never replace
# terms with other terms from the family, e.g. 신청, 선정 or 승인.
LEX = {
 '세대':r'세대|가구|같은집|가족',
 '배우자':r'배우자|남편|아내|부부',
 '따로':r'분리(?:된)?(?:세대|가구)|세대분리|분리배우|주소.{0,7}(?:다르|달라도|다른|따로)|같은.{0,6}아니|따로(?:사|살|있|등록|올라|된|되어|돼)|별도(?:의)?세대',
 '함께':r'함께|동일한|동일세대|같은세대|같은가구|같이|동거|한세대|같은주소',
 '부모':r'부모|어머니|아버지|직계존속|조부|조모|할머니|할아버지|장모|장인|시부모',
 '자녀':r'자녀|자식|아들|딸|직계비속|손자|손녀|아이',
 '모두':r'전원|모두|전부|각각|누구도|어느한|한명도|하나라도|한사람도|중한|한명이라도|모든|한명만|전세대원',
 '등록':r'주민등록|등재|등록(?:된|한|돼|되어)|올라있|가족관계|올려진|적혀있',
 '관계':r'공동|동반|친권|후견|보호자|가구원|법정대리|대리인|대신신청|세대원',
 '수급':r'수급|생활급여|생계급여|기초생활(?:비|보장)|생활비를지원|생활지원을받',
 '차상위':r'차상위',
 '소득':r'소득|월급|수입|버는돈|받는돈|한달에버는',
 '인정':r'산정|합산|계산|합치|더해|합한|포함|인정|제외|합쳐',
 '해당자':r'해당|경우|한해|조건|대상|이라면|인사람|자격',
 '이행':r'신청|접수|등록|제출|응모|발급|수령|이행|납부|결제|계약|완료|참석|참여|방문|입장|반환|받으|내야|출석|수강|이용|대여|발권|청약|기한|사용',
 '미이행':r'미(?:납|등록|이행|출석|제출|입금|결제|사용|접수|신청|수료|참석)|불참|지각|결석|못하|하지않|하지못|안하면|않으|못하면|않을|안한|안될|안된|빠지|빠진|넘기|지키지|늦으|않는경우',
 '사유':r'사유|이유|사정',
 '불이익':r'불가|말소|제한|중지|중단|탈락|제외|무효|부적격|잃|취소|못해|수없|받지못|안돼|안됩|지급하지|사라지|끊|정지|하지못|자격이없|멈|지원하지',
 '중복':r'중복|이중|두번|여러번|여러곳|둘이상|한번만|한곳만|여러개',
 '신청':r'신청|접수|청약|등록|지원|예약|응모|신고|신청서|심사|추천',
 '선정':r'합격|선정|당첨|뽑히|뽑혀|뽑힌|뽑아|승인|선발|통과',
 '이후':r'따로|다시|별도|추가|이후|되더라도|되면|뒤에|받아도|하더라도|에도|다음|후에|해도|되어도|뽑혀도',
 '먼저':r'이전|사전|전까지|기전에|보다먼저|먼저|하고나서|미리|전에|한뒤|한후',
 '준비':r'제출|첨부|지참|제시|가져|챙|보여|내야|보내|갖고|내세|준비|내면|필요해',
 '제외':r'제외|예외|면제|생략|내지않|없어도|필요없|안내도|하지않아도|빼고|제출하지|제외|빼요|내지않아도',
 '혼자':r'본인|직접|방문|찾아|가서|오셔|가야',
 '선착순':r'선착순|순서|한순|먼저|들어온순|등록순|빠른',
 '한도':r'마감|한도|까지|정원|한정|끝나|끝날|인원|소진|차면|제한|한번|한명|하루|정해진수',
 '우편':r'우편|등기|소인|우체국|우송|택배',
 '도착':r'도착|소인|접수일|도달|도장|받은날|들어와|들어오|보낸날|전달돼|와야',
 '돌려받기':r'환불|환급|반환|돌려|취소|반납|공제|위약금|돌려주|환급',
 '돈':r'금액|수수료|요금|이용료|입장료|사용료|납부|비용|부담|지급|지불|수강료|회비|가격|[0-9]원|만원|비용|내면|낼돈',
 '동시':r'동시|한꺼번에|한번에|한시간대|같은시간|입장정원',
 '위치':r'이동|출입|통행|운행|노선|우회|지나|진입|방향|통제|정류장|승차|탑승',
 '하지않기':r'금지|안돼|말아|마세|불가|않아|할수없|하지않|피하|피해|안됩|금합니다|제한',
}
LEX={k:re.compile(v) for k,v in LEX.items()}
def tags(t):
    p=flat(t)
    return {k for k,rx in LEX.items()if rx.search(p)}
# At least two distinct components per rule; a single label isn't a duty.
# Do not infer a negative from an affirmative, or AND from OR. Read both.
SHAPES=(
 (0,'사유에 따라 달라지는 불이익','사유 미이행 불이익',r'없|없이|않|면제|정당|인정|부득이|포함|불가피'),
 (0,'한 사람 또는 한 집단의 신청 결과가 달라지는 조건과 범위','신청 선정 불이익',r'(?:명|인)이상|한명|한사람|중복|하나라도|모두|전원|2명이|둘이'),
 (0,'주소가 달라도 포함되는 사람과 그 사람에게 붙는 요건','배우자 따로 세대',r'세대|주민등록|가구'),
 (0,'가족 중 어디에 등록된 누구를 포함하는지','함께 등록',r'직계|조부|손자|손녀|배우자|동거인|가구원|가족|자녀'),
 (0,'저마다 다른 대상, 소득과 제출할 증명 사이의 관계','소득',r'수급|차상위|저소득|기초생활|한부모|주거급여|장애|다자녀|가구원'),
 (0,'선정과 신청 순서, 그 밖에 할 일이 있는지','선정 신청 이후',r'등록|기한|기간|완료|별도|당일|반드시|미신청|계약|취소'),
 (0,'하지 않았을 때 누구에게 생기는 결과와 예외','미이행 불이익',r'반드시|경우|기한|미(?:제출|납|신청|등록|계약|수령|이행)|않으면|없으면|시에는|자동'),
 (1,'한도나 마감에 따라 달라지는 신청 순서','선착순 한도',r'선착순|소진|정원|예산|조기'),
 (1,'도착해야 하는지 보낸 날로 인정하는지','우편 도착',r'기준|마감|소인|도착분|도착한|한함|인정|도착해야|접수분|유효'),
 (1,'사전에 먼저 해야 하는 일과 그 다음 필수 조치','신청 먼저',r'별도|사전|사전에|반드시|먼저|미리'),
 (1,'증명이나 제출과 면제 사이의 관계','준비 제외',r'증명|서류|제출|신분증|동의|생략|발급'),
 (1,'준비하거나 확인할 일과 선정 시점의 관계','선정 준비',r'면접|계약|확인|기한|제출|기간|지참|반드시|현장|추가|별도|증명'),
 (1,'이동이나 출입을 제한하는 구간과 적용 대상','위치 하지않기',r'제외|한하여|구간|방면|차로|시점|지점|금지|우회|제한|불가'),
 (1,'돈을 돌려받거나 빼는 조건과 기준일','돈 돌려받기',r'전액|불가|공제|까지|이후|이전|경우|기준|변경|취소|반환'),
 (1,'같은 시간에 허용하는 사람 수와 적용 대상','동시 한도',r'\d+(?:명|인)'),
 (2,'보호자나 대리인이 따로 준비할 것','준비 관계',r'신분증|서류|위임|동의서|관계증명|친권|서명|도장'),
 (1,'여러 가지 요금 중 무엇을 고르면 얼마인지','돈',r'(?:[0-9][0-9,]*(?:천|만)?원).{2,60}(?:[0-9][0-9,]*(?:천|만)?원)'),
)
SHAPES=tuple((rank,key,set(shape.split()),re.compile(rx))for rank,key,shape,rx in SHAPES)
HIDE=re.compile(r'예시로|예를들어|참고자료|법령전문|보도자료문의|예제[:：]|가상사례|기입예시|작성예|예시화면|작성사례|입력예시|조문대비표')
GATE=re.compile(r'우편|선착순|배우자|가구|발급|소득|당첨|업무|주소|소인|사유|기초생활|동시|제외|자녀|[0-9]원|[0-9]만원|신청|거주|세대|가족|승인|지원|접수|등록|금지|제한|기한|추첨|지참|제출|환불|취소|준비|선정|청약|수급|대리인|장애|별도|납부|거주|중복|불가|반환')
BREAKS=re.compile(r'(?<=[다요음]\.)[ \n]+|(?:^|\n)[ \t]*(?=[※◦•□●▶▸➊-➓]|[가-하]\.\s|\d+\)\s|[-*]\s)')
def parts(q):
    p=flat(q)
    if not 6<len(p)<=5000 or HIDE.search(p) or '표시없음'in p:return
    pieces=[a.strip()for a in BREAKS.split(q)if a.strip()]
    used=set()
    for a in [*pieces,q]:
        t=flat(a)
        if not 7<=len(t)<=370 or t in used or not GATE.search(t):continue
        used.add(t)
        if re.search('예[:：]|예를들면',t) and len(t.split('예')[0])<9:continue
        yield a
def matches(q):
    found=[]
    for part in parts(q):
        s=flat(part)
        kinds=tags(s)
        for rank,topic,shape,rx in SHAPES:
            if not shape<=kinds or not rx.search(s):continue
            key=shape
            if topic.startswith('선정과')and re.search('선정취소|선정에서제외|선정하지|선정하지않|불합격|탈락',s)and not re.search('별도|추가서류|다시|추가로|포기|기간내|이후에도',s):continue
            if topic.startswith('준비하거나') and re.search('불합격|기준에따라|선정취소|선정하지|선정에서제외|제출된서류의|선정후제외|작성한사항만',s):continue
            if topic.startswith('돈을 돌려') and not re.search('환불|환급|반환|취소|위약|반납|돌려',s):continue
            if topic.startswith('증명이나') and not re.search('제출(?:하지않아도|을?제외|을?면제|을?생략|이?필요없)|생략|불필요|대신|갈음|발급면제|제외대상|제외하고|서류면제|면제대상|서류제외|대체',s):continue
            if topic.startswith('이동이나') and not re.search(r'도로|방향|차로|통행|운행|노선|우회|승차|출입금지|정류장|차량|출입통제|진입금지',s):continue
            if topic.startswith('사전에') and (not re.search('선행|먼저|신청전|접수전|마감전|이용전|사전|전까지|미리',s) or re.search('사전신청자|사전접수자|사전등록자',s)):continue
            if topic.startswith('사전에') and not re.search('선행|신청전|접수전|전까지|사전(?:에|등록|협의|통보|절차|준비|예약|승인|동의|확인|검토|교육|심사|상담)|미리|하여야|(?:먼저|해야).{2,15}(?:후|다음|가능|해야|합니다|신청|접수|가입)',s):continue
            if topic.startswith('저마다'):
                key=kinds&{'소득','수급','차상위','자녀','세대','관계'}
                if len(key)<2:continue
            if topic.startswith('가족 중'):
                key=key|(kinds&{'부모','자녀','배우자','관계'})
            if topic.startswith('여러 가지'):
                if re.search(r'시상|수상|상금|상별|소득|입상|예산|추정금액|총사업비|상품|상당|인건비|최저임금|임금|재산|한도|단위[:：]',s):continue
                if not re.search(r'요금|입장|이용|정액|회비|사용료|회원|요율|수수료|대관|[0-9]회권|[0-9]일권|1인당|일반|평일|주말|어른|청소년|수강료',s):continue
            if any(row['ask']==topic and (flat(row['quote']) in s or s in flat(row['quote'])) for row in found):continue
            row=dict(ask=topic,quote=part,rank=rank,keys=sorted(key))
            found.append(row)
    return found
def detect(book,limit=10):
    risks=[]
    bad=set(book.payload.get('lower_confidence',[]))
    for addr,source in book.labels.items():
        if addr in bad:continue
        for j,r in enumerate(matches(source)):
            risks.append((r['rank'],j,addr,r))
    topics=defaultdict(int);total=[];seen=set()
    def priority(z):
        rank,ordinal,i,r=z
        # Two easy-to-miss cuts of the same long cell outrank repeated references.
        broad=not any(k in r['keys'] for k in ('따로','동시','차상위','사유','도착','중복','부모','자녀'))
        return (rank,broad,ordinal,i)
    for _,_,i,row in sorted(risks,key=priority):
        code=flat(row['quote']),row['ask']
        if code in seen or topics[row['ask']]>=2:continue
        topics[row['ask']]+=1;seen.add(code)
        total.append(dict(row,at=i))
        if len(total)>=limit:break
    return total

def amounts(t):
    return {(n[1],n[2])for n in marks(t)if n[0]=='count'and n[2]in('원','만원','천원')}
def strong(t):
    return {n for n in marks(t)if n[0] in ('day','clock')or (n[0]=='count' and n[2]in('명','회','세','%','원','만원','천원','개월'))}
def evidence(entry,lines):
    """Retain only addresses where THIS step appears to have survived.
    Used to route review and ordering, not to auto-grade or approve facts."""
    matches=[]
    claim=entry['quote']
    original=flat(claim)
    for x in lines:
        if not any(original in flat(p.get('quote','')) for p in x.get('spans',[])):continue
        if expresses(entry,x.get('text','')):matches.append(x)
    return matches
def expresses(q,t):
    if not set(q['keys'])<=tags(t):return False
    if q['keys']==['돈']:
        numbers=amounts(q['quote'])
        return len(numbers)>=2 and numbers<=amounts(t)
    if '동시'in q['keys']or '차상위' in q['keys']:
        original=strong(q['quote'])
        key={z for z in original if z[0]=='count' and z[2] in ('명','%')}
        if key and not key<=strong(t):return False
    return True
def actions(book):
    """Avoid feeding derived document facts back into the prompts. Exact
    excerpts disambiguate subclauses that have the same printed address."""
    entries=detect(book)
    return {f'a{n}':entry for n,entry in enumerate(entries,1)}
def small(entry):
    q=entry['quote']
    if len(q)>146:q=q[:69]+'…'+q[-71:]
    return dict(source=entry['at'],locate=q,check=entry['ask'])
LEAD="""
본문과 표 안에 여러 결정이 함께 들어 있는 곳을 reader_steps로 짚었다. 이 목록은 원문 어느 줄을 자세히 읽을지 알려주는 질문이다. 질문에 적힌 상황이나 의무가 실제로 있다고 가정하지 마라. 각 source와 앞뒤의 같은 대상 근거를 읽는다. 한 문단에서 한 가지를 설명했다고 그 안의 다른 조건, 적용되는 사람, 예외를 넘기지 마라. 한 행동의 전후에 따로 필요한 일과 여러 사람이 각각 만족해야 하는 기준은 쉬운 문장으로 이어 쓴다. 원문에 없는 행동은 추가하지 말 것.
"""
AUDIT="""
step_review의 각 키는 reader_steps의 질문이다. 원문의 해당 부분을 다시 찾아 그 행동이나 조건, 예외가 독자의 결정에 영향을 주는지 본다. 설명에서 한 문장이라도 빠지거나 다른 사람에게 적용되면 결정을 바꿀 경우 essential로 적는다. 이때 반드시 decisions의 남은 설명에 해당 대상을 포함해 고치거나 reconciliation의 add 또는 missing에서 빠진 새 부분만 보충한다. 같은 칸을 인용한 것만으로는 안 된다. 표의 위치나 부연 설명이거나 해당하지 않으면 context, 원문이 불확실하면 unclear로 적는다. 설명과 별도로 질문을 되풀이하지 마라.
"""
def envelope(data,rows):
    return dict(data,reader_steps={k:small(r) for k,r in rows.items()}) if rows else data
def schema(form,rows):
    if not rows:return form
    from service import obj
    step=obj({n:dict(type='string',enum=['essential','context','unclear'])for n in rows})
    p=form['properties'];k='decisions'
    fields={}
    for key,v in p.items():
        if key==k:fields['step_review']=step
        fields[key]=v
    return dict(form,**obj(fields))
def trace(result,rows,v,book,limit=4):
    """When an important part has no exact witness after all reviews, ask
    about the source, with its surrounding headings, in the recovery pass."""
    notes=[];items=[];seen=set()
    decision=v.get('step_review')or {}
    for n,entry in rows.items():
        state=decision.get(n)
        if state not in ('essential','context','unclear'):continue
        i=entry['at'];hit=evidence(entry,result['lines'])
        note=dict(key=n,anchor=i,check=entry['ask'],reader=state,
                  matches=[x.get('proposal')for x in hit])
        notes.append(note)
        if state!='essential' or hit:continue
        if i in seen:
            item=next(q for q in items if q['anchor']==[i])
            if len(item['pieces'])<3:
                item['pieces'].append(entry)
                if entry['ask'] not in item['focus']:item['focus'].append(entry['ask'])
                note['reopened']=True
            continue
        if len(items)>=limit:continue
        if flat(entry['quote']) not in flat(book.labels[i]):continue
        if entry['keys']==['돈'] and len(amounts(entry['quote']))<2:continue
        # Other places may legitimately state the same condition. Only
        # the reviewer may decide whether to ask for additional prose.
        seen.add(i)
        ids=book.index.get(book.raw[i]['i'],[])
        close=[v for v in range(i-2,i+3)if v!=i and v in book.raw and
            (v in ids or (v in book.labels and len(flat(book.labels[v]))<=60))]
        items.append(dict(anchor=[i],read_with=sorted([i]+close),focus=[entry['ask']],values=[],previous=0,no_receiver=True,
                 origin='source_contract',pieces=[entry]))
        note['reopened']=True
    if notes:result['reader_steps']=notes
    return items
def fresh(entry,t,proof,rows):
    if flat(entry['quote'])not in flat(proof)or not expresses(entry,t):return False
    if evidence(entry,rows):return False
    why=set(entry['keys'])
    others=[z['text']for z in rows if any(flat(entry['quote'])in flat(s['quote']) for s in z['spans'])]
    if not others and any(expresses(entry,z['text'])for z in rows):return False
    old=tags(' '.join(others))
    if why<=old and not (strong(t)&strong(entry['quote'])-strong(' '.join(others))):return False
    # Re-reading a source is not permission to invent a different rule.
    if (re.search(r'소득|가구|세대|가족|일부|세대주',flat(t))and
        not re.search(r'소득|가구|세대|가족|일부|세대주|부모|자녀|연소득|친족',flat(proof))):return False
    return True
