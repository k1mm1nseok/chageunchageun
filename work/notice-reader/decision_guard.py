"""Keep independently checkable facts apart and dependent decisions together."""
import re
from collections import defaultdict

import scoped_guidance as scope

def plain(s):return ''.join(s.split())
# Only self-contained lines. A list or a hanging dependent phrase stays whole.
BULLET=re.compile(r'(?m)^[ \t]*[＊*•▸▶][ \t]+(?=\S)')
END=re.compile(r'(?:다|요|함|됨|가능|불가|미만|이상|이하|원|까지|마감|면제|부담|금지|필수)[.!]?$')
FOLLOW=re.compile(r'^(?:다만|단[,，]|이 경우|그 |해당 |위 |아래|이를|또는|및 |예외|제외|대신|그러나|따라서|또한|그중|이에|단서|같은 )')
ACTION=re.compile('신청|접수|제출|지원|자격|이용|비용|회비|납부|지급|신고|환불|모집|제공|참여|등록|배부|취소|할인|시간|정원|변경|선정|출석|교육|납입|반환|발급|배정|결제|운영')
def independent_lines(units):
    result={}
    parents={u.get('parent_id') for u in units.values()}
    for k,u in units.items():
        s=u['text']
        if (k in parents or u['kind']!='text' or '\n' not in s or any(u.get(f) for f in
            ('coordinate_reading_lines','layout_quality','layout_boxes','source_quality','source_aliases','field_label'))):
            result[k]=u;continue
        marks=list(BULLET.finditer(s))
        if len(marks)<2 or marks[0].start()!=0 or re.search('다음 중|다음과|아래와|모두 해당|중 하나|참고|※',s):
            result[k]=u;continue
        parts={}
        for i,m in enumerate(marks):
            stop=marks[i+1].start() if i+1<len(marks) else len(s)
            content=s[m.end():stop].strip()
            if (not END.search(content) or FOLLOW.match(content) or not ACTION.search(content)
                    or content.count('(')!=content.count(')') or re.search('[「」“”]',content)):break
            part=s[m.start():stop].strip()
            parts[f'{k}:b{i+1}']=dict(u,text=part,source_partition=k,
                layout_evidence=[v for v in u.get('layout_evidence',[]) if plain(v['text']) in plain(part)])
        if len(parts)==len(marks) and ''.join(plain(v['text']) for v in parts.values())==plain(s):
            result.update(parts)
        else:result[k]=u
    return result

# An exact named exception marker can be supplied without inventing a
# beneficiary. The rewritten text must still pass the normal checks.
PREFIX=re.compile(r'^\s*(?:[※＊*○●❍-]\s*)?(?:다만(?=[\s,，]|$)|단\s*[,，])')
def mark_exception(source,body):
    if (not PREFIX.match(source) or PREFIX.match(body) or not body.strip()
        or re.search('하지만|예외|다만|그러나|반면|대신',body)):return body
    # Only restore a connective with explicit common evidence. Adding a
    # connective cannot stand in for a missing beneficiary or provision.
    keys=set(re.findall(r'[가-힣]{2,15}(?=은 |는 |에게|의 경우|에 한해)',source))
    # For an explicitly conditional exception require the unchanged
    # controlling noun AND its conditional relation. A similar consequence
    # without that controller must not be promoted by adding '다만'.
    if not keys:
        match=re.match(r'^(?:다만|단)\s*[,，]?\s*([가-힣 ]{2,26}?)(?:에\s*따라|에\s*따른)\s+',source)
        if not match or plain(match[1])+'에따라' not in plain(body):return body
        if re.search(r'달리|변경|바뀔',source) and not re.search(r'다르|다른|다르게|달리|달라|변경|바뀔|바꿀',body):return body
    elif not all(k in body for k in keys):return body
    return '다만, '+body

