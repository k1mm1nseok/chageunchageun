"""Transfer complete, typed action clauses, never a number on its own.

Only the same cited source unit may contribute, and only through its own
approved reading. Negative tests (different actor, conditional, adjacent
selection or repeated label) leave the guide intact.
"""
import re
from task_links import flat,split
def grammar(t):
    return not re.search(r'따르면|하도록한|예를들|예시|다만|이때|한편|참고로|별도로안내|자세한내용|원문|하지않|해당하는경우만|하거나|중에서만|정하지|없다고|분명하지|하라고|불확실',flat(t))
def choices(t,src,body,alltext):
    """A form asks for the kind and number of copies. Recover the offered names."""
    if not re.search(r'(?:종류|유형|증명서|서류|발급|구분)',t)or not re.search(r'통수|몇부|부수|수량|발급매수|신청매수',flat(t)):return
    fields=re.findall(r'[□☐]\s*([가-힣][가-힣 ]{1,19}?(?:증명서|확인서|신청서|면허증|사실증명|신고서|발급서|허가증|승인서|신분증|증명원|신분증명))(?=\s*(?:[(（]|[□☐]|$))',src)
    if not 2<=len(fields)==len(set(fields))<=5 or len(fields)!=len(re.findall('[□☐]',src)):return
    if any(flat(x)in flat(t) for x in fields) or all(flat(x)in flat(alltext)for x in fields):return
    lines=[s for s in split(body)if len(s)<=124 and grammar(s)and all(flat(x)in flat(s)for x in fields) and re.search('체크|표시|선택|고르',s)and re.search('통수|수량|부수|몇부|발급매수|신청매수',flat(s))]
    if len(lines)!=1 or re.search('둘다|한가지만|하나만|모두|각각하나|반드시한',flat(lines[0])):return
    clause=lines[0]
    if re.search('또는|혹은',clause)and not re.search('또는|혹은|택일|하나를',src):
        # The boxes alone don't prove whether multiple ticks are permitted.
        clause='서류 종류를 고르는 칸에는 '+', '.join(fields)+' 항목이 있어요.'
        if all(flat(x)+'(발급통수' in flat(src)for x in fields) and '발급통수' in flat(lines[0]):
            return re.sub(r'(?:발급받을 )?(?:증명서|서류) 종류와 (?:발급)?통수도 (?:표시하거나 )?적어요\.',clause+' 필요한 서류에 표시하고 몇 부를 받을지 적어요.',t)
    if re.search('통수|수량|부수|몇부',flat(clause)):
        p=split(t)
        for j,z in enumerate(p):
            if re.fullmatch(r'(?:발급받을 |필요한 |신청할 )?(?:(?:신청|발급)할 )?(?:증명서|서류) 종류와 (?:발급)?(?:수량|부수|통수)(?:도|를|을)? (?:표시하거나 )?(?:적어요|쓰세요|기입하세요)\.',z):
                p[j]=clause
                return ' '.join(p)
    return t+' '+clause
_A=re.compile(r'(?<![가-힣0-9A-Z])([A-C][0-9])(?![A-Za-z0-9가-힣])')
def dim(t,src,body,alltext):
    p=set(_A.findall(src))
    if not (2<=len(p)<=6)or p&set(_A.findall(alltext)):return
    pattern=r'(?:도화지|종이|전단지|홍보물|인쇄물|작품|안내판|그림|문서|용지|포스터|도면|규격|크기)'
    common=set(re.findall(pattern,t))&set(re.findall(pattern,src))
    if not common:return
    lines=[s for s in split(body)if len(s)<92 and common&set(re.findall(pattern,s)) and set(_A.findall(s))==p and grammar(s)]
    if len(lines)!=1:return
    if not re.search(r'크기|용지|규격|사이즈',lines[0]):return
    if re.search('만가능|택1|이상|미만|초과|금지|이하|가로|세로|선택|지정|중하나|제외|원본|금액|참고|중복|[0-9]장|[0-9]부',flat(src))and not all(x in flat(lines[0])for x in re.findall('택1|이상|미만|초과|금지|이하|가로|세로|선택|지정|중하나|제외|원본|금액|참고|중복|[0-9]장|[0-9]부',flat(src))):return
    sizes=', '.join(dict.fromkeys(_A.findall(src)))
    obj=max(common,key=lambda v:(len(v),v))
    if '무료' in lines[0] and '무료' in t and '무료'in src and t.count(obj)==1 and re.search(obj+r'(?:를|을)\s*무료',t):
        return t+' '+obj+' 크기는 '+sizes+'예요.'
    return t+' '+lines[0]
