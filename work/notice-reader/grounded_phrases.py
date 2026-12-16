"""Bounded rewrites and reading aids. No extra model calls or model-supplied facts."""
import re


PROTECTED=re.compile(r'["“”‘’「」『』《》〈〉【】\[\]<>]|https?://|www\.|[가-힣]+(?:법률|시행령|시행규칙)\s*제')
def compact(text):return re.sub(r'\s+','',text)
# Only whole grammatical expressions with a matching anchor in this unit.
# Case endings are part of the pattern to avoid broken particles and nouns.
PATTERNS=[
    (r'근로개시일',r'(?<![가-힣])근로\s*개시일(?=에|전|후|부터|까지|은|이|\s|[,.])','일을 시작하는 날'),
    (r'직전근무지',r'(?<![가-힣])직전\s*근무지(?=에서|의|에|\s|[,.])','바로 전에 일한 곳'),
    (r'서류',r'(?<![가-힣])서류를\s*지참하고','서류를 가지고'),
    (r'신청일',r'(?<![가-힣])신청일을\s*기준으로','신청한 날을 기준으로'),
    (r'개시일',r'(?<![가-힣])교육\s*개시일\s*전날까지','교육을 시작하기 전날까지'),
    (r'전액환불',r'전액\s*환불받을\s*수\s*있어요','낸 돈을 모두 돌려받을 수 있어요'),
    (r'직접방문',r'직접\s*방문하여\s*(?=신청|제출|접수)','직접 가서 '),
    (r'거주',r'거주하는(?=\s)','사는'),
    (r'거주',r'거주하고\s*있(?=어|는|으|지|다|습)','살고 있'),
    (r'거주',r'거주해야(?=\s)','살아야'),
    (r'거주지',r'거주지(?=\s+(?:관할|읍|면|동|주민센터|행정복지센터))','사는 곳의'),
    (r'지참',r'지참해야\s*해요','가져가야 해요'),
    (r'지참',r'지참하세요','가져가세요'),
    (r'구비',r'구비해야\s*해요','준비해야 해요'),
    (r'납부',r'납부해야\s*해요','내야 해요'),
    (r'납부',r'납부하지\s*않아도','내지 않아도'),
    (r'납부',r'납부할\s*수\s*있','낼 수 있'),
    (r'체납',r'(보험료|요금|세금)(가|이)\s*체납돼(?=\s)',r'\1\2 밀려'),
    (r'부득이',r'부득이한\s+사유로(?=\s)','어쩔 수 없는 이유로'),
    (r'유선',r'유선으로\s+(?=문의|연락|신청|확인|안내)','전화로 '),
    (r'기한',r'기한\s*내에(?=\s)','정해진 기한 안에'),
    (r'대리',r'대리\s*신청할\s*수\s*있','대신 신청할 수 있'),
    (r'소득|재산|자산',r'(소득|재산|자산)\s*기준도\s*충족해야',r'\1 기준에도 맞아야'),
    (r'거주지',r'거주지에\s+따라','사는 곳에 따라'),
    (r'예산소진시까지',r'예산\s*소진\s*시까지(?=\s|[,.]|$)','예산을 다 쓸 때까지'),
    (r'예산소진시(?!까지)',r'예산\s*소진\s*시(?=\s+(?:조기|마감|종료|신청|지원))','예산을 다 쓰면'),
    (r'방문(?:하여)?신청',r'(?:직접\s+)?방문(?:하여)?\s*신청(?=하세요|해야|해요|할\s*수|하면|하지|하셔야|합니다)','직접 가서 신청'),
    (r'재제출',r'(?:다시\s+)?재제출(?=하세요|해야|해요|할\s*수|하면|하지|하셔야|합니다)','다시 제출'),
    (r'익익월',r'익익월(?=에\s|부터\s|까지\s|\s+\d)','다다음 달'),
    (r'(?<!익)익월',r'익월(?=에\s|부터\s|까지\s|\s+\d)','다음 달'),
    (r'동절기',r'동절기(?=\s|에|만|는|와|[,.])','겨울철'),
    (r'하절기',r'하절기(?=\s|에|만|는|와|[,.])','여름철'),
    (r'연납',r'한꺼번에 연납해요','한꺼번에 내요'),
    (r'실비',r'실비로 지원해요','실제로 든 비용만큼 지원해요'),
    (r'주민등록(?:표)?(?:상)?주소',r'주민등록(?:표)?(?:상)?\s*주소지(?=의|에|로|에서|인|를|는|[ ,.]|$)','주민등록에 적힌 주소'),
    (r'주민등록(?:표)?(?:상)?주소',r'주민등록(?:표)?(?:상)?\s*주소지가','주민등록에 적힌 주소가'),
    (r'주민등록(?:표)?(?:상)?주소',r'주민등록(?:표)?(?:상)?\s*주소가','주민등록에 적힌 주소가'),
    (r'주민등록등본상',r'주민등록등본상(?=\s)','주민등록등본을 기준으로'),
    (r'주소지관할',r'주소지를?\s*관할하는\s*','주소지를 담당하는 '),
    (r'주소지관할',r'주소지\s*관할\s+(?=[가-힣·]{2,12}(?:센터|청|사무소|공단|지사))','주소지를 담당하는 '),
    (r'중복(?:수혜|지원|수급)',r'^중복\s*(?:수혜|지원|수급)(?:는|이|은)?\s*(?:불가합니다|불가해요|불가능합니다|불가능해요)(?=[.!?]|$)','다른 지원과 함께 받을 수 없어요'),
    (r'내구연한',r'내구\s*연한이\s*(?:아직\s*)?(?:도래하지|지나지)\s*않', '정해진 사용 기간이 아직 지나지 않'),
    (r'내구연한미도래',r'내구\s*연한\s*미도래(?=[ )\].,]|$)','정해진 사용 기간이 아직 지나지 않음'),
    (r'해당자에한',r'해당자에\s*한(?:함|합니다)(?=\.|$)','해당하는 사람에게만 적용돼요'),
    (r'기재',r'기재해야\s*해요','적어야 해요'),
    (r'기재',r'기재하세요','적으세요'),
    (r'미제출|제출하지',r'(서류|신청서|증명서|보고서|동의서)\s*미제출\s*시(?=\s|,|$)',r'\1를 내지 않으면'),
    (r'미신청|신청하지',r'미신청\s*시(?=\s|,|$)','신청하지 않으면'),
    (r'신청자격',r'신청\s*자격을\s*충족해야','신청 조건에 맞아야'),
    (r'(?:기준|요건|조건)',r'(기준|요건|조건)을\s*충족하지\s*않으면',r'\1에 맞지 않으면'),
    (r'(?:기준|요건|조건)',r'(기준|요건|조건)을\s*충족해야',r'\1에 맞아야'),
    (r'(?:해당하는자|해당자)',r'해당하는\s*자(?=만|에게|의|[ ,.])','해당하는 사람'),
    (r'미발급',r'카드\s*미발급\s*여부와\s*관계없이','카드를 발급받았는지와 상관없이'),
    (r'신분증',r'신분증을\s*지참하고','신분증을 가지고'),
    (r'거부',r'지원을\s*거부한','지원을 받지 않겠다고 한'),
    (r'대조',r'명단을\s*대조해','명단을 서로 비교해'),
    (r'수혜|지원받|지원',r'이미\s*지원받는','이미 지원을 받는'),
    (r'전액',r'전액을\s*지원해요','전체 금액을 지원해요'),
    (r'일괄지급',r'일괄\s*지급해요','한꺼번에 지급해요'),
    (r'선정여부',r'선정\s*여부를\s*확인','뽑혔는지 확인'),
    (r'유의',r'유의하여|유의해(?=\s)','주의해서'),
    (r'공휴일|토요일|일요일',r'제외하고(?=\s)','빼고'),
]
RULES=[(re.compile(a),re.compile(r'(?<![가-힣A-Za-z0-9])(?:'+b+r')'),c) for a,b,c in PATTERNS]

