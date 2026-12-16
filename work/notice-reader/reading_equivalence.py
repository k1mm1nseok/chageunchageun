"""Recover typed evidence, never a set of disconnected matching digits."""
from datetime import date
import re

def short_calendar(text):
    # Two explicit Korean month/day fields after a full dated start.
    # Right-hand decimals in money, scores and percentages are not dates.
    if '~' not in text and '∼' not in text and '～' not in text:return text
    def end(m):
        start,year,m1,d1,join,m2,d2=m.groups()
        try:
            l=date(int(year or 2000),int(m1),int(d1))
            r=date(int(year or 2000),int(m2),int(d2))
        except ValueError:return m[0]
        if l>r:return m[0]
        return start+join+f'{m2}월 {d2}일'
    return re.sub(r'(?<![\d.])((?:((?:19|20)\d{2})년[ \t]*)?(\d{1,2})월[ \t]*(\d{1,2})일)([ \t]*[~∼～][ \t]*)(\d{1,2})\.[ \t]*(\d{1,2})[ \t]*일(?![자정])',end,text)

def not_clock(m):
    # '3 시상 내역', '7 시설물', '6 시범사업', '2 시민' and
    # '3. 시행일' are indexed nouns. '7시 정각' is a time.
    s=m.string[m.end():m.end()+8]
    return bool(re.match('상|설|공|범|행|험|민|내|점|장|청|군|대|기|각표|계|도|도별|스템|무|재|료|행령|비|책|립|리|외|용|간',s))

def printed_url_entries(t):
    """Do not eat Korean particles or a *matching* closing delimiter.
    A path, query, fragment, an internal comma and a balanced pair of
    parentheses are significant. Never match a URL by a shared prefix.
    """
    if not re.search('https?://',t):return set()
    out=set()
    for match in re.finditer(r'https?://[^\s<>「」“”"]+',t):
        v=match[0]
        if re.fullmatch(r'[ -~]+(?:로|으로|에서|에|이에요|예요|입니다|를|을|과|와|은|는|이|가|에요|에서도)[.。]?',v) or ')' in v:
            v=re.sub(r'(?<=[A-Za-z0-9_=/~#%.\-)])(?:로|으로|에서|에|이에요|예요|입니다|를|을|과|와|은|는|이|가|에요|에서도)[.。]?$','',v)
        # Paired punctuation belongs to the sentence only when it wraps the address.
        v=v.rstrip('。')
        if v.endswith('.') and (not v.endswith('..')):v=v[:-1]
        for a,b in [('(',')'),('[',']'),('（','）')]:
            if match.start() and t[match.start()-1]==a and v.endswith(b) and v.count(b)==v.count(a)+1:v=v[:-1]
        out.add(v)
    return out

def explicit_title_pieces(text,spans,keys,units):
    """A leading printed academic session or branded service may scope a
    decision. Copy it to the citation only when it literally starts BOTH
    strings and is the only prefix in the same page's heading. Do not
    lend a heading digit to a date, a price, an age or an unrelated rule.
    """
    pages={s['page']for s in spans}
    if pages!={1} or not re.match(r'\s*(?:\d|[가-힣]{2,12}(?:시|군|구|도)\s+\d)',text):return []
    strip=lambda x:re.sub(r'\s+','',x)
    t=strip(text)
    from heading_scope import good
    quotes=strip(''.join(s['quote']for s in spans))
    if len(t)<14 or not re.search(r'\d',t[:12]):return []
    candidates=[]
    for n,k in enumerate(keys[:3],1):
        unit=units[k]
        if not good(unit) or unit.get('kind') not in ('text','section_heading'):continue
        for line in unit['text'].strip().splitlines()[:2]:
            q=strip(line)
            if not 8<=len(q)<=52 or not re.fullmatch(r'[가-힣a-zA-Z0-9()·+‐\-]{8,52}',q) or q in quotes:continue
            if not re.fullmatch(r'(?:20[0-9]{2}학년도(?:제?\d학기)?|20[0-9]{2}년(?:도)?(?:제?\d{1,2}차)?)(?:[가-힣]{3,25}(?:관|소|센터|사업|행사|운영|과정|제도|강좌|사업단|서비스|공모전|모집|대회|계획))',q):continue
            if not t.startswith(q):continue
            from fact_checks import numbers
            if numbers(t[len(q):])-numbers(' '.join(s['quote']for s in spans)):continue
            if not re.match(r'비|에|의|은|는|이|가|합격|입사|이용|수강|신청|기간|등록|대상|지원|선정|참여|참가|환불|가상계좌',t[len(q):]):continue
            candidates.append(dict(i=n,q=line.strip()))
    return candidates if len(candidates)==1 else []

def same_hours(a,b):
    """Allow a common opening/closing clock pair across a date range
    only if the very same ordered dates and clocks are printed together.
    Does not collapse a different start date or attach isolated digits.
    """
    day=r'(?:(\d{4})년\s*)?(\d{1,2})월\s*(\d{1,2})일\s*(?:\([월화수목금토일](?:요일)?\)|[월화수목금토일]요일)?'
    clock=r'(\d{1,2}):(\d{2})'
    period=day+r'\s*[~∼～]\s*'+day+r'\s*(?:(?:[가-힣]{1,9}\s*)?(?:가능|운영|접수|이용|납부|입장)\s*(?:시간|시각)?\s*[:：]?\s*)?'+clock+r'\s*[~∼～]\s*'+clock
    def pairs(t):
        for m in re.finditer(period,t):
            y,mo,d,yy,mm,dd,h,i,j,c=[int(x or '0') for x in m.groups()]
            if yy and y!=yy or not (0<=h<=j<=24 and i<60 and c<60):continue
            try:
                if date(y or 2000,mo,d)>=date(y or 2000,mm,dd):continue
            except ValueError:continue
            yield y,mo,d,mm,dd,h,i,j,c
    common=set(pairs(a))&set(pairs(b))
    return {(mm,d,h,i) for _,_,_,mm,d,h,i,_,_ in common}
