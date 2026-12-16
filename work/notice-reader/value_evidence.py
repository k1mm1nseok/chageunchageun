"""Lossless equality of printed won amounts and age intervals.

The proof remains verbatim. Projection runs only on temporary copies for
validation. Do not infer a multiplier from nearby headings, another amount
or an example in the language database. Explicit integer amounts only.
"""
import re
from collections import defaultdict

_AMOUNT=re.compile(r'(?<![\d.,+/\-])([1-9]\d{0,13})[ \t]*(천만|백만|만|천|억|조|)[ \t]*원(?!본|문|칙|인|서|장|이상한|고료|고지|주|단위|산지|화폐|활|격|래|가량의|재료|료|어민|조|예)')
_SCALE={'':1,'만':10000,'천':1000,'백만':1000000,'천만':10000000,'억':100000000,'조':1000000000000}
# Permit explicit price labels. A line-break before a printed cell is fine;
# never make 2억 4천만원, 1만 5천원 or 3~5천원 into separate amounts.
_COMPOUND=re.compile(r'(?:[\d.][\d.]*[ \t]*[조억천백만십]|(?:\d|(?<![가-힣])[조억천만백십])[ \t]*[~∼～\-–/+×])[\t ]*$|[0-9][ \t]*$')
_UNIT={
 'hour':r'시간당|1시간(?:당|에)|한시간(?:당|에)',
 'day':r'일당|하루(?:에|마다|당)|1일(?:당|에)',
 'month':r'월(?:에|별|간)?|달마다|한달(?:마다|에)',
 'year':r'연(?:에|간)?|매년|1년(?:에|마다)',
 'count':r'건당|1건(?:당|에)|한건(?:에|당)',
 'one':r'인당|명당|1명(?:당|에)|한사람(?:당|에)|개인별',
 'family':r'세대당|가구당|가정당|한가구(?:에|당)',
 'each':r'회당|1회(?:당|에)|한번(?:에|당)',
 'total':r'합계|총액|총',
}
def _prefix(s):
    prior=re.sub(r'[ \t]+','',s[-36:])
    if re.search(r'(?:\d+년|\d+월|\d+일|기준일|한달|개월|가정의달|공연|운영일|기간|학년|원서|교원|시행일|접수일)(?:[:：])?$',prior):return ''
    for kind,rx in _UNIT.items():
        if re.search(r'(?:'+rx+r')(?:요금|수수료|이용료|지원금|납부액|사용료|최대|최소|금액|수당|지원액|비용|상한|한도|씩|은|는|이|가|[:：]){0,4}$',prior):return kind
    return ''

def amounts(text):
    for m in _AMOUNT.finditer(text):
        prefix=text[max(m.start()-50,0):m.start()]
        if _COMPOUND.search(prefix) or re.search(r'(?:조|억|만|천|백|십)$',prefix) and not re.search('최대|최소',prefix[-2:]):continue
        if re.match(r'[ \t]*(?:[~∼～–+×]|/[\d/])',text[m.end():]):continue
        n=int(m[1])*_SCALE[m[2]]
        if not 1<=n<10**15:continue
        yield m,n,_prefix(prefix)

def matching_won(src,msg):
    """Compare already normalized strings, never mutate the stored values.
    A shared *amount* is necessary, digit overlap alone proves nothing.
    Only when the surfaces differ are projections needed. Reject a shared
    numeric token migrating to a different field after the projection.
    """
    if '원' not in src or '원' not in msg or not re.search(r'[천만억조백십]',src+msg):return src,msg
    src,msg=expand_won(src),expand_won(msg)
    ps=list(amounts(src));pm=list(amounts(msg))
    left=defaultdict(set);right=defaultdict(set)
    for key,seq in ((left,ps),(right,pm)):
        for m,value,unit in seq:key[value].add(m[2])
    nums={n for n in left.keys()&right.keys() if len(left[n]|right[n])>1}
    if not nums:return src,msg
    def rest(s,seq,omit=False):
        for m,n,u in reversed(seq):
            if n in nums:s=s[:m.start()]+(' 금액 ' if omit else str(n)+'원')+s[m.end():]
        return s
    # Do not turn an amount in the proof into evidence for a newly
    # introduced bare count in the answer.
    if re.search(r'\d',msg):
        others=[set(re.findall(r'(?<!\d)\d+(?!\d)',rest(t,seq,True))) for t,seq in ((src,ps),(msg,pm))]
        if (others[1]-others[0]) & {str(v)for v in nums}:return src,msg
    return rest(src,ps),rest(msg,pm)

def rate_conflict(src,msg):
    if '원' not in src or '원' not in msg:return False
    fees=defaultdict(set)
    for m,n,u in amounts(src):fees[n].add(u)
    for m,n,u in amounts(msg):
        if u and n in fees and '' not in fees[n] and u not in fees[n]:
            # Annual/monthly labels alone can also be calendar dates. An
            # explicit per-event and per-person rate cannot be exchanged.
            if u in ('hour','day','count','one','family','each') and fees[n]<={'hour','day','count','one','family','each'}:return True
    return False

