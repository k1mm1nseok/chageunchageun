"""Prefer short Korean verbs in familiar situations. Never edit source text,
proper names in quotes, official UI labels, numbers or reader eligibility.
All new display strings still have to pass the caller's evidence checks.
"""
import re
from expression_bank import PROTECTED


def fragments(s):
    last=0
    for m in PROTECTED.finditer(s):
        yield False,s[last:m.start()]
        yield True,m[0]
        last=m.end()
    yield False,s[last:]

def rewrite(text,source):
    if not source or not text:return text
    # A UI instruction protects the literal control within that sentence.
    # It does not make the paragraph before/after it a button label.
    protected_action=r'메뉴|경로|버튼|클릭|화면에서|주소창|\w+@\w+|https?://|www\.|[▶➜→]'
    if re.search(protected_action,text):
        units=re.split(r'(?<=[다요죠음함]\.)(\s+)(?=[가-힣A-Za-z0-9])',text)
        # Never split an unmatched quote, browser address or literal URL.
        if len(units)==1 or len(units)>45 or any(re.search(r'[「」『』‘’“”"\[\]<>]',PROTECTED.sub('',v)) for v in units):return text
        from reader_language import keeps_names,same_digits
        mixed=''.join(part if j%2 or re.search(protected_action,part) else rewrite(part,source)for j,part in enumerate(units))
        return mixed if keeps_names(text,mixed) and same_digits(mixed,text,source) else text
    env=re.sub(r'\s+','',source)
    import sentence_editor,reader_language
    terms=sentence_editor.path(source) if len(source)<4800 else set()
    def part(s):
        if re.search('증빙|증명자료',env):
            # Another modifier already explains what this proves.
            s=re.sub(r'((?:입증|증명|확인)할 수 있는 |(?:증명|확인)해 주는 )증빙\s*(서류|자료)(?=[은는을를이가와과도만]|[. ,]|$)',r'\1\2',s)
            s=re.sub(r'(사실을 확인할 수 있는 |내용을 확인할 수 있는 )\1(?=서류|자료)',r'\1',s)
        import common_actions
        s=common_actions.sentences(s,env)
        s=sentence_editor.direct_roles(s,env,terms)
        if re.search(r'침수|호우|폭우|장마',env):
            s=re.sub(r'(?<![가-힣])(?:상습\s*침수|침수가\s*잦은)\s*(?:지역|구역|지점)(?=이[에네]|이므로|이라|이기|입니|으로|인|을|\s|[.,])', '자주 물에 잠기는 곳',s)
            s=re.sub(r'(?<![가-힣])집중\s*호우\s*(?:때|시)(?=[에는을도\s,.]|$)','짧은 시간에 비가 많이 올 때',s)
            s=re.sub(r'(?<![가-힣])침수로\s*(?:인한|생길\s*수\s*있는)\s*인명\s*[·ㆍ과및,]\s*재산\s*피해를\s*(?:예방|막)(?:하기|기)\s*위해', '물이 차서 사람과 재산에 피해가 생기는 일을 막기 위해',s)
        s=re.sub(r'(?<![가-힣])해당하는\s*경우에만','해당할 때만',s)
        s=re.sub(r'(?<![가-힣])(?:익일|이튿날)(?=까지|부터|에|오전|오후|\s|$)','다음 날',s)
        s=re.sub(r'(?<![가-힣])익월(?=까지|부터|에|\s|$)','다음 달',s)
        s=re.sub(r'(?<![가-힣])추후(?=에)','나중',s) if '추후에' in s else s
        s=re.sub(r'(?<![가-힣])추후\s+', '나중에 ',s)
        s=re.sub(r'(?<![가-힣])사전에\s+(?=신청|예약|알|연락|말|내|제출|준비|안내|전달|통보|확인|승인|허가)','미리 ',s)
        s=re.sub(r'(?<![가-힣])사전\s*통지\s*없이','미리 알리지 않고',s)
        s=re.sub(r'(?<![가-힣])정당한\s+사유(?=가|로|\s|를|는|에|,)', '정당한 이유',s)
        s=re.sub(r'(?<![가-힣])정해진\s+기한\s+내에', '정한 기한 안에',s)
        s=re.sub(r'(?<![가-힣])기한\s+내에', '기한 안에',s)
        s=re.sub(r'(?<![가-힣])직접\s+방문하여\s+', '직접 가서 ',s)
        s=re.sub(r'(?<![가-힣])유선으로\s+(?=연락|전화|문의|신청|접수|확인|안내)','전화로 ',s)
        s=re.sub(r'(?<![가-힣])허위\s*사실을\s*기재하(?=면|고|는|지|거나)','사실과 다르게 적',s)
        s=re.sub(r'사실과 다르게 적면','사실과 다르게 적으면',s)
        s=re.sub(r'(?<![가-힣])허위로\s*기재하면','사실과 다르게 적으면',s)
        s=re.sub(r'(?<![가-힣])기재(하세요|해요|해야 해요|하면|한|하고|하는|하지|할)',lambda m:'적'+dict(zip(['하세요','해요','해야 해요','하면','한','하고','하는','하지','할'],['으세요','어요','어야 해요','으면','은','고','는','지','을']))[m[1]],s)
        s=re.sub(r'(?<![가-힣])지참(하세요|해요|해야 해요|하면|한|하고|하는|하지|할|해 주세요)',lambda m:'챙겨 '+dict(zip(['하세요','해요','해야 해요','하면','한','하고','하는','하지','할','해 주세요'],['가세요','가요','가야 해요','가면','간','가고','가는','가지','갈','가 주세요']))[m[1]],s)
        s=re.sub(r'(?<![가-힣])구비\s*서류(?=는|가|를|와|\s|,|$)','미리 준비할 서류',s)
        s=re.sub(r'(^|[.!?] |[,:] |함께 |기타 |해당 )증빙\s*(서류|자료)(?=는|가|를|와|\s|,|$)',r'\1사실을 확인할 수 있는 \2',s)
        s=re.sub(r'(?<![가-힣])주민등록상\s+주소(?=가|를|는|지|에|와|\s|$)','주민등록에 적힌 주소',s)
        s=re.sub(r'(?<![가-힣])관할\s+(주민센터|구청|시청|행정복지센터|세무서|경찰서|동주민센터|보건소)(?=[이가은는을를에의와과도\s,])',r'그 지역을 담당하는 \1',s)
        if re.search(r'근무|교육|강좌|수업|학점|수료|수강|복학|학교|입학',env):
            s=re.sub(r'(?<![가-힣])직무에\s*(?:적합한|맞는)\s+과정','맡은 일에 맞는 과정',s)
            if not re.search(r'학점|학기|과목|이수역|이수동',s):s=re.sub(r'(?<![가-힣])이수(하세요|해요|해야 해요|하면|한|하고|하는|하지|할|해 주세요)',lambda m:'마'+dict(zip(['하세요','해요','해야 해요','하면','한','하고','하는','하지','할','해 주세요'],['치세요','쳐요','쳐야 해요','치면','친','치고','치는','치지','칠','쳐 주세요']))[m[1]],s)
            s=re.sub(r'수강을\s*(?:완료|이수)해야', '수업을 다 들어야',s)
        if re.search(r'복학|휴학|재학|근무|연가',env) and not re.search('수학과|수학여행|산수|수능|수학능력|국어|과학|영어',env):
            s=re.sub(r'(?<![가-힣])주간에\s+(?=수학|수업|등교)','낮에 ',s)
            s=re.sub(r'(?<![가-힣])수학(할|한|하는|하면|해도|하고|하거나|해서|하지|해야|했)',lambda m:'수업을 '+{'할':'들을','한':'들은','하는':'듣는','하면':'들으면','해도':'들어도','하고':'듣고','하거나':'듣거나','해서':'들어서','하지':'듣지','해야':'들어야','했':'들었'}[m[1]],s)
        if re.search('이월',env) and not re.search('도서|음반|월간|상영작',env):
            s=re.sub(r'(?<![가-힣])이월(한|하는|하면|해도|하고|하지|할|해요|해서)',lambda m:'다음으로 '+dict(zip(['한','하는','하면','해도','하고','하지','할','해요','해서'],['넘긴','넘기는','넘기면','넘겨도','넘기고','넘기지','넘길','넘겨요','넘겨서']))[m[1]],s)
            s=re.sub(r'(연가|이용권|잔액) 이월 대상이 아니에요',lambda m:m[1]+('를' if m[1]=='연가' else '을')+' 다음으로 넘겨 쓸 수 없어요',s)
        if re.search('대관|시설|공간|공연장|강의실|전시장',env) and '대관령' not in env:
            s=re.sub(r'(?<![가-힣])대관\s*가능일은','공간을 빌릴 수 있는 날은',s)
            s=re.sub(r'(?<![가-힣])대관\s*시간(에|을|은|이|과)',r'공간을 빌려 쓰는 시간\1',s)
            s=re.sub(r'(^|[.] )대관을 (변경|취소)',r'\1공간을 빌리기로 한 예약을 \2',s)
            s=re.sub(r'(^|[.] )대관 신청(?=이|을|은|에|\s)',r'\1공간을 빌리려는 신청',s)
        if re.search('교통|운행|버스|통제|정류소|운전|노선|철도',env):
            s=re.sub(r'임시 우회 운행','임시로 우회 운행',s)
            s=re.sub(r'(?<![가-힣])우회\s*운행(해요|합니다|할|해|하는|하세요)',lambda m:'다른 길로 돌아'+{'해요':'가요','합니다':'갑니다','할':'갈','해':'가','하는':'가는','하세요':'가세요'}[m[1]],s)
            s=re.sub(r'(?<![가-힣])회차(해요|합니다|한|해|하세요|하고)',lambda m:'방향을 바'+{'해요':'꿔 돌아가요','합니다':'꿔 돌아갑니다','한':'꾼','해':'꿔','하세요':'꿔 돌아가세요','하고':'꾸고'}[m[1]],s)
            s=re.sub(r'(?<![가-힣])정차하지 않(아요|습니다|는|고)','서지 않\\1',s)
        if re.search('신고|신청서|수기작성|등록|서명',env) and not re.search('공모|체험|공모전|원고|작품',env):
            s=re.sub(r'(?<![가-힣])수기로 (?:직접 )?작성','손으로 직접 작성',s)
            s=re.sub(r'(?<![가-힣])수기로 신고하고 접수', '신고서를 손으로 직접 써서 접수',s)
        if re.search('세금|신고|납세|부과|지방세|보험료|납부',env):
            s=re.sub('모든 세목의 (지방세|국세)',r'모든 종류의 \1',s)
            s=re.sub(r'일부 세목(은|을|이|의|에)',r'일부 세금\1',s)
            s=re.sub(r'([가-힣]+세) 신고[·‧ㆍ]납부 기한',r'\1를 신고하고 내야 하는 기한',s)
            s=re.sub(r'신고 후 납부가 필요한','먼저 신고하고 나서 돈을 내야 하는',s)
            s=re.sub(r'납부가 원활하지 않아요[.]', '돈을 내는 데 어려움이 있어요.',s)
        # Only when the source explicitly states a period restricted by
        # an amount in months. Calendar dates and other uses of 월 stay intact.
        months=set(re.findall(r'(?:기간|기한)(?:은|이|는|:|：)?(\d+)(?:개)?월(?:미만|초과|이상|이하|이내)',env))
        if months:
            def period(m):
                return m[1]+m[2]+'개월' if m[2] in months else m[0]
            s=re.sub(r'((?:기간|기한)(?:은|이|는)?\s*)(\d+)월(?=\s*(?:미만|초과|이상|이하|이내))',period,s)
        if re.search('수급|가구|소득|재산|세대|가족',env):
            s=re.sub('세대구성(?=,|이|을|[ ])','세대 구성',s)
        if re.search(r'면제',env):
            s=re.sub(r'(?<![가-힣])(수강료|참가비|이용료|입장료|등록금|수수료|신청비|교육비|요금)(?:는|은|가|이) (?:전액 )?면제(?:돼요|입니다|예요|됩니다)(?=\.|$)',lambda m:m[1]+('은' if m[1].endswith('금')else '는')+' 내지 않아도 돼요',s) if not re.search('일부|일정|제외한|감면율|한도|%|경감|일정액|[0-9]+원|한하여',s)else s
            s=re.sub(r'(?<![가-힣])(수강료|이용료|참가비|교육비|입장료|수수료) 면제를 신청할 수 있어요',r'\1를 내지 않아도 되도록 신청할 수 있어요',s)
        if '선착순' in env:
            s=re.sub(r'(?<![가-힣])온라인 선착순으로 (접수해요|접수합니다|신청을 받아요)(?=\.|$)','온라인으로 먼저 신청한 사람부터 받아요',s) if not re.search('결제|입금|납부|등록순',s)else s
            s=re.sub(r'(?<![가-힣])선착순으로 (?=신청을 받|접수(?:를 받)?해요|모집해요|뽑|선정해요|마감해요)', '먼저 신청한 순서대로 ',s) if re.search('접수|신청|모집',env)and not re.search('방문순|입장|입금|결제|납부한|도착한|문의순|등록순',s)else s
            s=re.sub(r'(신청|접수)은 선착순이에요',r'\1은 먼저 신청한 사람부터 받아요',s)
        if re.search('본인명의|타인명의|신청자명의|본인성명|본인이름',env) and not re.search('계좌|카드|은행|인증|휴대|계약|소유|명의자',s):
            s=re.sub(r'타인 명의로 (?=신청|접수|등록)','다른 사람 이름으로 ',s)
            s=re.sub(r'본인 명의로 (?=신청|접수|등록)','본인 이름으로 ',s)
        if re.search('설치|철거|수거',env) and re.search('철거',env) and not re.search('건축|건물|점포|주택|구조물|안전|업체|공사|기관|사업자|개인정보',s):
            s=re.sub(r'(?<![가-힣])미리 철거해야 (?=수거|가져|신청|방문|해요)', '미리 떼어 놓아야 ',s) if re.search('벽걸이|벽에|고정|에어컨',s)else s
        if re.search(r'접수|신청|납부|일정|방문|행사|기간|교육|개최|연도|시간',env):
            # Dotted calendar dates only. Leave address, legal and version
            # numbers alone, and retain the source digit sequence exactly.
            s=re.sub(r'(?<![\d.])(?:((?:19|20)\d\d)\.[ \t]*)?(0?[1-9]|1[0-2])\.[ \t]*(0?[1-9]|[12]\d|3[01])\.(?=[ \t]*\([월화수목금토일](?:요일)?\))',lambda m:((m[1]+'년 ')if m[1]else '')+m[2]+'월 '+m[3]+'일',s)
        import everyday_roles
        s=everyday_roles.reword(s,env,terms)
        natural=reader_language.contextual(s,env,terms)
        from plain_verb import plain
        import plain_steps
        import decision_prose
        return decision_prose.run(plain_steps.change(plain(sentence_editor.spoken(natural,env,terms)),env,terms),env,terms)
    candidate=''.join(value if protected else part(value) for protected,value in fragments(text))
    if candidate!=text and not reader_language.keeps_names(text,candidate):return text
    if candidate==text or len(candidate)>max(len(text)*1.95,len(text)+(23 if any(t in candidate for t in ('법정대리인','임대차계약서','먼저 들어야','보장받는 사람인','지원받을 자격이','교부기관이','한 해 치를','시작한 지','여권에 이름'))else 0)) or not reader_language.same_digits(candidate,text,source):return text
    if re.search(r'적(?:여|하|지면)|다음으로 다음으로|챙겨 가할|있아요|와와|을을|을를|[가-힣]를을',candidate):return text
    return candidate
