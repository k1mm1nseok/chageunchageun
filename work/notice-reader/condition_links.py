"""Protect the *relation* between a cohort, a time and a requirement.

No facts are derived from a database or a date calculation. These tests
compare the words in a pair of cited passages with the proposed wording.
"""
import re
def flat(s):return re.sub(r'\s+','',s)

_BINS=re.compile(r'(?<![0-9제상하전후매가-힣])(?:(반|분)기\s*(?:별(?:로)?|마다)|매\s*(반|분)기(?:마다)?)')
_MONTHLY=re.compile(r'(?<![\d.,])([36])\s*(?:개월|달)\s*(?:단위로|마다)')
def periods(t):
    # Canonical comparison keeps "for 6 months" and "every 6 months"
    # distinct. Include a marker separate from standalone month values.
    def divide(m):return ('6' if (m[1]or m[2])=='반' else '3')+'개월마다'
    s=_BINS.sub(divide,t)
    return _MONTHLY.sub(lambda m:m[1]+'개월마다',s)

_DATE=r"(?:(?:((?:19|20)\d{2}|[’‘']\d{2}))년)?(\d{1,2})월(\d{1,2})일"
def _normalize(s):
    from fact_checks import normalize
    return normalize(s)
def _period_list(text):
    return re.findall(r'(?<!\d)(\d+)개월마다',flat(periods(text)))
def date_key(m):
    a=tuple(m.groups()[:3])
    return (a[0]or'',int(a[1]),int(a[2]))
def time_pairs(raw):
    # Pair the closest dated endpoint with its cadence using the printed
    # order. No date or calendar period may be inferred from a bare number.
    context=flat(_normalize(raw))
    pairs=[]
    for m in re.finditer(_DATE+r'(?:(?!\d|[.!?]).){0,15}?(\d+)개월마다',context):
        pairs.append((date_key(m),m[4]))
    return pairs

def same_day(x,y):
    ax,bx=x[0],y[0]
    if not ax or not bx:return ax==bx and x[1:]==y[1:]
    if x[1:]!=y[1:]:return False
    return ax==bx or (ax[-2:]==bx[-2:] and (len(ax)==3 or len(bx)==3))

def matched_subject_date(a,b):
    """A special commencement only if the exact actor, rule, date and
    operative verb co-occur. Distinct earlier dates stay distinguishable."""
    if a.count('다만')!=1:return False
    tail=a.split('다만',1)[1].strip(', ，')
    if len(tail)>155 or re.search(r'또는|한하|한함|에만|아니|경우|않|제외|내지|없|라면|취소|될수|연장|이내|이후|불가|예외|전에|까지|유예|미만|초과|이상|이하',flat(tail)):return False
    s=flat(_normalize(tail))
    m=re.fullmatch(r'(?P<sub>[가-힣a-zA-Z]{4,36}?)(?:관련사항|관련규정|에관한사항|규정|관련내용|대상)?(?:은|는)(?:[가-힣]{1,18}(?:위해|위하여|두고|거쳐))?('+_DATE+r')부터(시행|실시|적용)(?:한다|한다는계획이다|된다|됩니다|합니다|함|됨)[.]?',s)
    if not m or '계획' in s:return False
    target=m['sub'].replace('에대한','').replace('에관한','')
    target=re.sub('^(?:해당|이중)','',target)
    if len(target)<4 or re.search('나머지|일부|등$|및|그외|모든|다른',target):return False
    when=m[2]
    for part in re.split(r'(?<=[다요][.])\s+|\n',b):
        other=flat(_normalize(part)).replace('에대한','').replace('에관한','')
        if target not in other:continue
        if re.search('않|아니|없|예정|계획|못|만약|경우|수있|추후|제외|금지',other):continue
        if len(re.findall(_DATE,other))!=1:continue
        if re.search(re.escape(when)+'부터(?:바로|즉시)?'+m[6],other):return True
    return False

# Require the members of an explicit exception list together. Only a
# separate printed list of two or more concrete groups is considered.
_LIST=re.compile(r'[(（]([가-힣A-Za-z \t,，·ㆍ‧/]{4,120}?)(?:은|는|을|를)?\s*(제외|면제)\s*[)）]')
def group_lists(source):
    for m in _LIST.finditer(source):
        words=[flat(v) for v in re.split(r'[,，·ㆍ‧/]|\s+및\s+|\s+또는\s+',m[1])]
        if not 2<=len(words)<=10 or len(set(words))!=len(words):continue
        if any(not 2<=len(w)<=18 or re.search('등$|이상|이하|미만|초과|해당|^기타|^단$|아닌|단순|또는|^다만|^예시',w)for w in words):continue
        # In A 또는 B 동의서 제출 시 제외, the last predicate applies
        # to both people. Test coverage of A and B, not a noun+verb string.
        last=re.fullmatch(r'([가-힣]{2,10}?)(?:의)?(?:동의서|승인서|승낙서|확인서|허가서|추천서)(?:를)?(?:제출|첨부)시',words[-1])
        if last and re.search('또는|및|[,·/]',m[1]):words[-1]=last[1]
        yield words
