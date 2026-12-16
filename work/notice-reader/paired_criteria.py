"""Keep the force of a pair fixed by an explicit rule in the same document.

Only named predicates containing a positive statement of both/either create
a link. A comma, dot or nearby rule cannot do so. A later ellipsis may use
the link if both terms recur, the writer and section agree, and no local
exception competes. We never infer a condition from an external document.
"""
import re
from collections import defaultdict
from functools import lru_cache
def compact(s):return ''.join(s.split())
_SEP=r'(?P<rel>및|또는|혹은|과|와|·|ㆍ|･|∙)'
_PAIR=re.compile(r'(?<![가-힣])(?P<x>[가-힣]{2,14}?)[ \t]*'+_SEP+r'[ \t]*(?P<y>[가-힣]{2,14}?)(?=\s|[을를은는이가에의]?(?:[ \t]+|[,.(（:：]|$))')
_BOTH=re.compile(r'두가지모두|두개모두|2가지모두|2개모두|둘다(?:해당|충족|필수|제출)|모두(?:충족|갖추|갖춰|제출|해당|필수)|동시에(?:해당|충족|갖추|갖춰|제출|필요)')
_ONE=re.compile('중(?:에서)?(?:어느)?(?:한가지|한개|하나|1개|한곳)|택[일1]|둘중하나')
_CONFLICT=re.compile('충족하지|아닌|해당하지|다만|하지만|하더라도|일부|준용|예외|제외|면제|이거나|하나만으로|필요없|해당없|미해당|을뺀|선택적으로|하지않')
_AVOID=set('다음 서류 제출 기한 이후 조건 내용 아래 모두 항목 대상 요건 목적 해당 경우 필요 이상 가능 공통 신청'.split())
_UNSAFE=('source_quality','diagram_context','ocr','unresolved_columns','parent_id','table_cells','ambiguous_panel','column')
def eligible(u):return u.get('kind')=='text'and not any(u.get(k) for k in _UNSAFE)
def declarations(t):
    s=compact(t)
    if not _BOTH.search(s) and not _ONE.search(s):return
    for sentence in re.split(r'[;\n]|[.?!](?=\s|$)',t):
        z=compact(sentence)
        if _CONFLICT.search(z)or len(z)>145 or z.count(',')>1:continue
        k,q=bool(_BOTH.search(z)),bool(_ONE.search(z))
        if k==q:continue
        pair=list(_PAIR.finditer(sentence))
        if len(pair)!=1:continue
        a,rel,b=pair[0].groups()
        more=re.match(r'[ \t]+([가-힣]{1,6}(?:기준|확인서|증명서|요건|증서|등록증|승인서|거주|납부|의무|신고서|수료증|신청서))(?=[을를은는이가의 ]|$)',sentence[pair[0].end():])
        if more:b+=more[1]
        if a==b or {a,b}&_AVOID or min(len(a),len(b))<2:continue
        if k and (rel in ('또는','혹은')or re.search('또는|혹은|하거나|이거나',z)):continue
        if q and rel not in ('또는','혹은'):continue
        if q and not re.match(r'^(?:(?:[을를이가]|중에서|,))?(?:중(?:에서)?(?:어느)?(?:한가지|한개|하나|1개|한곳)|택[일1]|둘중하나)',compact(sentence[pair[0].end():])):continue
        if k and re.search(r'(?:[가-힣]에서|다음중|,|및|또는|택1)',compact(sentence[:pair[0].start()])):continue
        if k and compact(sentence[pair[0].end():]).startswith(('와','과','및','또는','에한해','에대한')):continue
        if re.search(r'\d+가지|\d+개',z)and re.search('(?:^|[^0-9])(?:[013-9]|[1-9][0-9]+)(?:가지|개)',z):continue
        if k and _BOTH.search(z).start()<len(compact(sentence[:pair[0].start()]))-9:continue
        yield tuple(sorted((a,b))),('all'if k else 'any')
_ROLE=re.compile('임대인|임차인|신청인|신청자|대리인|위임자|수임자|법정대리인|장애인|학생|면접자|응시자|피보험자|가입자|채무자|채권자|고용주|근로자|계약자|사업주|양도인|양수인|신고자|피해자|신청기업')
def compatible(a,b):
    left=set(_ROLE.findall(compact(a)));right=set(_ROLE.findall(compact(b)))
    if left and right and not left&right:return False
    return True

def index(units):
    rules=defaultdict(lambda:defaultdict(list))
    for k,u in units.items():
        u.pop('explicit_pair',None)
        if not eligible(u):continue
        for pair,logic in declarations(u['text']):
            rules[(pair,u.get('section_owner'),u.get('article'))][logic].append(k)
    if not rules:return
    for k,u in units.items():
        if not eligible(u):continue
        s=compact(u['text'])
        for (terms,owner,art),controls in rules.items():
            if len(controls)!=1 or art!=u.get('article') or owner!=u.get('section_owner')or not all(x in s for x in terms):continue
            tag,ids=next(iter(controls.items()))
            a,b=terms
            x,y=map(re.escape,(a,b))
            joins='(?:및|와|과|·|ㆍ|･|∙)'if tag=='all'else '(?:또는|혹은)'
            if k not in ids:
                if min(len(a),len(b))<3:continue
                passages=[compact(t)for t in re.split(r'[✔✓☞⇨※;]|\.\s+',u['text']) if a in compact(t)and b in compact(t)]
                if len(passages)!=1 or _CONFLICT.search(passages[0]):continue
                local=passages[0]
                if not re.search(f'(?:{x}{joins}{y}|{y}{joins}{x})',s):continue
                if (tag=='all'and (re.search('또는|혹은|이거나',local)or _ONE.search(local)))or (tag=='any'and _BOTH.search(local)):continue
            def quality(j):
                e=compact(units[j]['text'])
                return (abs(int('증빙'in e)-int('증빙'in s)),0 if '충족'in e else 1,len(e))
            proof=k if k in ids else min(ids,key=quality)
            if k!=proof and not compatible(u['text'],units[proof]['text']):continue
            u.setdefault('explicit_pair',[]).append(dict(a=a,b=b,mode=tag,proof=proof))

