"""Relate times and permissions to a named event, not just a numeral.
Never compute an eligibility threshold or replace a stated weekday.
"""
import re,datetime
from fact_checks import normalize,dates
import source_context

def printed_calendar(source,text):
    """Only leave out an unprinted *added* weekday if the unambiguous
    printed date is the same, the label agrees with the calendar, and
    there isn't another printed day matching this reference. A wrong
    or ambiguous day remains an issue for validation.
    """
    if not source_context._WEEK.search(text):return text
    src=normalize(source)
    all_years={int(y) for y in re.findall(r'(?<!\d)((?:19|20)\d{2})년',src)}
    printed={(int(m or 0),int(d)) for _,m,d,_,_ in source_context._WEEK.findall(src)}
    found=dates(src)
    def keep(m):
        if not m[2]:return m[0]
        mo,day=int(m[2]),int(m[3])
        if (mo,day) in printed or (0,day) in printed:return m[0]
        years={y for y,j,k in found if (j,k)==(mo,day)}
        if not years or None in years and len(all_years)!=1:return m[0]
        if None in years:years=(years-{None})|all_years
        if len(years)!=1:return m[0]
        year=next(iter(years))
        if m[1] and int(m[1])!=year:return m[0]
        try:d=datetime.date(year,mo,day)
        except ValueError:return m[0]
        if source_context.day_name(d)!=(m[4]or m[5]):return m[0]
        return m[0][:m.end(3)-m.start()+1]
    return source_context._WEEK.sub(keep,text)

def compact_contacts(s):
    # Whitespace either side of printed hyphens or directly following
    # @ is a PDF layout artefact. No concatenation of separate numbers.
    s=re.sub(r'(?<!\d)(\d{2,4})[ \t]*-[ \t]*(\d{3,4})[ \t]*-[ \t]*(\d{4})(?!\d)',r'\1-\2-\3',s)
    s=re.sub(r'(?<!\d)(\d{4})[ \t]*-[ \t]*(\d{4})(?!\d)',r'\1-\2',s)
    return re.sub(r'(?<=[\w.+\-])@[ \t]+(?=[\w.-]+\.[a-zA-Z]{2,}\b|[\w.-]+\.[a-zA-Z]{2,}[가-힣])','@',s)

def flat(s):return re.sub(r'\s+','',s)
# These are common relations in Korean, not a dictionary of program names.
_ANCHOR=re.compile(r'(?:(?P<label>[가-힣]{2,14}?)\s*)?(?P<kind>개최|시행|시작|실시|진행|종료|접수|신청|등록|발급|제출|도착|개시|마감)(?:한\s*날|하는\s*날|일자|일|하는\s*날짜)?\s*(?:로부터|을\s*기준으로|기준|에서)?\s*(?P<n>\d+)\s*(?P<u>개월|영업일|근무일|주일|일|주|달|시간|년)\s*(?P<when>이전|이후|전|후|이내|안에)')
def rels(t):
    for m in _ANCHOR.finditer(t):
        tag=m['label'] or ''
        if tag in ('반드시','최소','또는','부터','예정','원칙','기준','다만','해당'):tag=''
        how={'주일':'주','달':'개월'}.get(m['u'],m['u'])
        when={'이전':'전','이후':'후','안에':'이내'}.get(m['when'],m['when'])
        yield tag,m['kind'],(int(m['n']),how),when
