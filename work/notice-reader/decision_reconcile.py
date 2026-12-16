"""One accountable decision per second reading.

We ask about *novel content*, not whether a second, usually overlapping
paragraph also sounds true. Proposals never bypass the existing semantic,
number, attribution or page checks. A claimed merge must identify the
target. Check high-impact omissions after local filtering as well.
"""
from collections import Counter
import re
from notice_relations import flat
from required_actions import marks,important
from service import obj

GUIDE="""
독립 판독의 결과 checks는 설명 초안 targets에서 빠진 결정을 찾는 점검 자료다. 원문 sources만 사실이다. checks를 두 번째 요약으로 뒤에 이어 붙이지 말 것. 각 n에 대해 reconciliation을 모두 작성한다. 한 권의 안내로 읽을 때 한 사람이 같은 말을 두 번 읽지 않게 한다. 핵심에는 실제 독자가 행동을 결정하고 끝내는 데 필요한 정보가 충분히 있어야 한다.
- 같은 뜻이 조건과 단서까지 있는 경우 {same:[번호들]}로 받는 targets 번호를 적는다. 단지 같은 주제이면 안 된다. 받는 쪽도 빠지면 어느 설명도 남지 않는다. 다른 checks를 가리키지 않는다.
- 함께 적을 단서는 대상 줄의 rewrite에서 모두 살린 뒤 {join:[고친 줄 번호]}를 적는다. 같은 행동에 새로운 날짜나 예외가 있으면 한 줄 안에 합쳐도 좋다.
- 다른 행동이나 다른 대상에게 꼭 필요한 결정이 남았다면 먼저 sources와 한 글씩 비교한다. 그 줄의 주체, 시점, 범위와 강도는 물론 ids까지 정확하고, 다른 채택 문장과 겹치지 않으며, 쉽고 자립적인 checks 한 줄은 adopt로 채택한다. 그 문장을 다시 쓰지 않는다. issues가 있거나 말이 어렵거나 한 부분만 새로울 때는 {add:새 line}에 꼭 필요한 새 사실과 적용 조건만 쉬운 말로 쓰고 직접 근거 ids를 담는다.
- checks는 앞선 checks도 함께 고려한다. 먼저 쓴 add와 adopt에 정보가 모두 들어간 반복은 detail이다. 비슷한 신청 방법이라도 사람이나 금액, 제출 기한 및 예외가 하나라도 다르면 그 차이를 남긴다. 불확실한 내용까지 중복이라고 간주하지 않는다.
- reconciliation을 모두 끝낸 뒤 key_checks와 missing을 쓴다. 남긴 targets와 add, adopt를 이어서 읽는다. 그 문장에 이미 담긴 행동을 missing에 다시 적지 않는다. 근거 번호 자체가 언급되어도 다른 대상의 조건이 빠졌다면 그 부분은 보충한다. 행정기관의 조사 절차나 홍보 문구는 넣지 않는다.
- detail은 이용자의 판단이나 준비에 영향을 주지 않는 배경, 내부 절차, 사례나 반복 설명이다. 신청할 수 없는 경우, 권리가 사라지는 경우, 가져갈 물건, 신청 경로와 전달할 곳, 서류 수량과 유효기간, 별도의 예약이나 최종 제출, 실제 행사 날짜와 시간은 배경이 아니다.
- inaccurate는 잘못 읽은 숫자, 대상이나 원문에 없는 추정이다. 원칙과 예외를 담은 올바른 설명이 남았는지 확인한다. 두 후보가 다르면 합쳐진 표 칸의 범위, 본문과 단서, 다른 쪽의 예외를 모두 읽는다. 표와 본문이 다르면 그 차이를 근거와 함께 전한다. 원문에 몇 가지 대상만 열거되면 없는 대상까지 확대하지 않는다.
"""
WRITE="""
조건과 금액이 무엇에 붙는지 한 문장씩 확인해라. 어떤 지출이 혜택의 대상이라는 뜻을 쓴 만큼 전부 돌려받거나 빼 준다고 바꾸지 않는다. 금액, 비율, 지급 상한은 구분한다. 기준이 되는 날짜나 요일은 원문에 적힌 일을 그대로 짚어서 쓴다. 주최 측과 참가자가 하는 일, 맡기는 날과 돌려받는 날을 맞바꾸지 마라. 경로가 바뀌면 지나가는 곳, 멈추지 않는 곳과 피해 가는 곳을 구분해라. 분명하지 않은 방향이나 대상을 정해서 덧붙이지 않는다.
어려운 명칭은 이 문서에서 누가 어떤 일을 하거나 어떤 자격으로 도움받는지 문장 안에서 풀어라. 어려운 말을 그대로 둔 채 끝에 요만 붙이지 마라. 가령 우대 대상은 다른 조건이 같을 때 먼저 뽑는지, 금액을 깎는지 원문에 명시한 실제 효과로 쓴다. 구체적인 효과가 없으면 지어내지 않는다. 자격과 서류의 정확한 이름은 함께 살린다.
독자가 결정을 내리기 전 꼭 알아야 하는 내용을 먼저 쓰고, 공모의 상 종류마다 상금을 적거나 법률 이름을 나열하거나 의견을 내는 사람의 이야기와 행정 담당자의 내부 업무를 뒤섞지 마라. 금액이 여러 개인 경우 공통 원칙과 달라지는 조건을 모아 쓴다. 다른 곳을 가리킨다는 말만 반복하지 마라.
정리 자체로 독자가 행동할 수 있어야 한다. 다른 자료가 꼭 필요하면 원문에서 어떤 경우에 무엇을 보라고 하는지 밝힌다. 각 문장이 무엇을 하라는지, 누가 언제까지 어디에서 어떤 방식으로 해야 하는지 직접 읽어라. 신청이나 제출은 실제 경로, 방문할 곳이나 받을 주소가 빠지지 않게 한다. 단순 확인, 구경, 변경 안내에는 신청을 지어내지 않는다. 표에 적힌 날과 본문에 풀어 쓴 날이 다르면 두 날짜의 출처를 밝혀 단정하지 않는다. 표를 세로로 읽어야 할 때에는 가로로 이웃한 내용과 섞지 않는다. 두 열에 서로 다른 원칙이 있으면 따로 쓴다.
내용을 바꾸지 말고 한 번 읽어서 뜻을 알 수 있게 한다. 어려운 명사는 누가 무엇을 하는지를 풀어 쓴다. 예를 들어 돈과 관련된 안내라면 어떤 돈을 누가 내거나 돌려받는지, 어떤 것에서 얼마를 빼는지 말한다. 증명서와 제도 같은 공식 이름은 처음에만 쉬운 뜻과 함께 둔다. 업무 용어를 다른 업무 용어로 바꾸거나 단어 풀이를 따로 나열하지 마라. 누구나 아는 일상어와 이상, 이하 같은 표현은 원래 뜻과 수치 경계를 살린다. 문서 제목, 기관명과 같은 긴 주어는 매 문장마다 붙이지 마라. 어느 사업이나 대상인지 달라지면 반드시 표시해라. 한 문장이 길면 같은 안내 안에서 짧게 끊어 쓴다. 안내문에는 적혀 있지 않다는 추정은 금지한다.
"""