def exception_error(src,body):
    # A connective alone cannot stand in for the subject or action.
    a,b=map(plain,(src,body))
    if not re.search(r'다만|단[,，]|예외|특례',a):return []
    tail=re.split(r'다만|단[,，]|예외|특례',a,maxsplit=1)[-1]
    for m in re.finditer(r'(?:^|[,，:])([가-힣]{2,14}?)(?:의경우|에한해|에한하여|은|는)(?!데)',tail):
        entity=m[1]
        if entity in ('이경우','그경우','신청','해당','다음','이때','최대','일부'):continue
        if re.search('자$|인$|생$|원$|가구$|단체$|기관$|기업$|주민$|부모$|가족$|지역$|회원$|아동$|고객$',entity):
            # In a coordinated list the last item can have the grammatical
            # marker for the whole list. Keep every noun, not the same
            # conjunction. Removing one noun or the exception still fails.
            members=[entity]
            if entity not in b:
                m2=re.fullmatch('([가-힣]{2,10})및([가-힣]{2,10})',entity)
                if m2 and '및' not in m2[1]+m2[2] and not re.search('또는|혹은|둘중|하나만',b):
                    members=list(m2.groups())
                    if plain(tail).startswith(entity):pass
                    elif tail[:m.start()].count(',')<=2 and re.fullmatch(r'[가-힣,，]{2,32}',tail[:m.start()]):
                        members+=[q for q in re.split(r'[,，]',tail[:m.start()]) if len(q)>1]
            if not all(q in b for q in members):return ['원문의 예외가 누구에게 적용되는지 확인해야 해요.']
    for cue,required in [
        ('연장',r'연장|늘릴|늘려|늘어|늦출|더길|더받|미룰|더쓸'),
        ('면제',r'면제|내지않아도|안내도|필요없|필요가없|하지않아도|안해도'),
        ('최대',r'최대|까지|넘지|많아도|가장많|한도'),
        (r'증빙|증명서|입증',r'증빙|증명|입증|확인할수있는|보여주는|확인하는서류')]:
        if re.search(cue,tail) and not re.search(required,b):
            # The document itself may name the evidence in parentheses or
            # as a numbered item. Require that exact name in the explanation
            # and preserve the obligation, refusal and consequences.
            if cue.startswith('증빙'):
                names=re.findall(r'증빙(?:서류|자료)\(([가-힣]{3,22})\)',tail)
                if names and all(w in b for w in names) and re.search('서류|제출|재무제표|확인서',b):
                    if not re.search('제출|첨부|송부|지참',tail) or re.search('제출|첨부|송부|지참|준비|가져|보내|내세|내야',b):continue
                docs=set(re.findall(r'[가-힣]{2,20}확인서',b))
                if ('증빙자료미제출'in tail and any(d in a for d in docs)
                    and re.search('미제출|내지않|안내면|제출하지않',b)):
                    continue
            return ['예외의 적용 범위나 필요한 절차를 다시 확인해야 해요.']
    return []

def time_pairs(s):
    # Preserve exact date-to-clock attachment, not just the two sets.
    return {(int(m),int(d),int(h),int(mi)) for m,d,h,mi in re.findall(
        r'(\d{1,2})월\s*(\d{1,2})일\s*(?:\([월화수목금토일](?:요일)?\)|[월화수목금토일]요일)?\s*(\d{1,2}):(\d{2})',s)}
def time_errors(src,body):
    a,b=time_pairs(src),time_pairs(body)
    if a and b and a!=b:return ['날짜별로 연결된 시각이 원문과 달라요.']
    return []

def cell_errors(unit,body):
    table=unit.get('table_cells')
    if not table:return []
    profiles=defaultdict(set)
    for label,value in zip(table['columns'],table['cells']):
        name=plain(label.split(' / ')[-1])
        if not re.fullmatch('[가-힣A-Za-z0-9]{2,16}',name) or name in profiles:return []
        facts=scope.typed_values(value)
        if facts:profiles[name]=facts
    # Require an explicit column subject only for comparable, distinct values.
    for kind in ('clock','day','q','count'):
        axis={k:{v for v in vals if v[0]==kind} for k,vals in profiles.items()}
        axis={k:vs for k,vs in axis.items() if vs}
        if len(axis)<2 or len(set(map(frozenset,axis.values())))==1:continue
        if kind=='q' and not set.intersection(*({v[1][1] for v in vs} for vs in axis.values())):continue
        heads=list(scope.owner_pattern(axis).finditer(body))
        # Split at verified labels even inside one sentence. A value
        # without its own label cannot silently change hands.
        spans=[body[m.start():(heads[i+1].start() if i+1<len(heads) else len(body))]
               for i,m in enumerate(heads)]
        if scope.mismatched(axis,'\n'.join(spans),strict=True):
            return ['표의 각 열 이름과 해당 값이 맞게 이어지는지 확인해야 해요.']
    return []

