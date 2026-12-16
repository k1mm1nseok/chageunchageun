"""A report's accounting period is not its filing deadline.

The heading 'quarterly report' cannot in general license 'file by the
end of each quarter'. Transfer just the size of the period if the note
after that heading also names the same evidence the reader must report.
"""
import re
def flat(t):return re.sub(r'\s+','',t)
_BLOCK=re.compile(r'(?<![0-9가-힣])(?P<k>분기|반기)\s*보고\s*[(（]([^()（）]{4,120})[)）]')
_CLAIM=re.compile(r'(?<![0-9가-힣])(?P<k>분기|반기)마다\s+(?P<content>[가-힣 ,·ㆍ]{4,93})(?=보고(?:를\s*)?(?:[해하합]))')
_OTHER=re.compile(r'이전|종료|초과|이내|기한|미만|첫째|반드시매|초일|일부터|말일|분기말|반기말|누적|제외|제한|기간중|그다음|통지|까지|만에|작성일')
def anchors(t):
    atoms=re.findall('사용|수입|후원금|원금|기부금|승인|잔액|비용|구매|비품|입금|고용|활동|배정|비율|이행|지출|출석|진행|출결|점검|실적|이용|교육|지급|성과|금액|증빙|증명|영수증|정산|납부|수강|훈련|고객|판매|거래|운영',flat(t))
    return set(atoms)
def bind(src,t):
    if not re.search(r'(분|반)기마다',t):return t,[]
    labels=list(_BLOCK.finditer(src))
    if len(labels)!=1:return t,[]
    label=labels[0];period=label['k']
    if re.search(r'(?:지난|다음|이번|해당|전체|마지막|매|[0-9]|첫|이전|앞선|금|차기|전년도)\s*$',src[:label.start()]):return t,[]
    if not re.search('보고|내역|실적|제출|서류|현황|내역서|실적서',label[2])or _OTHER.search(label[2]):return t,[]
    if re.search('분기별|매분기|매반기|반기별|개월마다|분기마다|반기마다',flat(src)):return t,[]
    proof=anchors(label[2])
    if len(proof)<2:return t,[]
    options=list(_CLAIM.finditer(t))
    if len(options)!=1:return t,[]
    point=options[0]
    if point['k']!=period or _OTHER.search(point[0])or proof!=anchors(point['content']):return t,[]
    if not re.match(r'[^.?!]{0,40}(?:보고(?:를\s*)?(?:해야|하여야|합니다|해요|합니|해\s*주세요))',t[point.end():]):return t,[]
    span='한 '+period+'(석 달)' if period=='분기' else '반년(여섯 달)'
    return t[:point.start()]+span+' 동안의 '+t[point.start('content'):],[]
def edits(source,t,units):
    if any(u.get('ocr') or u.get('source_quality') or u.get('unresolved_columns') for u in units):return t
    return bind(source,t)[0]
def checks(a,b):
    if not re.search(r'(?:분기|반기|[36]개월|세달|석달|여섯달)',flat(a+b)):return []
    s,t=flat(a),flat(b)
    for term,word,n in [('분기','(?:석|세)달',3),('반기','여섯달',6)]:
        if not re.search(word,t):continue
        if re.search(word+'(?:마다|간격으로)',t)and not re.search(r'(?<!\d)(?:매'+term+'|'+term+'(?:마다|별)|'+str(n)+'개월(?:마다|간격))',s):
            return ['보고하는 자료의 기간과 실제로 몇 번 보고하는지를 구분해야 해요.']
        if re.search(word+'(?:간|동안|후|이내|안에|까지|뒤|전에|에)',t) and not re.search(word+'|(?<![0-9])'+str(n)+'개월',s):
            return ['연결한 기간을 새로운 기한이나 지원 기간으로 안내할 수 없어요.']
        if re.search('한'+term+'[(]'+word+'[)]',t) and term not in s:return ['이 기간을 가리키는 원문이 필요해요.']
    if '반년(여섯달)' in t and not re.search(r'반기|반년|6개월|여섯달',s):return ['이 기간을 가리키는 원문이 필요해요.']
    return []
