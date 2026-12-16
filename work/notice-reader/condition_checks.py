"""Local consistency alarms on the linked evidence only, never on RAG text."""
import re

def compact(t):
    return re.sub(r'\s+', '', t)

def rate_pairs(t):
    # Only bind adjacent, explicitly related values. Never zip lists of numbers.
    return set(re.findall(r'(?<![\d.])(\d+(?:\.\d+)?)%(?:이상|이하|미만|초과)?(?:인|즉|에해당하는)?[（(=:：](\d+(?:\.\d+)?만?원)',t.replace(',','')))

def documents(t):
    # Preserve distinct document names even in abbreviated paired forms.
    t=re.sub(r'등[ㆍ·‧․/](?:주민등록표)?초본','등본 초본',t)
    t=re.sub(r'가족[ㆍ·‧․/]혼인관계증명서','가족관계증명서 혼인관계증명서',t)
    return set(re.findall(r'등본|초본|[가-힣]{2}관계증명서|소득금액증명서|납세증명서|재직증명서|장애인증명서|공인인증서|공동인증서|기본증명서',t))

# Compare explicit alternatives in the source itself. A retrieved example
# cannot trigger an alarm. Skip mixed/negative cases where direction is unclear.
MONTHS=(r'(?<![가-힣])전\s*월(?!\s*(?:세|대비|세금))|(?:바로\s*)?전\s+달(?=에|의|은|을|부터|까지|\W|$)|지난\s*달',
        r'(?<![가-힣])익\s*월|(?<!다)다음\s*달|한\s*달\s*뒤',
        r'익\s*익\s*월|다다음\s*달|(?:두|2)\s*(?:달|개월)\s*(?:뒤|후)')
def timing_errors(source,text):
    a,b=compact(source),compact(text)
    errors=[]
    if re.search('우편|등기|우체국',a) and re.search('소인분|도착분|소인까지|도착까지',a):
        if not re.search('불인정|무효|아니|아닌|제외|않|불가',a):
            if '소인' in a and '도착' not in a and not re.search('소인|우체국(?:의)?(?:날짜)?(?:도장|직인)|우편(?:물)?에.{0,10}도장',b):
                errors.append('우체국 소인 날짜가 기준인지 확인해 주세요.')
            elif '도착' in a and '소인' not in a and not re.search('도착|도달|받은날|받아야|전달된|전해진',b):
                errors.append('접수처에 도착한 날짜가 기준인지 확인해 주세요.')
    # Restrict the source to unmistakable administrative month names.
    if re.search(r'(?<![가-힣])(?:익익월|익월|전월)(?!\s*세)',source) and not re.search('아닌|아니|대비|전월세',a+b):
        def offsets(t):
            t=re.sub(r'익\s*익\s*월','익익월',t)
            return {i for i,p in enumerate(MONTHS) if re.search(p,t)}
        old,new=offsets(source),offsets(text)
        if old and new and old-new:
            errors.append('기준이 되는 달에서 몇 달 전이나 뒤인지 확인해 주세요.')
    return errors

