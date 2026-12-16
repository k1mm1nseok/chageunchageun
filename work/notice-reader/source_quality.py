"""Source-local planning and verification. No external examples can create facts."""
from collections import defaultdict
import re

from expression_bank import compact, unquoted
from grounded_phrases import GLOSSES,contextual_term
from plain_review import PHRASES, for_search
from term_matching import matches_term, lexical_text,local_match

# Only one label for each directly supported relation. Scores from the role
# classifier can prioritize an edit, not decide eligibility or block an answer.
RELATIONS={
    '조건 묶음':('모두|전부|동시에|어느하나|중하나|택일|이면서|이어야|또는|혹은','함께 필요한 조건과 하나만 맞으면 되는 조건을 나누고 선택지마다 공통 조건이 붙는지 확인한다.'),
    '예외 범위':('다만|단[,，]|제외|한하여|한정|면제|생략|에한함|불필요|불가(?!피)','어느 사람의 어떤 일만 달라지는지 짚고 남는 의무도 보존한다.'),
    '시점':('기준일|일현재|일기준|부터|까지|이내|이전|이후|소인|도착분','날짜마다 무슨 일의 시작, 끝, 기준인지 원문대로 붙인다.'),
    '부담 주체':('부담|지원비율|초과분|한도|납부액|면제|유예','누가 내는 돈인지, 얼마에 대한 비율인지, 면제인지 나중에 내는지 확인한다.'),
    '문서 목록':('제출서류|구비서류|제출자료|증명서|확인서|신분증|위임장','정식 서류명과 원본 또는 사본, 부수, 누구에게 필요한지 확인한다.'),
    '이용 시간':('운영시간|영업시간|휴무일|이용시간|운행시간','장소나 업무가 명확히 적혀 있으면 시간과 함께 쓴다. 적용 대상이 불분명하면 시간과 쉬는 날은 그대로 적고 어느 곳의 시간인지 원문에서 분명하지 않다고 설명한다.'),
    '순서':('이후|완료후|선택후|접수후|선정후|→|승인|발급후','신청과 승인, 접수와 완료를 구별하고 중간 단계와 마지막 행동을 빠뜨리지 않는다.'),
}
PATTERNS={k:re.compile(v[0]) for k,v in RELATIONS.items()}
def plan(units,keys,roles):
    result={}
    for k in keys:
        u=units[k]
        if u.get('parent_id') or u.get('source_quality') or u.get('kind')=='section_heading':continue
        raw=u['text'];s=compact(raw)
        tags=[tag for tag,pat in PATTERNS.items() if pat.search(s)]
        supported=set(roles.get(k,{}).get('roles',[]))
        # Multiple actions, conditions, exceptions or different dates in the
        # same source deserve an explicit cross-check. Never send classifier scores.
        high=len(tags)>1 or ('예외' in supported and len(supported)>1)
        if high or '이용 시간' in tags or u.get('table_cells') or len(roles.get(k,{}).get('dates',{}))>=2:
            result[k]=dict(links=tags,table=bool(u.get('table_cells')),roles=sorted(supported))
    return result

def instructions(plan,keys,numbers):
    groups=defaultdict(list)
    for k in keys:
        unit=plan.get(k)
        if not unit:continue
        for tag in unit['links']:groups[tag].append(numbers[k])
        if unit['table']:groups['표'].append(numbers[k])
    return [(ids,RELATIONS[t][1] if t!='표' else '각 행에서 항목명, 대상, 조건, 금액과 날짜가 같은 조합인지 확인한다. 표의 빈칸이나 기호에 임의의 뜻을 붙이지 않는다.') for t,ids in groups.items()]

def scoped_hints(refs,units,keys):
    # All eligibility decisions involve terms matched in this source unit.
    # Placeholder examples cannot locate real quantities in another paragraph.
    keys=list(keys); permitted=set(keys)
    protected={(k,compact(r['term'])) for r in refs if r.get('term') and r.get('role')=='keep_original_name'
               for k in r.get('eligible_units',keys)}
    seen=set();groups=defaultdict(list)
    def put(k,name,short):
        ident=(k,compact(name))
        if ident in seen or ident in protected:return
        seen.add(ident);groups[(name,short)].append(k)
    for k in keys:
        u=units[k]
        if u.get('source_quality'):continue
        text=unquoted(lexical_text(u['text']))
        searchable=for_search(text)
        for name,cue,short in PHRASES + GLOSSES:
            if contextual_term(searchable,name,cue):
                put(k,name,short)
    for r in refs:
        label=r.get('term') or r.get('original_example') or ''
        easy=r.get('explanation') or ''
        if (r.get('role')=='keep_original_name' or not 1<len(label)<=32 or not 1<len(easy)<=110
            or re.search(r'[〈〉\d@]|https?://',label+easy)):continue
        for k in r.get('eligible_units',[]):
            if k not in permitted or units[k].get('source_quality'):continue
            text=unquoted(lexical_text(units[k]['text']))
            if not text:continue
            # scoped() already checked exact aliases for lexical terms.
            if not r.get('term') and compact(label) not in compact(text):continue
            if r.get('term') and not local_match(r,text):continue
            put(k,label,easy)
    return [(ids,name,short) for (name,short),ids in groups.items()]

