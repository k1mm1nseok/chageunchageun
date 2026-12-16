"""Lossless, typed catalogue rows. Do not turn blanks into 'not available'.

Eligibility text, restrictions, handwriting, notes and mixed units retain
the existing explanatory and verification path. Conditions are never inferred
from the name of a column. Always recheck a typed claim before displaying it.
"""
import re
from collections import Counter,defaultdict
from datetime import date

def glue(x):return re.sub(r'\s+','',x)
def clean(x):return ' '.join(x.split())
CLOCK=r'(?:(?:[01]?\d|2[0-3]):[0-5]\d|24:00)'
DAY=r'(?:0?[1-9]|1[0-2])/(?:0?[1-9]|[12]\d|3[01])'
def day(x):
    if not re.fullmatch(DAY,x):return
    m,d=map(int,x.split('/'))
    try:date(2000,m,d)
    except ValueError:return
    return f'{m}월 {d}일'

def date_axis(cols):
    return (len(cols)>2 and re.fullmatch(r'(?:일자|날짜|일시|시간|구분|시각|노선)(?:[/／](?:시간|시각|구분|일자|날짜))?',cols[0])
            and all(day(x) for x in cols[1:]) and len({day(x)for x in cols[1:]})==len(cols)-1)
def axis_text(raw):
    """Read M/D as a day only on an explicit date/clock axis."""
    parts=raw.splitlines()
    if len(parts)<3:return raw
    # The printed direction can wrap within the first cell.
    if re.fullmatch(r'[（(][^:：\d\n]{1,18}[）)]',parts[1].strip()):
        parts=[parts[0]+' '+parts[1]]+parts[2:]
    rows=[re.fullmatch(r'([^:：\n]+)[:：]\s*(.*)',p.strip())for p in parts]
    if not all(rows):return raw
    cols=[glue(r[1]) for r in rows]
    if not date_axis(cols) or not all(re.fullmatch(CLOCK+r'|\[표시 없음\]',r[2])for r in rows[1:]):return raw
    return parts[0]+'\n'+'\n'.join(day(glue(x[1]))+': '+x[2] for x in rows[1:])

def plain_field(raw):
    # This is a second, typed reading of the same source. Never infer units
    # from free prose, multiplication, percentages or a range of amounts.
    m=re.fullmatch(r'([^\d:：\n]{1,26})[(（](명|천원|만원|원|개월|세)[)）]\s*[:：]\s*(\d+(?:\.\d+)?)',raw.strip())
    if not m:return
    name,u,n=glue(m[1]),m[2],m[3]
    if u=='명' and not re.search('인원|정원|인수|인원수|참여자|모집수|모집인원|수량|인구|합계|인원계|계$',name):return
    if u.endswith('원') and not re.search('료|액|금|가격|비용|예산|단가|비$|금액|요금|합계|총계',name):return
    if u in ('개월','세'):return
    if re.search('외화|달러|엔화|환율|증감률|당|이상|이하|미만|초과|내외|부터|까지|%|단위:',name):return
    return n,u

def ordinal_form(txt):
    """Transport and schedule labels are ordinals, never an allowed count."""
    return re.sub(r'(?<![가-힣])회\s*차[ \t]*[:：][ \t]*(\d{1,4})(?=$|[\s|])',r'\1회차',txt)
def ordinal_claim(src,dst):
    def seq(t):
        return {int(n)for n in re.findall(r'(?<![\d.])(\d+)\s*회\s*차(?!량)',t)}
    a=seq(ordinal_form(src));b=seq(dst)
    if not a:return []
    # A claim about a row must match an ordinal in its own source, never a
    # clock minute, age or maximum for a separate column.
    return [] if a==b else ['표에 적힌 차례와 설명의 회차가 맞지 않아요.']

