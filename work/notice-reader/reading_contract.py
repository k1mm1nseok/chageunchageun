"""Small, source-owned contracts for mistakes a list of numbers cannot catch."""
import re
from collections import defaultdict

def joined(s):return ''.join(s.split())
_EVENT=r'([가-힣]{2,16}?)'
_BASE=r'(?:[ ]*일)?'
_BEFORE=r'(?:전날|전일|[（(]전[)）]일|하루전|1일전|하루앞선날)'
_AFTER=r'(?:다음날|익일|[（(]후[)）]일|하루뒤|하루후|1일후)'
_END=r'(까지|부터)'
_FRONT=r'(?<![가-힣])'
_BOUNDARY=r'(?:[ ]*(?:까지|부터))'

def relative(s):
    # Parse on word boundaries. Exclude numeric dates and imperative
    # suffixes. "전일(종일)" in opening hours is not the preceding day.
    found=set()
    for m in re.finditer(_FRONT+_EVENT+r'(?:일)?[ ]*(전[ ]*날|전[ ]*일|[（(]전[)）][ ]*일|하루[ ]*전|1일[ ]*전|다음[ ]*날|익일|하루[ ]*뒤|하루[ ]*후|1일[ ]*후|당일)[ ]*'+_END,s):
        event,when,end=m.groups()
        if event in ('날','해당','해당일','그','한','바로','이','및','또는','기준'):continue
        d=-1 if re.fullmatch(_BEFORE,joined(when)) else 0 if when=='당일' else 1
        found.add((event,d,end))
    return found

def restore_boundaries(evidence,answer):
    """Only repair one unique event named on both sides and one unique bound.
    Never infer a date or move an event between sentences or speakers.
    """
    answer=preserve_clock(evidence,answer)
    found=relative(evidence)
    if len(found)!=1:return answer
    name,d,end=next(iter(found))
    if d!=-1 or re.search(r'또는|혹은|다만|예외|연장|변경|영업일|근무일',evidence):return answer
    pattern=_FRONT+re.escape(name)+r'[ ]*(?:당[ ]*)?일[ ]*'+end
    if re.search(pattern,evidence) or len(re.findall(pattern,answer))!=1 or relative(answer)-{(name,0,end)}:return answer
    return re.sub(pattern,name+' 전날'+end,answer)

def boundaries(source,answer,full=False):
    issues=clock_errors(source,answer)
    src=relative(source);dst=relative(answer)
    for name,d,end in src:
        if (name,d,end) in dst:continue
        if any(a==name for a,_,_ in dst) or re.search(re.escape(name)+r'(?:일|당일|하는날)(?:까지|부터)',joined(answer)):
            issues.append('기준일의 전날, 당일, 다음 날과 기한을 구분해야 해요.')
        elif full and not any((a,b)==(d,end) for _,a,b in dst):
            issues.append('언제부터인지 또는 언제까지인지 원문에 있는 날짜 관계를 남겨 주세요.')
    # Distinguish the day the sender posts a letter from the day it arrives.
    for a,b in [(r'소인(?:분|이|기준|까지|일|유효|날짜)|우체국소인',r'소인|우체국.{0,18}(?:날짜|도장|찍|접수한날)'),
                (r'도착(?:분|한것|한경우|한서류|해야|기준)(?:에한|만|까지|이유효|을기준|인정|유효)?',r'도착|도달|받은날|받아야|받은것|받은서류|받은우편')]:
        if re.search(a,joined(source)) and not re.search(b,joined(answer)) and (full or re.search('우편|발송|도착|등기|소인',answer)):
            issues.append('우편물을 보낸 날과 도착한 날 중 어떤 날짜가 기준인지 확인해야 해요.')
    # A polite request for completion is not by itself an enforceable rule.
    if re.search('요망|권고|권장',source) and not re.search('의무|필수|준수|반드시|강제|엄수|하여야|해야[한함합]|위반|취소|미이행|무효',joined(source)):
        if re.search(r'반드시|꼭[ ]|의무|필수|[가-힣]야[ ]*(?:해요|합니다|한다|돼요)',answer) and not re.search(r'권고|권장|요청|바라|부탁|좋아요',answer):
            issues.append('원문의 권장이나 요청을 의무로 바꾸면 안 돼요.')
    for source_term,negative in [(r'선착순',r'추첨(?:으로|해|을통해|합니다|해요)'),(r'추첨',r'선착순(?:으로|입니다|이에요)')]:
        a,b=joined(source),joined(answer)
        if re.search(source_term,a) and not re.search('추첨' if source_term=='선착순' else '선착순',a) and re.search(negative,b):
            issues.append('신청한 순서와 추첨을 구분해야 해요.')
    return list(dict.fromkeys(issues))

