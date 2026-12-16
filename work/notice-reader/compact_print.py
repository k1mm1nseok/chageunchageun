"""Typed readings of co-ordinated expressions in one printed clause.

All modifications are for the fact comparison only. No source string, address
or quote is ever mutated. Never supply a value from another table row. A new
presentation of a range is acceptable only as a complete ordered pair.
"""
import re
from datetime import date
_PRIME=r"[’‘'\x60′＇]"
_SHORT=re.compile(_PRIME+r'[ \t]*[0-9]{2}')
_YEARS=re.compile(r'''(?<![0-9./])(?:'''+_PRIME+r'''[ \t]*[0-9]{2}[ \t]*[,·ㆍ，][ \t]*){1,5}'''+_PRIME+r'''[ \t]*[0-9]{2}[ \t]*년(?!간|째|차|근|제|분의|생(?:산|활)|[가-힣]*차량)''')
def years(s):
    """An independent abbreviation mark is required on every printed year."""
    def fix(m):
        head=m.string[max(0,m.start()-24):m.start()]
        if re.search(r"(?:[0-9](?:년)?[ \t]*[,·.ㆍ，/:]|기간은|수명|금리|분기|학년|근속|경력|연령|걸리는[ ]*기간)[ \t]*$",head):return m[0]
        parts=_SHORT.findall(m[0])
        if len(set(v[-2:] for v in parts))!=len(parts):return m[0]
        return re.sub('('+_PRIME+r'[ \t]*\d{2})(?=[ \t]*[,·ㆍ，])',r'\1년',m[0])
    return _YEARS.sub(fix,s)
_D=r'(?:0?[1-9]|1[0-2])/[ ]*(?:[12]\d|3[01]|0?[1-9])'
_PAIR=re.compile(r'(?<![0-9./])('+_D+r')[ \t]*[~∼～][ \t]*('+_D+r')(?![0-9/])')
_SLOT=re.compile(r'(?m)^[ \t☞※■●□○·*①-⑳-]*(?:[가-힣 ]{0,21})?(?:기[ ]*간|일[ ]*정|일[ ]*자|접수일|신청일|작업일|휴무일|운영일|휴관일|납부일|행사일)[ \t]*[:：][ \t]*(?P<value>[0-9/ ~∼～,，\t]+)(?=[(（\n]|$)')
_NOT_DATE=re.compile(r'분수|비율|할인|요율|인원|총점|점수|한도|나누|소수|인치|나눗셈|금액|잔액|배정량|단가|분기|교시|단계|순위|회차|곱하|시간당|월별')
def days(s):
    def group(m):
        if _NOT_DATE.search(m[0]):return m[0]
        spec=m['value']
        clumps=re.split(r'[ \t]*[,，][ \t]*',spec.strip())
        if len(clumps)>8:return m[0]
        out=[];last=None
        for clump in clumps:
            match=_PAIR.fullmatch(clump)
            if not match:return m[0]
            for part in match.groups():
                mm,dd=map(int,part.split('/'))
                try:stamp=date(2001,mm,dd)  # A year is unknown. Reject a leap day.
                except ValueError:return m[0]
                if last and stamp<=last:return m[0]
                last=stamp;out.append((part,f'{mm}월 {dd}일'))
        # The slash must get disambiguated by the printed label. An input
        # with a sole pair of ambiguous fractions needs stronger evidence.
        if all(int(p.split('/')[1])<=12 for p,_ in out) and not re.search(r'(?:휴관|납부|운영|작업|행사|신청|접수|교육|등록|사용|모집|실시|근무|정비|격리|공사|예방|방학)',m[0]):return m[0]
        text=spec
        pos=0
        for old,new in out:
            at=text.index(old,pos)
            text=text[:at]+new+text[at+len(old):];pos=at+len(new)
        return m[0][:m.start('value')-m.start()]+text
    if '/' not in s or not re.search('[~∼～]',s) or len(s)>65000:return s
    return _SLOT.sub(group,s)