def weekday(v):return bool(re.fullmatch('[월화수목금토일](?:[·,~/~ㆍ∼‧・][월화수목금토일])*(?:요일)?',glue(v)))
def typed(col,val):
    v=clean(val);k=glue(col)
    if k in ('강사명','강사','담당강사','지도강사','담당선생님','강사이름','지도자') and re.fullmatch(r'[가-힣] [가-힣]',v):return '강사',v
    # Title words such as "초급부터 고급까지" have no temporal
    # meaning. Keep the entire original title, do not parse it as a rule.
    if k in ('교육강좌명','강좌명','수업명','프로그램명','강의명','과목명','과정명','교육명','강습명','강좌','강의','강습','프로그램','교육과정명','반명','종목','종목명','수업') and re.fullmatch(
            r'[가-힣A-Za-z][가-힣A-Za-z \-()]{1,35}부터 [가-힣A-Za-z ]{1,12}까지',v):
        if not re.search('신청|안내|대상|참여|해당|제외|조건|별도|전용|입금|선택|환불|개강|수강|초과|변경|요일|마감|접수|재료비|시간',v):
            return '이름',v
    if not v or len(v)>68 or re.search(r'※|단서|취소|별도|예외|제외|필수|불가|미정|한함|가능|초과|허용|부터|이하|이내|제한|참고|해당|다만|기준|무효|미포함',v):return
    if k in ('분야','교육분야','강좌구분','분류') and re.fullmatch(r'[가-힣a-zA-Z][가-힣A-Za-z·ㆍ /]{0,23}',v):return '분야',v
    if k in ('교육강좌명','강좌명','수업명','프로그램명','강의명','과목명','과정명','교육명','강습명','강좌','강의','강습','프로그램','교육과정명','반명','종목','종목명','수업'):
        if len(v)<=48:return '이름',v
    if k in ('강사명','강사','담당강사','지도강사','담당선생님','강사이름','지도자') and re.fullmatch(r'[가-힣]{2,6}(?: [가-힣]{2,6})?',v):return '강사',v
    if k in ('수강료(원)','교육비(원)','강습료(원)','수강료','수강비','수업료(원)','강의료(원)') and re.fullmatch(r'(?:(?:\d{1,3}(?:,\d{3})+|\d+)원?|무료)',v):
        if not v.endswith(('원','무료')) and not k.endswith('(원)'):return
        return re.sub(r'\(원\)$','',k),v if v.endswith(('원','무료')) else v+'원'
    if k in ('모집인원(명)','모집정원(명)','모집인원','정원','정원(명)','인원(명)','수강인원(명)') and re.fullmatch(r'\d{1,4}명?',v):
        if not v.endswith('명') and not k.endswith('(명)'):return
        return '정원' if k.startswith('정원')else k.split('(')[0],v if v.endswith('명')else v+'명'
    if k in ('요일','강의요일','수업요일','교육요일','강습요일','구분','시간대','운영요일','시간','수업일','주야간') and (weekday(v) or v in ['주간','야간','주말','평일','오전','오후']):
        return ('요일' if weekday(v) else '구분'),v
    if k in ('수업시간','시간','교육시간','강의시간','강좌시간','시간대','강습시간','운영시간') and re.fullmatch(CLOCK+r'[ ]*[∼～~\-–][ ]*'+CLOCK,v):return '수업 시간',v
    if k in ('강의실','교육장소','수업장소','장소','교육장','강의장','강의장소','강의실명') and len(v)<=28:return '장소',v
    if k in ('지역','구군','지역명','지자체','읍면동','시군','자치구','시·군','시군구','시도','자치구명','지역별','구분') and re.fullmatch(r'[가-힣]{2,14}(?:시|구|동|읍|면|군|도)',v):return '지역',v
    if k in ('접수처','담당부서','수행기관','기관명','신청장소','접수장소','담당기관','담당과','문의처','신청기관','부서명') and re.fullmatch(r'[가-힣A-Za-z·ㆍ() /.-]{2,44}',v):
        return {'접수처':'접수하는 곳','접수장소':'접수하는 곳','신청장소':'신청하는 곳','수행기관':'사업을 맡은 곳','담당부서':'담당 부서','기관명':'기관','부서명':'부서'}.get(k,k),v
    if k in ('연락처','전화번호','문의전화','전화','대표번호','담당자전화번호') and re.fullmatch(r'(?:0[2-9][0-9]?|0[0-9]{2,3})-\d{3,4}-\d{4}',v):return '전화',v