def simplify_checked(text,source):
    # A rule applicable to one sentence must never cross an exception or a quote.
    if len(text)>5000:return text
    if PROTECTED.search(text) or PROTECTED.search(source):return text
    src=compact(source)
    for anchor,pattern,plain in RULES:
        if anchor.search(src):text=pattern.sub(plain,text)
    return text

# Supplement official names that should remain searchable in the notice.
# Narrow contextual gates avoid rewriting multi-sense terms and everyday words.
GLOSSES=[
 ('무주택세대구성원',r'모집|임대|신청|입주','신청자와 주택 규정에서 같은 세대로 보는 사람 중 집을 가진 사람이 없어야 해요.'),
 ('성년자',r'신청|자격|입주|대상','법에서 어른으로 인정하는 나이가 된 사람이에요.'),
 ('기준 중위소득',r'지원|신청|가구|%','정부가 복지 지원 대상을 정할 때 쓰는 소득 기준이에요. 가구원 수에 따라 금액이 달라요.'),
 ('중위소득',r'가구|%|기준','가구를 소득이 적은 순서로 늘어놓았을 때 한가운데에 있는 가구의 소득이에요.'),
 ('체납',r'보험료|세금|세액|요금|과태료','내야 할 돈을 정해진 날까지 내지 못한 상태예요.'),
 ('기준일',r'신청|대상|자격|날짜','조건에 맞는지 판단할 때 기준으로 삼는 날이에요.'),
 ('신청인',r'대리인|본인|가족','신청하는 사람이에요.'),
 ('본세',r'재산세|지방세|세금','다른 세금이나 추가로 붙는 금액을 빼고, 원래 매긴 세금이에요.'),
 ('내구연한',r'품목|물품|제품|기기|장비','물건을 사용할 수 있도록 정해 놓은 기간이에요.'),
 ('폐문부재',r'반송|등기|우편|배달','문이 닫혀 있고 받을 사람이 없어 우편물을 전하지 못했다는 뜻이에요.'),
 ('수취인 불명',r'반송|등기|우편|배달','우편물을 받을 사람이 누구인지 확인하지 못했다는 뜻이에요.'),
 ('공시송달',r'통지서|반송|송달|공고','문서를 직접 전하기 어려워 그 내용을 공개해 알리는 절차예요.'),
 ('친권자',r'신청|접수|방문|동의','미성년 자녀를 보호하고 대신 결정할 법적 권한이 있는 사람이에요.'),
 ('소득인정액',r'선정|조사|재산|소득기준','지원을 결정할 때 소득과 재산을 기준에 따라 돈으로 계산한 금액이에요.'),
 ('구비서류',r'신청|방문|접수|제출','미리 준비해야 하는 서류예요.'),
 ('관할',r'사무소|센터|세무서|시청|군청|구청|공단|지사','그 지역이나 일을 맡아서 처리한다는 뜻이에요.'),
 ('중복 수혜',r'지원|혜택|사업|급여','둘 이상의 지원을 함께 받는다는 뜻이에요.'),
 ('이의신청',r'결정|결과|통지|처분','결정에 동의하지 않아 다시 살펴봐 달라고 요청하는 일이에요.'),
]
def contextual_term(source,term,cue):
    from term_matching import matches_term
    if term=='중위소득' and '기준중위소득' in compact(source):return False
    parts=re.split(r'[\n!?。;]|(?<=[다요음함])\.(?=\s|$)',source)
    return any(matches_term(s,[term]) and re.search(cue,compact(s)) for s in parts)