def relative_issues(source,text):
    from clause_links import logic_issues,direction
    import condition_links
    errors=meaning_edges(source,text)+logic_issues(source,text)+direction(source,text)+condition_links.compare(source,text)
    if not re.search(r'\d\s*(?:주일?|일|개월|시간|영업일|근무일)\s*(?:이?[전후]|이내|안에)',text):return errors
    orig=list(rels(source))
    for label,kind,delta,when in rels(text):
        same=[(l,k,w) for l,k,d,w in orig if d==delta]
        if not same:continue
        if when not in {v[2] for v in same} and when in ['전','후'] and any(w in ['전','후'] for _,_,w in same):
            errors.append('기한이 어느 날보다 앞인지 뒤인지 원문과 달라요.')
        if kind not in [k for _,k,_ in same] and kind not in flat(source):
            errors.append('신청일이나 발급일 등 기준이 되는 날을 다시 확인해야 해요.')
        if not label or label+kind in flat(source):continue
        if kind in ['개최','시작','종료','실시','시행','진행','개시'] and label not in flat(source) and any(k==kind for _,k,_ in same):
            errors.append('기한의 기준이 되는 행사나 절차 이름을 근거에서 찾지 못했어요.')
    return errors

_HEAD=re.compile(r'^(?:[■▪•□○◎▶※◇▷▸◆*‣\-◦]\s*)?(?:[가-힣\s]{0,12}?(?:일\s*시|기\s*간|시\s*간|기\s*한|일\s*정|날\s*짜|일\s*자|마\s*감))[ \t]*[:：][ \t]*.+$')
def isolated_when(t):
    """Standalone, named date before a table header. Return the exact
    printed line, retaining calendar labels, time ranges and qualifiers.
    """
    match,sep,rest=t.strip().partition('\n')
    if not sep or len(match)>116 or not _HEAD.fullmatch(match):return
    if not re.search(r'\d+[./년월:]|\d+ *시',match):return
    if re.search(r'[,，(/~∼～\-이나및또는별]$|부터$|까지의$|(?:신청|지급|납부|참가|입장)할?$',match.strip()):return
    header=rest.splitlines()[0].strip()
    if re.match(r'(?:※|단|다만|또는|이후|기간|예외|일부|제외|평일|주말|일요일|연장|단축|시간|변동|기준|대상자|\d)',header):return
    if len(re.split(r'[ \t]{2,}',header))<2 or len(header)>130 or not re.search('[가-힣]',header):return
    if re.search(r'[,()~:：※/\d]|제외|반드시|에\s*한|조건|경우|까지|부터|불가|적용',header):return
    return match.strip()

# Only compare explicitly *attributed* days. A number shared by two
# different events does not establish that they happen on the same date.
_MILESTONE=re.compile(r'(?P<v>수거|배출|폐기|발송|도달|수령|접수|지급|신청|제출|발표|추첨|행사|교육|예약|계약|채용|공급|이용|참가|심의|회의|통보|발급|취소|선정|입주|반납|대여|면접|필기|심사|납부|운행|검사|검진|공고)(?:하는|한|할|하는데기준이되는|하려는|가있는|를하는|이있는|개최)?(?:일자?|날짜?)(?:부터|기준|로부터|보다|[:：])?(?P<x>\d+)(?P<u>영업일|근무일|개월|주일|주|년|일|달|시간)(?P<w>이전|이후|전|후|이내|안에)')
_REGULAR=re.compile(r'(?P<v>수거|배출|퇴실|입실|개장|폐장|휴관|운영|접수|배송|발송|도착|진료|휴진|신청|수강|교육|납부|수령|반납)(?:하는|한)?(?:요일|일시?|날짜?|시간|기간)?(?:은|는|이|가|을|시각|별로|[부서지동장별]*로|준수|[(（]|[:：]){0,5}(?P<list>[월화수목금토일](?:요일)?(?:[·ㆍ,∙/및과와][월화수목금토일](?:요일)?){1,6})')
def day_pairs(text):
    for m in _REGULAR.finditer(text):
        yield m['v'],frozenset(re.findall('[월화수목금토일]',m['list'].replace('요일','')))

