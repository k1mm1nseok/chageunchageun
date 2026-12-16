"""Verify dual headers using the original row and the action in each clause.
Derive adjunct labels only as additional evidence for the polarity checker.
Unrelated clauses and isolated words cannot cancel a conflicting assertion.
"""
import re
def flat(t):return re.sub(r'\s+','',t)
HEAD=r'(이용|사용|접수|신청|예약|반입|출입|수강|입장)'
LABEL=re.compile(r'(?m)^[ \t]*'+HEAD+r'\s*(가능|불가)(?:[ \t]*[가-힣/·ㆍ]{1,12}){0,2}[ \t]*[:：][ \t]*')
_ACTION=r'(반납|보관|교환|대출|예약|제출|수령|수강|관람|구매|입장|입실|판매|참여|접수|등록|신청|환불|교환|수거|출입|결제|열람|납부|발급|출력|반입|촬영|신고|재발급|이용|사용|반출|이동|운반|이송)'
_YES=r'(?:할수있|할수도있|하실수있|가능|이가능|해주세|하세|하셔야|해야)'
_NO=r'(?:할수없|하실수없|불가|금지|이불가|못해|하지마세|할수는없|할수없을)'
STOP={'대상','항목','이용','가능','불가','전체','운영','서비스','시설','경우','이외','포함','이상','중단','전면','이용할','이용자','참여자','평일','정상','장소','기타','기간','사용','신청','시간','사람','중인','수단','경로','대부분','주중','이하','제한','토요일','일요일','각종','공휴일','신청자','접수','참가자','대상자'}
def names(s):
    out=set()
    for v in re.findall(r'[가-힣]{2,28}',s):
        x=re.sub(r'(?<=.)(?:만)?(?:불가|가능|금지|정상|이용)$','',v)
        if len(x)>=3 and x not in STOP:out.add(x)
    return out
def labels(src):
    hs=list(LABEL.finditer(src))
    if len(hs)!=2 or hs[0][1]!=hs[1][1] or hs[0][2]==hs[1][2]:return
    cells={h[2]:src[h.end():end].strip() for h,end in zip(hs,[hs[1].start(),len(src)])}
    # A following article must not be swallowed by the last header.
    for k,s in cells.items():
        s=re.split(r'\n[ \t]*(?:[※■○●□*·]|\d+[.)]\s+|[가-힣 ]{1,12}\s*[:：])',s,1)[0]
        if not s or len(s)>280 or re.search(r'다만|한하여|한함|경우|아닌|제외|예외|한정|미만|대신|(?:그러|하)지만|단,',flat(s)):return
        cells[k]=s
    agree,deny=cells['가능'],cells['불가']
    if re.search('불가|금지|수없',flat(agree)) or re.search('가능|허용|수있',flat(deny)):return
    return hs[0][1],agree,deny

