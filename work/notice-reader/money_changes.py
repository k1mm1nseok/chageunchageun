"""A comparison is a directed change, not a bag of prices.

The old/current order is explicitly printed. Confirm both the period and
the beneficiaries of amounts used for more than one purpose. A bare label
like "each month" is not an owner when these other checks prove a change.
"""
import re
from collections import Counter
from value_evidence import amounts

FREQ=frozenset(('매월','매달','매년','매주','매일','하루','연간','월별','달마다','매회','한달'))
OLD=r'(?:기존|이전|당초|종전|변경전|인상전|인하전|조정전|예전)'
PERIOD=r'(?:매월|월|매달|달마다|한달에|매년|연간|매주|매일|하루|연|매회)'
AGE=re.compile(r'(만)?(\d{1,3})(세|개월|학년|살|인|명|가구)(이상|미만|이하|초과)')
def tight(s):return re.sub(r'[\s\u200b]','',s)
def agekeys(s):return list(dict.fromkeys(AGE.findall(tight(s))))
def parent_pair(src):
    if not any(x in src for x in ('(','（')):return
    pairs=list(amounts(src));found=[]
    if not 2<=len(pairs)<=8:return
    for i,((a,cur,u),(b,prev,w)) in enumerate(zip(pairs,pairs[1:])):
        if prev==cur:continue
        split=tight(src[a.end():b.start()])
        if not re.fullmatch('[（(]'+OLD+r'(?:금액|지급액|요금)?[:：]?(?:'+PERIOD+')?',split):continue
        if not re.match(r'\s*[)）]',src[b.end():]):continue
        if re.search(r'(?:미만|이상|이하|초과|최대|최저|최소|한도|까지|별도|예시|최고|이내|의경우|약|추가)$',tight(src[max(a.start()-12,0):a.start()])):continue
        if u and w and u!=w:continue
        found.append((i,prev,cur,u or w))
    if len(found)==1:return pairs,found[0]

def roles(s,items):
    """Return explicit prior and new amounts in matching text order."""
    previous=set();changes=[];ambiguous=False
    for i,(m,n,u)in enumerate(items):
        before=tight(s[items[i-1][0].end() if i else 0:m.start()])
        prev=re.search(OLD+r'(?:(?:금액|지급액|요금)?(?:에는|에는요|의|은|는|에)?[:：]?)?(?:'+PERIOD+')?$',before)
        if prev:previous.add(i)
        if not i:continue
        left=items[i-1][1]
        if re.fullmatch('(?:에서|→|->)(?:변경후|지금은|앞으로는|새로|이제|현재)?(?:'+PERIOD+')?',before):
            changes.append((i-1,i));previous.add(i-1)
            right=tight(s[m.end():m.end()+18])
            if ((left<n and re.match('(?:으로|로)?(?:내리|내려|낮아|줄어|줄이|인하|감소)',right)) or
                (left>n and re.match('(?:으로|로)?(?:올리|올라|높아|늘어|늘리|인상|증가)',right))):ambiguous=True
    return previous,changes,ambiguous

def relation(src,msg):
    """Return bad, proved, or unknown. Unknown must keep all older guards."""
    if '원' not in msg:return
    data=parent_pair(src)
    if not data:return
    raw,(at,old,new,basis)=data;said=list(amounts(msg))
    if not said:return
    prev,pairs,bad=roles(msg,said)
    if bad:return 'bad'
    known={old,new}
    if any(said[k][1]==new for k in prev) or any((said[a][1],said[b][1])==(new,old)for a,b in pairs):return 'bad'
    if any(n not in known for _,n,_ in raw+said):return
    if any(said[k][1]!=old for k in prev):return 'bad'
    if not any(n==new for _,n,_ in said):return
    if any((said[a][1],said[b][1])!=(old,new)for a,b in pairs):return 'bad'
    if basis:
        if any(u and u!=basis for m,n,u in said):return 'bad'
        if any(u!=basis for i,(m,n,u)in enumerate(said)if i not in prev):return
    elif any(u for m,n,u in said):return
    if re.search('최소|최대|인당|가구당|한도|기준액|예시|이내|별도|가산|본인부담|한차례|추가|감면',tight(src+msg)):return
    marked=agekeys(src)
    if not marked and not agekeys(msg):
        if len(raw)!=2 or len(said)>2:return
        if len(said)==2 and len(prev)!=1:return 'bad' if set(n for m,n,u in said)==known else None
        if len(said)==1 and said[0][1]!=new:return
        return 'proved'
    if not marked or not set(agekeys(msg))<=set(marked):return
    # For complementary age/size categories a labelled exception can appear
    # just before the common amount. Do not copy the last-seen age into it.
    sides={'이상':'미만','미만':'이상','이하':'초과','초과':'이하'}
    if len(marked)==1 and len(raw)==2:
        expect={marked[0]:new}
    elif len(marked)==2 and len(raw)==3:
        if marked[0][:3]!=marked[1][:3] or sides[marked[0][-1]]!=marked[1][-1]:return
        if raw[0 if at==1 else 2][1]!=old:return
        other=raw[0 if at==1 else 2][0]
        branch=agekeys(src[src.rfind('\n',0,other.start())+1:other.start()])
        if len(branch)!=1:return
        if branch[0]==marked[0] and at==1:return
        expect={k:(old if k==branch[0]else new)for k in marked}
    else:return
    seen=set();begin=0
    for i,(m,n,u)in enumerate(said):
        if i in prev:continue
        applicable=agekeys(msg[begin:m.start()])
        if len(applicable)!=1:return
        if expect.get(applicable[0])!=n:return 'bad'
        seen.add(applicable[0]);begin=m.end()
    if seen==set(expect):return 'proved'
