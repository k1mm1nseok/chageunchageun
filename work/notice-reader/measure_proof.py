"""Local unit and range proofs, without borrowing values from a page.

A person is only a counter in an explicit range or distribution; bare 인
can mean a suffix, an ID, a stamp, a party, or an article number. Restore
omitted units only in a phrase with both endpoints. A date cannot be
turned into a duration by an unrelated suffix.
"""
import re

_YEAR=r'(?:19|20)\d{2}'
_BIRTH=re.compile(r'(?<![제\d.,/])('+_YEAR+r')[ \t]*[~∼～–][ \t]*('+_YEAR+r')[ \t]*년[ \t]*생(?!산|활)')
_GROUP=re.compile(r'(?<![가-힣])(?:참가|참여|신청|등록|이용|입장|모집|접수|교육|응시|선발|활동|동반|탑승|동행)?[ ]*(?:인원|인수|가족|구성원|참여자|참가자|수강생|동반자|동행자|어린이|보호자|청소년|성인|학생|회원|단체|한 팀|한 조|팀원|팀별|조별|가정|가구|인원수|정원|참석자|승객|인솔자|이용자|거주자|수용인원|대상자)')
_LO=r'(?:적어도|최소한?|최소)'
_HI=r'(?:많아도|최대(?:한)?)'
_SPAN=re.compile(r'('+_LO+r')[ \t]*([1-9]\d{0,4})[ \t]*(인|명)((?:에서|부터|은|까지)?[ \t]*[~∼～–,\-]?[ \t]*'+_HI+r'[ \t]*)([1-9]\d{0,4})[ \t]*(인|명)(?![당분증쇄용권치출상조실석당가])')
def count_interval(s):
    hits=[]
    for m in _SPAN.finditer(s):
        if int(m[2])>int(m[5]):continue
        pre=s[:m.start()].split('\n')[-1].split('.')[-1][-37:]
        rest=s[m.end():m.end()+8]
        if not _GROUP.search(pre) or re.search(r'인당|명당|실당|사업장|세액|억원|시간|호실|명의(?:자|변경)|법인|할인|제\d+조',pre):continue
        if re.match(r'(?:[ \t]*(?:분|용|조|실|실당|당|승|미만|이하가? 아닌|이상이어야))',rest):continue
        hits.append(m)
    return hits
def canonical(s):
    if '년' in s and '생' in s:
        s=_BIRTH.sub(lambda m:m[1]+'년생~'+m[2]+'년생' if int(m[1])<=int(m[2]) else m[0],s)
    if '인' in s and ('최소'in s or '적어도'in s):
        for m in reversed(count_interval(s)):
            s=s[:m.start(3)]+'명'+s[m.end(3):m.start(6)]+'명'+s[m.end(6):]
    return s

def closed_issues(source,t):
    if wrong_age_scope(source,t):return ['원문에 괄호로 적힌 출생연도를 출생 조건 하나로 단정하지 마세요. 나이 범위와 기준을 그대로 확인해 주세요.']
    # A successful bag-of-numbers match does not license a reversal.
    if '년'in source and '생'in source:
        for x in _BIRTH.finditer(source):
            a,b=x.groups()
            if a==b or int(a)>int(b)or any(z.count(v)!=1 for z in (source,t) for v in (a,b)):continue
            if not re.search(r'년\s*생|태어|출생',t) or re.search(b+r'\s*년(?:생)?\s*(?:부터|[~∼～–])\s*'+a,t) or re.search(a+r'\s*년(?:생)?\s*(?:이전|까지|미만|초과)|'+b+r'\s*년(?:생)?\s*(?:이후|부터|미만|초과)',t):
                return ['태어난 해의 시작과 끝이 원문과 맞는지 확인해 주세요.']
    if '최소' in source and '최대' in source and ('최소' in t or '최대' in t):
        src=count_interval(source);out=count_interval(t)
        if len(src)==len(out)==1 and (src[0][2],src[0][5])!=(out[0][2],out[0][5]):
            return ['가장 적은 인원과 가장 많은 인원을 구분해 주세요.']
        if len(src)==1 and src[0][2]!=src[0][5] and not re.search('한편|또는|별도로|다른',t):
            a,b=src[0][2],src[0][5]
            if (all(len(re.findall(r'(?<!\d)'+x+r'\s*(?:명|인)',t))==1 for x in (a,b))
                and re.search(r'최대\s*'+a+r'\s*[명인]|최소\s*'+b+r'\s*[명인]',t)):
                return ['최소 인원과 최대 인원이 바뀌었어요.']
    return []

