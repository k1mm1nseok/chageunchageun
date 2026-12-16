"""Evidence frames within one printed unit or a labelled panel of a page."""
import re,datetime
from collections import defaultdict
from source_matrix import proof_text
from fact_checks import normalize
def slim(t):return re.sub(r'[\s\x00\x01\u200b\uFEFF]','',t)
def flat(t):return ' '.join(t.split())
DATE=r'(?<!\d)((?:19|20)\d{2})년[ \t]*(\d{1,2})월[ \t]*(\d{1,2})일'
DOW=r'[ \t]*\(([월화수목금토일])(?:요일)?\)'
INTERVAL=re.compile(DATE+r'(?:[ \t]*\([월화수목금토일](?:요일)?\))?[ \t]*(?:[~∼～]|부터)[ \t]*(?:(?:((?:19|20)\d{2})년[ \t]*)?(\d{1,2})월[ \t]*)?(\d{1,2})일')
SHORT=re.compile(r'(?<![\d월])(\d{1,2})일'+DOW+r'(?=[ \t]*(?:\d{1,2}[:시]|오전|오후|[~∼～]|부터|까지|$))',re.M)
def day_name(d):return '월화수목금토일'[d.weekday()]
def time_context(raw):
    """Expand an explicitly dated subevent, never a relative duration.
    Require one same-month printed interval, one printed year, no competing
    month, matching day of week, in-range day and a time/event qualifier.
    """
    text=normalize(raw)
    if '(' not in text or not re.search(r'~|∼|～|부터',text):return text
    spans=list(INTERVAL.finditer(text))
    if len(spans)!=1 or len(set(re.findall(r'(?<!\d)(?:19|20)\d\d년',text)))!=1:return text
    a=spans[0];yr,mo,lo,eyr,em,hi=a.groups()
    year,month,lo,hi=map(int,(yr,mo,lo,hi))
    if int(eyr or year)!=year or int(em or month)!=month or lo>=hi:return text
    if any(int(mm)!=month for mm in re.findall(r'(?<!\d)(\d{1,2})월',text)):return text
    try:
        datetime.date(year,month,hi);datetime.date(year,month,lo)
    except ValueError:return text
    def replace(q):
        n=int(q[1])
        if not lo<=n<=hi or q.start()<a.start() or len(text[a.end():q.start()])>300:return q[0]
        if re.search('월[ \t]*$',text[:q.start()]) or re.search('마감[ \t]*일?[로부]*터[ \t]*$',text[:q.start()]):return q[0]
        if day_name(datetime.date(year,month,n))!=q[2]:return q[0]
        return str(year)+'년 '+str(month)+'월 '+q[0]
    return SHORT.sub(replace,text)
def date_conflicts(evidence):
    text=time_context(evidence)
    out=[]
    for hit in re.finditer(DATE+DOW,text):
        try:d=datetime.date(*map(int,hit.groups()[:3]))
        except ValueError:continue
        if hit[4]!=day_name(d):
            out.append(f'{d.year}년 {d.month}월 {d.day}일({hit[4]})')
    # A weekday at an explicitly bounded end date belongs to that
    # interval only. Never infer the end year across January or supply
    # dates for an unrelated short day elsewhere in the document.
    for a in INTERVAL.finditer(text):
        w=re.match(DOW,text[a.end():])
        if not w:continue
        yr,mo,lo,eyr,em,hi=a.groups()
        try:start=datetime.date(int(yr),int(mo),int(lo));end=datetime.date(int(eyr or yr),int(em or mo),int(hi))
        except ValueError:continue
        if end>=start and w[1]!=day_name(end):
            out.append(f'{end.year}년 {end.month}월 {end.day}일({w[1]})')
    return list(dict.fromkeys(out))

def grouped_text(spans,units):
    """A time range in a different article or table cannot supply a month."""
    groups=defaultdict(list)
    for s in spans:groups[s['id']].append(s)
    texts=[]
    for k,rows in groups.items():
        rows.sort(key=lambda z:z['offset'][0])
        raw='\n'.join(r['quote'] for r in rows)
        if (len(raw)<=640 and re.search(r'年|년|[12][90]\d{2}\.',raw) and '(' in raw and
            not units[k].get('table_cells') and not units[k].get('source_quality')):
            expanded=time_context(raw)
            if expanded!=normalize(raw):
                # Keep printed phone numbers, names, URLs and symbols in
                # their original form. Only add explicit day/hour context.
                raw+='\n'+expanded
        texts.append(raw)
    return '\n'.join(texts)

