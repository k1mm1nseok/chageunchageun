"""Evidence-aware checks for document-level actions. No stored answer key."""
import re,unicodedata,datetime
from collections import Counter,defaultdict
from fact_checks import normalize
def slim(s):return ''.join(unicodedata.normalize('NFC',s).split())
_NAME=re.compile(r'(?:^|[\s\[\(【〈])((?:대상\s*)?(?:기관명|학교명|노선명|운영기관|대상기관|지역명|시설명|지구명|행사명|교육명|공모명|사업명|강좌명|프로그램명|과정명|모집분야|유형|모집단위|항목명)[ \t]*[：:][ \t]*([가-힣a-zA-Z0-9][가-힣a-zA-Z0-9 .,()/\-]{1,62}?))(?=[\]】〉\n]|$)')
def owner_units(units):
    labels=defaultdict(list)
    for k,u in units.items():
        if u.get('table_cells') or u.get('parent_id') or u.get('unresolved_columns') or u.get('source_quality'):continue
        for m in _NAME.finditer(u['text'][:500]):
            v=m[2].strip()
            if len(v)<2 or re.search('제출|접수|시간|기간|[가-힣]{2}다[.]|[가-힣]요[.]|기입|기재|경우',v):continue
            labels[u['source']].append((k,m[1],v))
    return {k:v[0]for k,v in labels.items()if len(v)==1}
def table_subjects(spans,units,keys,core):
    tables=list(dict.fromkeys(z['ref']for z in spans if units[z['id']].get('table_cells')))
    if not tables:return spans
    names=owner_units(units)
    out=list(spans)
    for ref in tables:
        z=names.get(ref)
        if not z:continue
        k,q,_=z
        if any(s['id']==k and slim(q)in slim(s['quote']) for s in out) or k not in keys:continue
        hit=core.original_spans([dict(i=keys.index(k)+1,q=q)],keys,units)
        if hit:out.extend(hit)
    return out
def mark_owners(result,units):
    names=owner_units(units)
    if not names:return
    for item in result.get('items',[]):
        for c in item['clauses']:
            ids=[k for k in c.get('fact_ids',[]) if units.get(k,{}).get('table_cells')]
            if not c.get('typed_fields') or len(ids)!=1:continue
            ref=units[ids[0]]['source']
            if ref in names:
                k,q,v=names[ref]
                c['field_owner']=dict(name=v,quote=q,ref=ref,id=k)
_BLANK=re.compile(r'^[\s◯○▣□※＊•·\-]*((?:(?:신청|응모|제출|접수|납부|신고|답변|이행|완료|사용|보완|회신|대출|대여|반납|등록|교환|발급|방문|취소|결제)\s*)?(?:기한|만료일|종료일|마감일))\s*[:：]\s*(?:(?:20)?\s*년\s*월\s*일|(?:[.]\s*){3})(?:까지)?\s*$')
def blank_deadlines(units,keys):
    found=[]
    for i,k in enumerate(keys,1):
        u=units[k]
        if any(u.get(a) for a in ('table_cells','ocr','source_quality','parent_id','unresolved_columns','ambiguous_panel','coordinate_reading_lines')):continue
        m=_BLANK.fullmatch(u['text'])
        if m:found.append((i,m[1]))
    return found
def mark_blank(result,units,keys,guide):
    found=blank_deadlines(units,keys)
    if len(found)!=1:return
    i,term=found[0]
    s=units[keys[i-1]]['text']
    if any((keys[i-1] in {q['id'] for q in x['spans']} or re.search('기한|마감일|통보서|이 서식|기한란',x['text'])) and
           re.search(r'(?:비어|빈칸|비었|비워|기입되지|쓰여 있지|날짜가 없|날짜(?:는|가|를).{0,16}(?:직접|정해져 있지|정해지지|적혀 있지)|기한.{0,16}(?:정해져 있지|나와 있지|적혀 있지))',x['text']) for x in result['lines']):return
    t='이 서식의 '+term+' 칸은 비어 있어요. 실제로 받은 문서에서 날짜를 확인하세요.'
    witness=dict(t=t,role='기간',support=[dict(i=i,q=s)])
    ok,bad=guide.inspect(witness,keys,units)
    if ok:result['lines'].append(dict(ok,review='printed_blank'))

