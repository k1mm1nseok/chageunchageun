"""Ask for a smaller edit, then reconstitute the complete evidence-bound line.

A window is a full sentence. Punctuation inside a date, menu, quote, or name
does not split it. Existing meaning checks still apply to the whole line.
"""
import re
from collections import Counter
import plain_review
from reader_language import keeps_names
from plain_verb import complexity
from action_phrases import harder

_END=re.compile(r'(?<=[요다죠음함][.!?])\s+(?=[^ \n])')
_LIMITS='(이상|이하|초과|미만|이내|부터|까지|최대|최소|적어도|넘는|넘으면|넘지|모두|전부|또는|아니면|거나|어느하나|원하는경우|선택|전원|공통|각각|개별|다만|제외|예외|필수|예정|계획|가정|한해|한하여|조건부|권장)'
_OBLIGATION=r'해야|의무|하여야|필수|반드시|면안(?=돼|되)|금지|해선안|꼭.{0,6}세요'
_OPTION=r'할수있|받을수있|해도돼|해도됩|받아도|가능해|가능합|허용|원하면|원할경우'
_NEG=r'않|아니|없|못|출입금지|금지|불가(?!피)|면안돼|면안됩|안됩|하면안|안해요|안내도'
_PARTIAL=r'먼저|나중에|뒤에|마친후|이전|이후|전날|다음날|제출후|발표후|신청후|선정후|확인후|해야만'
_NUM=re.compile(r'(?<!\d)\d+(?:[.,]\d+)*(?:%p?|㎡|원|명|세|시|회|개|일|년|월|초|분|개월|가구|인|만원|천원)?')

def ranges(text):
    start=0
    for m in _END.finditer(text):
        x=text[start:m.start()]
        if any(x.count(a)!=x.count(b)for a,b in zip('([“‘〈「『【',')]”’〉」』】')):continue
        if x.count('"')%2:continue
        yield start,m.start()
        start=m.end()
    yield start,len(text)

def choose(t):
    rows=list(ranges(t))
    if len(rows)<2:return
    best=[];left=sum(e-s for s,e in rows)
    for a,b in rows:
        s=t[a:b]
        if b-a<13 or left-(b-a)<12:continue
        possible=harder(s)
        hard,long=complexity(s,possible)
        if not hard and not long:continue
        if any(c in s for c in '\n<>'):continue
        # Prefer unexplained terms, then a chain of actions or a long sentence.
        rank=(len([h for h in hard if h!='열거']),int(long),len(hard),b-a,-a)
        best.append((rank,a,b,hard))
    if best:
        _,a,b,h=max(best)
        return (a,b,h)

def offer(j,target):
    text=target['t']
    dat=dict(n=j['n'],style=True,t=text,ids=target['ids'],hard=j['hard'])
    if j['line']['t']!=text:return dat
    picked=choose(text)
    if not picked:return dat
    a,b,terms=picked
    j['window']=(a,b)
    dat.update(t=text[a:b],hard=terms,before=text[:a][-110:],after=text[b:b+110])
    return dat

def flags(t):
    z=re.sub(r'\s','',t)
    return [bool(re.search(x,z)) for x in (_OBLIGATION,_OPTION,_NEG)]

def safe(old,new):
    a,b=[re.sub(r'\s+','',t) for t in (old,new)]
    if not b or a==b or len(b)>2*len(a)+6 or len(b)<.58*len(a):return False
    if not re.search(r'[요다죠음함][.?!]$',new) or '\n'in new:return False
    if not plain_review.preserves(old,new)or not keeps_names(old,new):return False
    if _NUM.findall(a)!=_NUM.findall(b) or flags(old)!=flags(new):return False
    if Counter(re.findall(_LIMITS,a))!=Counter(re.findall(_LIMITS,b)):return False
    if re.findall(_PARTIAL,a)!=re.findall(_PARTIAL,b):return False
    if re.findall(r'[A-Za-z][A-Za-z0-9_-]*',old)!=re.findall(r'[A-Za-z][A-Za-z0-9_-]*',new):return False
    if re.search('없어서|알수없|써있지않|임의로|확인할수없|자세한내용|문의하세요|예를들|예시|참고하세요|수도있',b) and not re.search('없어서|알수없|써있지않|임의로|확인할수없|자세한내용|문의하세요|예를들|예시|참고하세요|수도있',a):return False
    return True

def apply(j,wording):
    if 'window' not in j:return wording
    text=j['line']['t'];a,b=j['window']
    item=wording.strip()
    if not safe(text[a:b],item):return
    if any(item.count(x)!=item.count(y) for x,y in zip("([“‘〈「『【",")]”’〉」』】")):return
    combined=text[:a]+item+text[b:]
    old=set(re.sub(r'\s','',text[x:y])for x,y in ranges(text) if x!=a)
    if any(re.sub(r'\s','',item[x:y])in old for x,y in ranges(item)):return
    return combined

INSTRUCTION="""
style에 before 또는 after가 있으면 앞뒤 문맥은 그대로 남는다. t 한 문장만 쉬운 한두 문장으로 바꿔 wording에 써라. 앞뒤 문장을 붙이거나 다른 사실을 보태지 않는다. 시각, 기한, 번호, 단위, 이상과 미만, 모두와 또는, 의무와 선택, 부정과 예외는 원래대로 둔다. 처음 보는 사람도 무엇을 하면 되는지 이해할 수 있게 행정 용어와 긴 명사구를 실제 행동으로 풀어라. 서류나 화면에 적힌 정식 이름은 그대로 쓰고 바로 앞에 쓰임을 풀어 준다. 낱말 뜻을 나열하지 마라. 이미 쉬워서 고칠 곳이 없으면 keep을 택한다.
"""
