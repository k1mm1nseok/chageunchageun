"""Keep what a condition, amount, rate or exception is *about*.

The only inputs to these decisions are verbatim expressions, the printed
line and cell geometry and edition-independent Korean syntax. Neither an
index hit nor a plausible name is a licence to add a denominator or a role.
"""
import re
from collections import defaultdict
from datetime import datetime

def tight(t):
    return re.sub(r'[\s\u200b\ufeff]+','',t)
def clean(t):return ' '.join(t.split())
def label(s):return tight(s).strip('□◦○▪■•-※*＊')
def words(s):return [w for w in re.findall('[가-힣]{2,}',s)]
def snippets(s):
    return re.split(r'(?<=다[.])\s+|(?<=요[.])\s+|(?<=죠[.])\s+|\n',s)
def currency(t):
    return [k.replace(',','') for k in re.findall(r'(?<![\d,])\d[\d,]*(?:\.\d+)?(?:천만|백만|만|천|억)?원(?!본)',tight(t))]
def original_note(p,a,b):
    # The printed box, as well as the native text, must put a note at the
    # right of a specific named row. A free-standing footnote is not enough.
    x=label(a);y=tight(b)
    if not (y.startswith(('※','＊','*'))and 5<=len(y)<=58 and len(currency(y))==1 and
            re.match(r'(?:□|▪|○|•|◦|▸)',tight(a)) and 4<=len(x)<=61):return
    if re.search('공통|전체|다만|별도|한함|제외|각각|조건|경우|초과|단,|모두',y)or currency(a):return
    xy=tight(a)+y
    geom=p.get('coordinate_reading_lines',[])+[r.get('text','') for r in p.get('layout_evidence',[])]
    if xy not in {tight(k)for k in geom}:return
    parens=re.search(r'[(（]([^(),/·]{2,26})[)）]$',x)
    core=parens[1] if parens else x
    if not re.search('[가-힣]{2}',core)or re.search('등$|제외|또는|예[시)]|가능|이하|이상',core):return
    return dict(target=core,subject=clean(a.lstrip('□▪○•◦▸ ')),amount=currency(y)[0],note=clean(b))
def sure(u):
    return u.get('kind','text')=='text' and not any(u.get(k)for k in ('parent_id','source_quality','unresolved_columns','table_cells','diagram_context'))
def sealed_notes(units,passages):
    out={};last=None
    parents={u.get('parent_id')for u in units.values()}
    for k,u in units.items():
        key=u.get('source');p=passages.get(key,{})
        if (last and k not in parents and sure(u)and sure(out[last])and key==out[last].get('source')
             and out[last].get('column')==u.get('column')and last not in parents):
            old=out[last];left,right=old['text'],u['text']
            note=original_note(p,left,right)
            if note and tight(left+right) in tight(p.get('text','')):
                if tight(p['text']).count(tight(left+right))==1:
                    out[last]=dict(old,text=left+'\n'+right,inline_amount=note,
                      layout_evidence=[z for z in p.get('layout_evidence',[])if tight(z['text'])==tight(left+right)])
                    last=None;continue
        out[k]=u;last=k
    return out
_SHARE=re.compile(r'(?P<agent>[가-힣]{1,12}?)(?:이|가)?부담(?:하는|할)?(?:금액|금|액|분|비율|률)[（(]([1-9]\d?(?:\.\d+)?%)[）)]')
_RATE=r'\d{1,3}(?:[.]\d+)?[ ]*%'
def shares(source):
    a=tight(source)
    if not ('부담'in a and '%'in a):return []
    return [m[2] for m in _SHARE.finditer(a)]
