"""Independent decisions for every requested body row. A mismatched reply
cannot approve a row even if the provider rejects or skips schema checks.
"""
from collections import defaultdict
from service import obj,array,STRING
GUIDE="""
판정은 votes의 각 번호에 하나씩 적는다. 원문번호와 검수할 설명 번호 i를 혼동하지 않는다.
ok는 주체와 행동, 조건과 예외, 적용 범위, 숫자와 근거가 모두 맞고 읽기 쉬울 때다.
wording은 원문과 대조해 기존 설명의 사실과 근거는 이미 완전히 정확하지만 표현만 고칠 때다. 고친 문장을 fix에 적는다. 사실 오류나 불확실성이 하나라도 있으면 wording을 쓰지 않는다.
fix는 의미 오류나 누락을 원문으로 되돌릴 때다. fix 배열에 i와 완전한 대체 문장 t를 적는다. 문제가 없는 부분을 삭제하지 않는다. 잘못된 단위와 항목 주인을 반드시 바로잡는다.
unclear는 확인이 어려울 때만 쓴다. ok나 unclear일 때 fix에 같은 번호를 넣지 않는다.
"""
def schema(ids,errors,rewrite):
    allowed={}
    for i in ids:
        options=['fix','unclear']
        if not errors.get(i):
            if i not in rewrite:options.insert(0,'ok')
            options.append('wording')
        allowed[str(i)]=dict(type='string',enum=options)
    return obj(dict(votes=obj(allowed),fix=array(obj(dict(i=dict(type='integer',enum=list(ids)),t=STRING)))))
def decode(result,ids,rules):
    if not isinstance(result,dict) or 'votes'not in result:return None
    if set(result)!={'votes','fix'} or not isinstance(result['votes'],dict) or not isinstance(result['fix'],list):return None
    items=defaultdict(list)
    for x in result['fix']:
        if not isinstance(x,dict) or type(x.get('i'))!=int or x['i'] not in ids:return None
        items[x['i']].append(x)
    rows=dict(ok=[],faithful=[],fix=[],unclear=[])
    for i in ids:
        v=result['votes'].get(str(i))
        if v not in rules['properties']['votes']['properties'][str(i)]['enum']:continue
        fixes=items[i]
        if v in ('ok','unclear'):
            if not fixes:rows[v].append(i)
        elif len(fixes)==1 and set(fixes[0])=={'i','t'} and isinstance(fixes[0].get('t'),str) and fixes[0]['t'].strip():
            rows['fix'].append(fixes[0])
            if v=='wording':rows['faithful'].append(i)
    return rows

def attached(legacy):
    """Generate an edit WITH its verdict, never in a parallel array.
    Errors still disallow ok. A style-only edit still requires prior
    independent affirmation and acceptance of the unchanged evidence.
    """
    votes=legacy['properties']['votes']['properties']
    defs={};fields={}
    for n,d in votes.items():
        choices=d['enum']
        mode='correct' if 'wording' not in choices else 'ordinary' if 'ok' in choices else 'language'
        if mode not in defs:
            union=[dict(type='string',enum=[t for t in choices if t in ('ok','unclear')])]
            union += [obj({v:STRING})for v in ('fix','wording')if v in choices]
            defs[mode]={'anyOf':union}
        fields[n]={'$ref':'#/$defs/'+mode}
    result=obj(dict(votes=obj(fields)))
    if defs:result['$defs']=defs
    return result

def unpack(result):
    if not isinstance(result,dict) or set(result)!={'votes'} or not isinstance(result['votes'],dict):return result
    choices={};fix=[]
    for n,v in result['votes'].items():
        if not isinstance(n,str)or not n.isdigit()or str(int(n))!=n:return
        if type(v)==str and v in ('ok','unclear'):choices[n]=v
        if isinstance(v,dict) and len(v)==1:
            k=next(iter(v))
            if k in ('fix','wording')and isinstance(v[k],str)and v[k].strip():
                choices[n]=k;fix.append(dict(i=int(n),t=v[k]))
    return dict(votes=choices,fix=fix)

LINKED="""
votes에는 검수할 설명 번호마다 그 자리에 판정과 완성 문장을 함께 적어라. 누락, 수치 오류, 의미 오류는 {fix:전체 새 문장}으로 고쳐라. 고친 내용에 원래 사실을 빠뜨리지 않는다. {wording:쉬워진 전체 문장}은 근거와 날짜, 숫자, 주체, 행동과 예외가 완전히 정확하고 표현만 고칠 때 쓴다. 사실 오류가 있거나 불분명하면 wording을 쓰면 안 된다. 원문과 근거가 완전하고 더 고칠 말도 없을 때만 ok. 근거를 끝내 읽을 수 없으면 unclear다. 앞의 지침 중 fix의 t, 수정 목록에 담으라는 말은 모두 이 형식으로 적는다. 서로 영향을 주는 단서는 범위가 이어지는지 읽고 해당 단서에 누가 어떤 조건에서 무엇을 해야 하는지를 말한다. 단독으로 제목이나 목록의 이름만 있을 때 거기에 없는 행동은 만들지 않는다.
"""
