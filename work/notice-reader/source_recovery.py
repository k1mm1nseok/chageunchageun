"""Proof of a printed date line, an unmarked year and a single table capacity.

No cross-page retrieval. A document may decide different windows for different
groups. Numerals in a different block are not interchangeable.
"""
import re
from collections import Counter
from datetime import date

def flat(s):return ''.join(s.split())

_DAY=r'(?:월|화|수|목|금|토|일)'
_SLOT=re.compile(r'(?<![.\d])(?:\d{4}[.년]\s*)?(\d{1,2})[.월]\s*(\d{1,2})[.일]?\s*\(('+_DAY+r')\)\s*(?:[01]?\d|2[0-4]):[0-5]\d')
_TIMING=re.compile(r'^[□○●※ㅇ▪·*▲-]?\s*\([가-힣 ]{2,18}\)\s*')
def printed_time(raw,alt):
    """The export separates digits, letters and delimiters into baselines.
    Require a single printed schedule field. A column or loose time cannot bind.
    """
    if len(alt)>140 or '\n'in alt or not re.search(r'\(\s{2,}|\s{2,}\)',raw):return False
    if not _TIMING.match(alt) or not re.search('기간|일시|접수|발표|출발|신청|일정|등록|운영|개시|마감|이용',_TIMING.match(alt)[0]):return False
    if not 1<len([x for x in raw.splitlines()if x.strip()])<=3:return False
    if re.search('[^0-9가-힣.:~()□○●※ㅇ▪·*▲\\s-]',alt):return False
    if Counter(flat(raw))!=Counter(flat(alt)):return False
    if re.findall(r'\d+',raw)!=re.findall(r'\d+',alt) or re.findall(r'[가-힣]',raw)!=re.findall(r'[가-힣]',alt):return False
    tail=alt[_TIMING.match(alt).end():].strip()
    hits=list(_SLOT.finditer(tail))
    if not 1<=len(hits)<=2 or hits[0].start()!=0:return False
    for h in hits:
        try:date(2000,int(h[1]),int(h[2]))
        except ValueError:return False
    if len(hits)==2 and flat(tail[hits[0].end():hits[1].start()]) not in ('~','-','부터'):return False
    return flat(tail[hits[-1].end():]) in ('','예정','까지','까지예정','부터')
def source_notation(text,src,related):
    """Keep yearless dates yearless, never a guessed report or event year.
    A multi-year explanation, explicit year, alternate calendar, elapsed
    duration or a crossing season cannot use this elision."""
    if not ('년'in text and '월'in text and '일'in text):return text
    from fact_checks import normalize,dates
    full='\n'.join(str(u.get('text','')) for u in related)
    if re.search(r"(?<!\d)\d{4}(?!\s*(?:원|만원|세대|명|만원|천원))|[‘’'″′]\s*\d\d|(?:\d|다음|이번|올|작|전|매|지날|내|그|지금|당해)\s*년|음력|양력|윤달|이듬해|연도|년도|회계",src+'\n'+full):return text
    if re.search(r'다음\s*해|다음\s*달|내년|작년|올해|전년|음력|양력|윤달|이듬해|연도|년도',text):return text
    stamp=re.compile(r'(?<!\d)(?:19|20)\d\d년\s*(?=(\d{1,2})월\s*(\d{1,2})일)')
    hits=list(stamp.finditer(text))
    if len(hits)!=1:return text
    h=hits[0];m,d=int(h[1]),int(h[2])
    if (None,m,d) not in dates(normalize(src)):return text
    mentioned=[(int(a),int(b))for a,b in re.findall(r'(\d{1,2})월\s*(\d{1,2})일',text)]
    if mentioned!=sorted(mentioned):return text
    return text[:h.start()]+text[h.end():]