def reading_aids(clause,source,refs):
    if not source or clause.get('state')!='generated' or clause.get('review_failure'):return
    text=clause['text']
    notes=clause['reading_notes']
    # Keep the first contextual explanation of an identical numeric bound.
    seen_bounds=set()
    unique=[]
    for note in notes:
        key=compact(note['term'])
        if re.fullmatch(r'(?:만)?\d+세(?:이상|이하|미만|초과)',key):
            if key in seen_bounds:continue
            seen_bounds.add(key)
        unique.append(note)
    notes[:]=unique
    caution=shared_age_note(text,source)
    if caution:
        notes.insert(0,dict(term='나이 조건',explanation=caution,origin='age_scope',
                            sources=clause.get('direct_sources') or clause['sources']))
    seen={compact(n['term']) for n in notes}
    for ref in refs:
        if ref.get('role')=='keep_original_name':
            seen.update(compact(t) for t in [ref.get('term',''),*(ref.get('aliases') or [])] if t)
    def add(term,easy,origin):
        name=compact(term)
        if any(name in other or other in name for other in seen if other):return
        # Keep warnings. A generic percentage definition must not displace
        # the meaning of an eligibility term. The bound stays in the body.
        if sum(n.get('origin')!='age_scope' for n in notes)>=3:
            generic=next((n for n in reversed(notes) if n.get('origin')=='numeric_boundary_rule' and '%' in n['term']),None)
            if not generic or origin!='context_gloss':return
            notes.remove(generic)
        notes.append(dict(term=term,explanation=easy,origin=origin,sources=clause.get('direct_sources') or clause['sources']))
        seen.add(name)
    # Written thousand-won amounts are explained separately. Do not change
    # the original number, its bound, or its period/person qualification.
    if not re.search(r'https?://|www\.',text):
        amount=re.compile(r'(?<![\d.,만억천])([1-9]\d{0,2})\s*천\s*원')
        for m in amount.finditer(text):
            if not any(v[1]==m[1] and not re.search('[억만천]\\s*$',source[:v.start()]) for v in amount.finditer(source)):continue
            if re.search('[억만천]\\s*$',text[:m.start()]):continue
            add(m[0],f'{int(m[1])*1000:,}원과 같은 금액이에요.','numeric_unit_rule')
    for term,context,meaning in GLOSSES:
        token=r'\s*'.join(map(re.escape,compact(term)))
        pattern=r'(?<![가-힣])'+token+r'(?=$|[^가-힣]|은|는|이|가|을|를|에|로|와|과|의|인|해요|합니다|하는|구역)'
        if not re.search(pattern,text) or not contextual_term(source,term,context):continue
        if re.search(token+r'\s*(?:즉|이?란|[:：]|\(이하)',text):continue
        add(term,meaning,'context_gloss')