def meaning_edges(source,text):
    a,b=flat(source),flat(text)
    errors=[]
    if '요일'in b or re.search('[월화수목금토일][·ㆍ,∙/]',b):
        week=list(day_pairs(a))
        for tag,days in day_pairs(b):
            owners={owner for owner,calendar in week if calendar==days}
            if owners and tag not in owners and any({tag,v}in (
                {'수거','배출'},{'퇴실','입실'},{'발송','도착'},{'개장','폐장'},{'휴관','운영'},
                {'진료','휴진'},{'신청','수령'},{'신청','교육'},{'접수','교육'},{'신청','수강'}) for v in owners):
                errors.append('요일이 적혀 있는 활동 이름이 달라졌어요. 누가 하는 일인지 구분하세요.')
    if re.search(r'\d+(?:주|일|시간|달|개월|영업일|년)',b):
        offsets=lambda s:[(m['v'],m['x'],{'주일':'주','달':'개월'}.get(m['u'],m['u']),m['w'].replace('이전','전').replace('이후','후').replace('안에','이내'))for m in _MILESTONE.finditer(s)]
        times=offsets(a)
        for t,n,u,w in offsets(b):
            peers=[(p,x)for p,y,z,x in times if n==y and u==z]
            if (t,w)in peers:continue
            # Documents may explicitly put the application and reception
            # within one online step. Never equate postal or split stages.
            if (t=='신청' and ('접수',w)in peers and w=='이내' and
                re.search('접수당일|신청접수|접수신청',a) and not re.search('우편|발송|도착|소인|가접수|도달|사전신청',a)):
                continue
            if any(p==t and x!=w and x in ('전','후')and w in ('전','후')for p,x in peers):
                errors.append('기한의 앞과 뒤가 바뀌었어요.')
            if peers and not any(p==t for p,x in peers) and t+'일'not in a:
                errors.append('같은 기간이지만 다른 절차의 날짜에 붙었어요. 기준일을 확인하세요.')
            if t in ('행사','공연','교육','참가','입주') and t+'일'not in a and t+'개최'not in a:
                for r in re.finditer('개최일'+n+u+'(?:이)?'+w,a):
                    if re.search('(?:위원회|회의|심의|심사|의결|안건)',a[max(0,r.start()-27):r.start()]):
                        errors.append('심사하는 회의와 실제 일정이 구분돼요. 개최일의 주체를 바꾸지 마세요.')
    # Bare road + 우회 is ambiguous; never invent "avoid this road"
    # or "drive along this road" from a compact table heading.
    if '우회' in a:
        for m in re.finditer(r'([가-힣0-9]{2,18}(?:길|대로|로|거리|대교|터널|교차로))\s*(?:을|를)\s*(?:피해|우회)',text):
            name=m[1]
            if name+'우회' in a and not re.search(re.escape(name)+'(?:[을를]|구간통제|구간진입금지|통제|진입금지)',a):
                errors.append('우회 구간의 길을 피하는지 지나가는지 원문 표현으로 확인해 주세요.')
    # Being eligible for a reduction does not guarantee recovery of the
    # whole underlying cost. A literal fraction or express full coverage
    # in the source overrides this danger signal.
    if re.search('공제|환급|감면|지원|보전|보상|할인',a) and re.search(r'(?:낸|썼던|쓴|납부한|지출한|결제한|부담한|사용한|낸금액|낸돈|요금|가격|비용|매출|월급|월세)(?:만큼|(?:돈|금액|비용|요금|값)만큼|(?:돈|금액|비용)?(?:을|를)?(?:전부|고스란히|그대로|모두))[^.?!]{0,17}(?:돌려[받줘]|준다|줘요|돌려주|돌려드|줄이|줄여|빼줘|빼주|빼요|받을수|받아요|보상해|환불해|지원해)',b):
        actual='실비' in a and '실비제외'not in a and ('한도'not in a or ('최대'in b or '한도'in b))
        if not actual and not re.search('전액|전부|100%|모두돌려|납부한만큼|지출한만큼|납부액만큼|모두환급',a):
            errors.append('지원이나 공제 대상으로 인정받는 것과 전액을 받는 것은 달라요. 근거에 없는 정도를 빼세요.')
    return list(dict.fromkeys(errors))