def paired_times(labels,row):
    """Two side-by-side labelled timetables. Match every composite column.
    No invented arrival time, unit, headcount or meaning of an empty cell.
    """
    if not 4<=len(labels)<=12:return
    fields=[];sides={};blanks=0
    if len(set(labels))!=len(labels):return
    for head,v in zip(labels,row):
        value=clean(v)
        if head in ('비고','참고','유의사항') and not value:
            blanks+=1;fields.append((head,'빈칸'));continue
        pair=head.split('/')
        if len(pair)!=2:return
        h,label=pair
        if h not in ('오전','오후','등교','하교','등원','하원','상행','하행','출근','퇴근','가는편','오는편','왕편','복편','변경전','변경후'):return
        if not label or not re.fullmatch(r'[\w가-힣()]{1,16}',label):return
        if re.search(r'까지|단,|제외|다만|예외|한정|이상|이하|미만|초과|출발하지|지나지|우회|무정차|참고|별도|경우|제한|불가|[※*]',value):return
        data=sides.setdefault(h,[])
        if label in ('시간','시각','운행시간','출발시간','도착시간','승차시간','하차시간','출발시각','도착시각'):
            if value and not re.fullmatch(CLOCK,value):return
            data.append(('clock',value))
        elif label in ('운행구간','정류소','정류장','정류장명','장소','구간','노선','출발지','도착지','운행노선','탑승장소','정차지','경유지'):
            if len(value)>34 or value in ('합계','계','소계','총계','총','평균'):return
            data.append(('place',value))
        elif re.fullmatch(r'(?:운행)?거리(?:\(km\)|\(㎞\))?|(?:승차|탑승|하차|승하차|이용|이동)?(?:인원|인원수|학생수)(?:\(명\))?',label):
            if value and not re.fullmatch(r'\d{1,5}(?:\.\d{1,3})?',value):return
        else:return
        fields.append((h+' / '+label,value or '빈칸'))
    if tuple(sides) not in [('오전','오후'),('등교','하교'),('등원','하원'),('상행','하행'),('출근','퇴근'),('가는편','오는편'),('왕편','복편'),('변경전','변경후')]:return
    if not all(sorted(y for y,b in s)==['clock','place'] for s in sides.values()):return
    if not any(all(v for k,v in s)for s in sides.values()):return
    return dict(kind='paired',heading='구간과 시간',fields=fields)

def project(u):
    if u.get('kind')!='table_row' or u.get('source_quality') or u.get('unresolved_columns') or u.get('parent_id'):return
    table=u.get('table_cells',{});cols=table.get('columns');row=table.get('cells')
    if not row or len(row)<3 or not cols or len(row)!=len(cols) or len(row)>12:return
    labels=[glue(x)for x in cols]
    if any('/'in x for x in labels):
        pair=paired_times(labels,row)
        if pair:return pair
    if date_axis(labels):
        if not re.fullmatch(r'[\w /().·-]{2,38}',clean(row[0])) or not re.search('[가-힣]',row[0]):return
        if not all(not x.strip() or re.fullmatch(CLOCK,x.strip())for x in row[1:]) or not any(x.strip() for x in row[1:]):return
        fields=[('항목',clean(row[0]))]+[(day(k),v.strip() or '빈칸') for k,v in zip(labels[1:],row[1:])]
        return dict(kind='calendar',heading='날짜별 시간',fields=fields)
    parts=[typed(h,x) for h,x in zip(cols,row)]
    if any(x and x[0]=='이름' for x in parts) and any(x and x[0]=='수업 시간' for x in parts):
        for i,(label,val) in enumerate(zip(labels,row)):
            # A bare number inherits the printed label, never a fabricated
            # unit. Only consecutive single-day names expand to full names.
            if label in ('정원','모집인원','수강인원') and re.fullmatch(r'\d{1,4}',clean(val)):parts[i]=(label,clean(val))
            if label.endswith('요일') and re.fullmatch(r'[월화수목금토일]{1,7}',glue(val)) and len(set(glue(val)))==len(glue(val)):
                parts[i]=('요일',', '.join(c+'요일'for c in glue(val)))
    if not all(parts):return
    seen={k for k,v in parts}
    if len(seen)!=len(parts):return
    if {'이름','수업 시간'}<=seen and seen.intersection(('요일','강사','장소','정원')):kind,title='courses','수업 시간과 장소' if '장소' in seen else '수업 시간'
    elif {'지역','전화'}<=seen:kind,title='directory','지역별 연락처'
    else:return
    return dict(kind=kind,heading=title,fields=parts)

def claim(projection):
    # Neutral labels keep amounts and telephone numbers under their owners.
    # Make an explicit blank visible; no absence or eligibility inference.
    return '\n'.join(k+'  '+v for k,v in projection['fields'])