_DOUBLE=re.compile(r'(?P<who>[가-힣]{1,12})(?:이|가)\s*(?:내는|낸|부담한|부담하는|실제로\s*낸|실제로\s*부담한)\s*(?P<fee>[가-힣]{1,9}(?:비용|금액|료|금|비|액)|비용|금액|돈|값)(?:\s*중|의)\s*(?P<p>'+_RATE+r')')
# A printed share in parentheses explains the portion of a charge
# that someone pays. It is not another rate to multiply by. Bind both
# the named payer and charge to the same citation before clarifying
# an ellipsis in a multi-clause guide. No inferred arithmetic.
_PLUS=re.compile(r'(?<![가-힣])(?P<who>[가-힣]{2,10}?)(?:이|가)\s*(?:내는|낸|부담한|부담하는|실제로\s*낸|실제로\s*부담한)\s*(?P<fee>[가-힣]{1,9}(?:비용|금액|료|금|비|액))(?P<link>\s*중|의|\s+)\s*(?P<p>'+_RATE+r')(?=(?:만|에\s*한|를|를?\s*지원))')
_OWNERS=r'근로자|근무자|임차인|신청인|신청자|가입자|대상자|수강생|계약자|학생|이용자|참여자|가입인|본인|환자|주민|입주자|세입자|소비자|수혜자|구매자|수급자|보호자|수강자'
def _one_share(source,t):
    if t.count('%')!=1 or source.count('%')!=1:return t
    hits=list(_PLUS.finditer(t))
    if len(hits)!=1:return t
    m=hits[0];who=m['who'];fee=m['fee'];percent=tight(m['p'])
    if not re.fullmatch(_OWNERS,who) or not re.search(r'지원|지급',t[m.end():m.end()+21]):return t
    if not 0<float(percent[:-1])<100:return t
    bits=[tight(s) for s in snippets(source) if '%' in s]
    if len(bits)!=1:return t
    a=bits[0]
    if not re.search(r'(?:^|[^가-힣]|경우|대해|때|은|는|의|에|한함|만|대상|한|시|중|면|해당)'+who+r'(?:이|가)?부담(?:금액|금|액|분|비율|률)[(（]'+re.escape(percent)+r'[)）](?:에한하여|에한해|만|을|를|에대하여|에대한|의)?(?:전액)?(?:지원|지급)',a):return t
    # Do not borrow a different charge, even if its rate happens to match.
    if fee not in tight(source) or re.search('부담금|부담액|부담분|비율',fee):return t
    # Short predicates often inherit the exact charge from an immediately
    # adjacent reference. Never cross past a different charge or recipient.
    if fee not in a:
        lines=[tight(x)for x in snippets(source) if tight(x)]
        prev=lines[lines.index(a)-1] if lines.index(a)>0 else ''
        if fee not in prev or not re.search(r'지원|지급',prev):return t
        if not re.search(r'(?:경우|[한인]때|한하[여고]|^[-※○]*'+who+r'부담)',a):return t
        if re.search(r'[가-힣]{1,8}(?:료|비용|수당|교육비|의료비|부담금)(?=의|에|을|를|중|는|은|과|와|[0-9])',a.split(who+'부담')[0]):return t
    if re.search('제외|초과|한도|않|미만|최대|최소|이상|이하|상한|중에서|선택|아니|공제|감액|환급|별도|추가|차감|반납|제한|할인|다만|이내|부터|까지|금지|불가|중단|폐지|정지|지원안|지원못|예정없',a):return t
    if a.count('부담')!=1 or len(re.findall(r'부담(?:금|분|액|률|비율)',tight(source)))!=1:return t
    clause=next((seg for seg in re.split(r'[,，](?!\d)|(?<=다\.)\s+|(?<=요\.)\s+|\n',t)if m[0]in seg),'')
    if not clause or re.search(r'불가|금지|지원안|지원못|할인|않|아니|이상|이하|초과|미만|다시|이미|차감|추가|반납|환급|최대|최소|보다|한도|이내|까지|에서|제외|별도|공제',tight(clause)):return t
    return t[:m.start()]+fee+' 가운데 '+who+('이' if (ord(who[-1])-0xac00)%28 else '가')+' 내는 몫인 '+m['p']+t[m.end():]