def names_in(w,s):
    if w in s:return True
    # Accepted grammatical renderings, never additional categories.
    if w.endswith('자') and len(w)>2 and re.search(re.escape(w[:-1])+r'(?:한|하는|인|받은|받는|할|을받는|를받는)사람',s):return True
    return False
_TIMES=re.compile(r'(?<!\d)(\d{1,4})(?:회|번)(?!지|호|길|차|대|권|출구|승강장|버스|정류|국도)')
def repeats(source,rendered):
    """Distinguish a count accumulated toward a qualification from
    a number of actions required each time. Numbers alone cannot do this."""
    if not ('회'in rendered or '번'in rendered):return []
    a,b=flat(source),flat(rendered)
    def info(s,m):
        prefix=re.split('[!?。.;]',s[max(0,m.start()-34):m.start()])[-1]
        suffix=s[m.end():m.end()+24]
        if re.search('^제|조제|조의',prefix[-2:])or prefix.endswith('제'):return 'unknown'
        if re.search(r'(?:모두|도합|합계|합쳐|총|통틀어|누적|전체|합산)(?:해서|해|한|횟수|로|가|이|은|는)?(?:최대|최소|적어도)?$',prefix):return 'total'
        if re.search(r'(?:마다|매번|매월|매주|매년|매일|달에|주에|하루에|날에각각|하루|매달|달별로|매회|회당|일당|월별로)(?:각|각각|적어도|최소|최대|무려|반드시)?$',prefix):return 'per'
        if (re.match('(?:이상|이하|초과|미만)?(?:을|를|에|까지)?(?:납입|납부|수강|근무|참여|방문|이수|신고|등록|지원|출석|수령|수상|수급|신청|당첨|활동|응시|참석|적립|실시|검사|평가)(?:한|받은|하였|했|을마친|이상한|된|받았|경력|이력)',suffix)or
            re.search('(?:누적|통산|전체기간|가입이후|이력|수령한|받은|납입한|이수한|참여한|이상다닌|이용한)(?:실적|횟수|기록|이력)?(?:은|는|가|이)?$',prefix)):
            if not re.search(r'매(?:일|년|월|주|달)|마다|하루에|월간|주간|회당',prefix[-10:]):return 'total'
        return 'unknown'
    pairs={}
    for m in _TIMES.finditer(a):
        pairs.setdefault(m[1],set()).add(info(a,m))
    for m in _TIMES.finditer(b):
        kinds=pairs.get(m[1])
        if not kinds:continue
        if (kinds=={'total'} and info(b,m)=='per')or (kinds=={'per'}and info(b,m)=='total'):
            return ['같은 횟수라도 전체 기간에 쌓은 실적과 매번 해야 하는 횟수는 달라요. 언제 무슨 일을 한 횟수인지 근거에서 다시 확인하세요.']
    return []

