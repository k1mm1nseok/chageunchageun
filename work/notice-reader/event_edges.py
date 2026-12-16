"""Check what a date or permission belongs to after all selection.

A request is not a receipt. A period end is not the start of an exception.
A year attached to income is not the date of a later declaration. Local
readings require a positive witness for the new wording. Never infer the
date of the next event or turn a provisional date into a definite promise.
"""
import re
from collections import defaultdict

def tight(s):return ''.join(s.split())

# Nominalizations with an explicitly printed procedural event.
_ACTION={
    '발급':'발급해 달라고','재발급':'다시 발급해 달라고','재교부':'다시 내달라고',
    '환불':'돌려 달라고','환급':'돌려 달라고','반환':'돌려 달라고',
    '지급':'지급해 달라고','교환':'바꿔 달라고','교체':'교체해 달라고',
    '승인':'승인해 달라고','연장':'연장해 달라고','갱신':'갱신해 달라고',
    '변경':'바꿔 달라고','감면':'줄여 달라고','면제':'면제해 달라고','해지':'해지해 달라고',
    '취소':'취소해 달라고','재등록':'다시 등록해 달라고','등록':'등록해 달라고',
}
# Both outcome-only and spurious sequential readings of a nominal phrase.
_REQUEST=re.compile(r'(재발급|재등록|재교부|'+ '|'.join(_ACTION)+r')신청(?:하[는기]|할|접수)?(?:할)?(?:시점|시|일|때)?(까지|전까지|한후|이후|전에는|전에|한뒤)')
_RESULT=re.compile(r'(?<![가-힣])(?P<r>다시[ ]*|새로[ ]*)?(?P<name>'+ '|'.join(_ACTION)+r')(?:을|를|이|가)?[ ]*(?P<stem>받을|받는|받기|받은|될|되는|되기|된|할|하는|하기|한|받아[ ]*신청할|받고[ ]*신청할|받아서[ ]*신청할|하고[ ]*신청할)[ ]*(?P<end>때까지|날까지|전까지|이후|후|뒤|전에는|전에)')
_AGE_YEAR=re.compile(r"(?<![\d.])((?:19|20)\d{2}|['’‘]\d{2})년(?:에|중|중에)[ ]*(?:연말[ ]*)?(정산|신고|납부|신청|제출)(?:을|를)?[ ]*한[ ]*(근로자|사람|분|납세자|사업자|가입자)")
_INCOME=re.compile('급여|소득|보수|임금|수입금액|매출')
_D_AFTER=re.compile(r'(?<!\d)(\d{1,2})월[ ]*(\d{1,2})일[ ]*이후(?=[에부 는,]|$)')
_D_END=re.compile(r'(?<![.\d])(\d{1,2})월[ ]*(\d{1,2})일(?:[ ]*[(][월화수목금토일](?:요일)?[)])?[ ]*까지')
def application(src,t):
    """Same operation and same boundary, not just an application noun."""
    if not any(k in t for k in _ACTION):return t
    s=tight(src);hits=list(_REQUEST.finditer(s))
    if len(hits)!=1:return t
    hit=hits[0];name,edge=hit.groups()
    if re.search(r'(?:신청(?:서|인)|접수|신청)일?(?:과|부터|에서|또는)|심사|선정|선착순|승인일|유효기간|발급일|지급일|취소일|해지일',s):return t
    after=s[hit.end():hit.end()+50]
    if re.search('반려|취소|변경|다음달|별도|신청하지|제외|않아도|아님',after):return t
    if name in ('발급','등록') and re.search('재'+name,s):return t
    if name in ('재발급','재등록','재교부') and re.search(r'(?<!재)'+name[1:]+r'(?:[시일]|신청)',s):return t
    rest=s[:hit.start()]+'|'+s[hit.end():]
    if re.search(name+'(?:을|를)?(?:받|되|하|완료|후|전|일|예정|시)',rest):return t
    forms=list(_RESULT.finditer(t))
    if len(forms)!=1:return t
    m=forms[0]
    given=m['name']
    if m['r']:
        if given not in ('등록','발급','교부'):return t
        given='재'+given
    if given!=name:return t
    if edge=='까지' and m['end']=='때까지':res='신청할 때까지'
    elif edge in ('전까지','전에','전에는') and edge==m['end']:res='신청하기 '+edge
    elif edge in ('한뒤','이후','한후') and m['end'] in ('뒤','이후','후'):res='신청한 뒤'
    else:return t
    if re.search('신청해야|신청할필요|신청하지|신청않|기다|신청없이|신청을받|신청할수없|대신신청',tight(t)):return t
    if name in ('환급','환불','반환') and not re.search('(금|료|용|돈|액|비|세|값|것|품|서류)(을|를)$',tight(t[:m.start()])):return t
    return t[:m.start()]+_ACTION[name]+' '+res+t[m.end():]

