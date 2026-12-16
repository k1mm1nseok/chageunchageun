"""Two presentation operations with no authority to approve new claims.

Coalesce repeat phrasings only after proof checking and within the same
source group. Small date matrices must already be cited in full by a
verified item. Render their original row order with month/day spoken
notation. No forward-fill, eligibility inference, merging or guessed year.
"""
from collections import defaultdict
from datetime import date
import re
def slim(a):return re.sub(r'\s+','',a)
def points(row):
    return set((x['ref'],x['page'],x['id'],slim(x['quote']))for x in row.get('spans',[]))
def identity(row):
    return tuple(str(row.get(k,''))for k in ('source_note','schedule_note','subject','subject_key','subject_title','programmes'))
def equivalent_words(text):
    """Allow inflection variants, not approximate or embedding matches.
    Preserve logical operators, conditions, quotation marks and sentence
    boundaries. No global stripping of particles or grammatical negation."""
    s=' '.join(text.split())
    if re.search(r'[‘’“”"「」『』]|(?:라는|단어|표시|이름|명칭|뜻|검색|경로|문구|버튼)',s):return s
    s=re.sub(r'(?<![가-힣])(당첨|선정|접수|발급|취소|등록|배정|확정)된 (뒤|후)(?=에|는|,|\s)',r'\1 \2',s)
    s=re.sub(r'(?<![가-힣])(?:해당 )?(강좌|수업|프로그램|행사|교육|과정|경기|공연|모임)(?:가|이|은|는) (?=(?:폐강|취소|종료|중단|연기|마감)(?:돼요|됩니다|될 수 있어요|될 예정이에요))',r'\1 ',s)
    return s

def consolidate(rows):
    """Either keep the line or prove identity and carry all its citations.
    Restrictive language and a later subheading never silently disappear.
    A different key or facet can be a different programme on the same page.
    """
    seen={};items=[];trace=[]
    for i,row in enumerate(rows,1):
        spans=points(row)
        if not spans or row.get('schedule_note')or row.get('source_note'):
            items.append(row);continue
        signature=(identity(row),tuple(sorted(spans)),equivalent_words(row['text']))
        prev=seen.get(signature)
        if prev is None:
            seen[signature]=len(items)
            items.append(row)
        else:
            prior=items[prev]
            # A role may identify another reader even when body text
            # matches. Only permit time/method/result navigation variants.
            if (prior['role']!=row['role'] and not any({row['role'],prior['role']}<=v for v in [
                {'결과','신청 후','주의할 점','예외','조건','신청 기간','기간','제출 기한'},
                {'작성 방법','작성할 칸','할 일','준비물','제출 방법','신청 방법','이용 방법'},
                {'일정','기간','신청 기간','교육 기간','이용 시간','언제'}])):
                items.append(row);continue
            if prior.get('when_needed') and not row.get('when_needed'):
                # The earlier secondary copy cannot absorb a primary one.
                items.append(row);continue
            trace.append(dict(occurrence=i,retained_index=prev+1,reason='same_statement_same_citations',
                              alternate=row['text'],label=row['role']))
    return items,trace

_DAY=re.compile(r'(?:(?P<y>(?:19|20)\d{2})[.년])?(?P<m>\d{1,2})[.월](?P<d>\d{1,2})(?:\.|일)?(?:[(（](?P<w>[월화수목금토일])(?:요일)?[）)])?')
def day(part):
    m=_DAY.fullmatch(part)
    if not m:return
    y,a,b,d=m['y'],int(m['m']),int(m['d']),m['w']
    try:num=date(int(y or 2000),a,b)
    except ValueError:return
    if y and d and '월화수목금토일'[num.weekday()]!=d:return
    return (int(y or 0),a,b),(str(y)+'년 ' if y else '')+str(a)+'월 '+str(b)+'일'+('('+d+')' if d else '')

