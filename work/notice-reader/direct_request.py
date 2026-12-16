"""Recognise one intact affirmative request in a list that also contains bans.
The independent action must have an explicit object, positive predicate,
request voice, and a printed boundary at each side. This cannot license
eligibility, permission, a new duty, exceptions or a new object. All of
the other checks, the original text and its anchors are unchanged.
"""
import re

_ACT=r'협조|착용|지참|소지|휴대|사용|준수|착석|이용|대피|정리|확인|보관|설치|폐기|주차|반납|신고|이동|서명'
# Preserve both the person and the object of the request. Deontic words
# and conditions are not disposable stopwords.
_BLOCK=re.compile(r'[0-9%]|단[,，]|(?:한해|특히|다만|예외|제외|불가|일부|경우|라면|할때|하는때|이상|이내|부터|까지|하면|해야|시오|않|못|지말|면제|채택|해제|취소|철회|제한|아니|변경|완화|폐지|후에|가급적|가능|자율|권리|대신|의무|한정|외에는|말고|하지만|하거나|또는|아닌|따라서|뒤에|든지|무관|전까지|불필요|없|선택|인가|허가|해당|중단|금한다|하도록|반드시|반례|금지하지|필요|실패|반대)')
_QUOTE=re.compile(r'[^.!?。…]{1,210}(?:바란다|바랍니다|부탁드린다|부탁드립니다|주세요|주십시오|부탁합니다)')
_REQ=re.compile(r'([가-힣]{2,24}?)(?:을|를|에)?(?:적극|잘)?('+_ACT+r')(?:해주[시세]요|해주세요|해주십시오|하세요)[.!。]?')
_PAT=re.compile(r'(?P<obj>[가-힣]{2,32}?)(?:을|를|에)?(?:적극|잘)?(?P<act>'+_ACT+r')(?:하고|하며|해주시고|해주시며|하시고|할것|해주기를|해주시기|해주시기를|하여주시기|해|하시기|해주십시오|해주세요)?(?=[,，、;]|등|및|바랍|바란|부탁|$)')
def _what(s):
    # Printed guidance by the same named person. This equivalence is
    # intentionally local to a request to cooperate, never to an order.
    return re.sub(r'(?<=[가-힣])의(?:지도|안내와지시|안내)$','의지도',s)

def proof(source,text):
    s=''.join(source.split());t=''.join(text.split())
    if '금지'not in s or len(s)>690 or _BLOCK.search(s) or _BLOCK.search(t):return
    if re.search(r'금지|금하|누구나|무조건|모두|꼭|반드시|즉시|및|이나|전부',t):return
    match=_REQ.fullmatch(t)
    if not match:return
    obj,act=match.groups()
    if len(obj)<2 or act in obj or s.count(act)!=1:return
    for q in _QUOTE.finditer(s):
        listing=re.split(r'[“‘「『"※●▶•◦：:]',q[0])[-1]
        if '금지'not in listing or not re.search(r'[,，、;]',listing):continue
        # A list of prohibited things ending in a single shared ban
        # ("X, Y 사용 금지") is not a series of positive requests.
        for item in _PAT.finditer(listing):
            if item['act']!=act:continue
            raw=item['obj']
            raw=re.sub(r'^(?:[가-힣]{1,8})?여러분(?:께서는|께서도|은|들께서는|들께서도|들도)','',raw)
            if len(raw)<2:continue
            if obj!=raw and not (act=='협조'and _what(obj)==_what(raw)):continue
            if len(raw)!=len(item['obj']) and item.start()!=0:continue
            if item.start() and listing[item.start()-1]not in ',，、;':continue
            # No release of an uninflected noun in a possible shared ban.
            if not re.search(r'하고$|하며$|하시고$|해주시고$|해주시며$|해주시기(?:를)?$|하여주시기$|해주기를$|해주십시오$|해주세요$',item[0]):continue
            before,after=listing[:item.start()],listing[item.end():]
            if before and '금지'not in before:continue
            if '금지'in after and not re.match(r'[,，、;][가-힣]{2,25}금지(?=등|[,，、;]|및)',after):continue
            if '금지'in before and not re.search('금지[,，、;]$',before):continue
            if raw in before+after or act in before+after:continue
            if re.search('것을금지|금지해|금지안|금지하|금지를|금지는|금지에|금지와|금지되지|금지되|금지도|금지의|금지를|금지중|안되는|사례|잘못|부적절|오류|중에는|만을|때에는',listing):continue
            return {'action':act,'wording':item[0]}
