"""Multi-role editorial hints. Scores never change sources or authorize a claim."""
import gzip, hashlib, importlib.util, json, logging, re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from fact_checks import normalize

ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'outputs/roles-v2/multi.json.gz'
CODE=ROOT/'work/gov24-role/role.py'
EXPECTED='8186fc0f6b910433626f1b7b18df560578fde5c812adffff1934e7ad5119a91d'

@lru_cache(maxsize=1)
def load():
    try:
        raw=MODEL.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=EXPECTED:raise ValueError('model digest')
        spec=importlib.util.spec_from_file_location('gov24_scoring',CODE)
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return json.loads(gzip.decompress(raw)),module.scores
    except (OSError,ValueError,ImportError,EOFError) as exc:
        logging.warning('항목 모델을 읽지 못해 원문 단서만 사용합니다 (%s)',type(exc).__name__)
        return None

def version():
    return EXPECTED if load() else 'rules'

def suggested(text):
    obj=load()
    if not obj:return []
    model,score=obj
    return [k for k,z,t in zip(model['names'],score(model,text),model['thresholds']) if z>=t]

# Keep distinct procedural events. A notice date alone says nothing about eligibility.
PHASES={
 '기준일':r'기준일|(?:공고|신청|접수|모집|마감)일(?:현재|기준)|\d일(?:현재|을?기준)',
 '공고':r'공고기간|공고일(?!현재|기준)|공고는',
 '이의신청':r'이의(?:신청|제기|접수)',
 '신청기한':r'(?<!이의)(?:신청|접수|모집)(?:기간|시기|기한|시작|일시|마감|하는날|받는날|은|는)|(?:까지|부터)(?:신청|접수)|(?<!이의)(?:신청|접수)(?=[:：]|\d{1,4}[년월])',
 '사용기한':r'(?:사용|이용)(?:기간|기한|마감|종료|할수있는날|은|는)|(?:까지|부터)(?:쓸수|사용|이용)',
 '결과발표':r'발표(?:일|예정|시기|날짜|는|해|하|됩니다|합니다|돼|한|$|(?=[:：\d]))|결과(?:통보|안내|를알려|를발표)|선정결과(?:는|[:：])',
 '심사일':r'심사(?:기간|일시|일정|일|는|예정)',
 '납부기한':r'납부(?:기간|기한|마감|는)|납기일|까지납부',
 '발급기한':r'발급(?:기간|기한|마감|은)|까지발급',
 '지급일':r'지급(?:시기|기간|예정|일|은)|에지급',
 '지원기간':r'지원기간|제공기간|사업기간',
 '제출기한':r'제출(?:기한|기간|마감)|까지제출',
 '처리기간':r'처리기간|처리기한',
}
PHASES={k:re.compile(v) for k,v in PHASES.items()}
DATE=re.compile(r'(?<!\d)(\d{1,2})월(\d{1,2})일')
PRIORITY=re.compile(r'우선(?:순위|권|선정|선발|공급|배정|지원(?!대상기업)|대상|으로(?:뽑|선정|선발))|(?:제?\d+|차)순위|선착순|가산점|고득점순|(?:소득|점수)(?:이|가)?(?:낮|높)은순|먼저(?:뽑|선정|선발)')
EXCEPTION=re.compile(r'제외|예외|다만|단[,，]|(?:서류|제출|수수료|요금)면제|제출생략|중복(?:지원|수혜|신청)?불가|대신제출|(?:신청|지원|참여)불가(?!피)')
PAST=re.compile(r'접수한결과|마감한결과|접수된.{0,15}건|신청을?받았|희망하였|종전에는|과거에는')

def compact(t):return re.sub(r'\s+','',t)
def events(text):
    """Dates stay local to a single unambiguous event. Never infer a year."""
    seen=set();links=defaultdict(set)
    if not re.search(r'\d|기간|기한|시기|마감|기준일|공고일|발표',compact(text)):
        return [],{}
    raw=normalize(text,text)
    for part in re.split(r'[\n,，;。|]|[.](?!\d)|(?:이고요|이고|이며|하고|예요|입니다|까지고|까지이며)\s+',raw):
        c=compact(part)
        if not c or PAST.search(c):continue
        local={k for k,p in PHASES.items() if p.search(c)}
        if '이의신청' in local and not re.search(r'(?<!이의)신청(?:기간|기한|은)',c):
            local.discard('신청기한')
        if not re.search(r'\d|기간|기한|시기|마감|일시|기준일|공고일|신청일|예정|발표일',c):continue
        seen.update(local)
        for m in DATE.finditer(c):
            if 1<=int(m[1])<=12 and 1<=int(m[2])<=31:
                date=f'{int(m[1])}월 {int(m[2])}일'
                links[date].update(local if len(local)==1 else {'불명확'})
    return [k for k in PHASES if k in seen],{d:next(iter(s)) for d,s in links.items() if len(s)==1 and '불명확' not in s}