_INTERVAL=re.compile(r'(?<![\d.])(?:만\s*|생후\s*)?([1-9]\d{0,2})\s*(개월|세)(?:\s*(이상|초과))?\s*[~∼～]\s*(?:만\s*)?([1-9]\d{0,2})\s*(개월|세)\s*(미만|이하)(?![가-힣]의)')
def age_bounds(text):
    """No conversions between years and months. An expressly labelled,
    ascending interval licenses its opening edge, not a changed upper edge.
    Require both units. '6~7세', '5년~7세', residence or durations cannot
    imply the lower edge of an age condition."""
    out=set()
    for m in _INTERVAL.finditer(text):
        a,u,op,b,v,end=m.groups()
        if v!='세' or int(a)>125 or int(b)>125 or int(a) >= int(b)*(12 if u=='개월' else 1):continue
        if re.search(r'(?:가입|거주|재직|장애정도|질병|근무|유효|체류|계약|기간|연수|보험기간|지급|이용기간|미납|교육기간)(?:기간|한지|일로부터|이상|기준|후)?[:：]?$',re.sub(r'\s+','',text[max(0,m.start()-16):m.start()])):continue
        if u=='개월' and not re.search('생후|아동|청소년|자녀|어린이|유아|아기|이용대상|나이|아이|대상연령|개월령|영아|예방접종',text[max(0,m.start()-40):m.end()+50]):continue
        out.add((a,u,op or '이상',b,v,end))
    return out

def range_licenses(src,msg):
    """Even in a preview only accept the full pair, retaining any 만."""
    bounds=age_bounds(src)
    if not bounds:return set()
    out=set()
    for a,u,x,b,v,y in bounds:
        if len([r for r in bounds if r[0]==a and r[1]==u])!=1:continue
        if re.search(r'만\s*'+a+r'\s*'+u,src) and not re.search(r'만\s*'+a+r'\s*'+u,msg):continue
        if re.search(r'(?<!\d)'+a+r'\s*'+u+r'\s*'+x+r'\s*(?:[~∼～,]\s*|이고\s*|이면서\s*)?(?:만\s*)?'+b+r'\s*'+v+r'\s*'+y,msg):
            from fact_checks import value
            out.add((value(a),u,x))
    return out

# Do not accept a substring of a compound amount as the whole price.
# Expand only explicit, descending components that fit the preceding unit.
# Preserve ambiguous or decimal sequences for separate review.
_NUMUNIT=r'(?:천만|백만|십만|조|억|만|천|백|십)'
_PART=re.compile(r'([1-9]\d{0,12})[ \t]*('+_NUMUNIT+r')?')
_CHAIN=re.compile(r'(?<![\d\.,\-])(?:[1-9]\d{0,7}[ \t]*'+_NUMUNIT+r'[ \t]*){1,4}[1-9]\d{0,7}[ \t]*'+_NUMUNIT+r'?[ \t]*원(?!서|문|본|칙|산지|단위|고료)')
_SCALES={**_SCALE,'백':100,'십':10,'십만':100000}
def expand_won(text):
    if not re.search(r'[억만천백십조][ \t]*\d',text):return text
    def expand(m):
        if _COMPOUND.search(text[max(m.start()-26,0):m.start()]):return m[0]
        terms=[(int(n),_SCALES[u])for n,u in _PART.findall(m[0])]
        if len(terms)<2:return m[0]
        if any(unit<=z or a*z>=unit for (_,unit),(a,z) in zip(terms,terms[1:])):return m[0]
        value=sum(n*u for n,u in terms)
        if value>=10**15:return m[0]
        return str(value)+'원'
    return _CHAIN.sub(expand,text)

_AM_LABEL=re.compile(r'([가-힣]{2,16})(?:의|를|은|는|이|가)?[ \t]*[)）:]?[ \t]*(?:한\s*(?:명|개|마리|시간)(?:당|에)|(?:한사람|세대|가구|시간|마리|하루|건|장|인|명|개)당)?[ \t]*(?:최대|최소|각각|각|요금|비용|금액)?[ \t]*$')
def cost_pairs(s):
    rows=defaultdict(set)
    for m,n,_ in amounts(s):
        prefix=s[max(0,m.start()-53):m.start()]
        near=_AM_LABEL.search(prefix)
        if not near:continue
        name=near[1]
        if len(name)>2 and name[-1] in '은는를을':name=name[:-1]
        if (len(name)<2 or name in {'해당','대상','대상자','비용','금액','비율','요금','최대','최소','경우','각각','지원','각자','최고','기본','한도','지급','금액은','한번','행사','지원금','지원액','가격','기준','정도','단가','이용료','수수료','등록비','납부액','신청'} or
            re.search(r'(?:부터|에서|까지|이후|이하|당|이전|초과|미만|경우|이며|받는|관련|하면|거나)$',name)):continue
        rows[name].add(n)
    return rows

