"""Positive and negative channels expressed on one line of a notice.

A parenthesised 'not available' may apply only to a named channel.
Require the full positive AND negative sets, a predicate for both and
no change of verb. A generic "can't" is never evidence of a match.
"""
import re
from dataclasses import dataclass
def flat(t):return ''.join(t.split())

_ACTION=r'납부|납입|결제|등록|접수|신청|제출|발급|예약|수령|신고|입금|송부'
_TERM=r'전자우편|이메일|등기우편|일반우편|우편|방문|온라인|인터넷|서면|팩스|전화|유선|현장|모바일|휴대폰|PC|홈페이지|누리집|직접방문|문자|계좌이체|카드결제|신용카드|체크카드|현금|카드|실시간계좌이체|계좌입금|가상계좌이체|[가-힣]{0,12}은행(?:전국)?(?:지점|영업점|본점)?창구|창구|[가-힣]{1,8}센터방문'
_FIELD=re.compile(r'^(?:(?:\d{1,2}|[가나다라마바사])[.)]|[■○●◦◯ㅇ·•‧※□▶＊◆-])?'
        r'(?:(?P<head>수납(?:은행|방법|처)|(?:'+_ACTION+r')(?:처|은행|대행기관|방법|수단|방식|경로)?)[:：])?'
        r'(?P<positive>[^:：;()（）]{2,65})[（(](?P<negative>[^:：()（）]{2,42}?)(?:불가(?:능)?|금지)[）)][.]?$')
_ITEM=re.compile(r'(?P<channel>'+_TERM+')(?:을통해|를통해|에서|으로|로)?(?P<action>'+_ACTION+r')?(?:가능)?$')
_SPLIT=re.compile(r'(?:또는|혹은|및|이나|[,ㆍ·/])')
_CHAN=re.compile(_TERM)

@dataclass(frozen=True)
class Options:
    action:str
    yes:tuple
    no:tuple
def _caption(t):
    return bool(re.fullmatch(r'[■□○●◆▶▣◯]?[가-힣]{2,21}(?:신청|제출|납부|접수|수령|결제)(?:자|금|제|방식|방법)?(?:안내|절차|공고)?',flat(t)) and
                not re.search(r'미납|대신|외에는|제외|한정|제한|금지|불가|취소|변경|경우|전후|하지|신청자만|가급적|대리인',flat(t)))
def parse(s):
    if not ('불가'in s or '금지'in s):return
    lines=[v.strip()for v in s.splitlines() if v.strip()]
    if len(lines)==2 and _caption(lines[0]) and _FIELD.fullmatch(flat(lines[1])):
        s=lines[1]
    m=_FIELD.fullmatch(flat(s))
    if not m:return
    actions=set()
    head=m['head']or''
    if head.startswith('수납'):actions.add('납부')
    elif v:=re.match(_ACTION,head):actions.add(v[0])
    def channels(f):
        out=[]
        for word in _SPLIT.split(m[f]):
            x=_ITEM.fullmatch(word)
            if not x or ('가능' in word and f=='negative'):return []
            if x['action']:actions.add(x['action'])
            label=x['channel']
            if re.search(r'하지|제외|지역별|아닌|인경우|만|한해|가급적|반드시|제한|불가|금지|다른',label):return []
            out.append(label)
        return out
    yes=channels('positive');no=channels('negative')
    if not yes or not no or len(actions)!=1 or len(yes)+len(no)>5:return
    if any(a in b or b in a for a in yes for b in no):return
    if len(set(yes+no))!=len(yes+no):return
    return Options(next(iter(actions)),tuple(yes),tuple(no))
def _found(expected,claim):
    if any(claim.count(a)!=1 for a in expected):return False
    rest=claim
    for label in sorted(expected,key=len,reverse=True):rest=rest.replace(label,'|')
    if _CHAN.search(rest):return False
    return True
def verdict(args,body):
    """True for explicit equivalent, False for a mapped reversal,
    None when the narrow two-clause proof isn't applicable."""
    if not args:return
    bits=[flat(t) for t in re.split(r'[.!?。]\s*',body)if t.strip()]
    if len(bits)!=2:return
    verb=args.action
    action=re.escape(verb)
    if verb in ('납부','납입','결제','입금'):
        action='(?:'+action+'|내|낼)'
    p=re.compile(action+r'(?:를|을|은|는|이|가)?(?:하실|할|받을|하실수|할수|수|이될수)?(?:는|가)?(?P<bool>가능해요|있어요|불가능해요|불가해요|없어요|하세요|안돼요|하면안돼요|해요|세요)$')
    found={}
    for bit in bits:
        end=p.search(bit)
        if not end or re.search('다만|제외|가끔|해당할때|아니|결국|일부|가능한경우|아닌|안되|않|반대로|대신|거나못|불가능|불가|제한|금지|수있|수없|예외|빼고|하지말|못하|힘들',bit[:end.start()]):return
        positive=end['bool'] in ('가능해요','있어요','하세요','해요','세요')
        if positive in found:return
        found[positive]=bit[:end.start()]
    if not (True in found and False in found):return
    if _found(args.no,found[True])and _found(args.yes,found[False]):return False
    if not _found(args.yes,found[True]) or not _found(args.no,found[False]):return
    if any(re.search(r'이외|외에|말고|가아니|편이더|하더라도|만할|까지는|아직|언제든',t)for t in found.values()):return
    if len(args.yes)>1 and not re.search(r'또는|거나|혹은|이나|가운데|중하나',found[True]):return
    return True