_E=re.compile(r'(?<!\d)(\d{1,2})월[ ]*(\d{1,2})일(?:[(][월화수목금토일][)])?[ ]*(?:[~∼～]|부터)[ ]*(?:(?:19|20)\d\d년[ ]*)?(?:(\d{1,2})월[ ]*)?(\d{1,2})일')
def cross(evidence,claim,canonical=None):
    """Reject borrowing a different endpoint within a printed group."""
    if '/' not in evidence or '월' not in claim:return False
    source=days(evidence)
    if source==evidence:return False
    def span(m):return ((int(m[1]),int(m[2])),(int(m[3]or m[1]),int(m[4])))
    pairs={span(m)for m in _E.finditer(canonical or source)}
    points={p for q in pairs for p in q}
    return any(span(m)not in pairs and set(span(m))&points for m in _E.finditer(claim))

# A parenthesis can denote capacity, the unit price, or a household type.
# Only accept name-to-count readings with matching subjects at both ends.
_PEOPLE=re.compile(r'(?<![\d.])([1-9]\d{0,3})명(?!의[자가]|단|칭|당|분|씩|서|세|가구|함|세대|이내|이상|미만|초과|이하|이하만|까지|마다|을넘|에서|중|~)')
_NAMED=re.compile(r'([가-힣][가-힣 ]{1,27})[ \t]*[(（][ \t]*([1-9]\d{0,3})[ \t]*인[ \t]*[)）]')
_EXTRAS=re.compile(r'(?<![가-힣*○])([가-힣*○]{2,12})[ \t]*외[ \t]*([1-9]\d{0,3})[ \t]*인(?=[,.?!)]|[ \t]*$)',re.M)
_EXCLUDE=re.compile(r'(?:주소|성명|명의|점수|수당|대가|상금|보증|주택|세대|가족|지원금|소득|사업비|인당|인실|객실|초과|이상|이하|미만|이내|분의|제외|서명|법률|요금|평균|할인|산출|단가|적립|배정액|평가|비율|가격|부담금|위원회)')
def compact(s):return ''.join(s.split())
def _labelled(source):
    # Require a parallel printed list of distinct noun phrases.
    out={}
    for raw in source.splitlines():
        line=raw.strip().lstrip('•▪■▶○●◦-ㆍ※ ').strip().rstrip('.')
        if not re.search(r'\d[ \t]*인[ \t]*[)）]',line) or _EXCLUDE.search(line):continue
        cells=re.split(r'[,，·ㆍ]',line)
        if len(cells)>10:continue
        data=[_NAMED.fullmatch(v.strip())for v in cells]
        if not all(data):continue
        for v in data:
            k=compact(v[1])
            if len(k)<2 or k in out:return {}
            out[k]=int(v[2])
    if len(out)<2 or any(a in b for a in out for b in out if a!=b):return {}
    return out
def _owner(prefix,labels):
    prefix=re.sub(r'(?:총|각각|각)$','',prefix)
    # A single entity or two entities governed by the *same* count.
    m=re.search(r'(?:는|은|이|가|도|의경우|에는|에|에서)?$',prefix)
    before=prefix[:m.start()]
    for name in labels:
        for base in (before,prefix):
            if not base.endswith(name):continue
            left=base[:-len(name)]
            if not left or left[-1] in '.:?!':return [name]
            if left.endswith(',') and re.search(r'\d+명(?:이|을|으로|만)?(?:[가-힣]{1,10})?,$',left):return [name]
            for other in labels:
                if name==other:continue
                for join in ('와','과','및','·',','):
                    if left==other+join or left.endswith('.'+other+join):return [other,name]
    return []