def compare(a,b):
    out=repeats(a,b);t=flat(b);s=flat(a)
    if '제외' in s or '면제' in s:
        for group in group_lists(a):
            present=[names_in(w,t)for w in group]
            if not any(present)or all(present):continue
            if re.search(r'제외|면제|내지않아|있어도|없어도|필요없|필요하지않|예외|그외|나머지|그밖|말고|빼고',t):
                out.append('원문에서 함께 제외하거나 면제한 사람 중 일부가 빠졌어요. 예외의 대상을 모두 확인하세요.')
    if _BINS.search(a) or _MONTHLY.search(a):
        actual,written=_period_list(a),_period_list(b)
        if any(k not in actual for k in written):
            out.append('같은 주기로 반복되어야 해요. 일반적인 기간과 매번 돌아오는 주기를 구분하세요.')
        if re.search('개월(?:동안|간|이내|후에|뒤에)',t)and not re.search('개월|달',s) and _BINS.search(a):
            out.append('반복해야 하는 주기를 한 번의 기한으로 바꿀 수 없어요.')
        if len(set(actual))>=2:
            first=time_pairs(a);second=time_pairs(b)
            if any(any(same_day(day,x)for x,_ in first)and not any(same_day(day,x)and z==n for x,z in first)for day,n in second) or (len(actual)==len(written)==2 and not second and actual!=written):
                out.append('시작일이나 종료일에 붙은 반복 주기가 달라요.')
            if written and len(set(written))<2 and len(first)>=2 and len(re.findall(_DATE,flat(_normalize(b))))>=2:
                out.append('전후에 달라지는 주기 중 한쪽이 누락됐어요.')
    # Beware combining printed cutoffs from the main line and an asterisk.
    if '세' in t and re.search(r'(?:연령|나이)',s):
        at=r'(공고일|공고한날|공고가난날|모집일|접수일|개시일|신청일|등록일|마감일|입사일|계약일|채용일|면접일|시험일|접수마감일|접수시작일|응시일)'
        first=re.findall(at+r'(?:을|를)?(?:기준|현재|당시|기준으로)(?:으로|일때)?만?\d+세',s)
        second=re.findall(r'(?:응시)?(?:연령|나이)(?:은|는|의)?(?:기준)?(?:은|는|일은)?(?:최종|최종시험\()?'+r'(면접|면접시험|시험|최종시험|접수마감|공고|응시|계약|입사)\)?일(?:을)?기준',s)
        if any(day!=n+'일'and n not in day for day in first for n in second):
            output=t.replace('공고가나온날','공고일').replace('공고한날','공고일')
            if not (any(re.search(v+r'(?:현재|기준|기준으로|을기준으로|을기준|에는|을따르면|에)?(?:나이|만|[0-9])',output)for v in first)
             and any(re.search(n+r'.{0,3}(?:일|날)',output)for n in second)
             and re.search(r'따로|확인|함께|모두|다르게|두기준|적혀|두가지|달라|나와|기준도|이라고도|문의',t)):
                out.append('원문에 나이를 따지는 날이 다르게 적혀 있어요. 양쪽을 모두 밝히고 담당 기관에 확인하도록 안내하세요.')
    return list(dict.fromkeys(out))

def period_conflict(a,b):
    # Written calendar units cannot license an unrelated new duration,
    # quantity, year, day or legal clause that happens to use that digit.
    if not (_BINS.search(a) or _BINS.search(b) or _MONTHLY.search(b)):return False
    if set(_period_list(b))-set(_period_list(a)):return True
    if _BINS.search(a):
        plain=_MONTHLY.sub('',b)
        for n in set(_period_list(a)):
            if re.search(r'(?<!\d)'+n+r'(?!\d)',plain)and not re.search(r'(?<!\d)'+n+r'(?!\d)',a):return True
    return False

# A narrower eligibility table and a list of exemptions elsewhere may
# both be true. Listing A and B in one place does not imply all others
# are subject to the ordinary rule. An alert is not a new entitlement.
_BROAD=re.compile(r'그밖|그외|그이외|이들외|나머지|이외의|모두|예외없이|사람만|자만|다른(?:사람|대상|지원|신청|추천|유형)|외에는|빼면|만면제|만제외|만필요없')
_GENERIC={'제출','지원','제외','필수','신청','안내','서류','등록','등록자','공급','요건','경우','신청자','이상','이하','대상','경우','확인','첨부','납부','기준','해당','해당하는','필요','미충족','가능','불가','대상자','그밖','충족','하지','하여','제출서류'}
def anchors(s):
    for t in re.findall(r'[가-힣A-Za-z]{3,20}',s):
        k=re.sub(r'(?:하지|하는|해야|하지못한|하는경우|에서|으로|까지|없는|받은|하여|하는|하고|을|이|를|은|는|의|와|과|에|가)$','',t)
        if k not in _GENERIC and len(k)>=3:yield k

def other_exemptions(units,refs,t):
    if not _BROAD.search(flat(t)):return []
    targets={units[k].get('section_owner')for k in refs if k in units and not units[k].get('parent_id')}
    if not targets:return []
    pages=[units[k]['page'] for k in refs if k in units and units[k].get('page')]
    if not pages:return []
    cited=flat(' '.join(units[k].get('text','') for k in refs if k in units))
    text=flat(t);keys=set(refs)
    out=[]
    for k,u in units.items():
        if k in keys or u.get('parent_id')or u.get('source_quality')or u.get('unresolved_columns'):continue
        raw=u.get('text','')
        if not re.search('제외|면제',raw) or not ('(' in raw or '（'in raw):continue
        if u.get('section_owner')not in targets or not u.get('page') or min(abs(u['page']-p)for p in pages)>2:continue
        for group in group_lists(raw):
            if all(names_in(w,text) for w in group):continue
            common=[w for w in group if names_in(w,cited)and names_in(w,text)]
            if not common:continue
            prefix=re.split(r'[(（]',raw)[0]
            related=[v for v in anchors(prefix) if v not in group and v in cited]
            if related:
                out.append(k)
    return list(dict.fromkeys(out))