def fix_base(source,t):
    if '%' not in t or '부담' not in source:return t
    a=_one_share(source,t)
    if a!=t:return a
    base=shares(source)
    if len(base)!=1 or len(re.findall(_RATE,t))!=1 or tight(re.search(_RATE,t)[0])!=base[0]:return t
    if re.search(r'중에서|별도|최대|최소|상한|초과|제외|할인율|한도|환급률|(?:금|료|액|비)(?:의|중)\s*\d|[이상미초]하|이상|미만|다만',source):return t
    if not re.search('지원|지급|부담',t)or len(shares(source))!=len(re.findall(_RATE,source)):return t
    if not re.search('지원|지급',source) or re.search('근로자가부담한|회사부담|사용자부담|기관부담|사업주부담|정부부담|공급자부담',tight(source)):return t
    if re.search(r'할인|아니|깎아|다시|이미|차감|추가|반납|환급',t):return t
    def swap(m):
        who=m['who']
        if who not in tight(source) and not (who in ('본인','신청자','신청인') and re.search('본인|신청[자인]|임차인|근로자|가입자|수혜자|수급자|이용자|대상자|참여자|환자|학생|가입인',tight(source))):return m[0]
        s='가' if not(ord(who[-1])-0xac00)%28 else '이'
        val=m['fee']
        if val not in ('돈','비용','금액','값') and not val.endswith(('비','액','료','금')):return m[0]
        fee=(val+' 가운데 ' if val not in ('돈','비용','금액','값')else '')
        return fee+who+s+' 내는 몫인 '+m['p']
    # The original route is only for a standalone first-person
    # description with its own charge in the sentence being rewritten.
    # A fee printed elsewhere or a different payer takes precedence.
    if len([s for s in snippets(source) if tight(s)])>1:return t
    if re.search(r'않|금지|불가|공제|제한|할인|아니|면제|미지급|미지원|폐지|중단|미포함|환불|정지|불인정',tight(source)):return t
    if re.search(r'않|불가|금지|이상|이하|다시|초과|제외|최대|최소|지급안|지원안',tight(t)):return t
    for m in _DOUBLE.finditer(t):
        if m['who'] not in ('본인','신청자','신청인'):return t
        if re.search(r'(?:료|지원비|수강비|등록비|교육비|의료비|보험금|교재비|통신비|교통비|수당)',tight(source)) and m['fee'] not in tight(source):return t
    original=t
    t=_DOUBLE.sub(swap,t)
    if t!=original:t=re.sub(r'(내는 몫인 \d{1,3}(?:\.\d+)?\s*%)에 해당하는 금액(?=만)',r'\1',t)
    return t
def sign_issues(s,t):
    a,b=tight(s),tight(t)
    if not ('서명날인'in a and '서명'in b):return []
    if re.search('서명또는|서명이나|서명하거나|서명[(/·]인|서명과도장중|날인또는서명',a):return []
    if re.search(r'서명(?:을)?(?:하거나|또는|이나|과도장중)|서명(?:및|과)(?:날인|도장)(?:을)?(?:중하나|중택)',b):
        return ['서명 날인을 임의로 서명이나 도장 중 선택으로 바꾸지 마세요. 선택지 전체와 원래 칸 이름을 그대로 보존해요.']
    return []

# A time and its cause may restrict a declaration. Only apply this
# constraint to the explicitly named designation, not all topics in a PDF.
_CAUSE=re.compile(r'(?P<m>(?<!\d)(?:[1-9]|1[0-2])월)\s*(?P<why>[가-힣 ]{2,23}?)(?:으?로\s*(?:인해|인한|인하여)|\s*때문에)\s*(?P<name>[가-힣]{2,14}?)(?:으?로)\s*(?P<how>선포|지정|선정|공표|인정|판정)(?:된|한|받은|되었|을\s*받은)')
def cause(source):
    if '월' not in source:return
    m=_CAUSE.search(clean(source))
    if not m or not m[3].endswith(('지역','구역','지구','대상','대상자','업체','시설','기관','단체','사업장','구간')):return
    phrase=m['why'].strip()
    reason=re.sub(r'^(?:극심한|심각한|대규모|갑작스러운|최근의|특정|지속적인|심한|강한|집중적인|발생한)\s*','',phrase)
    reason=re.sub(r'(?:으로|로)$','',tight(reason));reason=re.sub('피해$','',reason)or reason
    if not 2<=len(reason)<=15:return
    return dict(month=m[1],why=phrase,label=m[3],anchor=reason,verb=m[4],qualifier=clean(m[0]))
def cause_missing(mark,t):
    z=tight(t)
    if mark['label']not in z or not re.search(r'\d+\s*(?:%|만?원|일|명)|혜택|지원|입주|무료|신청|면제|할인|자격',z):return False
    reason=mark['anchor'];present=reason in z or (reason=='호우' and re.search('큰비|많은비|폭우|비가많이',z)) or (reason=='폭설'and '큰눈'in z)
    return not (mentions_month(mark,z) and present)