def named_counts(src,dst,missing):
    if not missing or len(src)>4500 or '인'not in src or not re.search(r'\d\s*명',dst):return missing
    if any(thing in compact(dst)for thing in ('명당','명씩','명기준','명이하가구','명가구','명한테','의성명','명에게각','명의경우는')):return missing
    labels=_labelled(src)
    # In expressions of the form 'name 외 N인' the named person is NOT
    # one of the N. A bare total or a repeated number is never equivalent.
    extras={(m[1],int(m[2]))for m in _EXTRAS.finditer(src)
            if (re.search(r'[*○]',m[1]) or m[1].endswith(('대표','회장','이사','위원','신청자','교사','교수','담당자','원장','학생','참가자','지원자','신청인')))}
    if not labels and not extras:return missing
    if re.search(r'아니|대신|제외|빠지|이상|이하|이내|초과|미만|합치|합쳐|명이더|명미만|명밖에|명만큼',compact(dst))and extras:return missing
    if labels and re.search(r'아니|제외|단[ ,]|예외|제한이 없|할 수 없|반드시 [가-힣 ]+명|총[ ]*[0-9]+[ ]*명|합계|정도|추가 인원|별도 인원|무제한',dst):return missing
    text=compact(dst)
    accepted=set()
    for n,u in missing:
        if u!='명' or not n.isdigit():continue
        seen=[m for m in _PEOPLE.finditer(text)if m[1]==n]
        if not seen or len(seen)!=len(re.findall(r'(?<![\d.])'+n+r'명(?!(?:칭|단))',text)):continue
        used=set()
        for m in seen:
            left=text[:m.start()]
            # Keep a negative, collective quantity, or a changed threshold
            # out of the interpretation of a bare named count.
            if re.search(r'^(?:(?:은|이|은요|도|으로)?아니|을초과|이(?:상|하)|도안|만큼|을넘|도초과|가량|이내|이나더|을제외|에불과|만더)',text[m.end():]):break
            if re.search(r'^(?:은아니|이아니|보다|을초과|을넘|으로제한하지|이되지|이될수없|이아닌|이제외)',text[m.end():]):break
            owners=_owner(left,labels)
            if owners and all(labels[who]==int(n)for who in owners) and not used.intersection(owners):
                used.update(owners);continue
            if len(seen)==1 and not re.search('총|말고|이외|이름은|모두|합쳐|제외',left[-20:]):
                # Keep the word boundary: a different named person sharing a
                # suffix or another title is not evidence for a party count.
                head=dst
                if any(left.endswith(who+'외') and int(n)==count and re.search(
                    r'(?<![가-힣*○])'+re.escape(who)+r'\s*외\s*'+n+r'\s*명',head) for who,count in extras):continue
            break
        else:accepted.add((n,u))
    return missing-accepted

_BOUNDED=re.compile(r'([가-힣][가-힣 ]{1,27})[ \t]*[(（][ \t]*([1-9]\d{0,3})[ \t]*(?:인|명)[ \t]*(이내|이상|이하|미만|초과)?[ \t]*[)）]')
def lost_modifier(src,dst):
    """Even a matching number can't erase a printed person's limit."""
    if '명' not in dst or not re.search(r'\d\s*[인명]\s*(?:이내|이상|이하|미만|초과)',src):return False
    text=compact(dst)
    for line in src.splitlines():
        hits=[_BOUNDED.fullmatch(v.strip())for v in re.split(r'[,，·ㆍ]',line.lstrip('•▪■▶○●◦-ㆍ※ ').strip().rstrip('.'))]
        if len(hits)<2 or not all(hits):continue
        for label,count,bound in (i.groups()for i in hits):
            if not bound:continue
            pattern=re.escape(compact(label))+r'(?:은|는|이|가|에는|도|에서)?(?:각각)?'+count+r'명(이내|이상|이하|미만|초과|까지)?'
            if any(m[1]!=bound and not (m[1]=='까지'and bound in ('이하','이내')) for m in re.finditer(pattern,text)):return True
    return False
