"""Nested wire format: JSON structure owns edges, the server owns node IDs.

The model never invents references to missing node IDs or leaves an orphan.
This ensures syntactic structure only, never correctness of meaning.
"""
import copy
from service import obj,array,STRING,ReaderError
from meaning_contract import ROLES,MODES,EVIDENCE,DISPOSITION
from fact_checks import restore_source_year_notation
from plain_language_policy import POLICY,grounded_terms

LEAF=obj({'op':{'type':'string','enum':['atom']},'role':{'type':'string','enum':ROLES},
          'modality':{'type':'string','enum':MODES},'claim':STRING,'refs':{**array(STRING),'minItems':1}})
def branch(ops,minimum,maximum=None):
    children={**array({'$ref':'#/$defs/node'}),'minItems':minimum}
    if maximum is not None:children['maxItems']=maximum
    return obj({'op':{'type':'string','enum':ops},'children':children,'refs':{**array(STRING),'minItems':1}})
WIRE_SCHEMA=obj({'title':STRING,'difficult_terms':array(obj({'term':STRING,'refs':{**array(STRING),'minItems':1}})),
    'rules':array(obj({'id':STRING,'heading':STRING,
    'subject':{**array(copy.deepcopy(LEAF)),'maxItems':1},'tree':{'$ref':'#/$defs/node'},'uncertainty':STRING}))})
WIRE_SCHEMA['$defs']={'node':{'anyOf':[LEAF,branch(['all','any','sequence','information','unknown'],2),branch(['not'],1,1),branch(['if_then','unless'],2,2)]}}


def instructions(text):
    text=text.replace('쉬운 설명은 아직 쓰지 않는다.','각 atom의 claim을 쉬운 해요체 문장으로 쓴다.')
    lines=text.splitlines()
    lines=[line for line in lines if not line.startswith(('subject는','root는','atom에는','모든 관계에도','coverage는','coverage.kind'))]
    return '\n'.join(lines)+'\n'+POLICY+'''\n출력 구조: rule.tree 안에 자식 항목을 직접 중첩한다. node 번호나 연결 번호는 만들지 않는다.
difficult_terms에는 assigned_units에서 읽는 사람이 이해하기 어려울 수 있는 용어나 복합 표현을 원문 그대로 term에 적고 그 말이 실제로 있는 unit 번호를 refs에 적는다. 사전에 없는 표현도 찾는다. 익숙한 말은 넣지 않는다. 이 목록에는 정의나 추측한 뜻을 쓰지 않는다. 해당 표현이 없으면 빈 배열이다.
subject는 적용 대상 leaf 0~1개를 담는 배열이다. 대상이 이미 tree에 포함됐거나 별도로 명시되지 않으면 빈 배열이다.
atom은 role, modality, claim, refs를 가진다. claim은 사용자가 읽을 쉬운 설명의 초안이다. 인용문인 척하지 않고, 흩어진 줄을 읽어 대상과 행동, 날짜와 단위를 빠짐없이 쉬운 문장으로 적는다.
납부는 돈을 내는 행동으로, 관할은 그 지역을 담당한다는 뜻으로 풀어 설명한다. 가까운 아무 기관으로 뜻을 바꾸지 않는다. 사전식 정의를 매 항목마다 반복하지 않고, 조건과 예외는 길이 때문에 빼지 않는다. 원문에 없는 자격이나 정보를 보충하지 않는다.
wording_references는 말뜻과 표현 참고다. 날짜, 금액, 자격은 source_units만 따른다. 참고 예시의 사실을 복사하지 않는다.
관계 노드는 op, children, refs만 가진다. 모든 refs는 해당 뜻을 뒷받침하는 실제 원문 unit 번호다. 원문 인용은 서버가 직접 연결한다. 없는 번호나 근거 없는 뜻을 만들어 넣지 않는다.
children의 순서는 if_then이면 조건 다음 결과, unless이면 기본 규칙 다음 그 규칙의 예외다. 단순 안내나 표의 여러 열은 information으로 묶는다. 안내 목록을 모두 충족해야 하는 자격 조건(all)으로 바꾸지 않는다.
누락 점검표는 서버가 refs로 만든다. assigned_units의 모든 실질 정보를 설명해야 한다. 제목은 context에 있으므로 독립 규칙을 만들지 않는다. 연도가 축약되어 있으면 세기를 추측하지 않고 원문 표기를 유지한다.'''