def mentions_month(mark,z):
    return bool(re.search(r'(?<!\d)'+mark['month'],z))
def reason_words(mark):
    # Use a full clause only for explicitly stated damage. Keep the event,
    # severity and month. A decision about the name is still shown verbatim.
    why=mark['why'];month=mark['month']
    x=re.fullmatch(r'(극심한|심각한|심한|큰)\s*([가-힣]{2,10})\s*피해',why)
    if x:
        danger={'호우':'큰비','폭설':'큰눈','폭우':'폭우'}.get(x[2],x[2])
        if danger.endswith(('비','눈','우','난','풍','재','염','진','수','해')):
            join='으로' if (ord(danger[-1])-0xac00)%28 not in (0,8) else '로'
            return month+'에 '+danger+join+' 피해가 '+('매우 ' if x[1]=='극심한'else '')+'커서'
    return month+' '+why+('으로' if (ord(why[-1])-0xac00)%28 not in (0,8) else '로')

def link_exceptions(units):
    # A lower or upper waiting period followed by an explicit early/late
    # permission in a proviso with the same duration. Carry the exception
    # with that waiting period, not the sibling clauses in the list.
    prior=None
    for k,u in units.items():
        if u.get('parent_id'):continue
        if prior and sure(u) and sure(units[prior]) and u.get('page')==units[prior].get('page')and u.get('column')==units[prior].get('column'):
            last=units[prior];before=tight(last['text']);after=tight(u['text'])
            matches=re.findall(r'(?<!\d)(\d{1,3}(?:년|개월|주|일))이상(?:경과|지나|재직|근무|거주|가입)',before)
            if (re.match(r'^(?:[※*○\-])?(다만|단[,，])',after)and len(matches)==1 and len(after)<240
                 and matches[0]in after and re.search(re.escape(matches[0])+r'(?:이지나기|을채우기|이지날|경과|도달)?(?:이전|전에도|전이라도|미만)',after)
                 and re.search('허가|가능|할수있|인정|예외|받을수있|허용',after)):
                last['time_proviso']=dict(id=k,limit=matches[0])
            if ('불가'in before or '금지'in before or '할수없'in before)and re.match(r'(?:※|\*|단[,，]|다만)',after)and re.search(r'별도(?:로)?(?:[가-힣]{0,5})(?:결제|납부|지불)(?:시|후|하면|한뒤)',after):
                m=re.search(r'([가-힣]{2,13})(?:은|는|이|가)(?:이용)?(?:불가|금지|할수없)',before)
                if not m: m=re.search(r'([가-힣]{2,13})(?:이용)은(?:불가|금지)',before)
                if m:
                    # Exact longest repeated activity (excluding the
                    # generic verb for use) in the neighbouring payment note.
                    w=re.sub('이용$','',m[1])
                    activity=next((w[i:]for i in range(len(w)-1)if w[i:]in after and w[i:] not in ('이용','사용','방문','입장')),None)
                    if activity:last['paid_proviso']=dict(id=k,activity=activity[-6:])
        prior=k