def age_limits(s):
    t=plain(s)
    ends={int(n) for n in re.findall(r'(?:\d+세?(?:~|∼|～|–|-|부터))(\d+)세',t)}
    ends.update(int(n) for n in re.findall(r'(\d+)세(?:이하|까지|초과)',t))
    ends.update(int(n)-1 for n in re.findall(r'(\d+)세(?:미만|이상)',t))
    return ends

def repeats_typed_rule(main,text):
    # Distinct administrative actions may happen on the same day.
    # Only flag a common rule if the literal field name and typed value agree.
    a,b=map(plain,(main,text))
    names=r'(?<![가-힣])(?:수강료|참가비|이용료|가입비|입장료|신청기한|제출기한|신청기간|접수기간|납부기한|등록기간|이용시간|모집인원|지원한도)'
    labels=set(re.findall(names,main))&set(re.findall(names,text))
    if not labels:return False
    if re.search('예외|다만|제외|대신|면제|단,|연장',b):return False
    facts=scope.typed_values(main)&scope.typed_values(text)
    for label in labels:
        if not (a.strip('※*○□-').startswith(label) and b.strip('※*○□-').startswith(label)):continue
        kind='day' if label.endswith(('기한','기간')) else 'clock' if label.endswith('시간') else 'q'
        if any(v[0]==kind for v in facts):return True
    return False

def protect_repeats(rows,units,runs,blocked,ordinals):
    """A detached, categorical restriction must not contradict an exception.
    No automatic transfer of eligibility between pages or applicant groups.
    """

    gates=[]
    for run in runs:
        main=units[run[0]]['text']
        tail=' '.join(units[k]['text'] for k in run[1:])
        gates.append((set(run),main,tail))
    for k,u in units.items():
        if u.get('parent_id'):continue
        pieces=re.split(r'다만|단\s*[,，]',u['text'],maxsplit=1)
        if len(pieces)==2 and pieces[0].strip(' ※*'):gates.append(({k},*pieces))
    hold={}
    for group,main,tail in gates:
        # Exact repeated rules and complementary age limits are evidence of
        # possible overlap, never proof that a person qualifies.
        key=re.sub(r'^[○●□▪*※-]+|[.。]+$','',plain(main))
        limit=age_limits(main) if re.search(r'(?:나이|연령|[0-9]\s*세)',main) and re.search(r'연장|상한|특례|예외|완화',tail) else set()
        if not limit and len(key)<4:continue
        for r in rows:
            if group.intersection(r['ids']):continue
            text=r['body']
            same=len(key)>=8 and any(plain(units[k]['text']).strip('○●□▪*※-.。')==key for k in r['ids'])
            conflicting=(limit and limit.intersection(age_limits(text))
                and re.search(r'불가|할수없|대상아니|대상이아니|제외|이어야|여야|참여하지못|제한|신청하지못',plain(text)))
            repeated=not r.get('linked_rule') and any(repeats_typed_rule(main,units[k]['text']) for k in r['ids'])
            if (same and not r.get('linked_rule')) or conflicting or repeated:
                for k in r['ids']:hold[k]=sorted(group)
    for k in hold:
        if k in ordinals:blocked[ordinals[k]]=['다른 부분에 있는 예외와 함께 확인해야 하는 조건이에요.']
    return [r for r in rows if not hold.keys() & set(r['ids'])],hold

# Only compare explicit decisions on the same action. Different conditions can
# legitimately allow and prohibit the same action within one source item.
ACTIONS=r'(신청|지원|접수|이용|등록|제출|참여|수령|참가|납부|발급|이의제기|수강|방문|입장|반납|연장|환불|면제)'
DECISION=re.compile(ACTIONS+
                    r'(?:이|가|은|는|을|를)?(?:받을|하실|할|할수|하실수|받을수|될수|을수|이될수)?'
                    r'(불가능|불가(?!피)|가능|없|있|못해|안돼|안됩)')
