"""Bind a street name / legal neighbourhood to its number inside a table cell.

PDF text can list both names before either number. Only trust a whole
address from a *single* labelled, native-text cell inside the cited span.
Do not geocode, infer a missing number, or expand an ambiguous address.
"""
import re
from collections import defaultdict
_LABEL=re.compile(r'(장소|지번|소재|주소|도로명|설치위치|위치|대상지|대상필지|이전지|해당필지|필지번호)')
_NAME=r'[가-힣](?:[가-힣0-9]{0,14})(?:리|동|로|길|가)'
_ADDR=re.compile(r'(?<![가-힣0-9])(?P<place>'+_NAME+r')[ \t]*(?:\n[ \t]*)?(?P<num>(?:산\s*)?\d{1,5}(?:[-－]\d{1,4})?)(?![\d.－-])(?=$|[\s,.，。:()·/]|번지|의|에|를|을|로|으로|는|은|이|가|이전|과|와|에서|부터|까지|와|도|입니다|예요)')
_GEO=re.compile(r'(?<![가-힣0-9])([가-힣]{1,12}(?:읍|면|시|군|구|도))\s*$')
_REJECT=re.compile(r'예시|가령|아니|잘못|않(?:고|아|는|습)|오기|정정|오류|기재하지|취소|달라|틀린|틀렸|http|[“”‘’「」"]')
def tight(value):return re.sub(r'\s+','',value).replace('－','-')
def discrepancies(rows,text,cited=None):
    if not re.search(r'[리동로길가]\s*(?:산\s*)?[0-9]',text)or _REJECT.search(text):return
    names=defaultdict(set);areas=defaultdict(set);entries=[]
    proof=tight(cited) if cited is not None else None
    for row in rows:
        if row.get('ocr')or row.get('source_quality'):continue
        grid=row.get('table_cells')or {}
        for head,cell in zip(grid.get('columns',()),grid.get('cells',())):
            if not _LABEL.search(tight(head or ''))or not isinstance(cell,str):continue
            if len(cell)>90 or _REJECT.search(cell):continue
            matches=list(_ADDR.finditer(cell))
            if len(matches)!=1:continue
            m=matches[0];p=m['place'];num=tight(m['num'])
            if proof is not None and tight(m[0])not in proof:continue
            if cell[m.end():].strip() and not re.fullmatch(r'(?:번지)?(?:\s*\([^()\n]{1,25}\))?',cell[m.end():].strip()):continue
            loc=_GEO.search(cell[:m.start()])
            if not loc: continue
            if not ('-' in num or len(num)>=2):continue
            names[num].add(p);areas[p].add(loc[1]);entries.append((num,p))
    if len(set(entries))<2:return
    for m in _ADDR.finditer(text):
        p,num=m['place'],tight(m['num'])
        if p not in areas or len(names[num])!=1 or p in names[num]:continue
        good=next(iter(names[num]))
        if len(areas[good])!=1 or areas[good]!=areas[p] or good[-1]!=p[-1]:continue
        loc=_GEO.search(text[:m.start()])
        if loc and loc[1]not in areas[good]:continue
        yield m.span('place'),good,num
def restore(rows,text,cited=None):
    corrections=list(discrepancies(rows,text,cited))
    if not corrections:return text
    if len(corrections)!=len(set(n for _,_,n in corrections)):return text
    if any(r.get('source_quality') or r.get('ocr') for r in rows):return text
    for (i,j),place,num in reversed(corrections):
        text=text[:i]+place+text[j:]
    return text
def check(rows,text,cited=None):
    if any(discrepancies(rows,text,cited)):return ['주소의 동네나 도로 이름이 같은 칸에 적힌 번호와 맞지 않습니다.']
    return []