def inspect(text):
    s=compact(text)
    phases,bindings=events(text)
    learned=set(suggested(text))
    roles=[]
    if PAST.search(s):return dict(roles=[],candidates=sorted(learned),dates={},context='과거 또는 의견')
    if PRIORITY.search(s) or ('우선순위' in learned and re.search(r'우대|가점|차례대로|접수순|높은사람부터',s)):
        roles.append('우선순위')
    if EXCEPTION.search(s) or ('예외' in learned and re.search(r'(?<![가-힣])면제(?!출)|(?:을|를|이|가)\s*면제(?!출)|생략|제한|불가(?!피)|대체\s*가능',text)):
        roles.append('예외')
    if re.search('(?:가구|세대|학생|주민|근로자|사업자|수급자|가입자|계층|자녀|대상자)(?:는|은|의경우|만)?(?:지원|신청|참여|제외)|(?:소득|재산).{0,10}%(?:이하|미만|이상|초과)|신청자격|신청대상|지원대상(?!기업)|참여대상|지원기준[(]대상|대상자[:：]|대상자산정|을대상으로|를대상으로|신청할수있|신청가능',s) or (
       '지원대상' in learned and re.search('가구|계층|거주|주민|세대|소득|세이상|세이하|수급|장애인|신청자|학생|사업자|가입자|해당하는|종사자|근로자',s)):
        roles.append('지원대상')
    if re.search(r'선정기준|선발기준|선정방법|추첨|배점|점수순|심사기준|대상자선정[:：]',s) or (
        '선정기준' in learned and re.search('선정|점수|심사|선발',s)):
        roles.append('선정기준')
    if re.search('(?:지원|제공|지급|교부)(?:품목|금액|내용|한도|항목)|전액지원|만원지원|요금면제|지원범위|지원한도',s) or (
        '지원내용' in learned and re.search(r'지원|급여|감면|교부|지급|보조|할인|금액|수당|바우처|장학금|무상',s)):
        roles.append('지원내용')
    if re.search('신청방법|접수방법|(?:신청|접수)(?:절차|경로|기간과방법)|방문신청|방문접수|온라인신청|우편접수|전자신청|신청대리|내방하여|신청절차|신청을?하지않아도',s) or (
        '신청방법' in learned and re.search(r'신청(?:하기|하려면|하시면|합니다|하면|하세요|하시기)|접수(?:처|창구|합니다|하세요)|방문(?:하여|해서|후).{0,15}(?:신청|접수|제출)|(?:온라인|우편|팩스|인터넷|방문|홈페이지).{0,12}(?:접수|신청(?!사)|제출)|로그인|본인인증',s)):
        roles.append('신청방법')
    if re.search('구비서류|제출서류|필요서류|신분증|신청서[와를,]|증빙서류',s) or (
        '구비서류'in learned and re.search(r'서류|확인서|등본|신청서|증명서|사본|동의서|계약서',s)):
        roles.append('구비서류')
    if not phases and '신청기한' in learned and re.search('신청|접수',s) and re.search('상시|연중|수시|마감시|소진시',s):
        phases.append('신청기한')
    return dict(roles=roles+phases,candidates=sorted(learned),dates=bindings)

# Inherit only the structural role of an explicit heading for immediately
# following sub-items. The parent is recorded locally, never copied as evidence.
HEAD=re.compile(r'^(?:[○◆❍□●■※▶*]|[0-9]{1,2}[.)])?(?P<name>(?:지원|신청|참여)대상|신청자격|(?:신청|접수)방법|구비서류|제출서류|지원내용|(?:참여|지원|교부|신청)제한)(?:[:：]|$)')
SUB=re.compile(r'^[-–•ㆍ·①-⑳㉠-㉭]')
def plan(units,keys):
    result={};context=None
    for k in keys:
        u=units.get(k,{})
        if not u or u.get('source_quality') or u.get('parent_id'):
            context=None
            continue
        s=compact(u['text'])
        title=HEAD.match(s)
        if title and u.get('kind') in ('section_heading','text') and u.get('source'):
            name=title['name']
            role=('신청방법' if name.endswith('방법') else '구비서류' if name.endswith('서류') else
                  '지원내용' if name.endswith('내용') else '지원대상')
            context=(k,role,name.endswith('제한'))
        elif (not SUB.match(s) or u.get('kind')!='text' or len(s)>250
              or (context and any(units[context[0]].get(f)!=u.get(f) for f in ('source','page')))):
            context=None
        if u.get('kind')=='section_heading':continue
        a=inspect(u['text'])
        # A row with aligned columns needs both row and column context.
        # No inference from a blank or a mark without a legend.
        table=u.get('table_cells') or {}
        if (u.get('kind')=='table_row' and len(table.get('columns',[]))>=2
                and len(table['columns'])==len(table.get('cells',[]))):
            a['table']=True
        if context and not title and not a.get('context'):
            parent,role,restricted=context
            if role not in a['roles']:a['roles'].append(role)
            if restricted and '예외' not in a['roles']:a['roles'].append('예외')
            a['heading']=parent
        result[k]=a
    return result

