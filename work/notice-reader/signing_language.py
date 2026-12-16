"""Separate what a blank form shows from what its instructions ask for.
Use only the cited Korean text. Do not infer that one mark suffices, that
both are obligatory or that the form changes a prose instruction.
"""
import re

_ALT=re.compile(r'서명(?:또는|이나|혹은)(?:날인|도장|인)(?![가-힣])')
_COMPLEX=re.compile('대신|제외|불가|무효|기타|가능|아니|하더라도|생략|오직|하여야|해당|택일|안됨|위조|위임받|금지|반드시|제한|조건|본인만|인이아닌|전자서명')
_NAME=re.compile(r'(?:성명|이름)[:：_]*[（(]?서명[）)]?(?P<company>회사|업체|법인|단체|사업자|기관|상호)(?:명|이름)?[:：_]*[（(]?직인[）)]?')
_TARGET=re.compile(r'(?P<prefix>(?:(?:성명|이름)(?:을|를)?\s*(?:적|쓰|써)(?:고|어|서)?\s*)?)(?P<word>서명)(?P<end>하세요|해요|합니다|해야\s*해요|해야\s*합니다|해\s*주세요|한\s*뒤|하고|하면)(?=[. !?]|$)')

def _compact(t):return re.sub(r'\s+','',t)
def _korean(t):
    # Never derive an instruction from the translated portion of a field.
    return re.sub(r'[^가-힣0-9]','',t)
def revise(source,text):
    if '서명'not in text or '서'not in source:return text
    s=_compact(source);b=_compact(text)
    if '서명'not in s or '서명하지' in b or '서명할수없' in b:return text
    # Explicit alternatives, often "서명 또는 인" in an application.
    if (_ALT.search(s) and s.count('서명')==s.count('또는')==1 and b.count('서명')==1 and
        not _COMPLEX.search(s+b) and not re.search('날인|도장|직인|거나|직접|자필|인감|공동|모두|신청인만',b)
        and not re.search('날인과|인감|서명란|날인후|날인하고|직인|동시에',s)):
        delta={'하세요':'찍으세요','해요':'찍어요','합니다':'찍습니다','해야해요':'찍어야 해요','해야합니다':'찍어야 합니다','해주세요':'찍어 주세요','한뒤':'찍은 뒤','하고':'찍고','하면':'찍으면'}
        if m:=_TARGET.search(text):
            if m.start()and re.search('[가-힣]',text[m.start()-1]):return text
            return text[:m.start()]+m['prefix']+'서명하거나 도장을 '+delta[_compact(m['end'])]+text[m.end():]
    if _ALT.search(s) and s.count('서명')==1 and '서명또는도장을적' in b and not _COMPLEX.search(b.split(".")[-2]if b.endswith(".") else b) and not re.search('전자서명|금지|직접|자필',s):
        def subject(m):
            role=m['role'];j='이'if (ord(role[-1])-ord('가'))%28 else '가'
            return m['date']+('을'if m['date'].endswith('일')else '를')+' 적고 '+role+(m['note']or'')+j+' 서명하거나 도장을 찍'+m['end']
        return re.sub(r'(?P<date>(?:날짜|연월일|일자))(?:와|과)\s*(?P<role>[가-힣]{2,9})(?P<note>\([가-힣]{1,9}\))?의\s*서명\s*또는\s*도장을\s*적(?P<end>어요|으세요)',subject,text)
    # Keep an unexpanded paired expression intact, with its plain-language
    # gloss inline. Avoid guessing AND/OR or the order of the two acts.
    if (re.search('서명[·ㆍ]?날인',s)and len(re.findall('서명[·ㆍ]?날인',s))==1 and b.count('서명')==1 and
        not re.search('서명(?:및|또는|후|이나|하고|뒤)|날인(?:또는|및)서명|서명[·ㆍ]?날인[(（]',s+b)
        and not re.search('서명[·ㆍ]?날인(?:은|이란)|서명날인.날인',b)):
        stamp=r'서명(?:[·ㆍ]?\s*날인하|(?:과\s*|한\s*뒤\s*(?:에\s*)?)도장(?:을)?\s*찍)(거나|고|세요|해요|아요|어요|습니다)'
        def rest(m):
            v={'거나':'하거나','고':'하고','세요':'하세요','해요':'해요','아요':'해요','어요':'해요','습니다':'합니다'}[m[1]]
            return '서명 날인(날인은 도장을 찍는다는 뜻이에요)'+v
        return re.sub(stamp,rest,text)
    # The named fields of a form do not by themselves establish a choice.
    if re.search('택일|둘중|하나만|두가지중|날인|반드시|신청자만|신청자외',b):return text
    if not ('직인'in s and '직인'in b and b.count('서명')==1 and b.count('직인')==1):return text
    if re.search('(?:날인|택일|또는|포함|위임|필요|직접|모두|경우|직인생략|필수|선택|가능|아닌|작성방법|인감|대표자|[0-9])',s):return text
    pairs=list(_NAME.finditer(_korean(source)))
    if not pairs or len({m[0] for m in pairs})!=1:return text
    a=pairs[0]['company']
    if a not in b:return text
    # Change only matched sentences made up of the label, fields and
    # the action asserted from their placement. Keep date, recipient,
    # affirmation and all other sentences unchanged.
    name=r'(?:성명|이름)(?:을|를)?\s*(?:적어|적고|쓰고|써서|써|쓴\s*뒤)\s*'
    unit=re.escape(a)
    body=r'(?:(?:확인하는\s*사람|제공자|작성자|본인|신청자|서명자)(?:은|는)\s*)?'
    body+=name+r'서명(?:하거나,?\s*|(?:하세요|해요)\.\s*'+unit+r'가?\s*확인(?:하는\s*경우에?는|할\s*때는)\s*)'
    body+=unit+r'(?:명|의\s*이름)(?:을|를)?\s*(?:적고|쓰고|적어|써서)\s*(?:'+unit+r'\s*)?직인(?:을)?\s*찍(?:으세요|어요|습니다)(?=[.!?]|$)'

    start=r'(?P<lead>^|[.!?]\s+)(?:(?P<date>[^.!?]{0,18}?(?:날짜|일자|연월일))(?:(?:를|을)\s*(?:적고|쓰고),?|와|과)\s*)?'
    def fields(m):
        prefix=m['lead']
        if m['date']:prefix+=m['date']+('을'if m['date'].endswith('일')else '를')+' 적어요. '
        return prefix+'이름 옆에는 서명 칸이 있고, '+a+' 이름 옆에는 직인(공식 도장)을 찍는 칸이 있어요'
    return re.sub(start+body,fields,text)