_ID_HEAD=re.compile(r'^\s*((?:[가-힣]{1,9})?\d{1,5}(?:-\d+)?(?:번)?(?:\s*[,，·ㆍ]\s*(?:[가-힣]{1,9})?\d{1,5}(?:-\d+)?(?:번)?)*)\s*(번|호선|호|구역|단지|동)(?=\s|[가-힣])')
def head_ids(t):
    # Accept only the heading line before a document topic, no free counts.
    if not re.search('안내|공고|공모|모집|운행|계획|일정|신청|변경|노선|시간표|통제|서식',slim(t)):return set()
    m=_ID_HEAD.match(t)
    if not m:return set()
    parts=[a.strip().removesuffix('번') for a in re.split(r'[,，·ㆍ]',m[1])]
    return {a+m[2]for a in parts}
def extra_ids(title,text):
    return any(re.search(r'(?<![\d가-힣-])'+re.escape(z),text) or (re.search(r'\d번$',z) and re.search(r'(?<![\d-])'+re.escape(z[:-1])+r'\s*[,，·ㆍ]',text)) for z in head_ids(title))

# Visual labels with no syntax are NOT substitutes for a sentence in the
# main part of a document, even when a noun and a time occur nearby.
_MAP=re.compile(r'(?:노선도|위치도|안내도|동선도|배치도|약도|구간도|개념도|조감도|교통통제도|오시는길|찾아오시는길|우회도|경로도|운행도|구역도|위치약도)(?:[가-힣]{0,2})?$')
def map_reference(u):
    """A one-line list of attached plans is not itself a map or a route."""
    if u.get('kind')!='text' or any(u.get(z)for z in ('source_quality','ocr','parent_id','table_cells','unresolved_columns','column','ambiguous_panel')):return
    m=re.fullmatch(r'[ \t]*(?:[○□※·-][ \t]*)?(첨부(?:서류|자료|파일)?|별첨|붙임)[ \t]*[:：][ \t]*([가-힣a-zA-Z \t·()]{2,54}?(?:노선도|위치도|안내도|동선도|배치도|약도|구간도|교통통제도|경로도|운행도|구역도|위치약도))[. \t]*',u.get('text',''))
    if not m or re.search(r'제외|아님|예정|미정|미첨부|없는|없음|표시|제출|신청|참고용|변경 전|예시',m[2]):return
    return m[1], ' '.join(m[2].split())

def map_labels(units):
    context={}
    for k,u in units.items():
        key=(u['page'],u.get('column'))
        t=u['text'].strip();lines=[slim(v)for v in t.splitlines()if v.strip()]
        if not lines or u.get('parent_id'):continue
        if not context.get(key) and map_reference(u):continue
        if len(lines[0])<=35 and _MAP.search(lines[0]):
            context[key]=True
        if not context.get(key):continue
        if u.get('table_cells') or re.search('신청|안내사항|제출|단,|단서|경우|단계|까지|문의|준비|※|주의사항|입장|제한|운행시간|업체명|전화|연락|요금|접수|☎|15[0-9]{2}-|[0-9]{3,4}-[0-9]{4}',slim(t)):
            # A native contact or article breaks the map. A separate OCR
            # supplement on a diagram page may contain also map labels.
            if not u.get('source_quality'):context[key]='ended'
            continue
        if context[key]=='ended' and not u.get('source_quality'):continue
        if any(re.search('다[.!]|요[.!]|니다$|하세요|운행하지|거치지|하차|탑승|무정차|정차하지|통행금지|통행불가|운행중단|[↔→]|(?:통제|구간|우회|운행|기간|시간)[:：]',x)for x in lines):continue
        if any(len(x)>22 for x in lines):
            # Isolated OCR strings on a map often join two place names.
            # Require a dense cluster of short labels and no sentence.
            if not (u.get('source_quality') and len(lines)>=12 and
                sum(len(s)<=12 for s in lines)>=len(lines)*.85 and
                max(map(len,lines))<=35 and sum(bool(re.search('역|학교|아파트|교차로|공원|센터|단지|정류장|출구',s)) for s in lines)>=5):continue
        if len(lines)==1 and len(lines[0])>15 and not _MAP.search(lines[0]):continue
        u['diagram_context']=True