def fiscal(src,t):
    """Bind a reference year to the printed income, never the filing date."""
    terms=list(_AGE_YEAR.finditer(t))
    if len(terms)!=1:return t
    m=terms[0];y,job,person=m.groups()
    if person not in ('근로자','납세자','사업자'):return t
    s=tight(src)
    # Positive, disjoint evidence on a single income-year. A different
    # explicitly dated action anywhere in its passage makes this ambiguous.
    y0=re.escape(y)
    if not re.search(y0+r'년(?:중|귀속|도?분)',s)or job not in s or person not in s:return t
    if len(set(re.findall(r"(?:19|20)\d\d년|[‘’']\d\d년",s)))!=1:return t
    if re.search(y0+'년(?:에|에도|중|도)?(?:연말)?'+job,s):return t
    if re.search('세액의|납부연도|계약연도|신고한해|기준연도|사망일|중도퇴사|원칙적으로|이듬해',s):return t
    qualified=[z for z in src.splitlines()if y+'년' in tight(z)]
    if not qualified or not all(_INCOME.search(tight(z))for z in qualified):return t
    if not re.search(y0+r'년(?:중|귀속|도?분).{0,32}(?:근로소득|사업소득|급여를받|소득이있|소득을얻|임금을받|소득이발생|소득금액)',s):return t
    # Only bind an already present expression. No inferred obligation.
    if not ('소득' in t and '소득' in s):return t
    action='연말정산' if '연말' in m[0] else job
    if action not in s:return t
    particle='을' if action in ('연말정산','정산','신청','제출')else'를'
    return t[:m.start()]+y+'년에 생긴 소득에 대해 '+action+particle+' 한 '+person+t[m.end():]

def end_dates(rows):
    """Additional corroboration from a separate linked range with same end."""
    index=defaultdict(list)
    for row in rows:
        t=row['text']
        if re.search('미정|변경될|예정|연장되|예시|가령|경우에만',t):continue
        for m in _D_END.finditer(t):
            last=tuple(int(v)for v in m.groups())
            for span in row.get('spans',[]):
                src=tight(span['quote'])
                mm,dd=last
                if re.search(r'(?<!\d)\d{1,2}(?:월|[./])\d{1,2}(?:[.]|일)?(?:\([월화수목금토일](?:요일)?\))?(?:부터|[~∼～–])(?:\d{4}[년.])?0?'+str(mm)+r'(?:월|[./])0?'+str(dd)+r'(?!\d)',src):
                    index[last].append((span['id'],row))
    return index