def negative_columns(units,text):
    """Check codes that occur only in the negative or positive column.
    Reject attributing a member of one column to the opposite side.
    """
    matches=re.compile(r'(?<![0-9-])\d{1,5}-\d{2,6}(?![0-9-])')
    no=r'미정차|정차하지|서지않|안서요|안섭니다|무정차|포함하지|미포함|이용할수없|정차하지|할수없|지원하지|제외|지급하지'
    neg=set();pos=set()
    for u in units:
        t=u.get('table_cells')
        if not t:continue
        cols=list(map(joined,t['columns']))
        if not any(re.search(r'미정차|무정차|미포함|제외|미지원|정차하지',n) for n in cols):continue
        for k,v in zip(cols,t['cells']):
            codes=set(matches.findall(v))
            if re.search(r'미정차|무정차|미포함|제외|미지원|정차하지',k):neg.update(codes)
            elif re.search('노선|경로|대상|정차|포함|선정|지원|구간',k):pos.update(codes)
    if not (neg or pos):return []
    for chunk in re.split(r'[.。!?]\s+|\n|하지만|[，,]?\s*(?:대신|다만)\s+',text):
        codes=set(matches.findall(chunk))
        if not codes:continue
        if re.search(no,joined(chunk)):
            if not codes&(neg-pos) and codes&(pos-neg):return ['표에서 제외되는 곳과 포함되는 곳의 번호가 뒤바뀌었어요.']
        elif codes&(neg-pos) and re.search('정차(?:해|합니다|합니|하고)|섭니다|서요|제공해|지원해',joined(chunk)):
            return ['표에서 제외한 대상을 포함했어요.']
    return []

from outcome_force import GUIDE as OUTCOME
RULES=OUTCOME+"""
한 문장의 주어와 조건을 끝까지 맞춘다. 전날까지, 당일까지, 행사일 며칠 전, 신청일부터 며칠 안에를 구분한다. 시각 뒤의 이전까지와 이후부터는 그대로 남긴다. 같은 시각이어도 신청일과 안내를 받은 날이 다를 수 있다. 시간 범위는 양쪽 모두 오전 또는 오후를 붙이거나 원문의 24시간으로 고정한다. 우편은 소인과 도착 기준을 구별한다. 요망이나 권장을 의무나 제재로 단정하지 않는다. 제재의 경우에는 결과를 바꾸는 원인, 기간, 적용 대상을 빠뜨리지 않는다.
교통 안내에서는 어디에서 어느 쪽으로 가는지 구별한다. 도로에서 도는 것과 그 도로 쪽으로 도는 것은 다르다. 방향과 시각, 통제 여부가 이어지는 구절을 모두 근거로 잡는다.
표에서 포함과 제외, 변경 전과 후는 서로 다른 열이다. 이름이 비슷해도 식별 번호에 따라 구분한다. 각 시점에 한정된 조치는 해당 기간과 시간대를 함께 쓴다. 표에 적힌 수치와 이미지에서 인식한 글자가 다르면 보이는 표를 우선하고 임의로 모순을 풀지 않는다. 그림 속 배경 지명이나 사이트의 주변 메뉴까지 안내하지 않는다."""
VOTE="""
fix는 사실 오류를 고치는 경우와 표현만 다듬는 경우를 구분한다. faithful 배열에는 fix 중 기존 설명의 사실, 기관과 독자의 역할, 조건, 예외, 수치, 적용 범위가 모두 원문과 대조해 정확하고 근거도 완전한 번호만 넣는다. 실제 내용이 빠졌거나 수치나 근거가 틀렸을 때, 근거가 불충분하거나 확신이 없을 때, 점검 오류가 남았을 때는 faithful에 넣지 않는다. faithful은 선택 사항이며 없으면 빈 배열이다."""

