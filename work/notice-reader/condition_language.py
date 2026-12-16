"""Evidence-bound edits to Korean relation words.

A correct amount/date alone cannot verify which way a payment moves, the
status of a deadline, or whether alternatives were actually offered. The
source must provide the operand and the relevant predicate together.
Changes are proposals. The presentation pass verifies them again.
"""
import re
from ko_particles import particle

def tight(s):return re.sub(r'[\s\x00-\x08]','',s)
def clean(s):return ' '.join(s.split())
def lit(s):return re.escape(s).replace(r'\ ',r'\s*')
def plain(s):return re.sub(r'^[○●▪□■※·◇\-*]\s*','',clean(s))
def one(s):return bool(re.fullmatch(r'[^:：!?\n]{2,230}(?:[.])?',s))
def alone(rx,s):
    m=list(re.finditer(rx,s))
    if len(m)==1:return m[0]
def patch(s,m,value):return s[:m.start()]+value+s[m.end():]
def changed(s,src):
    out=[];v=s;merged='\n'.join(src);full=tight(merged)
    if re.search('환수|회수',full) and re.search('돌려받|돌려 받|회수해요|환수해요',s):
        # Passivity is important. Do not turn a recovery by the authority
        # into a promise that the end user will receive a payment.
        for q in src:
            a=alone(r'([가-힣]{1,10}(?:금|비|수당|포인트|보조|바우처|금액|잔액|이용권))(?:이|가|은|는)\s*(?:회수|환수)(?:됩|됨|된|되)',q)
            if not a or re.search('환불|돌려받|반환받|미회수|일부|예정|취소시|환수되지|회수되지|수있|일수|수도|[배%]환수',tight(q)):continue
            obj=a[1]
            if not re.search('중복|부정|허위|부당|위반|오지급|자격상실',tight(q[:a.start()])):continue
            m=alone(r'(?P<paid>받은\s*)?'+lit(obj)+r'(?:을|를)\s*(?:돌려\s*받아요|환수해요|회수해요)(?=[.]|$)',v)
            if not m:continue
            context=re.split(r'[.!?]',v[:m.start()])[-1]
            if re.search('기관|담당자|장관|업체|시청|구청|관청|지자체|운영자|정부|재단|은행|사업자|적발|청구해|청구하면',context):continue
            if not re.search(r'(?:하면|받으면|썼다면|받았다면|경우|경우에는|쓰면|사용한다면|이용했다면)\s*[,]?\s*$',context):continue
            if not re.search('중복|부정|허위|부당|두 번|겹쳐|위반|거짓|잘못',context):continue
            new=obj+particle(obj,'을')+' 준 곳에서 그 돈을 다시 가져가요' if obj.endswith(('금','수당','비','금액')) else obj+particle(obj,'을')+' 준 곳에서 다시 거둬 가요'
            v=patch(v,m,new);out.append('direction');break
    if '중복' in full and re.search('중복(?:수혜|지원|수급|신청)(?:이)?(?:불가|금지|불가능)',full)and not re.search('중복(?:수혜|지원|수급|신청)(?:이)?(?:가능|허용)',full):
        lists=[m for q in src if (m:=re.fullmatch(r'중복\s*(?:수혜|지원|수급)\s*사업명\s*[:：]\s*([가-힣A-Za-z0-9 ,·ㆍ]{4,165})[.]?',plain(q)))]
        if len(lists)==1:
            m=lists[0];a=m[1].strip()
            if not re.search(r'중복신청불가|제외아님|제외하지|단,|예외',full) and len(a.split(','))>=2:
                end=alone(lit(a)+r'(?:도|은|는)\s*중복\s*(?:수혜|지원|수급)\s*대상(?:이에요|입니다)[.]',v)
                start=alone(r'중복\s*(?:지원|수혜|수급)\s*대상\s*사업은\s*'+lit(a)+r'(?:이에요|예요|입니다)[.]',v)
                if end or start:
                    v=patch(v,end or start,a+particle(a,'은')+' 이 사업과 함께 지원받을 수 없어요.');out.append('exclusive_programs')
    if '사본' in full and ('복사본'in v or '사본'in v):
        for m in re.finditer(r'([가-힣]{1,18}(?:증|대장|신분증|신청서|계약서|증서|확인서|영수증|면허증|통장|여권|증명서))\s*[(（]\s*사본\s*(?:인정|가능|허용|도\s*가능)\s*[)）]',merged):
            obj=m[1]
            if len(obj)<2 or re.search(lit(obj)+r'\s*(?:원본\s*만|사본\s*(?:만|필수|불가))',merged):continue
            b=alone(lit(obj)+r'\s*(?:복사본|사본)(?=\s*(?:[을를과와,]|도\s*함께))',v)
            if not b or re.search('원본|사본도|사본만|복사본도|복사본만|복사본이나|복사본 또는',v):continue
            v=patch(v,b,obj+'(복사본도 가능)');out.append('copy_option')
    if re.search('그다음해|이듬해|다음해|다음연도',tight(v))and re.search('년(에|귀속)',full):
        uncertain=any(len(re.findall(r'(?<![\d가-힣])년\s*(?=에|귀속|\d{1,2}\s*월)',q))>=2 for q in src)
        if uncertain and not re.search(r'(다음|익|이듬|당해|차|해당|같은|전)(년|연도|해)|이후|12개월|1년|[0-9]년',full):
            w=alone(r'(?:(?:그\s*)?다음\s*(?:해|연도)|이듬해)\s*(?=\d{1,2}월\s*\d{1,2}일)',v)
            if w and not re.search(r'예를|가정|이라면|예시|아니라|그다음 해가',v):
                v=patch(v,w,'');out.append('unfilled_year')
    if '포함' in full and re.search('포함.{0,12}(?:경우에도|때에도|돼도|해도|되어도|더라도)',v):
        for q in src:
            m=re.fullmatch(r'(?:해당\s*)?([가-힣 ]{2,28}?)에\s*([가-힣]{2,15})\s*포함\s*시\s*([가-힣]{2,9})\s*가능[.]?',plain(q))
            if not m or re.search('미포함|불포함|상관없이|관계없이|여부와|별도가능|둘다|포함하지않아도',full):continue
            a,o,act=m.groups()
            focus=alone(lit(o)+r'(?:이|가)\s*([가-힣 ]{2,23}?)에\s*포함(?:된 경우에도|돼도|되어도|된 때에도|되더라도)(?=\s*'+lit(act)+r')',v)
            if focus and tight(a).endswith(tight(focus[1])) and not re.search('미포함|불포함|포함되지',v):
                v=patch(v,focus,o+particle(o,'이')+' '+focus[1]+'에 들어 있으면')
                out.append('conditional_permission')
    if '및'in full and re.search('(?:이나 |나 |또는 )',v):
        # An explicitly conjoined requirement is not a list of examples.
        for m in re.finditer(r'([가-힣]{2,12}(?:\s+[가-힣]{2,10})?)\s+및\s+([가-힣]{2,10}(?:\s+[가-힣]{2,10})?)(?:이|가)\s+필요한(?:\s|$)',merged):
            a,b=m.groups()
            if re.search('또는|이거나|각각|하나|어느|한가지|선택|중1|중한',tight(m.string[max(0,m.start()-15):m.end()+20])):continue
            opt=alone(lit(a)+r'(?:(?:이?나)|\s*또는)\s*'+lit(b)+r'(?=(?:이|가)\s*필요한)',v)
            if not opt:continue
            v=patch(v,opt,a+particle(a,'과')+' '+b);out.append('conjunction')
    # Common issue: a comma becomes an explicit free choice. Preserve
    # the exact wording rather than deciding whether one or both suffice.
    if '또는' in v and ',' in full:
        for q in src:
            a=re.fullmatch(r'(?:\d{1,2}[.)]\s*)?([가-힣 ]{2,24}(?:증|서|본|장))\s*,\s*([가-힣 ]{2,18}(?:증|서|본|장))\s*[(]([가-힣]{2,10})\s*(신청|등록|접수)\s*시[)]\s*(\d+\s*부)[.]?',plain(q))
            if not a or re.search('택일|하나만|택1|한가지|또는|선택제출|각각',full):continue
            x,y,who,act,num=a.groups()
            opt=alone(lit(who)+r'\s*'+lit(act)+r'자(?:는|도)\s*'+lit(x)+r'\s+또는\s+'+lit(y)+r'(?:도|를|을)\s*'+lit(num)+r'\s*(?:첨부|제출)해야 해요[.]',v)
            if not opt:continue
            v=patch(v,opt,who+particle(who,'으로')+' '+act+'할 때 낼 서류는 '+x+', '+y+' '+num+'로 적혀 있어요.');out.append('comma_unchanged')
    return v,out