def decode(raw,units=None,assigned=None,ready=None):
    if not isinstance(raw,dict) or not isinstance(raw.get('rules'),list):raise ReaderError('의미 구조의 응답 형식이 불완전합니다.',502)
    result=copy.deepcopy(raw);converted=[]
    result.pop("local_records",None)
    result['difficult_terms'],result['term_detection_rejections']=grounded_terms(raw.get('difficult_terms',[]),units or {})
    for rule in result['rules']:
        if 'nodes' in rule:converted.append(rule);continue # saved legacy responses and fixtures
        if set(rule)!={'id','heading','subject','tree','uncertainty'} or not isinstance(rule['subject'],list) or len(rule['subject'])>1:
            raise ReaderError('의미 구조의 항목을 읽을 수 없습니다.',502)
        nodes=[]
        def walk(node,depth=0):
            if not isinstance(node,dict) or depth>16 or len(nodes)>=160:raise ReaderError('조건 구조가 너무 복잡해 처리하지 못했습니다.',502)
            reused=None
            if node.get('op')=='reuse':
                from local_reading import prepared
                reused=node.get('unit')
                if (set(node)!={'op','unit'} or not isinstance(reused,str) or reused not in (ready or {})
                        or reused not in (assigned or []) or reused not in (units or {})):
                    raise ReaderError('원문 번호와 준비한 설명이 일치하지 않습니다.',502)
                item=prepared(units[reused])
                if not item or item['claim']!=ready[reused]:
                    raise ReaderError('준비한 설명의 원문을 다시 확인해야 합니다.',502)
                node=dict(op='atom',role=item['role'],modality=item.get('modality','statement'),claim=item['claim'],refs=[reused])
            op=node.get('op');leaf=op=='atom'
            required={'op','role','modality','claim','refs'} if leaf else {'op','children','refs'}
            if set(node)!=required:raise ReaderError('조건 구조의 필드가 불완전합니다.',502)
            if not isinstance(node['refs'],list) or not node['refs'] or any(not isinstance(k,str) or k not in (units or {}) for k in node['refs']):raise ReaderError('조건 관계의 원문 번호가 잘못되었습니다.',502)
            refs=list(dict.fromkeys(node['refs']))
            for k in list(refs):
                parent=units[k].get('parent_id')
                if parent in units and parent not in refs:refs.append(parent)
            evidence=[{'unit':k,'quote':units[k]['text']} for k in refs]
            key='n'+str(len(nodes));target={'id':key,'op':op,'role':node.get('role','information'),
                 'modality':node.get('modality','statement'),'children':[],'evidence':evidence};nodes.append(target)
            if reused:result.setdefault('local_records',[]).append([rule['id'],key,reused])
            if leaf:
                if not isinstance(node['claim'],str) or not node['claim'].strip():raise ReaderError('추출한 뜻이 비어 있습니다.',502)
                target['claim']=restore_source_year_notation(node['claim'],'\n'.join(e['quote'] for e in evidence))[0]
            if not leaf:
                if not isinstance(node['children'],list):raise ReaderError('조건 목록을 읽을 수 없습니다.',502)
                target['children']=[walk(c,depth+1) for c in node['children']]
            return key
        root=walk(rule['tree']);subject=walk(rule['subject'][0]) if rule['subject'] else ''
        converted.append({'id':rule['id'],'heading':rule['heading'],'subject':subject,'root':root,'nodes':nodes,'uncertainty':rule['uncertainty']})
    result['rules']=converted
    if 'coverage' not in result:
        result['coverage']=[]
        for key in assigned if assigned is not None else units or {}:
            linked=[r['id'] for r in converted if any(e['unit']==key for n in r['nodes'] for e in n['evidence'])]
            if linked:result['coverage'].append({'unit':key,'kind':'content','rules':linked,'duplicate_of':'','reason':'원문 번호에서 직접 연결'})
    return result