def wider_checks(units,refs,t):
    if not refs:return []
    if other_exemptions(units,refs,t):
        return ['근거 밖에도 같은 항목의 면제나 제외 대상이 있어요. 그 밖의 사람 모두에게 의무를 부여하지 말고 표에 명시된 사람과 관련 예외를 함께 밝혀 주세요.']
    return []

_WHEN=re.compile(r'(개최|시행|시작|실시|종료|접수|신청|등록|발급|제출|도착|개시|마감|발표)일(?:기준|로부터)?(\d{1,3})(?:일|주|개월|년|시간|영업일)(?:이전|전|이후|후|이내)')
def attach_cross_read(book,units,keys):
    """Point the second pass at printed relationships outside its chosen
    excerpt. Same owner whenever known. No inferred facts are added."""
    if not hasattr(book,'raw'):return
    units_by_number={n:units[keys[row['i']-1]] for n,row in book.raw.items()}
    low=set(book.payload.get('lower_confidence',[]));links={}
    names={n:flat(label)for n,label in book.labels.items() if n not in low}
    for i,src in book.labels.items():
        if i in low:continue
        item=units_by_number[i]
        candidates=[n for n in names if n!=i and abs(n-i)<100 and
            item.get('section_owner')==units_by_number[n].get('section_owner') and
            isinstance(item.get('page'),int) and isinstance(units_by_number[n].get('page'),int) and
            abs(item['page']-units_by_number[n]['page'])<=2]
        found=[]
        for group in group_lists(src):
            words=set(anchors(re.split(r'[(（]',src)[0]))-set(group)
            if not words:continue
            same=[n for n in candidates if any(k in names[n]for k in words)]
            same.sort(key=lambda n:(-sum(k in names[n]for k in group),abs(n-i)))
            # In a table the controller may be in its first line, apart
            # from each of the actual groups on lines underneath it.
            members=[n for n in candidates if sum(k in names[n]for k in group)>=2 and
                any(abs(n-m)<4 for m in same)]
            if same:found.extend(same[:3]+members[:2])
        for m in _WHEN.finditer(flat(src)):
            event=m[1]+'일'
            for n in sorted(candidates,reverse=True):
                if n<i and i-n<=5 and units_by_number[n].get('source')==item.get('source') and re.search(r'[가-힣]{2,8}'+event,names[n]):
                    found.append(n);break
            if re.search('그이후|그뒤|이후제출|이전에|차기|차회|이번기한|이후접수|다음회차|지나면',names.get(i+1,'')) and i+1 in candidates:
                found.append(i+1)
        if found:links[i]=list(dict.fromkeys(found))[:7]
    if links:book.payload['compare_related_source_ids']=dict(list(links.items())[:25])

def extra_context(ids,book):
    mapping=getattr(book,'payload',{}).get('compare_related_source_ids',{})
    return [j for j in sorted(set().union(*(set([k,*v]) for k,v in mapping.items() if set([k,*v]) & set(ids)))) if j not in ids]

READING="""
날짜나 금액만큼 단위가 걸리는 범위도 중요하다. 주기적으로 하는 일에서 전체 실적이 몇 번 이상이어야 한다는 요건과 매번 몇 번씩 해야 하는 빈도를 구분한다. 예전에 이미 해야 했던 일과 앞으로 할 일을 구분한다. 이미 충족해야 하는 요건에는 과거형을 쓰고, 특정 기간 전체와 매회, 총액과 한 명당, 신청할 때와 선정 후를 섞지 않는다.
compare_related_source_ids는 원문을 대조할 번호 묶음이다. 같은 조건의 표와 본문, 다른 쪽의 예외까지 함께 확인한다. 표에서 대상 몇 가지를 나열했다고 나머지는 모두, 이들만 같은 말로 늘리지 않는다. 본문 예외와 표의 대상 목록이 다르면 각 근거에서 어떤 사람을 말하는지 따로 밝혀라. 자격은 단정하지 않는다. 표에 일부 이름만 있을 때는 그 범위 안에서만 설명한다.
관련 원문 번호에 앞선 날짜 이름이 있으면 앞뒤의 같은 행위가 언제인지 확인한다. 기준이 회의가 열리는 날인지 신청한 행사가 열리는 날인지 임의 결정하지 않는다. 단지 개최일이라고만 쓰고 주체를 확정할 수 없으면 해당 원문의 표현을 남기고 어느 날을 가리키는지 확인할 필요를 밝힌다. 쓴 문장 안의 모든 사실과 단서를 뒷받침하는 근거만 연결한다.
"""

