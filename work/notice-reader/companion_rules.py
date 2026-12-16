"""Verbatim companion constraints attached to factual statements.

Small repeated headings and nearby prohibitions often omit a condition
spelled out in a second place. Do not import facts from other documents.
Only a unique, directly printed condition plus a matching predicate may
narrow a sentence. A proof of context never counts as a second explained
paragraph.
"""
from collections import defaultdict
import re
import binding_facts as bf
from fact_checks import check_facts
from notice_relations import flat
def plain(v):
    return not any(v.get(k)for k in ('unresolved_columns','source_quality','ocr','parent_id','diagram_context','ambiguous_panel','unreadable_page','extraction_warnings'))
def same(a,b):
    return (a.get('column')==b.get('column') and a.get('section_owner')==b.get('section_owner') and
        a.get('article')==b.get('article') and abs(a['page']-b['page'])<=1)

_MEASURE=r'\d{1,3}(?:\.\d+)?(?:[%](?![pP포])|만?원|시간|개월|명|일)'
_KIND=r'(?:지역|구역|지구|구간|시설|시장|기관|업체|대상자|근로자|신청인|사업자|주민|가구|학교|단체|중소기업)'
_EFFECT=r'할인율|부담률|가산금|보조율|납부액|지원액|지원금|부담액|신청기간|대출기간|연장기간|이용료|수수료|감면율|우대금리'
def explicit(marker,u):
    t=flat(u['text'])
    if re.search('제외|다만|할수없|불가|금지|아니|하지않|예시|가령|참고사례|적용하지',t):return
    if t.count(marker['label'])>3:return
    if any(v in t for v in ('~예정','예정인','검토중')):return
    effects=set(re.findall(_EFFECT,t))
    if len(effects)!=1:return
    stem=re.escape(marker['label'])+r'으?로'+re.escape(marker['verb'])+'된'
    sub=re.findall(stem+'([가-힣]{1,10}?'+_KIND+r')(?:은|는|의경우|에서는|에는)(최대|최소|한도)('+_MEASURE+')',t)
    bonus=re.findall(r'(\d{1,3}(?:\.\d+)?)(?:%[pP]|%포인트)(?:가|를)?(?:추가|더|높|인상)',t)
    if len(sub)>1 or len(bonus)>1:return
    if not sub and not bonus:return
    return dict(effect=effects.pop(),sub=sub[0]if sub else None,bonus=bonus[0]if bonus else None)
def link(units,passages):
    catalog=defaultdict(list);keys=list(units)
    for j,(k,u)in enumerate(units.items()):
        if not plain(u)or not bf.sure(u):continue
        if not plain(passages.get(u.get('source'),{})):continue
        mark=bf.cause(u['text'])
        if mark:catalog[mark['label']].append((j,k,u,mark))
    for name,ex in catalog.items():
        if len(ex)!=1:continue
        j,k,owner,mark=ex[0];conds=explicit(mark,owner)
        if not conds:continue
        for pos,other in enumerate(keys):
            v=units[other];x=flat(v['text'])
            if (other==k or abs(pos-j)>24 or not plain(v) or not same(v,owner) or not bf.sure(v)
                or not plain(passages.get(v.get('source'),{})) or x.count(name)!=1 or conds['effect']not in x
                or re.search('가령|예시|사례|제외|불가|다만|미지정|미선정|아닌|예외|과거|전년도|별도공고|지정취소',x)):continue
            if any(units[m].get('kind')=='section_heading'for m in keys[min(j,pos)+1:max(j,pos)]):continue
            # A differently dated designation must stand on its own.
            if re.search(r'(?:[0-9]월|피해|재해|사고|호우|홍수|재난).{0,15}'+re.escape(name),x):continue
            match=[]
            if conds['sub']:
                sub,how,m=conds['sub']
                if re.search(re.escape(name)+r'(?:은|는|에|의경우|에서는|에는)'+re.escape(how+m),x):
                    match.append('sub')
            if conds['bonus'] and re.search(r'(?<!\d)'+re.escape(conds['bonus'])+r'(?:%[pP]|%포인트)',x):
                match.append('bonus')
            if len(match)!=1:continue
            v['effect_source']={**mark,**conds,'id':k,'match':match[0]}

def constrain(v,t):
    mark=v.get('effect_source')
    if not mark or not bf.cause_missing(mark,t):return t
    name=mark['label']
    if t.count(name)!=1 or mark['anchor']in flat(t) or bf.mentions_month(mark,flat(t)):return t
    if re.search('과거|작년|지난해|전년도|이미|기존에|아니|제외|취소|인정하지|해당하지|미지정|적용되지',t):return t
    if mark['match']=='sub':
        sub,limit,amount=mark['sub']
        if sub in flat(t)or not re.search(re.escape(name)+r'(?:은|는|의 경우|에서는|에는)\s*'+limit+r'\s*'+re.escape(amount),t):return t
        prefix=bf.reason_words(mark)+' '+name+('으로' if (ord(name[-1])-0xac00)%28 not in (0,8)else '로')+' '+mark['verb']+'된 '+sub
        def amend(m):
            ending=m[1]
            if ending in ('은','는'):ending='은' if (ord(sub[-1])-0xac00)%28 else '는'
            return prefix+ending
        return re.sub(r'(?<![가-힣])'+re.escape(name)+r'(은|는|의 경우|에서는|에는)',amend,t,count=1)
    if re.search(r'(?<![\d.])'+re.escape(mark['bonus'])+r'\s*(?:%[pP]|%포인트|퍼센트포인트)',t) and re.search('추가|더해|오르|올라|높아|더붙|더해져',flat(t)):
        return bf.narrow(mark,t)
    return t

