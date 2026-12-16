"""Independent arithmetic checks for a narrow class of printed examples.

Only one explicit equality between a won-denominated base, one rate and
a printed amount. No assumption about the actual legal basis, a rounding
rule, a cap, eligibility or the amount the reader should pay.
"""
from decimal import Decimal,InvalidOperation
import re
def flat(t):return ''.join(t.split())
def clean(t):return ' '.join(t.split())
_MONEY=r'(?<![\d,.\-~～])(?:[1-9]\d{0,2}(?:,\d{3}){1,4}|[1-9]\d{0,12})\s*(?:(?:천|만|백만)\s*)?원'
_EXPR=re.compile(r'(?P<base>'+_MONEY+r')\s*(?P<parenth>[(（][가-힣 ]{2,19}[）)])?\s*'
     r'(?:(?P<of>의)\s*|(?P<times>[xX×*])\s*)(?P<rate>(?:\d{1,2}(?:[.]\d{1,4})?|100))\s*[%％]\s*'
     r'(?(of)(?:인|는|에\s*해당하는|에\s*해당하는\s*금액은|인\s*금액은)|[=＝])\s*(?P<written>'+_MONEY+r')')
_EXAMPLE=re.compile(r'^(?:[【\[(<〈《☞▶▷▸○●※＊*□◇▪\- ]{0,5})(?P<label>[가-힣 ]{0,14}?(?:예시|계산\s*예|산출\s*예|예를\s*들어))\s*[)）〉》】〉>\]：:,\- ]*\s*')
_AMBIGUOUS=re.compile(r'약[0-9]|약[가-힣]{0,4}금액|추정|대략|반올림|절사|버림|올림|미만|이상|이하|초과|이내|전후|안팎|한도|최저|최대|가산|소수점|차감|추가|제외|절삭|감액|단,|할증|매월|월평균|미포함|[\+÷/\-]|[0-9]회|합계|부담률변경')
def _value(money):
    digits,unit=flat(money).replace(',','').split('원')[0],1
    for u,r in [('백만',1_000_000),('만',10000),('천',1000)]:
        if digits.endswith(u):digits=digits[:-len(u)];unit=r;break
    return int(digits)*unit
def check(raw):
    t=clean(raw)
    if len(t)>260 or len(t)<14 or not (intro:=_EXAMPLE.match(t)):return
    if _AMBIGUOUS.search(flat(t)) or len(re.findall('[%％]',t))!=1:return
    matches=list(_EXPR.finditer(t))
    if len(matches)!=1 or len(re.findall(_MONEY,t))!=2:return
    m=matches[0]
    if m['parenth']and not re.fullmatch(r'[(（][가-힣]{1,13}포함[)）]',flat(m['parenth'])):return
    try:
        rate=Decimal(m['rate'])
        base=_value(m['base']);printed=_value(m['written'])
        amount=Decimal(base)*rate/100
    except (ValueError,InvalidOperation):return
    if (rate<=0 or amount!=amount.to_integral_value() or amount==printed
        or max(amount,base,printed)>10**14 or min(amount,printed)<=0):return
    if abs(amount-printed)<10:return
    # Derived values exist solely on the check note, outside the claim and
    # its source quote. Preserve the original spelling and scale.
    heading=f"예시에는 {m['base']}의 {m['rate']}%를 {m['written']}이라고 적었어요. 계산한 값과 달라요."
    result=f"따로 계산해 보면 {m['base']}의 {m['rate']}%는 {int(amount):,}원이에요. 실제 금액은 담당자에게 확인하세요."
    return dict(base=base,rate=m['rate'],printed=printed,calculated=int(amount),text=heading,source_note=result,quote=t)
def proof(u):
    if (u.get('kind')!='text' or '%'not in u.get('text','').replace('％','%') or any(u.get(a)for a in
        ('parent_id','source_quality','ocr','unresolved_columns','ambiguous_panel','coordinate_reading_lines','table_cells','diagram_context'))):return
    item=check(u['text'])
    if not item:return
    rows=u.get('layout_evidence')or[]
    if any(r.get(k)for r in rows for k in ('parallel_segments','origin','reading_order_inferred')):return
    if flat(''.join(q.get('text','')for q in rows))!=flat(u['text']):return
    return item

def warn(rows,t):
    for u in rows:
        if not (v:=proof(u)):continue
        if not (re.search(r'예시|예를|예로|계산예|원문에|문서에',flat(t)) and
            re.search(r'계산.{0,19}(?:맞지않|달라|다르|틀리|다릅|맞지안)|값.{0,10}(?:달라|다르|다릅)|일치하지않|서로달라|서로다른',flat(t))):
            return ['원문에서 예시로 든 금액이 계산과 달라요. 예시임을 밝히고 그대로 적용하지 않게 알려 주세요.']
    return []
def guidance(payload,units,numbers,active):
    affected=[j for k in sorted(active) if proof(units[k])for j in numbers.get(k,[])]
    if affected:payload['검산이필요한예시']=dict(근거=affected,방법='예시 안의 금액에 백분율을 적용한 계산이 원문 결과와 일치하지 않는다. 예시 상황과 원문 수치를 쉽게 풀어 쓴다. 금액은 원문에 적힌 대로 쓰고 계산한 값과 다르다고 알린다. 실제 지급액으로 단정하거나 직접 계산한 결과를 쓰지 않는다.')
def complete(valid,keys,units,core):
    for i,k in enumerate(keys,1):
        if not (v:=proof(units[k])):continue
        existing=[z for z in valid if any(s['id']==k for s in z['spans'])]
        if existing:
            existing[0]['source_note']=v['source_note']
            continue
        support=[dict(i=i,q=units[k]['text'])]
        item,err=core.inspect(dict(role='주의할 점',t=v['text'],support=support),keys,units)
        if item and not err and item['text']==v['text']:
            item.update(source_note=v['source_note'],origin='example_arithmetic')
            valid.append(item)