_CAP=r'(?:(?:채용|모집|선발|수용|예정|참여|접수|추첨|수강|신청|인원)(?:예정)?인원|정원|인원수)'
_NPERSON=re.compile(r'(?<![\d.,])([1-9]\d{0,3})\s*명(?!의|시|칭|목)')
def capacity_line(keys,units,spans,text):
    """One isolated numeric cell on a single line under a count column.
    A second data row, count, limit, field range or misaligned column vetoes it.
    Restore the entire row as an extra proof so it passes all normal checks.
    """
    matches=list(_NPERSON.finditer(text))
    if len(matches)!=1 or not re.search(_CAP+r'(?:은|는|이|가)?'+matches[0][1]+r'명',flat(text)):return
    proof='\n'.join(s['quote']for s in spans)
    if _NPERSON.search(proof) or not re.search(_CAP,flat(proof)):return
    candidates=[]
    for item in spans:
        if not re.search(_CAP,flat(item['quote'])):continue
        i=keys.index(item['id']);u=units[keys[i]]
        if i+1>=len(keys)or flat(item['quote'])!=flat(u['text']):continue
        v=units[keys[i+1]]
        if v['page']!=u['page'] or any(w.get('kind')!='text'or w.get('parent_id') or any(w.get(j)for j in ('ocr','diagram_context','source_quality','table_cells','ambiguous_panel','unresolved_columns')) for w in [u,v]):continue
        if re.search(r'\d|[÷%~+=]|최대|이하|이상|내외|분야별|예비자|각각',u['text'])or re.search('(?:내외|이하|이상|이내|가량|분야별|최대|약\\s*\\d|최소|미만|초과|각각|부문별|전후)',v['text']):continue
        if _NPERSON.findall(v['text'])!=[matches[0][1]] or len(v['text'])>190:continue
        if i+2<len(keys):
            stop=units[keys[i+2]]
            if stop['page']==v['page'] and (not re.match(r'^\s*(?:\d{1,2}[.)]\s*|[□○▶■][ ]*)[가-힣]',stop['text']) or _NPERSON.search(stop['text'])):continue
        hs=u.get('layout_evidence',[]);vs=v.get('layout_evidence',[])
        if len(hs)<2 or len(vs)<2:continue
        if flat(''.join(x['text'] for x in hs))!=flat(u['text']) or Counter(flat(''.join(x['text']for x in vs)))!=Counter(flat(v['text'])):continue
        heads=[x for x in hs if re.match(_CAP,flat(x['text']))]
        vals=[x for x in vs if flat(x['text'])==matches[0][1]+'명']
        if len(heads)!=1 or len(vals)!=1 or len(re.findall(_CAP,flat(u['text'])))!=1:continue
        if any(not w.get('bbox')or len(w['bbox'])!=4 or w.get('reading_order_inferred')for w in hs+vs):continue
        h,j=heads[0],vals[0]
        bx,by,bx1,by1=h['bbox'];x,y,x1,y1=j['bbox']
        if not 0<by1-by<35 or not 0<y1-y<35 or not 0<y-by1<3.6*(by1-by):continue
        if not (bx-1<=x<x1<=min(bx1+1,bx+len(re.match(_CAP,flat(h['text']))[0])*(by1-by)*1.1)):continue
        if any(w!=j and w['bbox'][0]<x1 and w['bbox'][2]>x for w in vs):continue
        candidates.append(dict(i=i+2,q=v['text']))
    if len(candidates)==1:return candidates

def route_heading(keys,units,spans,text):
    """A two-line heading may say which line a service number belongs to.
    Read the printed service & whole identifier with route words together."""
    m=re.search(r'(?<![0-9A-Za-z가-힣-])(\d{1,5}(?:-\d{1,4})?번)\s*(?:버스|노선)',text)
    if not m or not spans or {z['page']for z in spans}!={1} or not re.search('연락|문의|전화|시각|시간표|정류장',text):return
    front=[(i,units[k])for i,k in enumerate(keys,1)if units[k].get('page')==1 and not units[k].get('parent_id')]
    if not 2<=len(front)<=12 or any(u.get('diagram_context')or u.get('ocr')or u.get('source_quality')or u.get('unresolved_columns')for i,u in front):return
    if {m[1]}!=set(re.findall(r'(?<![0-9-])(\d{1,5}(?:-\d{1,4})?번)(?!지|길|가|째|호|출구)',' '.join(flat(u['text']).lstrip('-')for i,u in front))):return
    for (i,a),(j,b) in zip(front,front[1:]):
        if i>4 or len(a['text'])>86 or not re.search(r'버스(?:운행|노선|정보|시간|변경|안내|개편)',flat(a['text'])):continue
        line=b['text'].strip().split('\n')[0]
        if len(line)>65 or not re.match(r'^[-□●▪•ㅇ○※]?'+re.escape(m[1])+r'(?:경유|노선|회차|버스|운행|배차|우회|시각|시내|시간표|정류)',flat(line)):continue
        if not all(abs(keys.index(s['id'])+1-j)<=2 for s in spans):continue
        return [dict(i=n,q=q)for n,q in [(i,a['text']),(j,line)]if not any(s['id']==keys[n-1] and flat(q)in flat(s['quote'])for s in spans)]