def paired(src,body):
    panel=labels(src)
    if not panel:return set(),[]
    verb,allowed,barred=panel
    positive={x for x in names(allowed)if x not in flat(barred)}
    negative={x for x in names(barred)if x not in flat(allowed)}
    pos=neg=False
    posobjects=set()
    for m in re.finditer(_ACTION+r'(?:만)?\s*가능',allowed):
        act=m[1]
        if act==verb:continue
        # A narrower permission, such as "예약자만 입장 가능",
        # cannot be presented as unrestricted access.
        prefix=re.split(r'[\n,，·ㆍŸ•▪]',allowed[:m.start()])[-1]
        if re.search(r'만|이후|(?:오전|오후)|까지|자$|한정|경우|시$|면$|\d',flat(prefix)):continue
        if act not in flat(barred):posobjects.add(act)
    mixed=False
    reason='원문 표의 할 수 있는 항목과 할 수 없는 항목이 바뀌었어요.'
    clauses=re.split(r'(?<=[다요음함][.!?])\s+|(?<=지만)[,，]?\s+|(?<=있고)[,，]?\s+|(?<=없고)[,，]?\s+|(?<=있으며)\s+|(?<=없으며)\s+',body)
    for raw in clauses:
        t=flat(raw)
        if not t:continue
        truth=bool(any(k in t for k in positive))
        false=bool(any(k in t for k in negative))
        # The exception to a full closure may use its own action, e.g.
        # returning loaned objects during a period of suspension.
        blanket=bool(re.search(r'전체.{0,8}(?:이용불가|금지|중단)',flat(barred)) and
                     re.search(r'(시설(?:과|및|도|을|이용)|전체시설|모든시설|서비스(?:도|는|를))',t)and
                     not truth and re.search(r'전체|모든|전면',flat(body)))
        if blanket:false=True
        main=re.findall(verb+r'(?:은|는|을|를|이|가|도)?('+_YES+'|'+_NO+')',t)
        if main:
            if not(truth or false)or truth and false or re.search('않|제외|빼고|말고|아니|때만|경우|목적|가능성|수도있|있진|없진|때에는|수없을',t):
                mixed=True;continue
            for flag in main:
                if bool(re.fullmatch(_YES,flag))!=truth:return set(),[reason]
            if truth:pos=True
            if false:neg=True
        for act in posobjects:
            # Requires the actual printed action and an explicit affirmative
            # predicate. Mere mention cannot supply a missing polarity.
            who=re.search(re.escape(act)+r'(?!기|대|처|실|함|구|관)(?:은|는|을|를|이|가|만|도)?([^,.!?]{0,18}?)('+_YES+'|'+_NO+')',t)
            if not who:continue
            between=who[1]
            if between and not re.fullmatch(r'[가-힣]{2,14}(?:기|대|함|처|구|실|창구|관)(?:에서|로|으로|에)',between):continue
            if between and between.rstrip('에서로으')not in flat(allowed):continue
            if re.search(r'아니|않|말고|다만|신분증|예외|경우|수도|가능성|수없을|(?:있는|없는|인지|한)지|물어보|여부|문의|(?<=있)다며|(?<=있)다고',t):continue
            route=re.search(r'([가-힣]{2,12}(?:기|대|함|처|구|실|창구|관))(?:에서|로|으로|에)\s*'+act+r'(?:해|할|하)',raw)
            if route and route[1] not in flat(allowed):continue
            if re.fullmatch(_NO,who[2]):return set(),[reason]
            if not false:pos=True
    if pos and neg and not mixed:return {(verb,'')},[]
    return set(),[]
def roles(src,text):
    """Positive duty of an organisation and bar on an individual."""
    a,b=flat(src),flat(text)
    if not re.search('개인(?:은|이)?(?:직접)?(?:신청|접수|지원)(?:이|은)?불가',a):return set(),[]
    matches=list(re.finditer(r'(개인)(?:은|이)?(?:직접)?(신청|접수|지원)(?:은|이)?불가',a))
    seen=set()
    for v in matches:
        act=v[2]
        if not re.search(r'(기관|담당자|단체|학교|관리자)(?:만|에서만|이|가|은|는|에서|을통해)?'+act+r'(?:이|은)?(?:가능|할수있)',a):continue
        if re.search(r'개인(?:은|이|도|의)?(?:직접)?'+act+r'(?:은|이|도)?(?:할수있|가능|하실수있|하세)',b):
            return set(),['개인이 직접 할 수 없는 일을 할 수 있다고 설명했어요.']
        if re.search(r'(?:대신|개인이아닌|아니라|대리|할수도|않아도|안해도|라면|아니면|개인사업자|불가피|예외|일부가능)',b):continue
        if not re.search('개인(?:은|이|도)?(?:직접)?'+act+r'(?:은|이)?(?:할수없|불가|안돼|할수는없|못해)',b):continue
        for role in ['기관','담당자','단체','학교','관리자']:
            if role not in a:continue
            if re.search(role+r'(?:이|가|만|는|은|에서만|에서|을통해)'+act+r'(?:을|를)?(?:해야|해요|할수있|가능)',b) or re.search(act+r'(?:은|는).{0,24}'+role+r'(?:에서|가|이|만)(?:해야|해요|하세)',b):
                if re.search(role+r'(?:은|는|이|가|만|에서|에서만)?'+act+r'(?:이|은)?(?:불가|할수없|안돼|금지)',a+b):continue
                if re.search(role+r'(?:및|과|와)?(?:[가-힣]{2,5})?(?:에서만|만)?'+act+r'(?:가능|할수있)',a):seen.add((act,''))
    return seen,[]