# A minute value can occur under several independent conditions on the same
# printed page. Never move "이전까지" from an application to a later reminder.
_CLOCK=re.compile(r'(?<![\d:])(?:(오전|오후)\s*)?([01]?\d|2[0-3])(?:\s*시(?!간)(?:\s*([0-5]?\d)\s*분(?!의))?|:([0-5]\d)(?![\d:]))\s*((?:이\s*전|이\s*후|전|후)?\s*(?:까지|부터)|이전(?![가-힣])|이후(?![가-힣]))')
_ANCHOR=re.compile(r'(신청|접수|등록|결제|마감|이용|예약|발송|수신|결과|발표|도착|안내|통지|개최|행사|선정|당첨)(?:일|한날|하는날|당일|한당일|되는날|받은날)(?:인|은|에|의)?$')
def clock_bounds(text):
    for m in _CLOCK.finditer(text):
        ap,h,min1,min2,word=m.groups()
        h=int(h)
        if ap and not 1<=h<=12:continue
        if ap:h=h%12+(ap=='오후')*12
        if not min1 and not min2 and re.match(r'\s*\d+\s*분',text[m.end(2)+1:]):continue
        mark=joined(word)
        left=re.split(r'[.\n!?。]',text[max(0,m.start()-43):m.start()])[-1]
        anchor=_ANCHOR.search(joined(left))
        if anchor:
            event={'신청':'접수','등록':'등록'}.get(anchor[1],anchor[1])
        else:event=''
        yield h*60+int(min1 or min2 or 0),event,mark,m

def proven_bound(records,clock,event):
    matches=[(a,b) for t,a,b,_ in records if t==clock]
    if not matches:return
    if event and any(a==event for a,b in matches):
        matches=[(a,b) for a,b in matches if not a or a==event]
    elif event and any(a for a,b in matches):return
    markers={b for _,b in matches}
    if len(markers)==1:return next(iter(markers))

def preserve_clock(evidence,answer):
    if not re.search(r'(?:이\s*)?(?:전|후)\s*(?:까지|부터)',evidence):return answer
    records=list(clock_bounds(evidence))
    for time,event,marker,m in reversed(list(clock_bounds(answer))):
        if marker not in ('까지','부터'):continue
        bound=proven_bound(records,time,event)
        if (marker,bound) not in {('까지','이전까지'),('부터','이후부터'),('까지','전까지'),('부터','후부터')}:continue
        answer=answer[:m.start(5)].rstrip()+' '+bound+answer[m.end(5):]
    return answer

def clock_errors(source,text):
    if not re.search(r'시|:',text):return []
    records=list(clock_bounds(source))
    for time,event,marker,m in clock_bounds(text):
        bound=proven_bound(records,time,event)
        if not bound or marker==bound:continue
        if ((marker.endswith('부터') and bound.endswith('까지')) or
            (marker.endswith('까지') and bound.endswith('부터')) or
            ('이전'in bound and ('후'in marker or marker=='까지')) or
            ('이후'in bound and '전'in marker) or
            ('전'in bound and '후'in marker) or ('후'in bound and '전'in marker)):
            return ['같은 시각이라도 언제부터인지 언제까지인지, 이전과 이후가 원문과 같은지 확인해 주세요.']
    return []
