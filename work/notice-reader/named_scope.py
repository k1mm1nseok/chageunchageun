"""Resolve the intake/benefit edition independently of the date of a
payment, application or birth. The local heading must name the programme.
Years appearing on the same page by chance cannot back a statement.
"""
import re
from heading_anchors import norm,eligible


_NAME_START=re.compile(r'^(?P<year>(?:19|20)\d{2})(?:[ \t]*년[ \t]*|[ \t]+)(?P<subject>[가-힣a-zA-Z][가-힣A-Za-z· ]{2,42}?)(?:은|는|에는|에선|에서는)(?=\s)')
_EDITION=re.compile(r"[「『〈“‘'\"]((?:19|20)\d{2}(?:[ \t]*년[ \t]*|[ \t]+)[가-힣A-Za-z][가-힣A-Za-z· ]{2,42})[」』〉”’'\"](?:(?:을|를|의|이|가)?[ \t]*(?:안내|모집|개최|신청|운영|접수|신설|진행|시작|실시))")
_INTRO=re.compile(r'^[▣◈○□•■\s]*([가-힣A-Za-z][가-힣A-Za-z· \t]{3,40}?)(?=\s*(?:이?란(?:\?|[ \n])|소개[ \n]|안내(?:$|\s)))')
_IGNORED=re.compile(r'예시|예를|마감한|지난해|참고사례|비교|작년|과거|옛날|종전|기존|가상|가령|이전|개정전|기산|산출|출처|미정|시행전|예정|공고일현재')
_SUPPORT=re.compile(r'^(?:[※●•○□■*]\s*)?(?:지원|이용|수강|운영|지급|활동|교육|혜택)\s*(?:기간|시기|시작일)\s*(?:[:：]\s*)?.{0,26}?(?<!\d)((?:19|20)\d{2})년\s*(?:1[012]|0?[1-9])월\s*부터\s*(?:지원|제공|지급|이용|운영|실시|수령|사용|활동|개시|교육)')
def _safe(u):
    return eligible(u) and not any(u.get(x) for x in ('ambiguous_panel','unresolved_columns','unreadable_page','example_only','example_context','printed_dispute','ocr'))
def _domain(u):
    return (u['page'],u.get('column'),u.get('section_owner'),u.get('article'))

def _title(match,positions,keys,units):
    low=positions[0];first=units[keys[low]]
    domain=_domain(first)
    if not all(_safe(units[keys[j]])for j in positions):return
    targets=[];names=set()
    for i in range(0,min(len(keys),low+1)):
        u=units[keys[i]]
        if _domain(u)!=domain or not _safe(u):continue
        raw=u['text']
        for m in _EDITION.finditer(raw):
            stem=norm(m[1])
            if stem[4:].removeprefix('년')!=norm(match['subject']):continue
            names.add(stem[:4])
            if not norm(match[0]).startswith(stem) or _IGNORED.search(norm(raw)):continue
            if (low-i<=1 or (i<3 and low<10 and u['page']==1)) and i not in positions:
                targets.append([dict(i=i+1,q=m[1])])
    if len(targets)==1 and names=={match['year']}:return targets[0]
    if names:return
    # A framed explanation of a single programme: definition -> audience
    # -> exact start of provision. This is never a licence for putting
    # that year on a deadline or publication date.
    if len(positions)!=1 or low+1>=len(keys) or not match[0].startswith(match['year']+'년'):return
    if not re.match('^[•※□■○\\s]*(?:지원|이용|신청|참여|수강|교육)대상',first['text'].strip()):return
    if _IGNORED.search(norm(first['text'])):return
    heading=[]
    for j in range(max(low-3,0),low):
        z=units[keys[j]]
        if _domain(z)!=domain or not _safe(z):
            if heading:return
            continue
        h=_INTRO.match(z['text'])
        if h:
            if norm(h[1])!=norm(match['subject']):return
            heading.append(dict(i=j+1,q=h[1]))
        elif heading and (len(norm(z['text']))>22 or re.search(r'\d|대상|조건',z['text'])):return
    if len(heading)!=1:return
    z=units[keys[low+1]]
    if _domain(z)!=domain or not _safe(z) or _IGNORED.search(norm(z['text'])):return
    lines=z['text'].splitlines()
    dates=[(line,m[1])for line in lines if (m:=_SUPPORT.search(line.strip()))]
    if len(dates)!=1 or dates[0][1]!=match['year'] or len(dates[0][0])>92:return
    if len(re.findall(r'(?:19|20)\d\d',z['text']))!=1:return
    return heading+[dict(i=low+2,q=dates[0][0].strip())]

def support(text,spans,keys,units,core):
    if not spans or not (m:=_NAME_START.match(text)):return text,spans
    refs=sorted({keys.index(z['id'])for z in spans})
    if len({units[keys[i]]['page']for i in refs})>2:return text,spans
    proof='\n'.join(z['quote']for z in spans)
    if m['year'] in proof:return text,spans
    ext=_title(m,refs,keys,units)
    if not ext:return text,spans
    # The full title may disambiguate the name but cannot stamp a year
    # onto a second, relative recruitment date. Preserve the actual "지난".
    rest=text[m.end():]
    if m['year'] in rest:
        if rest.count(m['year'])!=1 or len(ext)!=1:return text,spans
        stamp=re.search(r'(?<!\d)'+m['year']+r'년\s*((?:1[0-2]|0?[1-9])월\s*(?:[12]\d|3[01]|0?[1-9])일)',rest)
        if not stamp or '지난'+norm(stamp[1]) not in norm(proof):return text,spans
        if re.search(r'(?:작년|전년|내년|과거|다음해|연도|이듬해|(?:19|20)\d\d년|[\x27’‘]\d\d)',norm(proof)):return text,spans
        rest=rest[:stamp.start()]+'지난 '+rest[stamp.start(1):]
    from fact_checks import check_facts
    # Context pieces may also contain other unrelated quantities.
    # Even if we add their citations, those quantities are not new evidence.
    if check_facts(rest,proof) or core.numeric_crosscheck(rest,proof):return text,spans
    pieces=core.original_spans(ext,keys,units)
    if len(pieces)!=len(ext):return text,spans
    if len(ext)==2:
        date_text=re.search(r'((?:19|20)\d{2})년\s*(1[012]|0?[1-9])월\s*부터\s*지원(?=\s*(?:[.）)]|$))',ext[1]['q'])
        if not date_text or date_text[1]!=m['year']:return text,spans
        revised=f'{date_text[1]}년 {int(date_text[2])}월부터 지원하는 '+text[m.start('subject'):]
        return revised,spans+pieces
    return text[:m.end()]+rest,spans+pieces