# A separate qualification note can disagree with a printed age limit.
# Use neighbouring blocks, not a global match or guesses from the year.
_BDAY=r'(?:응시원서접수마감|접수마감|접수시작|모집공고|채용공고|공고|신청|등록|마감|입사|계약|채용|면접|시험|접수|응시)일'
_LOWER=re.compile(r'('+_BDAY+r')(?:을)?(기준|현재)(?:으로)?(만)?(\d{1,3})세(이상|이하|미만|초과)')
_AGE_NOTE=re.compile(r'(?:※|주\)|\*)?(?:응시|지원|신청)?(?:연령|나이)(?:은|는|의)?(?:기준)?(?:은|는|일은)?((?:최종시험\((?:면접시험|면접)\)일|최종시험일|면접시험일|'+_BDAY+r'))(?:을)?기준')
def two_bases(units,keys):
    candidates=[]
    for p,k in enumerate(keys):
        u=units[k]
        if any(u.get(s) for s in ('unresolved_columns','source_quality','parent_id','diagram_context','table_cells')):continue
        src=flat(u['text'])
        mm=list(_LOWER.finditer(src))
        if len(mm)!=1:continue
        m=mm[0]
        if not re.search(r'나이|연령',src) or re.search(r'(초과|미만|이상|이하|제외|이내|다만|또는|미만인|단,|~|이후|이전|이상인경우|예외|면제)',src[:m.start()]+src[m.end():]):continue
        if len(re.findall(r'\d+세',src))!=1:continue
        if not re.match(r'^(?:인?사람|인?자|인?분)?(?:연령|응시연령|나이)?$',src[m.end():]):continue
        for j in range(p+1,min(p+3,len(keys))):
            v=units[keys[j]]
            if v.get('parent_id'):continue
            if any(v.get(s) for s in ('unresolved_columns','source_quality','diagram_context','table_cells')):break
            if any(u.get(s)!=v.get(s)for s in ('page','section_owner','column','list_ref')):break
            q=next((line.strip()for line in v['text'].splitlines()if line.strip()),'')
            note=_AGE_NOTE.fullmatch(flat(q).rstrip('.'))
            if note and note[1]!=m[1] and m[1] not in note[1] and note[1] not in m[1]:
                candidates.append(dict(primary=p+1,other=j+1,event=m[1],rule=m[2],
                    age=(m[3]+' ' if m[3] else '')+m[4]+'세 '+m[5],basis=note[1],quote=q))
            break
    return candidates

def show_both(result,units,keys,guide):
    for case in two_bases(units,keys):
        a,b=case['primary'],case['other']
        refs={keys[a-1],keys[b-1]}
        day=case['event'];different=case['basis'];age=case['age']
        label=different.replace('최종시험','최종 시험').replace('면접시험','면접 시험')
        line=dict(role='주의할 점',
            t=f'나이를 따지는 날이 두 곳에 다르게 적혀 있어요. 한 곳은 {day} {case["rule"]} {age}, 다른 곳은 {label} 기준이에요. 담당 기관에 어느 날을 기준으로 보는지 확인하세요.',
            support=[dict(i=a,q=units[keys[a-1]]['text']),dict(i=b,q=case['quote'])])
        ok,errors=guide.inspect(line,keys,units)
        if not ok:continue
        ix=[]
        for i,old in enumerate(result['lines']):
            prior=flat(old['text']);joined={s['id']for s in old['spans']}
            if not joined&refs or not re.search(r'\d+세',prior):continue
            if refs<=joined and (day in prior or '공고가나온날'in prior) and (different in prior or '면접'in prior and '면접'in different) and re.search('다르|달라|확인|문의|따로|두가지',prior):
                break
            # A mixed sentence may contain other conditions. It is
            # still subject to the original checks and is never deleted.
            if flat(age)in prior:ix.append(i)
        else:
            result['lines'].insert(min(ix)if ix else min(1,len(result['lines'])),dict(ok,review='dual_age_basis'))
            result.setdefault('cutoff_notes',[]).append([a,b])