def period(s):
    raw=re.split(r'[~∼～–]',slim(s))
    if len(raw) not in (1,2):return
    items=[day(k)for k in raw]
    if not all(items):return
    (y,a,b),first=items[0]
    if len(items)==1:return first
    (ey,ea,eb),last=items[1]
    if (ey and not y)or (int(ey or y),ea,eb)<(y,a,b):return
    if y and not ey:
        # Omitted end year must not undermine a printed weekday.
        if not day(str(y)+'.'+raw[1]):return
    return first+'부터 '+last+'까지'

_NAME=re.compile(r'(?:구분|유형|항목|종류|분야|대상|과정|일정|회차|장소|기관|지역|차수|권역|해당지역|분류|지원분야|강좌명|프로그램(?:명)?|종목|학년|학과|반|학기|강좌|교육명)')
_WHEN=re.compile(r'(?:모집|시행|신청|접수|대관|예약|선정|발표|결과발표|교육|진행|참가|등록|운영|납부|제출|마감|이용|접종|수업|휴관|시험|지원|행사|수강|방문|변경|수령|배부|공고)?(?:기간|일정|일자|날짜|기한|시작일|마감일|개시일|종료일|일)')
def tablekey(k):
    return k.rsplit('r',1)[0] if re.fullmatch(r'.+:t\d+r\d+',k) else ''
def schedule_for(group):
    if not 2<=len(group)<=12:return
    parsed=[];cols=None;names=set();dates=set()
    if len({(v.get('page'),v.get('section_owner'),v.get('column'),v.get('source'))for _,v in group})!=1:return
    for j,(k,v) in enumerate(group):
        if (not k.endswith('r'+str(j)) or v.get('kind')!='table_row' or
                any(v.get(x) for x in ('parent_id','source_quality','unresolved_columns','diagram_context'))):return
        c=v.get('table_cells')or {}
        if len(c.get('columns',[]))!=2 or len(c.get('cells',[]))!=2:return
        headers=[slim(s)for s in c['columns']]
        if cols and headers!=cols:return
        if not (_NAME.fullmatch(headers[0])and _WHEN.fullmatch(headers[1])):return
        cols=headers
        raw,val=c['cells']
        name=' '.join(raw.split())
        if not 1<=len(name)<=32 or not re.fullmatch(r'[가-힣A-Za-z0-9 ()·ㆍ&/,\-]+',name):return
        if re.search('단,|경우|예외|불가|포함|한함|제외|미정|다만|변경시|예시|참고|취소시|가정하면|비고|원칙|가능한|같음|상동|공통사항',slim(name)):return
        if slim(name) in names or not re.search('[가-힣A-Za-z0-9]',name):return
        timing=period(val)
        if not timing:return
        expected='\n'.join(h+': '+x for h,x in zip(c['columns'],c['cells']))
        if slim(expected)!=slim(v['text']):return
        names.add(slim(name));dates.add(timing);parsed.append(dict(id=k,category=name,period=timing))
    if len(dates)<2:return
    return dict(columns=cols,rows=parsed)

def add_dates(rows,units):
    groups=defaultdict(list)
    for k,u in units.items():
        group=tablekey(k)
        if group:groups[group].append((k,u))
    if not groups:return
    for group in groups.values():
        tab=schedule_for(group)
        if not tab:continue
        # A panel must already own the complete printed matrix, not a
        # different column or an isolated end point.
        must={(k,slim(v['text']))for k,v in group}
        recipients=[]
        for i,x in enumerate(rows):
            if x.get('calendar_rows') or x.get('source_note') or x.get('schedule_note'):continue
            if not must.issubset({(s['id'],slim(s['quote']))for s in x.get('spans',[])}):continue
            if x.get('role')not in {'기간','일정','언제','신청 기간','교육 기간','이용 시간','할 일','제출 기한','신청 방법','제출 방법','예약 방법'}:continue
            if not re.search('일정|기간|접수|모집|다르|날짜|부터|까지|시작|기한',x['text']):continue
            recipients.append(i)
        if not recipients:continue
        visible=slim(' '.join(x['text']for x in rows if not x.get('when_needed')))
        if all(slim(r['category'])in visible for r in tab['rows']):continue
        rows[recipients[0]]['calendar_rows']=tab
