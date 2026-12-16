"""Small source-backed edits for scope errors. Never synthesize an eligibility rule."""
import re
from scoped_guidance import compact

# The grammatical owners of an address are not automatically the people allowed to apply.
address_pair=re.compile(r'(?<![가-힣])([가-힣]{2,10})\s*\(\s*또는\s*([가-힣]{2,10})\s*\)\s*(?:의\s*)?(주민등록\s*주소지|주소지|거주지|소재지)')
def restore_owner(text,source):
    matches=list(address_pair.finditer(source))
    if len(matches)!=1:return text
    a,b,field=matches[0].groups()
    if a==b or a in ('신청','접수','방문','온라인'):return text
    scope=rf'{a}\s*또는\s*{b}'
    field=re.escape(field).replace(r'\ ',r'\s*')
    if '주민등록' in field:field=r'주민등록(?:\s*주소지|에 적힌 주소)'
    # Exact inversion at the start of a visit instruction only. Preserve all
    # destination, document and visit information after the address.
    m=re.match(rf'^{scope}(?:은|는|이|가)\s+(?:{a}|{b})의\s+({field})',text)
    if m and re.search('방문|찾아가',text[m.end():]) and re.search(r'방문\s*(?:신청|접수|제출)',source):
        return f'{a} 또는 {b}의 '+text[m.start(1):]
    return text

# A numbered procedure sometimes crosses a page boundary. A closed list
# may be rendered only if its exact step label and case survive in the same
# source unit. Do not infer a subject, add missing fields from other units,
# or make an optional verb mandatory.
FIELDS=r'(?:[가-힣]{2,10}(?:\s*[·ㆍ]\s*[가-힣]{2,10})?)'
STEP=re.compile(r'^\s*[①-⑳]\s*([가-힣 ]{1,16}(?:신청|접수|제출|등록))\s*\n[ \t]*('+FIELDS+r'[ \t]+(?:확인|등록|입력)(?:[ \t]*,[ \t]*'+FIELDS+r'[ \t]+(?:확인|등록|입력)){1,5})[ \t]*\n[ \t]*([가-힣 ]{2,26}(?:받지 않은 경우|받은 경우|없는 경우|있는 경우))')
def confirm_step_case(units,key):
    # The next line can introduce a different case. Check the closest
    # preceding branch and step numbers, ignoring duplicated table rows.
    m=STEP.match(units[key]['text'])
    if not m:return False
    number=ord(m[0].lstrip()[0])-ord('①')+1
    if number<2 or number>6:return False
    prev=[]
    for k,u in units.items():
        if k==key:break
        if u.get('parent_id') or 'table_cells' in u:continue
        if u.get('kind')!='text' or u.get('source_quality') or units[key]['page']-u['page'] not in (0,1):
            prev=[]
        else:prev.append(u['text'])
    context='\n'.join(prev[-(number+1):])[-1200:]
    branch=context.rsplit(m[3],1)
    if len(branch)!=2 or re.search('경우|면제|생략|선택 사항|선택사항|해당자만|불필요|예외',branch[1]):return False
    return re.findall('[①-⑳]',branch[1])==[chr(ord('①')+i) for i in range(number-1)]

def restore_steps(text,source):
    m=STEP.match(source)
    if not m or '→' not in source[m.end():].split('\n')[0]:return text
    if not text.startswith(m[3]):
        # A shortened object is safe only for a previously confirmed branch
        # with matching verb and polarity. Always print the full source label.
        branch=re.fullmatch(r'([가-힣]{3,15})(?:을|를)\s*(받지 않은|받은) 경우',m[3])
        short=re.match(r'([가-힣]{3,15})(?:을|를)\s*(받지 않은|받은) (?:사람|분)(?:은|는)\s',text)
        if not branch or not short or branch[2]!=short[2] or not branch[1].endswith(short[1]):return text
    actions=[]
    first=text.split('. ',1)[0]
    if not re.search('신청|등록|접수|제출',first) or re.search('필요 없|면제|생략|하지 않아|할 수 없',first):return text
    for item in m[2].split(','):
        name,verb=item.strip().rsplit(None,1)
        if any(t in name for t in ('선택','면제','예외','제외','가능','생략','불필요','금지','미등록')):return text
        if compact(name) in compact(first) or re.search(compact(name)+r'[을를]?'+verb,compact(text)):return text
        particle='을' if (ord(name[-1])-0xac00)%28 else '를'
        name=re.sub(r'\s*[·ㆍ]\s*',lambda m:'과 ' if (ord(m.string[m.start()-1])-0xac00)%28 else '와 ',name)
        actions.append(name+particle+' '+verb+'해요.')
    # Attach the complete list to the step label, not to the next method.
    return m[3]+'에는 '+m[1].strip()+' 단계에서 '+' '.join(actions)+'\n'+text

def pair_day_exception(left,right,units):
    """Keep an isolated day exception with a preceding processing interval.
    Only adjacent units of the very same passage can be joined."""
    x,y=left['ids'][-1],right['ids'][0]
    a,b=units[x],units[y]
    if a['source']!=b['source'] or not re.match(r'^\s*[※*]',b['text']):return
    keys=list(units)
    if keys.index(y)!=keys.index(x)+1:return
    if any(units[k]['source']!=a['source'] or units[k]['kind']!='text' or units[k].get('source_quality')
           or units[k].get('table_cells') or units[k].get('coordinate_reading_lines') for k in left['ids']+right['ids']):return
    limit=re.search(r'(\d+(?:[~∼-]\d+)?일)(?:이?내)(수거|처리|발송|배송|지급|결과통보|배달|발급|회신)$',compact(a['text']))
    exc=re.match(r'^\s*[※*]\s*(주말|공휴일|[월화수목금토일]요일)\s*제외[ \t]*\n\s*(?:운영|영업|이용)\s*시간\s*[:：]',b['text'])
    if not limit or not exc:return
    day=exc[1]
    tail=left['body'].strip().split('. ')[-1]
    if limit[1] not in compact(tail) or limit[2] not in compact(tail) or re.search('제외|불가|못|않|없',tail):return
    suffix=re.match(rf'^{day}(?:을|를)?\s*(?:제외하고|빼고)\s*(?=\d{{1,2}}:\d{{2}})',right['body'])
    if not suffix:return
    if re.search('제외|휴무|쉬는',b['text'].split('\n')[1]):return
    # Both statements keep their original source and are revalidated as a pair.
    return dict(left,ids=left['ids']+right['ids'],heading='기간과 이용 안내',
                body=left['body'].rstrip()+f' 이 기간을 셀 때 {day}은 빼요.\n'+right['body'][suffix.end():])