# Korean predicates can change the linker while paraphrasing a noun.
# They are recognition patterns only. Neither side ever supplies a fact.
_FORMS={
    '소재불명':r'(?:(?:어디(?:에)?\s*있는지|소재를|어디에\s*사는지)\s*(?:알\s*수\s*없|모르|확인할\s*수\s*없)|행방(?:을\s*알\s*수\s*없|이\s*불명))',
    '연락두절':r'연락(?:이|을)?\s*(?:끊[기긴겨]|닿지\s*않|되지\s*않|받지\s*않|할\s*수\s*없|안\s*[되돼]|끊어[져지])',
    '납부':r'돈을\s*(?:내|냈|낸)|납부하',
    '구직':r'일자리(?:를)?\s*찾',
    '재학':r'학교에\s*다니',
    '거주':r'(?:에|에서)\s*살',
    '미납':r'(?:돈|요금|세금)을\s*내지\s*않',
    '보유':r'가지고\s*있',
}
@lru_cache(512)
def stem(w):
    raw=r'\s*'.join(re.escape(z)for z in w)
    return '(?:'+raw+('(?:하|되|이|인)?')+('|'+_FORMS[w]if w in _FORMS else '')+')'
@lru_cache(512)
def matcher(a,b,mode):
    join=r'이?거나|이나|나|또는|혹은'if mode=='all'else r'과|와|및'
    return re.compile('('+stem(a)+r')(\s*)('+join+r')([ \t]*(?:[가-힣]{1,8}의[ \t]+)?'+stem(b)+')')
def resolve(text,ids,units):
    # Detect one changed connective with a uniquely stated pair. A new
    # connector can leave negation or a third branch ambiguous. Defer in
    # that case instead of guessing.
    from ko_particles import particle
    applies={};warnings=[];change={}
    for k in ids:
        for item in units[k].get('explicit_pair',[]):
            a,b,mode,p=item['a'],item['b'],item['mode'],item['proof']
            if p not in units or not eligible(units[p]) or not eligible(units[k]):continue
            if any(units[k].get(f)!=units[p].get(f) for f in ('section_owner','article')):continue
            if min(compact(units[k]['text']).find(x) for x in (a,b))<0 or not compatible(units[k]['text'],units[p]['text']):continue
            if ((a,b),mode)not in set(declarations(units[p]['text'])):continue
            applies[(a,b,mode)]=p
    if not applies:return text,[],[]
    for (x,y,mode),p in applies.items():
        for a,b in [(x,y),(y,x)]:
            for match in matcher(a,b,mode).finditer(text):
                left,gap,link,right=match.groups()
                start=max(text.rfind(z,0,match.start())for z in '\n.!?')+1
                around=re.split(r'[.!?]\s|\n',text[start:],1)[0]
                if re.search('중에서|아니라|하지 않아도|않아도|하거나 말거나|경우도|한 가지만|하나만|둘 다 아니|뿐만 아니라|이외에|제외하고|무관하게|관계없이|않습니다|하진 않',around):continue
                if link=='나'and not right.startswith(' '):continue
                if re.search('반드시.+하지않|적지않아도|제출하지않|한쪽|서로다른|둘중한|필요가없|둘중어느|둘다아니',compact(around)):continue
                # An assertion in the opposite polarity would require
                # transforming both the connector and the scope of negation.
                if re.search('하지 않아도|하지 않으면|없더라도|미제출|게 아니|면 안 |라는 뜻|하지 못|상관없',around):continue
                if re.search(r'또는|혹은|고\s*있는\s*사람|거나|하면서',around.replace(match[0],'',1)):continue
                if mode=='all':
                    if link in ('이거나','거나'):
                        new='이고' if link=='이거나'else '고'
                    elif compact(left)==a:new=particle(left,'과')
                    else:continue
                else:
                    if compact(left)!=a or re.search('둘 다|전부|모두|함께|동시에|둘 중|각각',around):continue
                    new=' 또는'
                if not gap.strip()and link in ('또는','혹은','및'):gap=''
                if left.endswith('거나')or not left[-1].isalnum():continue
                sep=' 'if not right.startswith(' ')else ''
                pos=(match.start(2),match.end(3))
                change[pos]=(gap+new+sep,p)
                warnings.append('같은 문서에 두 조건의 관계가 명시돼 있어요. '+x+', '+y+' '+('두 가지 모두 필요한지'if mode=='all'else '하나를 선택하는지')+' 확인하세요.')
    if len(change)!=1:return text,[],warnings[:2]
    ((a,b),(edit,p)),=change.items()
    return text[:a]+edit+text[b:],[p],warnings[:1]

def notes(units,linkmap,assigned):
    out=[]
    for k in units:
        if k not in assigned:continue
        for q in units[k].get('explicit_pair',[]):
            refs=linkmap.get(k);key=linkmap.get(q['proof'])
            if not refs or not key:continue
            out.append(dict(항목=refs,기준원문=key,표현=[q['a'],q['b']],관계='모두 충족'if q['mode']=='all'else '하나 선택'))
    return out