def scoped_messages(ids,units,t,is_guide=False):
    ans=tight(t);err=[]
    for k in ids:
        if k not in units:continue
        u=units[k]
        q=u.get('inline_amount')
        if q and q['amount']in currency(t) and sum(currency(units[j]['text']).count(q['amount'])for j in ids if j in units)==1:
            local=[s for s in snippets(t) if q['amount'] in currency(s)]
            if any(q['target']not in tight(sentence)for sentence in local):
                err.append('같은 줄의 금액은 '+q['subject']+'에 붙은 안내예요. 그 항목 이름과 금액을 한 문장에 쓰고 큰 분류 전체의 금액으로 넓히지 마세요.')
        data=u.get('joint_dates')
        if data and any(dt in ans or fmt in ans for dt,fmt in data['days']):
            # Keep equivalent names for an extra period. A real general or
            # new period named in this paragraph is not a fictitious one.
            own=tight(data['label'])
            others=' '.join(tight(units[x]['text'])for x in ids if x in units)
            if (re.search('추가|미달|잔여|잔여분|예비|미충원|잔여석|추첨',own) and
              any(word not in others and word in ans for word in ('전체모집','일반모집','일반접수','전체접수','전체신청','신규모집'))):
                err.append('같은 칸의 여러 날짜에 별개 모집 이름을 붙이지 마세요. 왼쪽의 '+data['label']+'에 딸린 여러 기간이에요.')
        if not is_guide:continue
        e=u.get('time_proviso')
        if e and e['limit'] in ans and re.search('이상|경과|지나|지났|지낸|기다려|지나야|이후|부터',ans):
            if e['id'] not in ids or not re.search('전에도|전이어도|앞당|앞서|지나지않|안지나|이전에도|되기전|전이라도|못채워|채우지않',ans):
                err.append('이 기간이 지나기 전에도 허용하는 바로 다음 단서가 있어요. 해당 대상과 조건까지 함께 근거를 붙여 설명하세요.')
        paid=u.get('paid_proviso')
        if paid and paid['activity']in ans and re.search('안돼|못해|못써|못들어|수없|금지|불가',ans):
            if paid['id']not in ids or not re.search('별도|따로|내면|결제|이용료|요금을내',ans):
                err.append('다음 각주에 돈을 따로 내고 이용할 수 있는 경우가 있어요. 그 경우와 시간 제한도 같은 항목에 설명하세요.')
    return list(dict.fromkeys(err))
_DATE=re.compile(r'(?<![\d.])((?:19|20)\d\d)[.] *([0-1]?\d)[.] *([0-3]?\d)(?:[.]|일)(?!\d)')
def printed_windows(p):
    """A vertically centred merged field can be above two or more dates.
    Associate its printed subject only if a complete, adjacent rectangle
    has exactly the same height and a single unique label. No interpolation."""
    cells=p.get('layout_cells',[])
    if (not 2<=len(cells)<=35 or p.get('unresolved_columns') or p.get('ocr') or p.get('extraction_warnings')):return
    for rc in cells:
        x=rc.get('bbox')
        if not x or len(x)!=4:continue
        text=rc['text'];rows=[s.strip()for s in text.splitlines() if s.strip()]
        dates=[(_DATE.match(w),w)for w in rows if _DATE.match(w)]
        if not 2<=len(dates)<=6 or not all(len(w)<90 for w in rows):continue
        if any(re.search(r'[:：]?[가-힣]{2,}(?:접수|대상|모집|신청)',z) for _,z in dates):continue
        days=[];valid=True
        for match,_ in dates:
            y,m,d=map(int,match.groups())
            try:datetime(y,m,d)
            except ValueError:valid=False;break
            days.append((str(m)+'월'+str(d)+'일',str(m)+'.'+str(d)+'.'))
        if not valid or len(set(days))!=len(days):continue
        labels=[]
        for lc in cells:
            box=lc.get('bbox')
            if not box or len(box)!=4:continue
            if max(abs(a-b)for a,b in zip([x[0],x[1],x[3]],[box[2],box[1],box[3]]))>1.25:continue
            group=clean(lc['text'])
            if (4<=len(group)<=45 and re.search(r'접수|신청|등록|모집|제출|면접|예약|수강|납부',group)
              and not re.search(r'\d|※|제외|불가|별도|[:：]',group) and
              sum(1 for s in lc['text'].splitlines()if not s.strip().startswith(('(','（')) and re.search('모집|신청|접수|등록|예약|납부|제출|면접|수강',s))==1):
                labels.append(group)
        if len(labels)==1:
            yield dict(label=labels[0],days=days,lines=[s for _,s in dates],contents=text)
def mark(units,passages):
    groups=defaultdict(dict)
    for k,u in units.items():
        if not u.get('parent_id'):groups[u.get('source')][k]=u
    for ref,cells in groups.items():
        p=passages.get(ref,{})
        for data in printed_windows(p):
            label0=data['label'].split('(')[0].strip()
            lefts=[k for k,v in cells.items() if tight(label0)in tight(v['text'])]
            if not lefts:continue
            for k,v in cells.items():
                if not (v.get('kind') in ('layout_cell','text') and not v.get('source_quality')):continue
                if all(tight(r)in tight(v['text']) for r in data['lines']):
                    v['joint_dates']={**data,'left':lefts[0]}
    link_exceptions(units)
    details=[]
    for k,u in units.items():
        if sure(u)and (x:=cause(u['text'])) and len(u['text'])<=320:details.append((k,u,x))
    counts=defaultdict(set)
    for k,u,x in details:counts[x['label']].add(x['qualifier'])
    for k,u,x in details:
        if len(counts[x['label']])!=1:continue
        for key,other in units.items():
            if other.get('page')!=u['page']or other.get('source_quality')or other.get('parent_id'):continue
            if x['label']not in tight(other['text']):continue
            if key!=k and not (other.get('table_cells') or other['kind']=='layout_cell'):continue
            other['cause_qualifier']=dict(x,id=k)
    return units