def extend(schema,targets):
    """The action and replacement travel together. An independent edits
    array allowed a valid explanation to be lost via a second wrong index.
    Each alternative is disjoint, even under a streaming JSON decoder.
    """
    from service import STRING,array
    ref=lambda key:{'$ref':'#/$defs/'+key}
    def earlier(end):
        # Reference only real main targets. Numeric constraints are shared
        # over alternatives to avoid large per-target enumerations.
        return dict(array(dict(type='integer',minimum=1,maximum=max(1,end))),minItems=1)
    end=len(schema['properties']['decisions']['properties'])
    into=earlier(end)
    fields=dict(schema['properties'])
    action=fields.pop('corrections')['items']['properties']['line']
    fields.pop('edits')
    # A dict assignment to an existing key does not change its position.
    # Serialise the residual gap list *after* deciding on the second reading.
    # Otherwise the model is asked to fill missing facts before it knows
    # which of the independent candidates have already supplied them.
    fields.pop('missing',None)
    key_checks=fields.pop('key_checks',None)
    change={'anyOf':[{'type':'string','enum':['keep','detail','unsure']},
                     obj({'edit':STRING}),obj({'rewrite':ref('action')})]}
    route={'anyOf':[{'type':'string','enum':['detail','inaccurate','adopt']},
                    obj({'same':into}),obj({'join':into}),obj({'add':ref('action')})]}
    # Only the earlier main statements can absorb a later one. The
    # first has no outgoing edge; a loop is unrepresentable. An edit or
    # rewrite stays attached to the statement that will actually be read.
    fields['decisions']=obj({k:(ref('change') if int(k)==1 else
        dict(anyOf=[*change['anyOf'],obj(dict(covered=earlier(int(k)-1)))]))
        for k in fields['decisions']['properties']})
    defs={'action':action,'change':change}
    if targets:
        fields['reconciliation']=obj({str(x['n']):ref('route')for x in targets})
        defs['route']=route
    if key_checks:fields['key_checks']=key_checks
    fields['missing']=array(ref('action'))
    return dict(obj(fields),**{'$defs':defs})