def printed_declaration(s,src):
    if len(src)!=1:return
    a=re.fullmatch(r'(?:위와\s*같이|상기와\s*같이|위\s*내용으로)\s+([가-힣0-9A-Za-z ·ㆍ]{3,68})([을를])\s+(신청|청구|요청|신고)합니다[.]?',clean(src[0]))
    if not a:return
    name,post,act=a.groups()
    m=re.fullmatch(r'(?:신청인|본인|신청자|작성자|신고인|청구인)(?:은|는)\s*'+lit(name)+post+r'\s*'+act+r'한다고\s*(?:적어요|쓰세요|작성하세요)[.]?',s)
    if not m:return
    return '이 부분은 '+name+post+' '+act+'한다는 뜻이에요.'
def direction(s,src):
    if not re.search('(?:방면|방향)', ''.join(src))or not re.search('정류소|노선|출구|정류장|승강장',s):return
    # A parenthesized direction modifies a particular service number,
    # not every service in the same list. Bind the following sibling too.
    pair=r'(?<![가-힣0-9\-])([가-힣A-Za-z]{0,5}\d{1,5}(?:-\d{1,3})?번)\s*[(（]\s*([가-힣0-9 ]{2,18}?(?:방면|방향))\s*[）)]\s*[,·ㆍ]\s*([가-힣A-Za-z]{0,5}\d{1,5}(?:-\d{1,3})?번)'
    options={(m[1],m[2],m[3])for v in src for m in re.finditer(pair,v)}
    if len(options)!=1:return
    k,name,right=options.pop()
    if k==right or tight(name)in tight(s) or any(re.search('다만|양방향|양쪽|제외|반대편',q)for q in src):return
    if any(re.search(lit(right)+r'\s*[(][^)]*(?:방향|방면)',q)for q in src):return
    m=alone(r'(?<![가-힣0-9\-])'+lit(k)+r'(?=\s*(?:[·ㆍ,]|과|와)\s*'+lit(right)+')',s)
    if m and s.count(k)==1:return patch(s,m,k+'('+name+')')