def paired_payment(t,first,second):
    """A usage restriction cannot be left in direct contradiction
    with the next sentence granting a specific paid alternative."""
    pre=first.get('paid_proviso')
    if not pre or not (plain(first)and plain(second)) or first.get('source')!=second.get('source'):return t
    label=pre['activity']
    if len(label)<3 or not label.isalpha():return t
    x,y=flat(first['text']),flat(second['text'])
    if label not in x or label not in y:return t
    # A later sentence can refer to another audience, day, or product.
    # Require the same explicit trigger, not just the same activity.
    before=x[:x.rfind(label)]
    after=y[:y.find(label)].lstrip('※*단,，')
    after=re.sub('(?:에|에는|의|은|는)$','',after)
    prefix=re.sub('(?:에는|에도|에|의|은|는|은,|는,)$','',before)
    if not 3<=len(after)<=25 or not prefix.endswith(after):return t
    if re.search('위반|미지급|미달|미납|다른날|변경된|이미',after):return t
    if re.search('미납|예외없|무관|면제|취소|제외|이용불가|아니|않|금지|불인정|잠정|할수없|결제만으로',y):return t
    if not re.search(r'별도(?:로)?(?:의)?(?:이용료|입장료|사용료|수강료|요금|비용)?(?:를|을)?(?:결제|납부|지불)(?:시|후|하면|한뒤)',y):return t
    pattern=r'(?<![가-힣])'+re.escape(label)+r'(?:을|를|은|는|도)?\s*(?:이용|신청|사용|참여)(?:할 수 없어요|하지 못해요|이 불가능해요)(?=[.!?]|$)'
    if re.search('따로내지않|요금없이|추가지불없이|내야만|따로내야|만으로는|무료로는|그대로는',flat(t)):return t
    if len(re.findall(pattern,t))!=1:return t
    return re.sub(pattern,lambda m:'요금을 따로 내지 않으면 '+m[0],t,count=1)
def guide(spans,t,keys,units,core):
    ids=list(dict.fromkeys(s['id']for s in spans))
    for k in ids:
        u=units[k];m=u.get('effect_source')
        if m and m['label'] in flat(' '.join(s['quote'] for s in spans if s['id']==k)):
            extra=m['id'];changed=constrain(u,t)
            if changed!=t and extra in keys and plain(units[extra]) and m['qualifier'] in bf.clean(units[extra]['text']):
                added=core.original_spans([dict(i=keys.index(extra)+1,q=units[extra]['text'])],keys,units)
                if added:
                    if extra not in ids:spans=spans+added
                    elif not any(m['qualifier']in bf.clean(p['quote'])for p in spans if p['id']==extra):continue
                    t=changed
        if (q:=u.get('paid_proviso'))and q['id']in ids:
            if not any('별도'in flat(z['quote'])and q['activity']in flat(z['quote']) for z in spans if z['id']==q['id']):continue
            t=paired_payment(t,u,units[q['id']])
    return spans,t

def annotate(rows,units,passages):
    """Apply the same proof to the secondary prose. The primary unit
    remains the basis of missing-anchor checks. Attach context separately
    and keep it visible in the page viewer on re-open as well."""
    import reading_map as rm
    from general_reader import missing_anchors
    keys=[k for k in units if not units[k].get('parent_id')]
    places={k:i for i,k in enumerate(keys,1)}
    audit=[]
    if not any(u.get('effect_source')or u.get('paid_proviso')for u in units.values()):return audit
    for row in rows:
        ids=[k for k in row['ids']if k in places]
        if len(ids)!=1 or row.get('details')or row.get('scope') or row.get('relation')not in ('plain',None):continue
        k=ids[0];v=units[k];q=v.get('effect_source')or v.get('paid_proviso')
        if not q or q.get('id')not in places or not plain(v):continue
        l=q['id'];other=units[l]
        if any(not plain(passages.get(units[z]['source'],{}))for z in (k,l)):continue
        t=row['body'];s=v['text']
        revised=constrain(v,t)if v.get('effect_source')else paired_payment(t,v,other)
        if revised==t:continue
        context=other['text']
        answers=[dict(i=places[z],q=units[z]['text'])for z in (k,l)]
        record=dict(id=k,context=l,applied=False,reason='qualification'if v.get('effect_source')else 'payment')
        audit.append(record)
        line,bad=rm.inspect(dict(t=revised,role='조건',support=answers),keys,units)
        if not line or bad or revised!=line['text']:record['issues']=bad;continue
        if not {k,l}.issubset({v['id']for v in line['spans']}):continue
        if check_facts(revised,s+'\n'+context)or missing_anchors(s,revised,''):continue
        row['body']=revised
        row['context']=list(dict.fromkeys(row.get('context',[])+[l]))
        row['linked_context']=l
        record['applied']=True
    return audit
