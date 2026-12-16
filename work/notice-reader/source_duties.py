"""Re-open material source values lost between a draft and its review.

A number without the associated activity, beneficiary or time basis is
not an answer. Re-read bare eligibility rows, monthly operating periods
and per-task document counts at *their own* cited address. No copied
number is added directly to the guide. Every proposed line must survive
the ordinary attribution, scope, facts, duplicates and display checks.
"""
import re
from collections import defaultdict
from notice_relations import flat

_YEAR=r'(?:19|20)\d{2}'
_MON=r'(?:0?[1-9]|1[012])'
_MONTH_RANGE=re.compile(
    rf'(?<![\d.:])(?P<y>{_YEAR})\s*(?:년|[.])\s*(?P<a>{_MON})\s*(?:월|[.])\s*(?:~|∼|～|ㅡ|–|—|-|부터)\s*'
    rf'(?:(?P<e>{_YEAR})\s*(?:년|[.])\s*)?(?P<b>{_MON})\s*(?:월|[.])(?!\s*\d{{1,2}}\s*(?:일|\.|~|∼|～|[-–]))')
_INTERVAL=re.compile('(?:(?:운영|이용|활동|진행|수업|교육|접수|사용|신청|공사|사업|지원|채용|파견|고용|계약|근무|수강|모집|임대|지급|제공|대여|접종|입주|휴관|휴장|폐쇄|통제|적용)(?:예정)?(?:기간|기한|시기|시점|일시|일정)|휴관|휴장)')
_CAP=re.compile(r'(?:소득|재산|나이|연령|거주|세대|재학|근로|근무|성적|연소득|가점|가구|보증금|자산|경력|자격|신용|학력|보유|지원|임대료|연봉|연수|이수|등록|전입|재직|가입|점수|가액|금액)(?:조건|기준|요건|제한|상한|한도|평점|자격|산정)|중위소득|월평균소득|재산가액|금융재산|신용점수|저축총액')
_COMP=re.compile(r'(?:이상|이하|이내|미만|초과|최소|최대|넘지|이전|이후|한도)')
_QUOTA=re.compile(r'\d+(?:[.,]\d+)*\s*(?:%|퍼센트|세|원|만|억|점|주|개월|달|년|일|시간|인|명|회|학기|㎡|m²|학점)')
_SKIP=re.compile('통계|사례|실적|표본|참고로|예를들|산출예|문의처|기입예|지원예시|산정예|작성례|작성예|마련계획|예산편성|평가결과|최근[0-9]년간|사업추진|년대비')
_MATERIALS=re.compile(r'신분증(?:명서)?|진단서|처방전|여권|신청서|확인서|증명서|동의서|사진|이력서|등본|초본|도장|통장|서약서|영수증|추천서|진료비|성적표|자격증|원서|원본|사본|위임장')
_AMOUNT=re.compile(r'(?<![\d.])\d{1,2}(?:\s*개)?\s*(?:부(?!터)|장|매|개월|통)(?![서가을의자처였])')
def windows(t):
    result=set()
    for m in _MONTH_RANGE.finditer(t):
        a,b=int(m['a']),int(m['b']);yr=int(m['y']);last=int(m['e']or yr)
        if (yr,a)>(last,b) or last>yr+10:continue
        # A period expressed at day precision has a different role.
        if re.match(r'\s*\d{1,2}\b',t[m.end():]):continue
        result.add((yr,a,last,b))
    return result
def quantitative(label):
    s=flat(label)
    return (len(s)<=495 and _CAP.search(s) and _COMP.search(s) and _QUOTA.search(s) and not _SKIP.search(s))
def brief_month(t):
    return bool(len(t)<430 and _INTERVAL.search(flat(t)) and not _SKIP.search(flat(t)) and windows(t))
def packet(unit):
    r=unit.get('responsibility')or{}
    name=flat(r.get('task',''));s=flat(r.get('submit',''))
    if not 2<=len(name)<=49 or not s or _SKIP.search(s):return
    if not _MATERIALS.search(s):return
    return (name,s)
def material_missing(u,t):
    pair=packet(u)
    if not pair:return False
    task,source=pair
    pure=flat(t)
    basic=re.split(r'※|대리인|대리신청',source)[0]
    hints=set(_MATERIALS.findall(basic))
    quantities=set(_AMOUNT.findall(basic))
    if not (hints and (len(hints)>1 or quantities)):return False
    # Ask, do not automatically add. Never treat a check performed by an
    # official, or an example, as the applicant's obligation.
    if not pure:return True
    def included(hint):
        if hint=='신분증명서':return '신분증'in pure
        return hint in pure
    if any(not included(x)for x in hints):return True
    if any(s not in pure for s in quantities):return True
    return False

def prompts(book,keys,units,lines,limit=10):
    import required_actions
    usage=defaultdict(list)
    for line in lines:
        if isinstance(line,dict)and line.get('t'):
            for i in line['ids']:usage[i].append(line['t'])
    low=set(book.payload.get('lower_confidence',[]));asks=[]
    for i,s in book.labels.items():
        if i in low or len(s)>690 or i not in book.raw:continue
        j=book.raw[i]['i'];u=units[keys[j-1]]
        if u.get('source_quality')or u.get('unresolved_columns') or u.get('parent_id'):continue
        msg='\n'.join(usage[i])
        if quantitative(s):
            missing=required_actions.marks(s)-required_actions.marks(msg)
            if any(z[0]=='count' for z in missing) or not _COMP.search(flat(msg)):
                asks.append((0,i,'조건의 적용 대상과 소득이나 자격의 수치 경계, 함께 지켜야 하는 예외를 확인'))
                continue
        if brief_month(s) and windows(s)-windows(msg):
            asks.append((1,i,'기간의 시작과 끝이 달 단위로 적혀 있다. 언제 무엇을 할 수 있는지 확인'))
            continue
        if len(book.index[j])==1 and material_missing(u,msg):
            asks.append((0,i,'이 업무의 신청인이 실제로 내야 할 준비물, 크기, 부수 및 유효기간을 구분. 같은 준비물이면 업무를 모두 밝히고 한 번에 설명. 직원 확인란과 구별'))
    return {str(i):question for rank,i,question in sorted(asks)[:limit]}

def rescue(result,book,keys,units,tasks):
    visible=[]
    by_key={k:i for i,k in enumerate(keys,1)}
    for line in result['lines']:
        addresses=[]
        for sp in line['spans']:
            for j in book.index.get(by_key.get(sp['id']),[]):
                if flat(book.labels[j])in flat(sp['quote']):addresses.append(j)
        visible.append(dict(t=line['text'],ids=addresses))
    need=prompts(book,keys,units,visible)
    if need:
        result['unmet_duties']=need
        return dict(tasks,**need)
    return tasks