def modes(src,t,before,after):
    rule=parse(src)
    if not rule:return []
    value=verdict(rule,t)
    if value is False:return ['원문에서 허용한 방법과 금지한 방법이 서로 바뀌었어요.']
    if value is not True:return []
    # Add only the printed *positive* alternatives. Preserve every negative
    # label already observed by the ordinary conflict checker.
    action=rule.action
    if before.get((action,''))=={False}and after.get((action,''))=={True,False}:
        before[action,''].add(True)
    for key,values in list(after.items()):
        if key[0]!=action or not key[1]:continue
        if any(key[1]in x for x in rule.yes) and values=={True}:before[key].add(True)
        if any(key[1]in x for x in rule.no) and values=={False}:before[key].add(False)
    return []

def source_fields(units):
    """Index closed fields without absorbing adjacent titles or recipients."""
    titles={}
    for key,u in units.items():
        if u.get('kind')=='section_heading':titles.setdefault(u.get('source'),[]).append(key)
    for key,u in units.items():
        if u.get('kind')!='text' or any(u.get(f)for f in ('parent_id','unresolved_columns','column','source_quality','ocr','article','table_cells','diagram_context')):continue
        if not (rule:=parse(u['text'])):continue
        heads=titles.get(u.get('source'),[])
        if len(heads)>1:continue
        if heads and not _caption(units[heads[0]]['text']):continue
        yield key,rule,heads

def guidance(data,units,index,active):
    fields=[]
    for k,rule,titles in source_fields(units):
        if k not in active or not index.get(k):continue
        fields.append(dict(행=index[k],제목=[index[a]for a in titles if a in active and index.get(a)],
            행동=rule.action,가능=rule.yes,불가=rule.no))
    if fields:data['방법별허용여부']=dict(목록=fields,읽기='같은 절차에서도 할 수 있는 방법과 할 수 없는 방법을 함께 쓴다. 일반적인 이용 방법이 다른 대상에게 그대로 적용되는 것처럼 쓰지 않는다. 하위 절차의 제목과 근거 행을 함께 인용한다.')

def attach(result,valid,keys,units,core):
    """Lift an intact pair only in the presence of the corresponding scope.

    An accepted detail and the same heading must support the whole pair;
    never lift a method from another programme. Revalidate on the actual
    two spans and place the exception directly by the competing action.
    """
    from action_finish import _UNFINISHED
    matches=[]
    for k,rule,heads in source_fields(units):
        if len(heads)!=1 or k not in keys or heads[0] not in keys or keys.index(heads[0])>=keys.index(k):continue
        group=units[heads[0]]
        if group.get('page')!=units[k]['page']or group.get('source_quality') or group.get('ocr'):continue
        if any(s['id']==k for x in valid for s in x['spans']):continue
        if any(x.get('subject_title')or x.get('subject')or x.get('programmes')for x in valid):continue
        # A document or chapter heading alone cannot identify an application type.
        title=flat(group['text'])
        if not (scope:=re.search(r'(분할납부|일시납부|일괄납부|대리신청|본인신청|사전신청|사전예약|방문신청|온라인신청|현장접수|현장신청|방문접수|온라인접수|추가접수|추가신청|추가등록|방문수령|우편수령)',title)):continue
        label=scope[1]
        focused=[i for i,x in enumerate(valid) if label in flat(x['text'])]
        adjacent=[i for i,x in enumerate(valid) if any(v in flat(x['text'])for v in rule.no)]
        if not (focused or adjacent):continue
        target=(adjacent or focused)[0]
        if valid[target].get('when_needed'):continue
        p=result.get('passages',{}).get(units[k]['source'],{})
        if not p or p.get('page')!=units[k]['page'] or any(p.get(f)for f in ('ocr','unreadable_page','incomplete_extraction','extraction_warnings')):continue
        if any(flat(units[ref]['text'])not in flat(p.get('text',''))for ref in [heads[0],k]):continue
        pool=[c for i in result.get('items',[])for c in i.get('clauses',[])if c.get('fact_ids')==[k]
              and c.get('state')=='generated'and not any(c.get(flag) for flag in _UNFINISHED)
              and set(c.get('sources',[]))=={units[k]['source']} and set(c.get('context_ids',[]))<=set(heads)]
        if len(pool)!=1:continue
        body=pool[0].get('text','')
        if verdict(rule,body)is not True or label not in flat(body) or len(body)>192:continue
        if any(all(x in flat(v['text'])for x in rule.no) and label in flat(v['text']) for v in valid):continue
        if any(re.match(r'다만|하지만|또는|또한|[이그] (?:경우|때)|이후',v['text'])for v in valid[target:target+1]):continue
        support=[dict(i=keys.index(a)+1,q=units[a]['text'])for a in [heads[0],k]]
        role='돈을 낼 때' if rule.action in ('납부','납입','입금','결제')else '이용 방법'
        item,err=core.inspect(dict(t=body,role=role,support=support),keys,units)
        if err or not item or verdict(rule,item['text'])is not True or not {k,heads[0]}<={s['id'] for s in item['spans']}:continue
        valid.insert(target,dict(item,method_field=k))
        matches.append({'source':k,'heading':heads[0],'occasion':label})
    return matches