def linked(v,length):
    """Lower the tagged response to the already tested public protocol.
    Detect dangling links, cycles, edits without text, and old versions.
    A covered line never becomes a fact without separate verification.
    """
    if not isinstance(v,dict) or not isinstance(v.get('decisions'),dict):return v
    if 'edits'in v or 'corrections'in v:return v
    old=v['decisions'];positions={};edits=[];corrections=[];table={};covered={}
    def valid(item):
        return isinstance(item,dict) and set(item)=={'t','role','ids'} and isinstance(item['t'],str) and item['t'].strip() and isinstance(item['ids'],list) and item['ids'] and all(type(i)==int and i>0 for i in item['ids'])
    for n in range(1,length+1):
        a=old.get(str(n));state='unsure'
        if a=='keep' or a=='unsure':state=a
        elif a=='detail':state='duplicate'
        elif isinstance(a,dict) and len(a)==1:
            if isinstance(a.get('edit'),str) and a['edit'].strip():
                edits.append(dict(n=n,t=a['edit']));state='polish'
            elif valid(a.get('rewrite')):
                corrections.append(dict(n=n,line=a['rewrite']));state='correct'
            elif 'covered' in a:covered[n]=a['covered']
        positions[str(n)]=state
    def direct(into):
        return isinstance(into,list) and into and all(type(j)==int and 1<=j<=length and positions[str(j)]in('keep','polish','correct') for j in into)
    suppressed={}
    for n,into in covered.items():
        if direct(into):positions[str(n)]='duplicate';suppressed[n]=into
        else:suppressed[n]=[]
    for k,b in (v.get('reconciliation')or{}).items():
        if not str(k).isdigit()or int(k)<=length:continue
        state='unsure';into=[]
        if b in ('detail','inaccurate','adopt'):state=b
        elif isinstance(b,dict) and len(b)==1:
            if valid(b.get('add')):
                state='add';corrections.append(dict(n=int(k),line=b['add']))
            else:
                key=next(iter(b))
                if key in ('same','join') and direct(b[key]):state=key;into=b[key]
        table[str(k)]=dict(disposition=state,into=into)
    return dict(v,decisions=positions,edits=edits,corrections=corrections,reconciliation=table,
                suppressed=suppressed)

def votes(v,checks,length):
    v=linked(v,length)
    if not checks or not isinstance(v,dict):return v
    table=v.get('reconciliation',{});positions=dict(v.get('decisions')or{})
    edits=Counter(x['n']for x in v.get('corrections',[]))
    for target in checks:
        n=target['n']
        choice=table.get(str(n))or{}
        verdict=choice.get('disposition')
        into=choice.get('into',[])
        if verdict=='adopt' and not edits[n] and n>length:
            # It has a separate human-readable address and a positive
            # source review. Keep the original text, subject to exactly
            # the same local facts and reading checks as a main target.
            status='keep'
        elif verdict=='add' and edits[n]==1:
            status='correct'
        elif verdict in ('same','join') and into and all(type(i)==int and 1<=i<=length for i in into):
            status='duplicate'
        elif verdict in ('detail','inaccurate'):
            status='duplicate'
        else:status='unsure'
        positions[str(n)]=status
    return dict(v,decisions=positions)