_COUNT=re.compile(r'(\d{1,4})명')
_MONEY=re.compile(r'(?:(?:각|1명당|인당|1인당|한명당|매월|월))?([\d,]+(?:[.]\d+)?(?:천|만)?원)')
def paired_amounts(related,text):
    """Guard fully stated name + head count + named amount triples.
    A count from another category can pass a document-wide set comparison.
    Keep an integer headcount separate from the amount after it."""
    if '명'not in text or '원'not in text:return text,[]
    catalog={}
    for u in related:
        cells=u.get('table_cells')
        if not cells:continue
        kv={flat(k):flat(v) for k,v in zip(cells['columns'],cells['cells'])}
        def one(rx):
            vs=[v for k,v in kv.items()if re.fullmatch(rx,k)]
            return vs[0]if len(vs)==1 else ''
        name=one('구분|시상명|수상명|종류|시상구분|상격|유형|등급|분야|단계|종목')
        n=_COUNT.fullmatch(one(r'(?:수상|선발|수혜|대상|지원|선정|시상)?인원(?:수)?'))
        won=one('상금|부상|장학금|지급액|지원액|지급금액|지원금액|지원단가|단가|1인당(?:지원액|장학금|지급액)')
        x=_MONEY.fullmatch(won)
        if not (x and n and re.fullmatch('[가-힣A-Za-z0-9]{2,22}',name)):continue
        catalog.setdefault(name,set()).add((n[1],x[1].replace(',',''),bool(re.match(r'각|1명당|인당|1인당|한명당',won))))
    target=text;bad=[]
    for name,s in catalog.items():
        if len(s)!=1:continue
        c,v,per=next(iter(s))
        pat=r'(?<![가-힣0-9a-zA-Z])'+re.escape(name)+r'(?:은|는|을|를|에는|에|이|가)?[,:： ]*\(?(\d+)\s*명(?:\s*(당|에게|씩|에))?[ ,:：)]*\s*(?:각각?|한\s*명당)?\s*([\d,]+(?:\.\d+)?\s*(?:천|만)?\s*원)'
        for m in re.finditer(pat,text):
            payout=flat(m[3]).replace(',','')
            if (m[1],payout)!=(c,v) or int(c)>1 and not per and re.search(r'각|당',m[0]):
                bad.append('표 안에서 이름에 연결된 인원과 금액, 한 사람의 금액과 전체 금액을 구분해 주세요.')
            elif c=='1' and not m[2] and not re.search(r'각|당',m[0]):
                # Explicitly mark the person as the recipient for readability.
                target=target.replace(m[0],re.sub(r'(1\s*명)(?=\s*\d)',r'\1에게 ',m[0]).replace('  ',' '))
    return target,list(dict.fromkeys(bad))
def decision_context(src,t):
    """An exception to one disqualification cannot grant full eligibility.
    A window for starting an activity is distinct from its duration."""
    a,b=flat(src),flat(t)
    if (re.search(r'(?:동의서|승인서|확인서|허가서|승낙서|추천서)(?:를)?(?:제출|첨부)시(?:제외|면제)',a)
        and re.search('(동의서|승인서|확인서|허가서|승낙서|추천서).{0,10}면(?:바로)?(?:신청|지원|이용|참여|응시)(?:할수있|가능)',b)
        and not re.search('(?:신청|지원|이용|참여|응시)(?:이|가)?(?:가능|할수있)',a)):
        return ['특정 결격 사유에서 빠진다는 뜻이에요. 한 가지 예외를 전체 신청 자격이나 승인으로 단정하지 마세요.']
    if (re.search(r'(서로다르|서로다르게|다르게적혀|모순되|서로맞지|내용이다르|충돌해|일치하지않)',b)
        and not re.search('다를수있|상이하|모순|정정|우선하|충돌|일치하지',a)
        and re.search(r'\d+(일|개월|년|주|시간)이내에',a)
        and re.search(r'기간|계속|유지|의무',a)):
        return ['일을 시작할 수 있는 기한과 그 이후 유지하는 기간을 구분하세요. 기한과 기간이 서로 모순된다고 단정하지 마세요.']
    return []

def measure_swap(src,body):
    if '원'not in body or '원'not in src:return []
    from fact_checks import normalize
    money=re.compile(r'(총급여|연봉|종합소득금액|재산가액|총자산|월평균소득|기준시가|월소득|지급한도|지원한도|총소득|보증금|임대료|등록금|월세|연소득)(?:액|금액)?(?:은|는|이|가|의|:|기준|최대|최소){0,3}(\d+(?:\.\d+)?)(만원|천원|억원|원)(?!당|씩)')
    if src.count('원')<2 or not re.search('급여|연봉|소득|재산|자산|기준시가|한도|보증금|임대료|등록금|월세',body):return []
    x={};y={}
    for d,t in [(x,src),(y,body)]:
        for name,n,kind in money.findall(flat(normalize(t))):
            d.setdefault(name,set()).add((n,kind))
    if len(x)<2:return []
    for k,a in x.items():
        if len(a)==1 and k in y and y[k]-a and any((y[k]-a)&v for name,v in x.items() if k!=name):
            return ['서로 다른 항목의 금액이 섞였어요. 항목 이름과 금액을 원문에서 한 쌍으로 확인하세요.']
    return []