_BASIS=r'(?:기준[ \t]*중위[ \t]*소득|중위[ \t]*소득|최저[ \t]*(?:시급|임금|임금액)|도시[ \t]*근로자[ \t]*월평균[ \t]*소득|개별[ \t]*공시[ \t]*지가|공시[ \t]*가격|소비자[ \t]*물가[ \t]*지수|기준[ \t]*시가|근로[ \t]*소득|사업[ \t]*소득|가격[ \t]*수준|예산[ \t]*기준|보험료[ \t]*기준)'
def basis(src,t):
    # Copy the source's short notation only at the same, unambiguous
    # annual index. Do not reinterpret a term (such as years employed).
    if '년'not in t or '년'not in src:return t
    for m in re.finditer(r'(?<![\d.,/제-])(\d{2})[ \t]*년[ \t]*('+_BASIS+r')(?=[ \t,.():：]|$|을|를|에|으|이|가|기준)',src):
        yy,word=m[1],m[2]
        whole=r'(?<![\d./-])(?:19|20)'+yy+r'\s*년'
        if (re.search(whole,src) or len(re.findall(whole,t))!=1 or
           re.search(r'이상|이내|년간|경력|연수|납부기간|가입기간|이후|이전|기간|초과|미만|근속',src)
           or len(re.findall(_BASIS,src))!=1):continue
        if not re.search(r'기준|책정|계산|산출|적용|단가|조사|이용|대비',src):continue
        label=re.escape(word).replace('\\ ',r'[ \t]*')
        t=re.sub(whole+r'(?=[ \t]*'+label+r')',yy+'년',t)
    return t

def direct(src,t):
    if not t or not src:return t
    t=age_note(src,basis(src,t))
    if '고유'in src and '고유'in t and '번호'in src and '번호'in t:
        # One distinct number assigned to each individual rather than
        # one selected recipient. Match the subject and assignment verb.
        for a in re.findall(r'(?<![가-힣])([가-힣]{2,10})\s*1\s*[인명]\s*당\s*(?:부여|발급|배정|지정)(?:되|하|한|해|된|하는|되는|한)?[가-힣 ]{0,4}고유\s*번호',src):
            if re.search(r'번호가\s*아니|발급하지|제외|공동|대표자|중\s*1|원씩|당첨|다수|가구당|최대|최소',src+t):continue
            t=re.sub(r'(?<![가-힣])'+a+r'\s*(?:한|1)\s*명에게\s+(?=(?:부여|발급|배정|지정)[가-힣 ]{0,5}고유\s*번호)',a+' 1명당 ',t)
    return t

def max_duration(src,t):
    # A definite inclusive duration. "않을 수도" or a calendar date is
    # not proof of a ceiling. Keep other relations and units unchanged.
    if '이내' not in src or '넘지' not in t:return t
    for n,u in re.findall(r'(?<![.제\d])(\d{1,3})\s*(년|개월|시간|주일|주|달)\s*이내',src):
        pair=r'(?<![.제\d])'+n+r'\s*'+u
        if len(re.findall(pair,src))!=1 or len(re.findall(pair,t))!=1:continue
        lead=r'((?:(?:전체|총|모든|사용|지원|입주|계약|이용|근무|대출|대여|체류|지급|연장|보장|참여|납부|복무|신청|활동|개최|실습|접수)\s*)?(?:기간|시간)(?:은|는|이|가)\s*(?:모두\s*|총\s*)?)'
        if re.search(r'(?:기간|시간)|연장|계약|이용|근무|지급|지원|체류|대여',src):
            t=re.sub(lead+pair+r'(?:을|를)\s*넘지\s*(?:않아요|않습니다|않아야\s*(?:해요|합니다)|않아야만\s*해요)(?=[.?!]|$)',lambda m:m[1]+n+u+' 이내예요',t)
    return t

# In an age threshold a birth year inside parentheses is not a demand
# that every child or senior was born in that single calendar year.
# Keep the printed notation; do not calculate a year or move the cut-off.
_BOUND_AGE=re.compile(r'(?<![\d~∼～.])(?P<whole>만\s*)?(?P<age>[1-9]\d{0,2})\s*세\s*'
      r'(?:[（(]\s*(?P<year>'+_YEAR+r')\s*년\s*생\s*[)）]\s*(?P<op>이상|이하|미만|초과)'
      r'|(?P<op2>이상|이하|미만|초과)\s*[（(]\s*(?P<year2>'+_YEAR+r')\s*년\s*생\s*[)）])')