def prepare(units,passages):
    return mark(sealed_notes(units,passages),passages)

def guidance(units,index,active):
    result=[];seen=set()
    for k in units:
        if k not in active or not index.get(k):continue
        u=units[k]
        for key,why in [('inline_amount','오른쪽 금액은 같은 줄의 세부 항목에 표시됨'),('time_proviso','기간보다 일찍 허용하는 조건'),('paid_proviso','비용을 별도로 내면 이용하는 조건'),('joint_dates','같은 표 한 칸 안에 있는 여러 일정'),('cause_qualifier','특정 시점과 사유로 지정된 대상')]:
            if key not in u or not isinstance(u[key],dict):continue
            data=u[key];other=data.get('id') or data.get('left')
            ids=[*index[k],*index.get(other,[])] if other and other!=k else list(index[k])
            if other and other not in index:continue
            extra=data.get('target')or data.get('label') or data.get('activity')or data.get('limit')
            ident=(why,tuple(ids),extra)
            if ident in seen:continue
            result.append(dict(ids=ids,rule=why,focus=extra));seen.add(ident)
    return result[:40]

def scalar_errors(src,t):
    alert=[]
    if fix_base(src,t)!=t or any(tight(m['p'])in shares(src) for m in _DOUBLE.finditer(t)):
        alert.append('부담금 뒤 괄호의 비율은 본인이 내는 몫이에요. 이미 낸 돈에 다시 곱하면 안 돼요.')
    if shares(src) and re.search(r'부담(?:하는)?(?:금|액|분)의[0-9.]+%',tight(t)):
        alert.append('같은 금액에서 한 번 더 비율을 뺀 것으로 설명했어요. 괄호 안의 비율을 확인하세요.')
    import time_bands
    alert.extend(time_bands.explicit_pairs(src,t))
    alert.extend(sign_issues(src,t))
    return alert
def controlled_connective(source,t):
    """Keep an exception only if the entire list, age/duration, reason
    and early permission survive. No generic 'however' to bypass a check."""
    if not re.match(r'^\s*(?:다만|단[,，])',source)or len(source)>320 or not t.strip():return t
    x=tight(source);y=tight(t)
    if re.search('다만|예외|하지만|그러나|경우에|단,',y):return t
    if not (re.search(r'필요할경우.{0,40}(?:경과이전|이전에도|전이라도).{0,30}(?:할수있|가능)',x)
        and re.search(r'필요하(?:면|다면).{0,38}(?:전에도|전이라도|이전에도).{0,32}(?:할수있|가능)',y)):return t
    if re.search(r'제외|불가|허용하지|않|반드시|한정|이상|최대|최소',x+y):return t
    required=re.findall(r'\d+(?:개월|년|일|주)',x)
    if not required or required!=re.findall(r'\d+(?:개월|년|일|주)',y):return t
    members=re.split('필요할경우',x,1)[0].lstrip('다만단,，')
    allnames=[re.split('(?:은|는|에서|의)?(?:교육|이수|참여|신청|수행|근무|등록|지원|신청)',w)[0]for w in re.split('[,，(（)）·ㆍ/]',members)]
    names=[w for w in allnames if len(w)>1]
    if len(names)>=3 and all(w in y for w in names) and not re.search('또는|아닌|선착순|모든',y):return '다만, '+t
    return t