def expired(src,t,corroborated,used):
    """Only explicit after-the-end semantics. Do not change an explicit 이후."""
    if '이후'not in t or not corroborated:return t
    s=tight(src)
    if '이후'in s or '일이후부터'in tight(t) or re.search('조기|변경될|연장|당일|마감일포함|마감시각|당해|종료일로부터|별도|마감시간',s):return t
    if not re.search('(?:기간|행사|사업|이용|지원|접수|신청)종료',s):return t
    if not re.search(r'종료(?:[이한된]*후|뒤|한다음|되면|.{0,76}(?:또는|혹은).{1,15}(?:후|뒤))',s):return t
    terms=list(_D_AFTER.finditer(t))
    if len(terms)!=1:return t
    m=terms[0];stamp=tuple(int(a)for a in m.groups())
    if re.search(r'부터|최대|오전|오후|시까지|일전|신청일|갱신일|영업일|예정|조기',tight(t)):return t
    # A second statement must bind that very day, a second source and
    # an actual common action noun, not the presence of a date alone.
    verbs='접종|발급|등록|접수|제출|신청|수강|방문|이용|결제|지급|공연|납부|제공|수거|할인|대여|관람|입장|주차|예약|반납|체험|모집'
    subjects=[v for k,v in corroborated.get(stamp,[]) if k not in used and
              set(re.findall(verbs,s))&set(re.findall(verbs,tight(v['text'])))&set(re.findall(verbs,tight(t)))]
    if not subjects:return t
    if len({tight(x['text'])for x in subjects})>1 and len(corroborated)>1:return t
    years=lambda x:set(re.findall(r'(?<!\d)(?:19|20)\d{2}(?=[.년/])',tight(x)))
    if any(years(x['text'])and years(t) and years(x['text'])!=years(t)for x in subjects):return t
    return t[:m.end()-2].rstrip()+'이 지난 뒤'+t[m.end():]

def endpoint(source,t,index,ids):
    proposals=[(k,o) for k,o in (('application_stage',application(source,t)),
        ('reference_year',fiscal(source,t)),('period_after_end',expired(source,t,index,ids)))if o!=t]
    if len(proposals)!=1:return t,None
    k,new=proposals[0]
    if re.findall(r'\d+',t)!=re.findall(r'\d+',new):return t,None
    return new,k

def context_units(clause,units,keys,positions):
    """A hanging particle or overprinted cell must bind to actual text.

    The original layout may contain two text layers. Do not silently
    squeeze repeated Korean characters. Match the entire independent text
    stream on the same page and require a unique, continuous range.
    """
    ids=clause.get('fact_ids',[])
    if len(ids)!=1 or ids[0]not in positions:return
    key=ids[0];u=units[key];s=tight(u.get('text',''))
    if not s or u.get('source_quality') or u.get('ocr')or u.get('diagram_context')or u.get('unresolved_columns'):return
    if s!=tight(clause.get('unit_evidence')or''):return
    if u.get('kind')=='text':
        if not re.match('까지|까지는|전에|후에는|이후|이전에|전까지|뒤에는',s):
            return ids
        idx=positions[key]
        if idx<1:return
        left=units[keys[idx-1]]
        if not (left.get('kind')=='text'and left['page']==u['page'] and re.search('신청(시|일|때)?$',tight(left['text']))):return
        if any(left.get(v)!=u.get(v)for v in ('article','column','panel_heading','list_ref','layout_quality','parent_id')):return
        return [keys[idx-1],key]
    if u.get('kind')!='layout_cell' or len(s)<48 or len(s)>3200 or s[0::2]!=s[1::2]:return
    unique=s[::2]
    native=[(k,tight(units[k]['text']))for k in keys if units[k].get('kind')=='text' and units[k]['page']==u['page']]
    options=[]
    for i,(k,t)in enumerate(native):
        if not t or not unique.startswith(t):continue
        text='';refs=[]
        for j,v in native[i:i+18]:
            if not v or not unique.startswith(text+v):break
            text+=v;refs.append(j)
            if text==unique:
                options.append(refs);break
    if len(options)==1:return options[0]

