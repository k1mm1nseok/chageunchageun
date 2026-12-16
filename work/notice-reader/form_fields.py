"""Different questions answered by the same physical record.

A row of a multi-purpose form can describe what I bring, what an official
checks, and a separate price. A note about a staff-only check cannot be
used to waive the price, nor to establish a fee for an adjacent service.
Independent answers retain the full row, printed geometry and every note.
"""
from collections import defaultdict
import re
import form_responsibility as fr
from source_bands import safe
from cell_transcript import tight

_PRICE=re.compile(r'(?:수수료|발급수수료|신청수수료|비용|이용료|발급비용|발급비|신청비|등록비|사용료)')
_ONLY_AMOUNT=re.compile(r'(?:(?:\d{1,3}(?:,\d{3})+)|(?:\d{1,9}))원')
_LIMIT=re.compile(r'금지|제외|불가(?!피)')
def roles(u):
    if not u or not u.get('responsibility') or u.get('kind')!='table_row':return
    if any(u.get(f)for f in ('parent_id','unresolved_columns','source_quality','ocr','article','ambiguous_panel')):return
    data=u.get('table_cells')or{}
    cols=data.get('columns',[]); vals=data.get('cells',[])
    if not 3<=len(cols)==len(vals)<=8 or any(not isinstance(t,str)for t in cols+vals):return
    boxes=u.get('layout_boxes')or[]
    if len(boxes)<len(cols)+sum(bool(tight(s))for s in vals)or not all(safe(b)for b in boxes):return
    r=u['responsibility']
    a,s=r.get('apply_title'),r.get('check_title')
    if not (a in cols and s in cols and fr.ROW.fullmatch(tight(cols[0])) and fr.APPLICANT.fullmatch(tight(a)) and fr.STAFF.fullmatch(tight(s))):return
    if len(set(map(tight,cols)))!=len(cols):return
    if len([n for n in cols if fr.APPLICANT.fullmatch(tight(n))or fr.STAFF.fullmatch(tight(n))])!=2:return
    owner,app,check=vals[0],vals[cols.index(a)],vals[cols.index(s)]
    if [owner,app,check]!=[r.get(n)for n in ('task','submit','check')]:return
    source=tight(u.get('text',''))
    if any(tight(k)+':'+tight(v)not in source for k,v in zip(cols,vals)if tight(v)):return
    return owner,app,check,[(k,v)for k,v in list(zip(cols,vals))[1:]if k not in (a,s)]

def price_witness(related,source,claim):
    if len(related)!=1 or '원'not in claim or not (row:=roles(related[0])):return
    title,app,staff,other=row
    if len(other)!=1:return
    field,raw=other[0]
    label,task,amount=map(tight,(field,title,raw))
    if not _PRICE.fullmatch(label)or not _ONLY_AMOUNT.fullmatch(amount)or not 2<=len(task)<=42:return
    if not tight(staff)or not _LIMIT.search(tight(staff))or _LIMIT.search(tight(app)+task):return
    if re.search(r'면제|감면|금액|제외|해당자|한함|할인|수수료|비용|원미만|무료|다만',task+tight(app)):return
    if re.search(r'면제|감면|기준|한함|할인|수수료|금액|요금|제출불가|납부|비용|유료|무료|\d원',tight(staff)):return
    # Refuse a partial/fused citation, even if a number happens to match.
    if tight(source)!=tight(related[0]['text']):return
    stated=tight(claim)
    fee=re.escape(label)
    price='(?:'+re.escape(amount)+'|'+re.escape(amount.replace(',',''))+')'
    rule=re.escape(task)+r'(?:의|할때|시)?'+fee+r'(?:는|은|가|이)?'+price+r'(?:이에요|입니다|을내요|을내세요)[.]?'
    if not re.fullmatch(rule,stated):return
    return dict(row=title,column=field,value=raw,other_column=related[0]['responsibility']['check_title'])

