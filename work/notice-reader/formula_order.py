"""Detect changes in *which value is subtracted from which*.

A numeric-set comparison is invariant to swapping the operands. Bind a
plain Korean amount, day count, score or quantity on each side of a
printed minus sign to the corresponding case markers in the explanation.
Only a single simple, unambiguous expression licenses a local correction.
This module never calculates amounts, fills variables, or decides rights.
"""
from functools import lru_cache
import re

_NAME=r'[가-힣]{1,16}?(?:금액|총액|누계|가액|세액|소득|임금|보수|원금|이자|이익|지출|매출|경비|재산|일수|횟수|인원|점수|총점|실적|비용|가격|잔고|예산|잔액|배점|부채|한도|수익|인정액|금|액|료|비)'
_PAIR=re.compile(r'(?<![가-힣0-9])(?P<a>'+_NAME+r')\s*[-−－–—]\s*(?P<b>'+_NAME+r')(?![가-힣0-9])')
_COMPLEX=re.compile(r'[-−－–—×÷*+/＋()（）%±∓^]|(?:이상|미만|초과|이하|상한|하한|중작은|중큰|인경우)(?![가-힣])')
_PREDICATE=r'(?:뺀|빼(?:고|요|야|면|서|는|주|며|세요|기|지|도록)|차감|공제|제한\s*뒤|제외한)'
_MINUS=re.compile(_PREDICATE)
_REFUSE=re.compile(r'아니|않|말고|안\s*빼|못하|잘못|예시|예를|반대|대신|정정|오류|차례로|그중|다시|~|[?？]|인지|제외하지|빼지|하지|이하인|이상인|따지지|작은|큰\s*쪽|없다면|가정|보는\s*경우')
_BOUNDARY=r'(?<![가-힣0-9])'

@lru_cache(maxsize=120)
def pairs(source):
    if not re.search('[-−－–—]',source):return ()
    found=[]
    for m in _PAIR.finditer(source):
        a,b=m[1],m[2]
        if min(len(a),len(b))<2 or a in b or b in a:continue
        # Disallow a fragment of a compound expression, a time range
        # and bullet/list punctuation. Both nouns must be complete.
        pre=source[:m.start()].rstrip().split('\n')[-1]
        post=source[m.end():].lstrip()
        if (pre and pre[-1]in '×÷-−－–—+＋*/%([（') or (post and post[0]in '×÷-−－–—+＋*/%)]）'):continue
        if re.search(r'(?:이상|미만|이하|초과|~)\s*$',pre) or re.match(r'(?:대신|아님|수정|변경|오류|잘못|외에|차례|속함)',post):continue
        if len(a+b)<5:continue
        pair=(a,b)
        if pair not in found:found.append(pair)
    return tuple(found)

def particle(s):
    return '을' if (ord(s[-1])-0xac00)%28 else '를'

@lru_cache(maxsize=128)
def backwards(a,b):
    # B에서 A를 뺀, or B로 보고 여기서 A를 뺀.
    item=rf'({a})(?:을|를)?\s*(?={_PREDICATE})'
    return (re.compile(_BOUNDARY+rf'{b}(?:에서|로부터)\s*'+item),
            re.compile(_BOUNDARY+rf'{b}(?:으?로\s*(?:보고|잡고|계산하고|놓고|정하고)|이?며|인데|이고)\s*[,，]?\s*(?P<expr>여기(?:에서|서)|이\s*금액에서)\s*'+item),
            re.compile(_BOUNDARY+rf'{a}(?:을|를)\s*{b}에서\s*(?={_PREDICATE})'),
            re.compile(_BOUNDARY+rf'{b}\s*[-−－–—]\s*{a}(?![가-힣])'))
def misplaced(text,proof):
    if not _MINUS.search(text) and not re.search('[-−－–—]',text):return
    for a,b in pairs(proof):
        for j,rx in enumerate(backwards(a,b)):
            for match in rx.finditer(text):yield a,b,j,match

def issues(source,text):
    if re.search(r"빼지\s*않|아니|않아요|잘못|대신|정정|오류|수정|하지\s*마|하지\s*않|예시",text):return []
    if any(misplaced(text,source)):
        return ['뺄 금액 또는 수량의 순서가 원문 식과 다릅니다. 무엇에서 무엇을 빼는지 확인하세요.']
    return []

def restore(source,text):
    if not _MINUS.search(text) or len(pairs(source))!=1:return text
    hits=list(misplaced(text,source))
    if len(hits)!=1:return text
    a,b,j,m=hits[0]
    if j==3:return text
    if re.search(r'[「」『』‘’“”"⟨⟩]|→|https?://|(?:메뉴|입력란|예시|정정|오류)',text+source):return text
    before=re.split(r'[.!?。]\s+',text[:m.start()])[-1]
    clause=re.split(r'[.!?。](?:\s|$)',text[m.end():])[0]
    if _REFUSE.search(before+clause) or re.search(r'(?:차감|더하|곱하|나누|빼|뺀|공제)',before):return text
    if not re.match(r'(?:뺀\s*(?:부족분|나머지|차액|금액|액수|돈|값|점수|일수|날짜|비용|수치|결과|것)|빼(?:요|면|야|세요|서)|차감한|공제한)',clause):return text
    if len(_MINUS.findall(clause))!=1 or _COMPLEX.search(clause):return text
    if re.search(r'잘못|아님|변경\s*전|오류|취소|정정|예시',source):return text
    # Preserve the introduction to an anaphoric expression. Do not
    # replace other occurrences in the line, including a threshold.
    start=m.start('expr') if j==1 else m.start()
    fixed=text[:start]+a+'에서 '+b+particle(b)+' '+text[m.end():]
    return fixed if not issues(source,fixed) else text

