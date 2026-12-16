"""Keep printed origin, direction and manoeuvre associated in traffic notices."""
import re
from collections import defaultdict
_TURN=re.compile(r'(?<![가-힣A-Za-z0-9])(?P<place>[가-힣A-Za-z0-9.·\-]{1,21}(?:거리|사거리|교차로|대로|도로|입구|출구|방면|터널|광장|로|길|역|교|문|앞|동|정류장))'
    r'(?P<rel>\s*(?:쪽으로|방향(?:으로)?|방면(?:으로)?|쪽|에서(?:는|만)?|쪽에서(?:는|만)?|부터|로|으로))\s*'
    r'(?P<move>우회전|좌회전|유턴|직진|오른쪽으로\s*(?:돌|도|꺾)|왼쪽으로\s*(?:돌|도|꺾))')
def _type(v):
    return '우회전' if v.startswith('오른쪽') else '좌회전' if v.startswith('왼쪽') else v
def _relation(m):
    v=m['rel'].strip()
    if '에서' in v:return 'from'
    if v=='부터':return 'start'
    return 'toward'
def _evidence(s):
    facts=defaultdict(list)
    for m in _TURN.finditer(s):
        facts[(m['place'],_type(m['move']))].append(m)
    return facts
def specific_turns(source,t):
    """Repair only the added direction noun between an identical named road
    and manoeuvre. Do not add a place or infer what the reader should do."""
    if not re.search('좌회전|우회전|직진|유턴',t):return t
    proof=_evidence(source)
    def fix(m):
        role=m['rel'].strip()
        if role not in {'방향','방향으로','방면','방면으로','쪽으로','쪽'}:return m[0]
        name=m['place'];move=m['move'];refs=proof.get((name,move))
        if not refs or any(q['rel'].strip()!='에서' for q in refs):return m[0]
        if not re.search(r'(?:로|길|거리|교차로|교|터널)$',name):return m[0]
        if any(k==name and val!=move for k,val in proof):return m[0]
        # If the same place also appears with a direction marker outside
        # this pair, the relation may be ambiguous.
        if re.search(re.escape(name)+r'\s*(?:방향|방면|쪽|으로|로)',source):return m[0]
        return name+'에서 '+move
    revised=_TURN.sub(fix,t)
    # Two explicitly forbidden turns at the same junction. Keep both road
    # names and prohibit each manoeuvre, rather than implying a detour.
    if revised!=t:
        def paired(m):
            p,move,q,other=m.groups()
            if (p,move)not in proof or (q,other)not in proof:return m[0]
            return p+'에서 '+move+'하거나 '+q+'에서 '+other+'할 수 없어요.'
        revised=re.sub(r'(?<![가-힣0-9])([가-힣0-9·]{2,23})에서 (우회전|좌회전)과 ([가-힣0-9·]{2,23})에서 (우회전|좌회전)이 금지돼요[.]',paired,revised)
        revised=re.sub(r'(교차로|사거리|삼거리|네거리)에서 (?=[가-힣0-9·]{2,23}에서 (?:우회전|좌회전))',r'\1에서는 ',revised)
    return revised
def check(source,answer):
    if not re.search('좌회전|우회전|직진|유턴|오른쪽|왼쪽',answer):return []
    proof=_evidence(source);known={k[0]for k in proof}
    if not proof:return []
    for m in _TURN.finditer(answer):
        name=m['place'];move=_type(m['move'])
        if name not in known:continue
        labels=proof.get((name,move))
        if not labels:return ['회전하는 도로와 왼쪽 또는 오른쪽 방향이 원문과 달라요.']
        if _relation(m)not in {_relation(q)for q in labels}:
            return ['어디에서 도는지와 어느 쪽으로 가는지가 섞였어요.']
    return []