# Alternate applications sharing the same blank form. Specific obligations
# must be read from their document column, not inferred from a blank box.
ITEMS=re.compile(r'증명사진|컬러사진|여권사진|사진|위임장|인감증명서|신분증명서|신분증|재직증명서|재학증명서|통장사본|가족관계증명서|주민등록표등본|주민등록등본|주민등록초본|등록증사본|자격증사본|사업자등록증')
def objects(text):
    return {'사진' if s.endswith('사진')else s for s in ITEMS.findall(tight(text))}
def contrasts(units):
    groups=defaultdict(list)
    for k,u in units.items():
        if not u.get('responsibility'):continue
        ref=k.rsplit('r',1)[0]
        groups[(u.get('source'),ref)].append((k,roles(u)))
    for rows in groups.values():
        if len(rows)<2 or not all(v and tight(v[1])for k,v in rows):continue
        keys=[k for k,v in rows]
        things={k:objects(v[1])for k,v in rows}
        diff=set.union(*things.values())-set.intersection(*things.values())
        if diff:yield keys,{s:[k for k in keys if s in things[k]]for s in sorted(diff)}

def prompt(data,units,index,active):
    cited=[]
    for rows,delta in contrasts(units):
        if not set(rows)<=active or not all(index.get(k)for k in rows):continue
        cited.append(dict(신청업무=[index[k]for k in rows],제출란에등장={s:[index[k]for k in keys]for s,keys in delta.items()}))
    if cited:
        data['종류별준비물']=dict(표=cited,주의='같은 서식이어도 내는 것은 종류마다 다르다. 앞면에 빈칸이 있다는 이유만으로 모두에게 내거나 붙이라고 하지 않는다. 제출란에 등장해도 대리인, 해당자 등 각 서류에 붙은 제한은 다시 읽는다. 직원 확인란의 예외를 다른 비용이나 준비물에 적용하지 않는다.')

_ACT=r'(?:붙이세요|붙여요|붙여\s*주세요|붙여야\s*해요|붙입니다)'
_JOINED=re.compile(r'(?P<head>(?:신청|신고|청구|등록|민원|접수)(?:인|자)(?:의)?\s*(?:인적\s*사항|정보|이름|성명|연락처))(?:와|과)\s*사진을\s*(?P<verb>적|쓰|작성하|기재하)고\s*,?\s*'+_ACT+r'(?=[.]|$)')
_ATTACH=re.compile(r'(?<![가-힣])(?P<p>(?:컬러\s*|증명\s*)?사진(?:\s*1\s*장)?)(?:을|를)\s*(?:(?:해당|사진)\s*칸에\s*)?'+_ACT+r'(?=[.]|$)')
def conditional_field(units,related,t):
    if '사진'not in t or '붙'not in t:return t
    if any(u.get('kind')!='text' or any(u.get(k)for k in ('ocr','source_quality','unresolved_columns','parent_id'))for u in related):return t
    source=tight(''.join(z['text']for z in related))
    if '사진'not in source or not re.search('신청인|신고인|청구인|등록자|민원인|성명',source):return t
    if not re.search(r'(?:cm|㎝|센티미터)|사진란|사진붙이는곳',source,re.I):return t
    if re.search(r'반드시|필수|모두|모든|공통|예외없이|무조건|생략|면제|제외|[0-9]장제출|[0-9]장첨부|해당자만|사진(?:을)?(?:내야|부착|붙이|첨부)',source):return t
    if len(t)>460 or not re.search(r'(?:붙이|붙여|붙입)',t):return t
    if not (_JOINED.match(t) or _ATTACH.match(t)):return t
    matched=[keys for keys,diff in contrasts(units)if '사진'in diff]
    if len(matched)!=1:return t
    if not all(max(z['page']for z in related)<units[k]['page']for k in matched[0]):return t
    full=_JOINED.match(t)
    if full:
        from ko_particles import particle
        name=full['head']
        return name+particle(name,'를')+' 적으세요. 사진을 내야 하는 신청이라면 사진 칸에 붙이세요'+t[full.end():]
    photo=_ATTACH.match(t)
    if photo:
        return '사진을 내야 하는 신청이라면 '+t
    return t