def age_pairs(src):
    if '세'not in src or '년'not in src:return
    matches=list(_BOUND_AGE.finditer(src))
    counts={}
    for m in matches:
        age=m['age'];year=m['year']or m['year2'];op=m['op']or m['op2']
        counts.setdefault((age,year,op),[]).append(m)
    for (age,year,op),pairs in counts.items():
        # Printed in both the title and in an eligibility row. Ignore
        # repeats only if *every* occurrence is part of that same pair.
        if len(re.findall(r'(?<!\d)'+year+r'\s*년\s*생(?![활산일])',src))!=len(pairs):continue
        if len(re.findall(r'(?<!\d)'+age+r'\s*세',src))!=len(pairs):continue
        yield pairs[0],age,year,op

def _birth_restatement(src,t,n,y,op):
    # A commentary sentence may accidentally copy an age inequality
    # onto a calendar year. Restore the printed shorthand at the *same*
    # age, without inferring a birthday or translating into a year range.
    if len(re.findall(y+r'\s*년\s*생',t))!=1:return t
    age=r'(?<!\d)'+n+r'\s*세\s*'+op
    year=y+r'\s*년\s*생'
    mistaken=year+r'\s*(?:이상|이하|미만|초과)'
    if not re.search(mistaken,t):return t
    who=r'(?:원문|자료|안내문?|문서|표|공고문?|원래\s*글|신청서)(?:은|는|에|에는|에서는|에서)'
    how=r'(?:으로|로)\s*(?:(?:표[시기]|안내|설명)(?:해요|합니다|했어요|돼\S*요)|(?:적혀|쓰여|나와|써|되어|표[시기]되[어여])\s*(?:있어요|있습니다))'
    when=r'(?:(?P<base>'+_YEAR+r')년\s*기준(?:으로)?\s*)?'
    repeated=when+who+r'\s*(?:'+age+r'(?:을|를)\s*)?'+mistaken+how+r'[.]'
    sub=re.search(r'(?<=[.!?])\s+'+repeated+r'(?=\s|$)',t)
    if sub and not re.search('아니|없|않|못|별도|제외',sub[0]):
        before=t[:sub.start()];after=t[sub.end():]
        prior=re.split(r'(?<=[.?!])\s+',before)[-1]
        if len(re.findall(age,before+after))!=1 or len(re.findall(r'\d+\s*세',prior))!=1 or not re.search(age,prior):return t
        addition=''
        if sub['base']:
            if not re.search(sub['base']+r'\s*년\s*기준',src):return t
            addition=' '+sub['base']+'년 기준이에요.'
        return re.sub(age,n+'세('+y+'년생) '+op,before)+addition+after
    # Appositions immediately following the exact threshold.
    pair=age+r'\s*[（(]\s*'+mistaken+r'\s*[)）]'
    if len(re.findall(r'(?<!\d)'+n+r'\s*세',t))==1:
        return re.sub(pair,n+'세('+y+'년생) '+op,t)
    return t
def age_note(src,t):
    if not t or '세'not in t or '생'not in t:return t
    for match,n,y,op in age_pairs(src):
        t=_birth_restatement(src,t,n,y,op)
        word=r'(?<!\d)'+n+r'\s*세\s*'+op+r'(?P<link>인|의|이면서|이고)?[ \t]+'+y+r'\s*년\s*생'
        if t.count(y)!=1 or len(re.findall(r'(?<!\d)'+n+r'\s*세',t))!=1:continue
        def restore(m):
            rest=t[m.end():]
            if not re.match(r'[ \t]+[가-힣]',rest)or re.match(r'\s*(?:이전|이후|부터|아닌|보다|까지|이상|이하|중|가운데|또는|혹은|만[ \t]|다음|제외|사이에|생일|위|아래|포함|미만|초과)',rest):return m[0]
            if m['link'] in ('이면서','이고'):return m[0]
            return f'{n}세({y}년생) {op}'+(m['link']or '')
        t=re.sub(word,restore,t)
    return t
def wrong_age_scope(src,t):
    if '생'not in t or '세'not in src:return False
    for match,n,y,op in age_pairs(src):
        if not re.search(y+r'\s*년\s*생(?![활산일])',t):continue
        if re.search(y+r'\s*년\s*생\s*(?:이상|이하|초과|미만)',t):return True
        if re.search(y+r'\s*년\s*생(?:만|에만|인\s*(?:사람|분|자녀|아이))',t):return True
        if re.search(n+r'\s*세\s*'+op+r'\s*(?:인|의|이면서|이고)?[ \t]*'+y+r'\s*년\s*생(?![활산일]|[ \t]*(?:이전|이후|부터|까지|보다|포함|이상|이하))',t):return True
        # Do not transfer an exclusion to the other end of the range.
        flip={'이상':'이후','이하':'이전','미만':'이전','초과':'이후'}[op]
        if re.search(y+r'\s*년\s*생\s*'+flip,t):return True
    return False