def fix_named_limit(u,t):
    record=u.get('inline_amount')
    if not record:return t
    # Only a single, explicitly printed cap can supply the subject. Preserve
    # every other sentence. Check again after editing in the normal gate.
    if not re.fullmatch('(?:※|＊|[*])최대'+re.escape(record['amount'])+'지원',tight(record['note'])):return t
    def amend(m):
        p=m[0];x=m[2];rate=tight(m[3])
        if (len(x)>28 or rate!=record['amount'] or record['target']in tight(x) or re.search('별도|전체|예외|중복|제외|최소|합산|추가|만 |당 ',x)):return p
        end='입니다' if m[4]=='입니다'else '이에요'
        return m[1]+record['subject']+'의 지원 한도는 '+m[3]+end
    return re.sub(r'(^|[.]\s+)([가-힣A-Za-z0-9 ]{2,32}?)(?:은|는)\s*최대\s+([1-9][0-9,]*(?:[.][0-9]+)?\s*(?:만|천|억)?\s*원)(이에요|입니다|까지예요)(?=[.]|$)',amend,t)
def adjust(t,source,related,allow_condition=True):
    t=fix_base(source,t)
    if allow_condition:t=controlled_connective(source,t)
    if len([v for v in related if v.get('inline_amount')])==1:
        q=next(v for v in related if v.get('inline_amount'))
        amount=q['inline_amount']['amount']
        if tight(q['text']) in tight(source) and currency(source).count(amount)==1 and currency(t)==[amount]:t=fix_named_limit(q,t)
    return t
def source_qualifier(units,spans,keys,core,t):
    """A table may restate the name but not the cause printed directly
    above. Bring the defining sentence into the evidence, not a free gloss."""
    named={}
    for z in spans:
        mark=units[z['id']].get('cause_qualifier')
        if mark and mark['label']in tight(z['quote']) and cause_missing(mark,t):named[mark['id']]=mark
    if len(named)!=1:return spans,t
    k,mark=next(iter(named.items()))
    if k not in keys:return spans,t
    if not any(z['id']==k and tight(mark['qualifier']) in tight(z['quote']) for z in spans):
        extra=core.original_spans([dict(i=keys.index(k)+1,q=units[k]['text'])],keys,units)
        if not extra:return spans,t
        spans=spans+extra
    # Anchor the exact source phrase in the first eligible occurrence,
    # only when it has not already been specified with a different date.
    return spans,narrow(mark,t)
def narrow(mark,t):
    if not mark or not cause_missing(mark,t):return t
    label0=mark['label']
    month,why=mark['month'],mark['why']
    if mentions_month(mark,tight(t)) or mark['anchor'] in tight(t):return t
    if any(label0 in s and re.search(r'\d월[^.]{0,22}'+label0,s)for s in snippets(t)):return t
    def expand(m):
        p=reason_words(mark)
        full=m[0]
        if full==label0:
            if not label0.endswith(('지역','지구','구역','구간')):return m[0]
            article='으로' if (ord(label0[-1])-0xac00)%28 not in (0,8) else '로'
            full+=article+' '+mark['verb']+'된 '+('곳' if label0.endswith(('지역','지구','구역','구간'))else '대상')
        return p+' '+full
    m=re.compile(r'(?<![가-힣])'+label0+r'(?:으?로\s*'+mark['verb']+r'된|(?=은|의|이|에|도))')
    return m.sub(expand,t,count=1)
def subject_issues(ids,units,t,guide=False):
    import time_bands,painted_scope
    issues=scoped_messages(ids,units,t,guide)+time_bands.issues([units[k]for k in ids if k in units],t)
    issues+=painted_scope.errors(ids,units,t,guide)
    for k in ids:
        u=units.get(k,{})
        if (q:=u.get('cause_qualifier'))and cause_missing(q,t):
            issues.append('대상이 지정된 시점과 이유를 생략하면 적용 범위가 넓어져요. 시기와 지정 사유를 함께 설명해 주세요.')
        info=u.get('source_quality',{}).get('ocr') if isinstance(u.get('source_quality'),dict)else {}
        if info and info.get('confirmed_inline_groups') and re.search('대상|자격|지원받|신청할|받을수있',tight(t)):
            for part in u['text'].splitlines():
                if len(part)>114 or re.search(r'\d',part)or part.count(',')<2:continue
                groups=[tight(z)for z in part.split(',')]
                if all(len(s)>1 for s in groups)and not any(z in tight(t)for z in groups):
                    issues.append('조건 바로 아래 같은 영역에 대상이 더 적혀 있어요. 대상 목록과 조건을 한 문장으로 묶어 주세요.')
    return list(dict.fromkeys(issues))