def hints_for(hints,keys,numbers,*,drafts=None):
    scope=set(keys); items=[]
    for locations,name,gloss in hints:
        ids=[k for k in locations if k in scope]
        if not ids:continue
        residual=[] if not drafts else [k for k in ids if matches_term(drafts.get(k,''),[name]) and gloss not in drafts.get(k,'')]
        from action_phrases import priority as rank
        priority=(0 if residual else 1,rank(name),-len(name))
        items.append((priority,([numbers[k] for k in ids],name,gloss)))
    return [row for _,row in sorted(items,key=lambda x:x[0])[:30]]

def style_advice(text,source,hints,ids):
    plain=unquoted(text)
    if not plain:return []
    remaining=[]
    for places,term,easy in hints:
        if not set(places).intersection(ids) or not matches_term(plain,[term]):continue
        if not matches_term(unquoted(lexical_text(source)),[term]):continue
        if term in ('이상','이하','초과','미만','신청','신청기간','지원대상','또는','제출서류','접수','공고','주소','필수'):continue
        if compact(easy) in compact(text) or re.search(re.escape(term)+r'\s*(?:[(（]|즉|이?란\s)',text):continue
        from reader_language import explained
        if explained(term,text):continue
        if term not in remaining:remaining.append(term)
    return ['낯선 말이 남았는지 확인한다. 뜻이 맞으면 쉬운 행동이나 상태로 풀고 정식 이름이 필요하면 함께 쓴다. '+', '.join(remaining[:4])] if remaining else []

# Keep exact conditions in their own clause. A second unrelated occurrence
# of "또는", "제외" or a money amount cannot certify the first.
NOUN=r'[가-힣]{2,15}'
EITHER=re.compile(rf'(?<![가-힣])({NOUN})\s+(?:또는|혹은)\s+({NOUN})')
FEE_DIR=re.compile(r'(?<![가-힣])([가-힣]{2,14}(?:금|비|료)|요금|세금|회비|학비|차비)(?:은|는|이|가|을|를)?\s*(?:별도\s*)?(면제|부과|유예|납부\s*유예|납입\s*유예|따로\s*내야|내지\s*않아도|안\s*내도|내야|납부해야|나중에\s*내|내는\s*시기.{0,8}미[뤄루])')
def fee_roles(text):
    found=defaultdict(set)
    for m in FEE_DIR.finditer(text):
        if re.match(r'\s*(?:여부|검토|가\s*아니|가\s*아닙|해\s*달라|해\s*주지|가능|신청|대상|제외|불가|요청|할\s*수|되지\s*않|하지\s*않|일지|할지)',text[m.end():]):continue
        mode=compact(m[2])
        found[m[1]].add('면제' if mode.startswith(('면제','내지않아도','안내도')) else '유예' if re.search('유예|나중에|시기',mode) else '납부')
    return found

def contradictions(source,answer):
    if not source or not answer:return []
    errors=[]
    before,after=fee_roles(source),fee_roles(answer)
    for owner,directions in before.items():
        if len(directions)==1 and after.get(owner) and directions.isdisjoint(after[owner]):
            errors.append(f'{owner}을 내야 하는지, 면제인지, 나중에 내는지 원문과 달라요.')
    for m in EITHER.finditer(source):
        a,b=m.groups()
        b=re.sub('(?:에서|으로|까지|에게|을|를|은|는|이|가|에|와|과|로|만)$','',b)
        if len(b)<2 or a==b or not re.search('증|서|본|자|인|부모|학생|신청|우편|방문|접수|온라인|팩스|가구|세대|계층|기관',a+b):continue
        mixed=rf'(?<![가-힣])(?:{a}(?:과|와| 및 |하고|,\s*)\s*{b}|{b}(?:과|와| 및 |하고|,\s*)\s*{a})(?:을|를|이|가|은|는)?\s*(?:모두|둘\s*다|각각|전부|함께|동시에)'
        changed=re.search(mixed,answer)
        if changed and not re.search(mixed,source) and not re.search(r'없|않|아니|아닙|안\s*돼|못|필요가?\s*없',answer[changed.end():].split('.')[0]):
            errors.append(f'{a} 또는 {b} 중 고를 수 있는 조건을 모두 필요하다고 바꿨어요.')
    return errors