def standing(t,src,body,alltext):
    if not re.search('상시|항상|계속',src)or re.search('늘 |항상|상시|계속|종일|내내|해마다|평생|유지',t):return
    args=[('게시',r'붙여\s*주세요|붙이세요|게시해\s*주세요','늘 붙여 두세요',r'늘붙여두|항상붙여두|상시게시|계속붙여두'),
          ('비치',r'비치하세요|비치해\s*주세요|놓아\s*주세요','늘 갖춰 두세요',r'늘갖춰두|계속비치|상시비치|항상비치'),
          ('착용',r'착용하세요|착용해\s*주세요','항상 착용하세요',r'늘착용|항상착용|상시착용|계속착용'),
          ('휴대',r'가지고\s*다니세요|휴대하세요|챙겨\s*다니세요','늘 가지고 다니세요',r'늘가지고다니|항상휴대|상시휴대|항상가지고다니')]
    for action,pattern,rep,same in args:
        if not re.search('(?:상시|항상|계속)'+action,flat(src)) or len(re.findall(pattern,t))!=1:continue
        if re.search('중단|금지|한해|시간중|경우에만|어렵|예외|아니|불가|않|신청기간|선택|상시가능|예정',flat(src)):continue
        if re.search(same,flat(body))and re.search('주세요|바랍니다|주시기|하여야|하시기|해야|필수|요청|의무',flat(src)):
            return re.sub(pattern,rep,t,count=1)
def advance(t,src,body,alltext):
    if not re.search('선정|추천|통보|선발|신청할|심사|당첨|지급대상|신청해야',flat(t)):return
    env=flat(src)
    if not re.search('먼저|우선신청|사전에|사전신청',env)or not re.search('신청|접수|등록|신고|동의|요청|승인',env):return
    if re.search('선착순|먼저신청한|먼저신청하면|신청하지|신청제외|선정제외|대신신청|신청할필요|예외',env):return
    parts=split(body)
    base=parts[0]
    if not (12<=len(base)<=103 and grammar(base) and re.search('먼저|미리',base) and re.search(r'해야|하여야|하세요|필요해요',base)):return
    verb=r'(신청|접수|등록|신고|동의|요청|승인)'
    obj=re.search(r'(?:먼저|미리).{0,32}?(기관|학교|센터|단체|담당자|부서|부처|관청|시청|구청|공단|대학|소속사|사업장|회사|은행|공사|지자체)(?:에|에서|으로|에다|의|을|를|에먼저)\s*'+verb,base)
    if not obj:return
    owner=flat(obj[1]);pred=obj[2]
    if not re.search('(?:먼저|사전에).{0,23}?'+owner+'(?:에|에서|으로|에다|의|을|를)'+pred+'(?:해야|하여야|필요|하시기|하세요|하셔야)',env):return
    if re.search(owner+r'(?:에|에서|으로|에다|의|을|를|으로먼저|에먼저|에미리)(?:먼저|미리)?'+pred,flat(alltext)):return
    if not(owner in t or len(set(re.findall('[가-힣]{3,}',base))&set(re.findall('[가-힣]{3,}',t)))>=2):return
    extra=''
    for z in parts[:6]:
        if z==base or len(z)>104 or not grammar(z):continue
        if not re.search(r'만\s*(?:신청|이용|등록|청약|접수|응모|참여|납부)할 수 있',z):continue
        head=re.findall(r'[가-힣]{2,8}(?:대상자|신청자|선정자|합격자|후보자|추천자)',z)
        if len(set(head))>=2 and all(x in env for x in head) and not all(x in flat(alltext) for x in head):
            if not re.search('만(?:신청|이용|등록|청약|접수|응모|참여|납부)',env):continue
            extra=' '+z;break
    return base+' '+t+extra
def worksheet(t,src,body,alltext):
    if not re.search('적어|입력|쓰세요|써요|적고|작성',t):return
    nums=r'([①-⑳])'
    pat=re.compile(nums+r'\s*([가-힣 \t]{2,28}?)\s*[(（]\s*=?\s*'+nums+r'\s*([+−\-])\s*'+nums+r'\s*[)）]')
    found=list(pat.finditer(src))
    if len(found)!=1:return
    out,name,a,op,b=found[0].groups()
    if len({a,b,out})<3 or out in alltext:return
    if not all(src.count(k)==2 for k in (a,b)):return
    if not src.index(a)<src.index(b)<src.index(out):return
    la=src[src.index(a)+1:src.index(b)].strip();lb=src[src.index(b)+1:src.index(out)].strip()
    if not all(re.fullmatch(r'[가-힣 \t]{2,34}',s)for s in [la,lb,name]):return
    if not all(k in body for k in (a,b,out)):return
    if (op=='+' and not re.search('더하|더해|더한|합한|합쳐',body))or(op!='+'and not re.search('빼고|빼면|뺀|뺍',body)):return
    if flat(name)not in flat(body):return
    if not set(re.findall(r'[가-힣]{2,6}',la+' '+lb))&set(re.findall(r'[가-힣]{2,6}',t)):return
    part=out+' '+name+' 칸에는 '+a+'의 값'+('과 '+b+'의 값을 더해 적어요.' if op=='+' else '에서 '+b+'의 값을 뺀 결과를 적어요.')
    if len(la)+len(lb)<46 and '전체'in la and re.search('제외|이미|기납|공제|면제',lb) and op!='+':
        from ko_particles import particle
        left=' '.join(la.split())
        second=' '.join(lb.split())
        second=re.sub('과세\\s*제외', '세금을 매기지 않는',second)
        part=out+' '+name+' 칸에는 '+a+' '+left+'에서 '+b+' '+second+particle(second,'을')+' 뺀 값을 적어요.'
    return t+' '+part
