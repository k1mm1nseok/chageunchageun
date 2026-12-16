"""Typed comparison of household size, per capita basis and rate.

A household containing n people and n households are different units.
Only expand '개별' inside a schedule when it immediately labels a sum
under a household-size threshold alongside an explicit one-person row.
Never infer a household total or the number of beneficiaries.
"""
import re
from collections import defaultdict
from decimal import Decimal
_SIZE=re.compile(r'(?<![\d.\-])([1-9]\d?)\s*(?:인|명)\s*(?:(이상|이하|미만|초과)\s*)?(가구|세대)(?!원|수|주|당|별|분|를\s*초과)(?:\s*(이상|이하|미만|초과))?')
_MONEY=r'(\d[\d,]*(?:\.\d+)?)[ \t]*(억|만|천)?[ \t]*원(?!본|문|칙|서)'
_MIX=re.compile(r'(?:에는|에는요|는|은|에|를|가|의|이면|일\s*때|일\s*경우|라면|일\s*경우에는)?[ :：\t]*(?P<per>개별|개인별|각각|한\s*(?:사람|명)당|1\s*[명인]\s*당|가구당|세대당)?[ \t]*(?P<amount>'+_MONEY+r')')
def matches(s):
    if '가구' not in s and '세대' not in s:return
    for m in _SIZE.finditer(s):
        if m[2]and m[4]:continue
        if not (a:=_MIX.match(s,m.end())):continue
        # A household-size row is not itself proof of individual entitlement.
        person=''.join((a['per']or'').split())
        yield m,a,(m[3],int(m[1]),m[2]or m[4]or''),person
def canonical(s):
    entries=list(matches(s))
    if not entries:return s
    singular={name for _,_,(name,k,op),per in entries if k==1 and not op and not per}
    for m,a,(name,k,op),per in reversed(entries):
        if k<=1 or not op:continue
        active=name in singular and per in ('개별','개인별')and op=='이상'
        if not active and not m[4]:continue
        left=f'{k}명 {op} {name}'
        if active:
            s=s[:m.start()]+left+s[m.end():a.start('per')]+'1명당 '+s[a.start('amount'):]
        else:s=s[:m.start()]+left+s[m.end():]
    return s
def proof(s):
    q=defaultdict(set)
    for m,a,(name,n,bound),per in matches(s):
        if per in ('각각','개별','개인별'):continue
        if n<2:continue
        basis='개인' if per in ('1명당','1인당','한명당','한사람당')else '전체'if per else '미표기'
        amount=re.sub(r'[\s,]','',a['amount'])
        if not (val:=re.fullmatch(r'(\d+(?:\.\d+)?)([억만천]?)원',amount)):continue
        amount=Decimal(val[1])*{'':1,'천':1000,'만':10000,'억':100000000}[val[2]]
        q[(name,n)].add((bound,basis,amount))
    return q
def conflict(src,dst):
    if not any(s in src and s in dst for s in('가구','세대'))or '원'not in src or '원'not in dst:return
    a,b=proof(src),proof(dst)
    for key in a.keys()&b:
        if len(a[key])!=1:continue
        op,how,value=next(iter(a[key]))
        for k,basis,amount in b[key]:
            if op!=k or (how=='개인'and basis!='개인') or (how=='전체'and basis=='개인') or amount!=value:
                return '가구에 몇 명이 사는지와 한 사람당 받는지, 한 가구가 받는지 및 금액을 함께 확인하세요.'