def plan(units,passages):
    groups=defaultdict(list)
    for k,u in units.items():
        m=re.fullmatch(r'(.+):t(\d+)r(\d+)',k)
        if m:groups[(m[1],int(m[2]))].append((int(m[3]),k))
    result={}
    for k,u in units.items():
        p=passages.get(u.get('source'),{})
        if not p or any(p.get(f) for f in ('ocr','unreadable_page','unresolved_columns','ambiguous_panel','incomplete_extraction','extraction_warnings')):continue
        info=timetable(u)
        if info:result[k]=info
    for (ref,idx),members in groups.items():
        p=passages[ref]
        if any(p.get(k)for k in ('ocr','ambiguous_panel','incomplete_extraction','unreadable_page','unresolved_columns','extraction_warnings')):continue
        tables=p.get('table_context',[])
        if idx>=len(tables):continue
        table=tables[idx]
        if table.get('method')=='physical_clock_paths':
            import clock_grid
            if p.get('grid_ref')==ref and [i for i,k in members]==list(range(len(table['rows']))):
                for i,k in members:
                    if units[k].get('table_cells')==dict(columns=table['columns'],cells=table['rows'][i]):
                        candidate=clock_grid.projection(table,i)
                        if candidate:result[k]=candidate
            continue
        if len(members)<2:continue
        if table.get('method') not in ('merged_cell_rectangles_and_header_paths','pdf_coordinates_and_full_width_row_boundaries','physical_numeric_bands'):continue
        if [i for i,k in members]!=list(range(len(table['rows']))):continue
        import measure_matrix
        matrix=measure_matrix.plan(p,table,passages)
        if matrix and not all(project(units[k])for _,k in members):
            if all(units[k].get('table_cells')==dict(columns=table['columns'],cells=table['rows'][i]) and
                   not any(units[k].get(f)for f in measure_matrix.RISK) for i,k in members):
                result.update({k:matrix[i]for i,k in members})
                continue
        if len(members)<4:
            # A short timetable can be a real course list if ALL its
            # physical records are unambiguous and an entire fee, time,
            # teacher, weekday, location and class name are present.
            if not table.get('cell_boxes') or len(table['cell_boxes'])!=len(members):continue
            small=[project(units[k]) for _,k in members]
            required={'이름','요일','강사','장소','수업 시간'}
            if not all(o and o['kind']=='courses' and required<=set(dict(o['fields'])) and
                       set(dict(o['fields'])).intersection(('수강료','교육비','강습료','수업료','강의료')) for o in small):continue
        for i,k in members:
            u=units[k];x=project(u)
            if table.get('method')=='physical_numeric_bands':
                import numeric_panels
                if not numeric_panels.span(table,p['text'].splitlines()):continue
                x=numeric_panels.projection(table,i)
            if not x:continue
            if u['table_cells']!=dict(columns=table['columns'],cells=table['rows'][i]):continue
            # Keep every printed number in its own column. The only conversion
            # here is the date-axis expansion, including leading zeros.
            result[k]=x
    return result

def timetable(u):
    """Unruled calendar with explicit session/date and time-range pairs.
    Reject inconsistent series and stray notes; do not derive a missing day.
    """
    if u.get('kind')!='text' or any(u.get(k)for k in ('source_quality','unresolved_columns','ocr','diagram_context','ambiguous_panel','parent_id')):return
    lines=[s.strip() for s in u['text'].splitlines()if s.strip()]
    if not (4<=len(lines)<=17 and re.fullmatch(r'(?:회차|차수|회별)(?:교육|공연|강의|행사|발표|체험|수업|운영|진행|시험)?(?:일시|일정|시간)',glue(lines[0]))):return
    rx=re.compile(r'(\d{1,2})(회|차)\s+(\d{1,2})[.월]\s*(\d{1,2})(?:일|[.])?\s*\(([월화수목금토일])(?:요일)?\)\s+('+CLOCK+r')\s*[~∼～]\s*('+CLOCK+r')')
    rows=[];last=0;prev=None
    for t in lines[1:]:
        m=rx.fullmatch(t)
        if not m:return
        stamp,count,month,d,w,lo,hi=m.groups()
        if last and int(stamp)!=last+1:return
        last=int(stamp)
        if prev and prev!=count:return
        prev=count
        try:date(2000,int(month),int(d))
        except ValueError:return
        if tuple(map(int,lo.split(':')))>=tuple(map(int,hi.split(':'))):return
        rows.append((stamp+count,f'{int(month)}월 {int(d)}일({w}) {lo}~{hi}'))
    return dict(heading='회차별 날짜와 시간',kind='timetable',fields=rows)