# Only editorial instructions are retrieved. Do not transmit a model's guessed
# class, a reconstructed date or a government service's eligibility terms.
GUIDES={
 '순서':'자격과 우선순위를 구분한다. 어떤 일에 순서나 가점이 적용되는지 밝힌다.',
 '예외':'누가 어떤 조건에서만 빠지는지, 나머지 조건은 무엇인지 밝혀 쓴다.',
 '일정':'날짜마다 무엇을 하는 날인지 붙인다. 서로 다른 기간의 시작과 끝을 섞지 않는다.',
 '대상':'대상별로 받을 수 있는 내용과 한도를 나눠 적는다.',
 '표':'각 행의 대상과 열 제목을 붙여 설명한다. 빈칸이나 기호의 뜻은 범례 없이 추측하지 않는다.',
 '서류':'어떤 방법으로 신청할 때 누가 어떤 서류를 내야 하는지 구분한다.',
}
def aids(analysis,keys,numbers):
    refs=defaultdict(list)
    for k in keys:
        if k not in analysis:continue
        a=analysis[k];r=set(a['roles']);phases=r.intersection(PHASES)
        if '우선순위' in r or {'선정기준','지원대상'}<=r:refs['순서'].append(numbers[k])
        if '예외'in r and len(r)>1:refs['예외'].append(numbers[k])
        if len(phases)>1 or (phases-{'신청기한'} and a['dates']) or ('신청기한'in phases and '예외'in r):refs['일정'].append(numbers[k])
        if a.get('table') and r.intersection({'지원내용','구비서류','지원대상','신청기한','선정기준'}):
            refs['표'].append(numbers[k])
        elif {'지원대상','지원내용'}<=r:refs['대상'].append(numbers[k])
        if {'구비서류','신청방법'}<=r:refs['서류'].append(numbers[k])
    return [(list(dict.fromkeys(v)),GUIDES[k]) for k,v in refs.items()]

# Check an owner only if the original has an explicit noun tied to the
# preferential action, and the same noun reappears in a separate clause.
# A bare "priority" heading or a paraphrased subject cannot establish a swap.
PARTS=re.compile(r'[.!?。;，,\n]|(?:있고|있으며|하지만|반면|하며|이고|이며)\s+')
OWNER=re.compile(r'(?<![가-힣])([가-힣]{2,}(?:\s+[가-힣]{1,}){0,2}?)(?:에게는|에게|[은는을를이가])\s*(?:먼저\s*(?:뽑|선정|선발)|우선\s*(?:선정|선발|배정|공급))')
ORDER_WORD=re.compile(r'우선|먼저|순위|선착순|가점|가산점|점수를더|순서|순으로|유리')
def changed_owner(source,answer):
    chunks=[compact(p) for p in PARTS.split(answer) if p.strip()]
    preferred=[p for p in chunks if ORDER_WORD.search(p)]
    if not preferred:return False
    for clause in PARTS.split(source):
        for m in OWNER.finditer(clause):
            noun=compact(m[1])
            if len(noun)<2 or noun in ('사람','신청자','경우','대상자'):continue
            if any(noun in p for p in chunks) and not any(noun in p for p in preferred):
                # A stand-alone subject before a repeated predicate can be
                # ambiguous. Require a competing explicit owner.
                if OWNER.search(answer):return True
    return False

def conflicts(source,answer):
    """Hard checks only on explicit, comparable source evidence. No ML decisions."""
    s,t=map(compact,(source,answer))
    errors=[]
    if re.search('우선선정|우선선발|우선순위|먼저뽑|선착순|\\d+순위|가산점',s):
        if not ORDER_WORD.search(t):
            errors.append('먼저 뽑는 순서나 가점이 설명에서 빠졌어요.')
        elif changed_owner(source,answer):
            errors.append('먼저 뽑는 대상이 원문과 달라졌는지 확인하세요.')
        elif re.search('우선(?:선정|선발)',s) and not re.search('우선(?:선정|선발)(?:대상)?만|만신청',s) and re.search('우선(?:선정|선발)(?:대상)?만신청',t):
            errors.append('먼저 뽑는 대상을 신청할 수 있는 유일한 대상으로 바꿨어요.')
    if '월' in t or re.search(r'\d[.\-/]\d',t):
        _,before=events(source)
        if before:
            _,after=events(answer)
            for d in sorted(before.keys() & after.keys()):
                if before[d]!=after[d] and {before[d],after[d]}!={'신청기한','제출기한'}:
                    errors.append(f'{d}이 가리키는 일정이 원문과 달라요. {before[d]} 항목을 확인하세요.')
    return errors