def recheck(result,checks,v,book,keys,tasks,main=()):
    """Trace each suppression. Reopen high-impact novel anchors whose
    designated receiver was rejected, or whose numbers never survived."""
    table=dict(v.get('reconciliation',{}))
    checks=list(checks)
    for n,into in v.get('suppressed',{}).items():
        if 1<=n<=len(main):
            checks.append(main[n-1])
            table[str(n)]=dict(disposition='same',into=into)
    if not checks:return tasks
    visible='\n'.join(x['text'] for x in result['lines'])
    read=marks(visible)
    bad={r['n']for r in result['rejected']if r['n']>0}
    reopens={};audit=[]
    for t in checks:
        choice=table.get(str(t['n'])) or {}
        verdict=choice.get('disposition')
        into=choice.get('into',[])
        entry=dict(n=t['n'],decision=verdict,receivers=into)
        audit.append(entry)
        if verdict not in ('same','join','detail','unsure'):continue
        ids=t['line']['ids']
        rejected=(verdict in ('same','join','unsure')and not into)or any(i in bad for i in into)
        if verdict=='join'and not any(v['decisions'].get(str(i))=='correct'for i in into):
            entry['join_unfulfilled']=True
            rejected=True
        need=marks(t['line']['t'])-read
        for i in ids:
            if i not in book.labels:continue
            s=book.labels[i]
            unseen=marks(s)-read
            fresh={m for m in unseen & need if m[0] in ('route','clock','day','count','action')}
            if not fresh and not rejected:continue
            why=important(s,unseen)
            if not why:continue
            # Details with isolated background numbers are not a decision.
            if verdict=='detail' and (why[0] or not re.search(r'접수|신청|구비|제출|자격|제외|반드시|마감|납부|이용|운행',s)):continue
            reopens[str(i)]=why[1]
            entry.setdefault('reopen',[]).append(i)
    result['editorial_routes']=audit
    return {**tasks,**dict(list(reopens.items())[:6])}

BROAD=re.compile(r'(?:모두|전부|전원|누구나|모든|그밖|나머지)')
LIMITED=re.compile(r'해당자|해당시|해당하는경우에?만?|필요한경우|선택사항|신청자에한함|해당이있는|해당자에한해')
def row_errors(related,t):
    """An explicitly conditional physical row cannot be a common item."""
    groups=[]
    for u in related:
        if u.get('kind')!='table_row' or not u.get('table_cells'):continue
        fields=[flat(z.split(':',1)[1])for z in u['text'].splitlines()if ':' in z]
        if len(fields)<2:continue
        for scope in fields:
            if not LIMITED.fullmatch(scope):continue
            for text in fields:
                if text==scope or len(text)<4:continue
                text=re.sub(r'\([^)]*\)|\d+부$','',text)
                if len(text)<4 or len(text)>45:continue
                groups.append(text)
    for phrase in re.split(r'(?<=[요다])\.\s*|[\n;]',t):
        p=flat(phrase)
        if not BROAD.search(p) or re.search(r'해당|필요한경우|사람만|선택|조건에따라|제외|빼고|면제|아니',p):continue
        for label in groups:
            if label in p or (len(label)>=10 and label[:8]in p):
                return ['limited_table_row']
    return []

def broken_receivers(result,v,initial):
    """No retroactive approvals. Only invalid references from *covered*
    may ask for a fresh grounded correction. A genuine uncertainty remains
    withheld. Suppressions where the target subsequently failed get the
    same correction path. The original reference must still rebind.
    """
    if not v.get('suppressed'):return
    failed={r['n']for r in result.get('rejected',[])}
    missing=[]
    for i,into in v['suppressed'].items():
        if type(i)!=int or not 1<=i<=initial or i not in failed:continue
        if not into or any(k in failed for k in into):
            for row in result['rejected']:
                if row['n']==i and row['reasons'] in (['editorial'],['review']):
                    row['reasons']=['review']
                    missing.append(i)
    if missing:result['recheck_transfer']=missing