def request_deadline(old,previous,current):
    """An event named in a time field is not the identity of the applicant."""
    a=re.fullmatch(r'(?:신청|제출|접수|요청)\s*(?:기간|기한)\s*[:：]\s*([가-힣 ·ㆍA-Za-z]{2,42}?)(일)(?:로)?부터\s*(\d{1,4})\s*(일|개월|주)\s*(?:이내|안)[.]?',plain(current))
    if not a:return
    b=re.fullmatch(r'([A-Za-z가-힣 ·ㆍ]{2,46}?)에\s*(?:대한\s*)?(?:이의|불복사유)가\s*(?:있는\s*경우|있으면)\s*([가-힣 ]{2,16}?(?:신청|청구|제기))\s*(?:가능|할\s*수\s*있음)[.]?',plain(previous))
    if not b or not re.search(r'결과|결정|판정|처분|통지',b[1]):return
    event=a[1].split()[-1]
    if len(event)<2 or not tight(b[1]).startswith(tight(a[1])) or not 2<=len(event)<=7:return
    found=re.fullmatch(lit(event)+r'자(?:는|가)\s*'+lit(event)+r'일(?:로)?부터\s*'+a[3]+r'\s*'+a[4]+r'\s*(?:이내에|안에)\s*'+lit(b[2])+r'(?:을|를)?\s*(?:해야\s*해요|하세요|해야\s*합니다)[.]?',old)
    if not found or re.search('한정|제외|신청자만|본인만|선정자만|불가|제한|반드시|의무',tight(previous+current)):return
    body=clean(b[1])+'에 동의하지 않으면 '+event+'일부터 '+a[3]+a[4]+' 안에 '+clean(b[2])
    return body+particle(b[2],'을')+' 할 수 있어요.'
def parallel_limit(s,src):
    """Repeated printed ordinal, first half has an explicit provider."""
    pat=r'([①-⑳])\s*(?:기타\s*)?(국가|정부|중앙정부|공공기관)\s*(?:및|과|와)\s*(지방자치단체|지자체|공공기관)에서\s*(시행|운영|제공)하는\s*(서비스|사업|제도)\s*중'
    pairs=[]
    src=[x for entry in src for x in re.split(r'\n(?=[①-⑳])',entry)]
    for l,r in zip(src,src[1:]):
        a=re.fullmatch(pat,clean(l))
        if not a:continue
        b=re.fullmatch(a[1]+r'\s*([가-힣A-Za-z ]{3,36})(?:과|와)\s*(?:유사한|비슷한)\s*([가-힣 ]{2,16}?)\s*(이용자|수혜자|참여자)',clean(r))
        if b:pairs.append((a,b))
    if len(pairs)!=1 or re.search('국가|정부|공공기관|지자체|지방자치단체|시군구|시[·ㆍ]군',s):return
    a,b=pairs[0];ref=b[1].strip();item=b[2]
    match=alone(lit(ref)+r'(?:과|와)\s*(?:유사한|비슷한)\s*'+lit(item)+r'(?=(?:을|를)\s*(?:이용|받|쓰|신청))',s)
    if not match:return
    subject=a[2]+particle(a[2],'과')+' '+a[3]
    lead=subject+particle(a[3],'이')+' '+{'시행':'운영','운영':'운영','제공':'제공'}[a[4]]+'하는 '+a[5]+' 중에서 '
    return patch(s,match,lead+ref+particle(ref,'과')+' 비슷한 '+item)