def simple(c):
    return (c.get('state')=='generated' and not c.get('details') and not c.get('context_ids')
            and not c.get('linked_rule') and not c.get('semantic_blocks') and not c.get('meaning_uncertainty')
            and not c.get('table_rows') and not c.get('original_rows') and not c.get('source_facts')
            and not c.get('missing_explanation')and not c.get('reading_notes')
            and (not c.get('reading_structure')or c['reading_structure']==dict(lead=c.get('text'),details=[],relation='plain')))

def pass_checks(proposal,src,core):
    from fact_checks import check_facts
    if check_facts(proposal,src)or core.numeric_crosscheck(proposal,src):return False
    if core.decision_guard.polarity_errors(src,proposal)or core.decision_guard.exception_error(src,proposal):return False
    return True

def clauses(result,units,keys,core):
    """Keep input IDs unaltered for the coverage audit. Supplement the link."""
    log=[];changes=[];idx={k:i for i,k in enumerate(keys)}
    for j,section in enumerate(result.get('items') or []):
        for i,c in enumerate(section.get('clauses')or []):
            old=c.get('text')or''
            if not _RESULT.search(old)or not simple(c):continue
            ids=context_units(c,units,keys,idx)
            if not ids or any(any(units[k].get(v)for v in ('source_quality','ocr','table_cells','diagram_context','unresolved_columns'))for k in ids):continue
            sources=list(dict.fromkeys(units[k]['source']for k in ids))
            if not all(units[k]['source']in result.get('passages',{})and
                       tight(units[k]['text'])in tight(result['passages'][units[k]['source']]['text'])for k in ids):continue
            joined='\n'.join(units[k]['text'] for k in ids)
            new=application(joined,old)
            if new==old or not pass_checks(new,joined,core):continue
            item=dict(c,text=new,unit_evidence=joined,sources=sources,direct_sources=sources,
                      context_ids=[v for v in ids if v not in c.get('fact_ids',[])])
            if c.get('reading_structure'):item['reading_structure']=dict(c['reading_structure'],lead=new)
            changes.append((section['clauses'],i,item))
            log.append(dict(where=[j,i],reason='application_stage',before=old,after=new,sources=ids))
    for group,at,item in changes:group[at]=item
    return log

def certify(core,units,keys,r,s):
    z=core.inspect(dict(t=s,role=r['role'],support=[dict(i=keys.index(v['id'])+1,q=v['quote'])for v in r['spans']]),keys,units)
    new,why=z
    addr=lambda w:[(v['id'],v['page'],v['quote'])for v in w['spans']]
    return not why and new and new['text']==s and new['role']==r['role']and addr(r)==addr(new)
def apply(result,rows,units,keys,core):
    changes=[];log=[]
    def eligible(x):return x.get('spans')and not any(x.get(k)for k in ('nav_table','row_units','when_needed','printed_request','field_witness','scope_disputed','situation','notation_proof'))
    ends=end_dates(rows)
    for j,r in enumerate(rows):
        if not eligible(r):continue
        ids=list(dict.fromkeys(u['id']for u in r['spans']))
        raw='\n'.join(u['quote'] for u in r['spans'])
        s,why=endpoint(raw,r['text'],ends,set(ids))
        if not why:continue
        if any(any(units[k].get(b)for b in ('unresolved_columns','diagram_context','ocr','source_quality'))for k in ids):
            # A mixed OCR label can never supply a new number. A printed,
            # corroborated inclusive end can clarify its own boundary only.
            if why!='period_after_end':continue
            m=_D_AFTER.search(r['text'])
            stamp=tuple(map(int,m.groups()))
            if not any(not any(units[u['id']].get('source_quality') or units[u['id']].get('ocr') for u in row['spans'])
                       for k,row in ends[stamp] if k not in ids):continue
        if not certify(core,units,keys,r,s):continue
        changes.append((r,s))
        log.append(dict(where=j,reason=why,before=r['text'],after=s,sources=ids))
    log.extend(clauses(result,units,keys,core))
    for r,s in changes:r['text']=s
    return log