def moved_price(src,msg):
    if src.count('원')<2 or '원' not in msg:return False
    from money_changes import relation,FREQ
    proof=relation(src,msg)
    if proof=='bad':return True
    raw=cost_pairs(src)
    if len(raw)<2:return False
    # The two distinct names and two prices must both be present in the
    # printed proof. No inferences about bare counts or aliases.
    for k,ys in cost_pairs(msg).items():
        if proof=='proved' and k in FREQ:continue
        if k in raw and len(raw[k])==1 and any((ys-raw[k]) & v for j,v in raw.items() if k!=j):
            return True
    return False

# Administrative price scales (e.g. 300천 원). Only an explicit multiplier
# at the amount itself may be converted. The printed statement is untouched.
_BUDGET_SCALE=re.compile(r'(?<![\d.,+\-~/×∼～–])([1-9]\d{0,2}(?:,\d{3}){1,3}|[1-9]\d{0,9})[ \t]*(천|백만)[ \t]*원(?!본|인|서|장|주|료|문|화|가량의|단위|격|칙|고료)')
_LIST=r'[\d조억천만백십][ \t]*[,，/≈~∼～–—\-+×·][ \t]*$'
def readable_won(t,source):
    if not isinstance(t,str)or not isinstance(source,str)or '원'not in t or not any(a in t for a in ('천','백만')):return t
    from expression_bank import PROTECTED
    def values(s):
        projected=expand_won(re.sub(r'(?<=\d),(?=\d{3}(?:\D|$))','',s))
        return [(n,u)for _,n,u in amounts(projected)]
    matched=list(_BUDGET_SCALE.finditer(t))
    if not matched:return t
    spans=[m.span() for m in PROTECTED.finditer(t)]
    written={n for n,u in values(source)}
    reword=t
    for m in reversed(matched):
        raw=int(m[1].replace(',',''))
        if m[2]=='천' and raw<10 or m[2]=='백만'and raw==1:continue
        n=raw*_SCALE[m[2]]
        if n not in written or n>=10**12:continue
        if any(a<m.end() and m.start()<b for a,b in spans):continue
        left=t[max(m.start()-50,0):m.start()];tail=t[m.end():m.end()+38]
        if (_COMPOUND.search(left) or re.search(_LIST,left) or re.search(r'[조억천만백십\d][ \t]*$',left)
          or re.match(r'[ \t]*(?:[~∼～＋×=+÷\-–―]|[/]\d|으로\s*표시|단위|기준의\s*표기)',tail)
          or re.search(r'단위[ \t]*[:：]?[ \t]*$',left)):continue
        amt=n
        parts=[]
        for unit,label in [(100000000,'억'),(10000,'만')]:
            count,amt=divmod(amt,unit)
            if count:parts.append(f'{count:,}'+label)
        if amt:parts.append(f'{amt:,}원')
        else:parts.append('원')
        if len(parts)>3 or not parts:continue
        shown=' '.join(parts)
        if values(shown)!=[(n,'')]:continue
        reword=reword[:m.start()]+shown+reword[m.end():]
    if reword!=t and values(reword)==values(t):return reword
    return t

def display_units(valid,keys,units,core):
    """Presentation recheck on a copy. Never lose a correct guide line."""
    idx={k:i for i,k in enumerate(keys,1)}
    changes=[]
    for i,v in enumerate(valid):
        q=v.get('spans')or[]
        if v.keys() & {'fields','amount_rows','source_note','schedule_rows','table_rows','clock_rows','calendar','time_bands','value_groups','timetable'}:continue
        if not q or any(s.get('id') not in idx or any(units[s['id']].get(a)for a in ('ocr','source_quality','diagram_context','unresolved_columns')) for s in q):continue
        t=v['text'];src='\n'.join(s['quote']for s in q)
        alt=readable_won(t,src)
        if alt==t:continue
        item,err=core.inspect(dict(role=v['role'],t=alt,support=[dict(i=idx[s['id']],q=s['quote'])for s in q]),keys,units)
        if err or not item or item['text']!=alt or q!=item['spans']:continue
        v['text']=alt
        changes.append(dict(index=i,original=t,normalized=alt))
    return changes

_EXCESS=re.compile(r'(?:초과|초과하는|초과한|초과된|넘은|넘는|넘어간|넘어가는)(?:한도)?(?:금액|금|분|비용|액|부분|만큼|돈|차액)|차액(?:을|은|만|전부|전체)|넘는만큼|초과시그만큼')
def excess_misread(proof,claim):
    if '원'not in proof or '초과'not in proof or not re.search('자부담|본인부담|개인부담|본인이부담',re.sub(r'\s+','',proof)):return False
    src,ans=[re.sub(r'\s+','',v)for v in (proof,claim)]
    return bool(re.search(r'\d+(?:만|천|백만)?원(?:을|보다)?초과(?:시|하면|한경우|할경우|하는경우|할때)',src)
        and _EXCESS.search(ans)and not _EXCESS.search(src)
        and re.search('내야|내요|냅니|냅니다|부담|본인이|지불|따로내|신청자가|내세|개인이',ans))