def polarity_errors(src,body):
    def modes(t):
        ops=defaultdict(set)
        s=re.sub(r'(?<=수)[는가](?=없|있)', '', plain(t))
        for m in DECISION.finditer(s):
            if re.match(r'(?:하지않|하지못|지않|지는않|하다고볼수없|한것은아니|한것이아니|성이|성은|성을|성도|을수도|는것은아니)',s[m.end():]):continue
            if m[2] in ('없','있') and not m[0].endswith(('수없','수있')):continue
            method=re.search(r'(전자우편|이메일|우편|방문|온라인|인터넷|전화|팩스|모바일|휴대폰|스마트폰|[Pp][Cc]|컴퓨터|현장)(?:으로|로|에서|을통해)?(?:는|도|만)?$',s[:m.start()])
            channel=method[1] if method else ''
            if channel=='전자우편':channel='이메일'
            if channel=='인터넷':channel='온라인'
            val=m[2] in ('있','가능')
            if not val and re.match(r'할수(?:도)?있',s[m.end():]): val='might_not'
            ops[m[1],channel].add(val)
        # Don't discard the negative half of mixed conditional permission
        # when it is written in the passive voice ("되지 않을 수 있다").
        for m in re.finditer(ACTIONS+r'(?:이|가|은|는)?(?:되지|되지는|이루어지지)않을수(?:도)?있',s):
            method=re.search(r'(전자우편|이메일|우편|방문|온라인|인터넷|전화|팩스|모바일|휴대폰|스마트폰|[Pp][Cc]|컴퓨터|현장)(?:으로|로|에서|을통해)?(?:는|도|만)?$',s[:m.start()])
            key=method[1] if method else ''
            ops[m[1],{'전자우편':'이메일','인터넷':'온라인'}.get(key,key)].add('might_not')
        return ops
    import permission_proof
    a,b=modes(src),modes(permission_proof.payments(src,body))
    import member_limits
    for action in member_limits.joint(src,body):
        if a.get((action,''))=={True,False} and b.get((action,''))=={False}:b[action,''].add(True)
    conflict=permission_proof.roles(src,body,a,b)
    if conflict:return conflict
    # Preserve restrictions on one channel even if a different channel
    # remains open. A bare opposite decision with no channel is unsafe too.
    opposite=any(a[k]!=b[k] for k in a.keys() & b.keys())
    for action in {k[0] for k in a}&{k[0] for k in b}:
        before=set().union(*(v for k,v in a.items() if k[0]==action))
        after=set().union(*(v for k,v in b.items() if k[0]==action))
        if before.isdisjoint(after):opposite=True
    if opposite:
        return ['같은 행동을 할 수 있는지에 대한 설명이 원문과 달라요.']
    return []

def explicit_ban(src,text):
    """State a directly printed duplicate restriction AND its consequence.

    A limit per person, a prohibition on duplicate actions, and the result
    of ignoring the prohibition are three separate facts. Never turn a
    disqualification by itself into a ban. Never infer a scope or a penalty.
    """
    a,b=map(plain,(src,text))
    if not ('중복'in a and '중복'in b and '불가'in a):return text
    if len(a)>210 or len(b)>230:return text
    if re.search('다만|예외|제외하고|분야별|대상자|경우에한|한하여|가능한|소급|선택시|경우만|반면|서로다른|일부|내에서|하지만|우선|미적용|아니|않|못|안돼|할수없|안됩|두번이상|재신청|중복가능',a+b):return text
    ban=re.search(r'(?:^|[.,(，:•※○]|하며|이고|가능|가능하며|가능하고|할수있으며|할수있고)중복'+ACTIONS+r'(?:은|는|이|가)?불가(?=[.!,()。]|합니다|하다|함|입니다|$)',a)
    if not ban:return text
    verb=ban[1]
    if len(re.findall('중복'+verb+r'(?:은|는|이|가)?불가',a))!=1:return text
    if not re.search(r'중복'+verb+r'(?:시|할경우|하는경우|하면|한경우)',a):return text
    if not re.search('취소|탈락|무효|제외|환수|반환',a) or not re.search('취소|탈락|무효|제외|환수|반환',b):return text
    bad=rf'중복\s*{verb}(?:을|를)?\s*(?:할\s*수\s*있|가능|할\s*때만|가\s*가능)'
    if b.count('중복')!=1 or re.search(bad,text)or re.search('중복'+verb+r'(?:은|는|이|가)?(?:불가|금지|불가능|안되)',b):return text
    # The clause must stand on its own; never remove the person's name,
    # a qualification or an exception from an existing sentence.
    stop=rf'(?:(?<=\.)\s+|^)(?=중복\s*{verb}\s*(?:시|하면|할\s*경우|한\s*경우))'
    if len(re.findall(stop,text))!=1:return text
    return re.sub(stop,lambda m:m.group(0)+'중복 '+verb+('은' if (ord(verb[-1])-ord('가'))%28 else '는')+' 할 수 없어요. ',text)