def relation_errors(source,text):
    a,b=compact(source),compact(text)
    if a==b:return []
    errors=timing_errors(source,text)
    for rate,amount in sorted(rate_pairs(b)-rate_pairs(a)):
        if any(y==amount and x!=rate for x,y in rate_pairs(a)):
            errors.append(f'{amount}에 연결한 {rate}% 기준이 원문과 달라요.')
    missing=documents(a)-documents(b)
    if missing:errors.append('서류 이름을 빠짐없이 확인해 주세요. '+', '.join(sorted(missing)))
    for pattern,match,msg in (
        (r'우선(?:적으로)?(?:공급|선발|선정|배정|지원|배분)',r'우선|먼저|앞서|순위','먼저 뽑거나 지원하는 기준이 빠졌어요.'),
        (r'월평균',r'월평균|(?:한달|달마다|매달|한개월)(?:에|의|동안)?평균|평균(?:한달|월)','한 달 평균인지 확인해 주세요.'),
        (r'(?:할|될|시행|실시|선발|지급|지원|개최|발표|접수)예정',r'예정|계획|하려고|할생각|할방침|하려해|하려합니다|할거|할것|될것','예정된 일을 확정된 일로 설명했는지 확인해 주세요.'),
        (r'(?:방안|여부|도입|확대|적극)(?:을|를)?(?:적극)?검토(?:중|$|[.,])',r'검토|살펴|논의|고려|고민|정해지지','아직 검토 중인지 확인해 주세요.'),
        (r'횟수(?:와|에)?(?:관계없이|상관없이|제한없)',r'횟수|몇번|여러번|몇차례|얼마든지|몇번이든|무제한','횟수 제한이 없다는 내용이 빠졌어요.'),
        (r'로만가능',r'로만|만가능|에서만|만할수|에만|한해|만바꿀|만돼|만됩|만할|만신청|한정|밖에','허용되는 범위가 한정되어 있어요.'),
    ):
        if re.search(pattern,a) and not re.search(match,b):errors.append(msg)
    # Relative timing is evidence. A conjunction does not prove an end date.
    if (re.search(r'(?:게재|공고|게시|공개)(?:하여|해|하고|하며)',a)
        and not re.search(r'(?:게재|공고|게시|공개)(?:한|된|가끝난|종료)?(?:뒤|후|이후|다음)',a)
        and re.search(r'(?:게재|공고|게시|공개)(?:한|된|가끝난|종료)(?:뒤|후|이후|다음)',b)):
        errors.append('원문에 없는 순서를 덧붙였는지 확인해 주세요.')
    # The source may itself be ambiguous. Do not guess which application is waived.
    if (re.search(r'동의.{0,80}(?:추가신청|재신청)(?:은|이)?(?:불필요|필요없)',a)
        and re.search(r'(?:[,.]|다면|경우|므로|면)(?:다시신청|재신청|추가로신청)(?:하지않아도|할필요|은필요)',b)
        and not re.search(r'불분명|분명하지|확인해|확인이필요|명확하지',b)):
        errors.append('다시 신청하지 않아도 되는 대상이 무엇인지 확인하고 원문이 모호하면 구분해서 알려 주세요.')
    # The base amount needs its owner close by when more than one total is possible.
    for owner,base in re.findall(r'(?:해당|각)([가-힣]{2,12}?)의(총매출|총소득|전체매출|총사업비|전체예산)',a):
        if base in b and not re.search(r'(?:'+re.escape(owner[-2:])+r'|해당|그|같은)(?:의|별)?'+base,b):
            errors.append(f'{base} 기준이 누구 또는 무엇에 해당하는지 바로 앞에 밝혀 주세요.')
    if (re.search(r'적격자(?:를)?(?:선발|선정|채용)',a) and re.search(r'(?:신청한사람|지원자|응시자|신청자)(?:는|은).{0,100}?(?:사람|대상자|적격자)(?:으)?로(?:뽑|선발|선정)',b)
        and not re.search(r'중에서|가운데|골라|가려|통과한|합격한',b)):
        errors.append('지원자 중 자격에 맞는 사람을 가려 뽑는다는 뜻을 확인해 주세요.')
    # A second unrelated "or" cannot justify dropping a document/channel.
    # Separate electronic mail from post. The slash used to concatenate
    # independent form labels is not a choice between ways of applying.
    channel_text=re.sub(r'전자우편|e-?mail|이메일','이메일',a,flags=re.I)
    for term,aliases in (('팩스',r'팩스|fax'),('우편',r'(?<!전자)우편|우체국|편지'),('이메일',r'전자우편|이메일|e-?mail|메일'),('방문',r'방문|직접가|직접오|찾아'),('온라인',r'온라인|인터넷|누리집|홈페이지|웹사이트'),('기초생활수급자',r'기초생활수급자|기초생활보장수급자')):
        if term not in channel_text:continue
        method_list=r'팩스|우편|이메일|온라인|방문|등기|인터넷|전화|접수|누리집|문자|홈페이지'
        # Be conservative for explicit prose, including lists ending in
        # '제출', '신청' and binary conjunctions without other channel names.
        chain=re.search(r'(?:또는|혹은|및|[·ㆍ‧․/])'+term+'|'+term+r'(?:또는|혹은|및|[·ㆍ‧․/])',channel_text)
        if term=='이메일' and chain and '/' in chain[0] and not re.search(r'(?:'+method_list+')/이메일|이메일/(?:'+method_list+r')|이메일(?:로|접수|제출)|(?:신청|접수|제출)방법',channel_text):
            chain=None
        if term=='기초생활수급자' or chain:
            if not re.search(aliases,b.replace('전자우편','이메일') if term=='우편' else b,re.I):errors.append(f'원문에 나온 {term} 항목이 빠졌는지 확인해 주세요.')
    # A linked assertion about a specific action, not a negation elsewhere.
    for action in ('면제','생략','제출','신청','신고','납부','갱신','반납','등록'):
        pattern=action+r'(?:을|를)?할필요(?:가|는)?(없지않|없|있|하지않|$|[.。])'
        def directions(s):
            return {v not in ('없','하지않') for v in re.findall(pattern,s)}
        left,right=directions(a),directions(b)
        if left and right and left.isdisjoint(right):
            errors.append(f'{action}할 필요가 있는지에 대한 설명이 원문과 반대예요.')
    return errors