def is_cue(t):
    return bool(re.search('선착순|연간|이후|제한|까지|반드시|때만|경우에만|유효|기한|납부|면제|제외|금지|아니|없|취소|이내|초과|이상|미만|이하',t))
def clockset(t):
    return set(re.findall(r'(?<![\d:])\d{1,2}:[0-5]\d(?!\d)',normalize(t)))
def obligations(book,lines):
    """Find uncovered source heads and hours not stated even though the
    correct citation is present. They are questions for the reviewer,
    not unconditional additions to the first page.
    """
    used=defaultdict(list)
    for x in lines:
        for i in x.get('ids',[]):used[i].append(x['t'])
    jobs=[]
    visible=slim('\n'.join(x['t']for x in lines))
    seen=set()
    def task(rank,fact,i):
        s=slim(book.labels[i])
        if s in seen:return
        seen.add(s)
        jobs.append((rank,i,fact))
    for i,s in book.labels.items():
        text=slim(s);linked=' '.join(used[i])
        if i in book.payload.get('table_row_ids',[])or i in book.payload.get('lower_confidence',[]):continue
        if not 3<=len(text)<=530:continue
        high=(re.search(r'신청|접수|등록|제출|예약|수령|신고|통제|개방|입장|납부|서명|취소|이용|배출|방문|마감|결제|도착|교육일|운행',text))
        if high and clockset(s)-clockset(linked) and clockset(s)-clockset(visible):
            task(0,'시간과 적용 대상',i);continue
        if '선착순'in text and not re.search('선착순|신청한순|먼저신청|접수한순|먼저접수|들어온순',visible):
            task(1,'순서와 제한',i);continue
        if re.search(r'(?:휴대폰|휴대전화|[가-힣]{0,5}신분증|주민등록(?:등본|초본)|서명|신청서|날인|동의서).{0,28}(?:필수|지참|필요|제출|원본|사본|날인)',text) and not any(x in visible for x in re.findall('신분증|주민등록|신청서|서명|필수|동의서|도장',text)):
            task(2,'필수 준비물과 작성',i);continue
        if '필수'in text and re.search('동의|서류|항목',text) and '필수' not in visible:task(2,'필수로 표시한 항목과 거부할 때 결과',i);continue
        if linked:continue
        if re.search('기한|마감|선착순|이전까지|전까지|소인|기준일|기산|접수당일|접수일|무효|미제출|처리기간|확인기한',text) and high:task(0,'제출과 인정 기한',i);continue
        if re.search('담당자작성|작성하지|적지않|비워|해당하는칸|신청하시는|해당란|이름으로|명의로|적지말',text):task(1,'누가 어느 칸을 작성할지',i);continue
        if re.search(r'접수방법|방문수거|예약방법|직접방문|신청하는곳|신청방법|참여방법|답변방법|신고방법|이의신청|제출처|접수처|제출방법|탑승|이용방법|연락처|문의처|등록방법|대피소|예약센터',text):task(3,'실제로 할 일과 경로',i);continue
        if re.search('변경될수|제외|예외|생략|취소|금지|받을수없|불이익|없어야|최소|한정|한하여|책임과비용|책임및비용|즉시|사전신청',text):task(4,'예외와 제한 또는 비용',i);continue
        if re.search('대상자|대상[:：]|신청자격|지원자격|대상연령|모집대상|제한없음|참여자격|대상아님',text):task(2,'대상과 조건',i)
    return {str(i):label for _,i,label in sorted(jobs)[:12]}

def flag_labels(units,keys,book):
    labels=owner_units(units)
    rows=[]
    for ref,(k,q,v) in labels.items():
        if k not in keys:continue
        found=next((n for n in book.index[keys.index(k)+1] if slim(q)in slim(book.labels[n])),None)
        children=[n for n,m in book.raw.items()if units[keys[m['i']-1]]['source']==ref and units[keys[m['i']-1]].get('table_cells')]
        if found and children:rows.append(dict(title_id=found,rows=children))
    if rows:book.payload['table_scopes']=rows
    deadlines=[n for i,f in blank_deadlines(units,keys) for n in book.index[i]]
    if deadlines:book.payload['unfilled_deadline_fields']=deadlines