def rewrite_rows(rows,units):
    from general_reader import missing_anchors
    from fact_checks import check_facts
    audit=[]
    for row in rows:
        t=row.get('body','')
        if '서명'not in t or row.get('missing_explanation')or row.get('details'):continue
        refs=[units[x]for x in row['ids'] if x in units]
        if not refs or any(x.get('source_quality') or x.get('ocr')or x.get('unreadable_page') for x in refs):continue
        source='\n'.join(x['text']for x in refs)
        alt=revise(source,t)
        if alt==t:continue
        if check_facts(alt,source) or missing_anchors(source,alt,''):continue
        row['body']=alt
        audit.append({'ids':row['ids'],'before':t,'after':alt})
    return audit

def address(labels,value,unclear):
    fields=[];instructions=[]
    for n,s in labels.items():
        if n in unclear:continue
        t=_compact(s)
        if not re.search(r'서명|날인|직인|도장|자필기재|서약인',t):continue
        if re.search('또는|택일|신청인만|서명및|가능|불가|생략|반드시|직접|자필|필요|날인후|하십시오|날인한다|제외|전자서명',t):
            instructions.append(n)
        elif '서명)'in t or '직인)'in t or '명:'in t or re.search(r'(?:신청인|신고인|대표자|보호자|성명)\(?(?:서명|날인)',t):fields.append(n)
    if fields or instructions:
        value['서명관련']=dict(작성규칙후보=instructions[:18],빈칸후보=fields[:18],
          읽는법='서명할 사람과 가능한 방법을 원문에서 확인한다. 서식 칸 배치만으로 둘 중 하나를 고를 수 있다고 하지 않는다. 별도 작성법이 있으면 적용 대상, 작성법과 해당 칸을 함께 읽고 한 번에 설명한다. 서명, 날인의 순서나 허용 여부를 추측하지 않는다. 다른 언어로 반복한 동일한 한국어 서식은 따로 설명하지 않는다.')