def attach_reading(valid,keys,units,core):
    if not valid:return
    for j,k in enumerate(keys,1):
        u=units[k]
        if u.get('diagram_context') or not (hit:=map_reference(u)):continue
        kind,title=hit
        if any(k==s['id'] and slim(title) in slim(row['text'])for row in valid for s in row.get('spans',[])):continue
        # A route is never inferred from a title. Refer to the named document only.
        text=f'{kind} 항목에 {title}가 있어요.'
        if '우회도로' in slim(title):text=f'어느 길로 돌아가야 하는지는 {kind}에 적힌 {title}에서 확인하세요.'
        elif '대피' in title:text=f'대피할 때는 {kind}에 적힌 {title}도 확인하세요.'
        elif re.search('약도|위치도',title):text=f'위치는 {kind}에 적힌 {title}에서 확인하세요.'
        r,e=core.inspect(dict(role='할 일',t=text,support=[dict(i=j,q=u['text'])]),keys,units)
        if not e and r and len(r['spans'])==1 and r['spans'][0]['id']==k:
            r['origin']='attached_map_title'
            valid.append(r)

def diagram_claim(units,body):
    if not any(x.get('diagram_context')for x in units):return []
    raw='\n'.join(v['text']for v in units if not v.get('diagram_context'))
    if raw and slim(body)in slim(raw):return []
    # A controller/verbal interpretation of mere visual proximity is unsafe.
    if (re.search('통제|우회|정차|운행|출발|도착|갈 수|갑니다|지나|거쳐|경유|들어|이용|건너|하차|에서|쪽으로|방향으로|타세요|회전|닫|폐쇄|막히|되지|없어|해야',body)
        or not re.search('글자|이름|표시|적혀|지명|지도|그림|그려|그린|노선도',body)):
        return ['그림에서 가까이 적힌 글자만으로 이동 경로나 이용 조건을 정할 수 없어요.']
    return []

def clean_title(t):
    t=re.sub(r'\s*[(（](?:앞쪽|뒤쪽|앞면|뒷면|[0-9 ]+쪽 중 [0-9 ]+쪽)[)）]\s*$','',t)
    return re.sub(r'^(?:제\s*목\s*[:：]?\s+|[0-9]+\s*/\s*[0-9]+\s+)(?=.{5})','',t).strip()

# The calendar flags a disagreement. It never chooses which fact to correct.
_WEEK=re.compile(r'(?<!\d)(?:((?:19|20)\d{2})년\s*)?(?:(\d{1,2})월\s*)?(\d{1,2})일[ \t]*(?:\(([월화수목금토일])(?:요일)?\)|([월화수목금토일])요일)')
def weekday_mismatch(src,answer):
    """Reject crossed dates even when each weekday occurs somewhere."""
    facts=[(int(y or 0),int(m or 0),int(d),w or v) for y,m,d,w,v in _WEEK.findall(normalize(src))]
    for year,month,day,a,b in _WEEK.findall(normalize(answer)):
        if not any(d==int(day) and (not year or not y or y==int(year)) and
                   (not month or not m or m==int(month)) and (a or b)==w
                   for y,m,d,w in facts):return True
    return False

def date_note(raw,answer):
    if not '(' in raw and not '（' in raw:return ''
    facts=date_conflicts(raw)
    if not facts:return ''
    text=normalize(answer)
    dates=re.findall(r'(?<!\d)(?:((?:19|20)\d{2})년\s*)?(\d{1,2})월\s*(\d{1,2})일',text)
    for a in INTERVAL.finditer(text):
        yr,mo,lo,eyr,em,hi=a.groups()
        dates.append((eyr or yr,em or mo,hi))
    for a in re.finditer(r'(?<!\d)(\d{1,2})월\s*(\d{1,2})일(?:\s*\([월화수목금토일]\))?\s*(?:[~∼～]|부터)\s*(\d{1,2})일',text):
        if int(a[3])>=int(a[2]):dates.append(('',a[1],a[3]))
    noted=[]
    for s in facts:
        y,m,d=map(int,re.match(DATE,s).groups())
        if any((not yr or int(yr)==y) and int(mo)==m and int(da)==d for yr,mo,da in dates):
            noted.append(s)
    if not noted:return ''
    return '원문에 '+', '.join(noted)+'이라고 적혀 있지만 날짜와 요일이 맞지 않아요. 담당 기관에 날짜를 확인하세요.'