def shared_age_note(text,source):
    """Do not distribute a shared age modifier across an abbreviated list."""
    pattern=r'(?<![가-힣0-9])((?:만\s*)?\d{1,3}\s*세\s*(?:이상|이하|미만|초과))\s*([가-힣]{2,12})(?:\([^()\n]{1,28}\))?\s*[‧·ㆍ/]\s*([가-힣]{2,12})(?=[\s,;.)]|$)'
    for m in re.finditer(pattern,source):
        age,left,right=m.groups()
        if not all(compact(w) in compact(text) for w in m.groups()):continue
        if not all(re.search(r'자$|인$|생$|계층$|가구$|주민$|부모$|세대$|회원$|청년$|아동$|노인$',word) for word in (left,right)):continue
        if left==right or re.search(r'모두|각각|공통|둘 다|한해|한정|관계없이|무관',source[m.start():].split('\n')[0]):continue
        if re.search(re.escape(compact(age))+re.escape(right),compact(source)):continue
        age=re.sub(r'(만)?\s*(\d+)\s*세\s*(이상|이하|미만|초과)',lambda x:('만 ' if x[1] else '')+x[2]+'세 '+x[3],age)
        return f'{right}에도 {age} 조건이 붙는지는 이 문장만으로 분명하지 않아요. 신청 전에 담당 기관에 확인해 주세요.'
