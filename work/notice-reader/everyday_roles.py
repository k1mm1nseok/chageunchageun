"""Turn selected administrative phrases into complete actions.

Call only on unquoted prose. Keep full predicates, time, figures, duties
and uncertainty. Every proposal goes back through the original validators.
"""
import re
B=r'(?<![\w])'
_LABEL=re.compile(r'서류명|항목명|적혀|(?:에|을|를) 표시|누르|클릭|서명란|입력란|체크|신청서의|버튼|메뉴|항목에서|라고 (?:적|쓰)|뜻은|준말|[□☑]')

def reword(s,env,terms):
    if not s or not env or _LABEL.search(s):return s
    if '관내'in env and not re.search('직접관리|관할|관리하는|관리주체|담당하는|관리구역|관리대상|관내부|혈관|도서관내|배관|회관내',env):
        # The location of a site and the authority maintaining it are
        # different facts. Recover only when the object follows 관내 verbatim.
        def district(m):
            place=m[1]
            if '관내'+m[2]not in env:return m[0]
            return (place if place+'관내'in env else '이 지역')+' 안에 있는 '
        s=re.sub(B+r'([가-힣]{1,8}[시군구도읍면])(?:가|이) (?:맡아 )?관리하는 (?=([가-힣]{1,10}(?:학교|구역|주택|하천|시설|도로|통행로)))',district,s)if re.search('장소|구역|시설|소재',env)else s
        s=re.sub(B+r'([가-힣]{1,8}[시군구읍면]) 관내 (?=([가-힣]*)(?:주택|학교|어린이집|도로|아파트|하천|시설|가맹점|업체))',r'\1 안에 있는 ',s)
    if '상주인력' in env and re.search('배치|두어야|근무|확보',env)and not re.search('인력비|고용계약|배치표|책임자|배치계획|명단|상주인력기준',s):
        s=re.sub(B+r'상주\s*인력을 배치(해야|해요|하지|하면|하지는|합니다|하는|하고|하며|하셔야)',
                 lambda m:'현장에 계속 있을 사람을 '+{'해야':'두어야','해요':'둬요','하지':'두지','하면':'두면','하지는':'두지는','합니다':'둡니다','하는':'두는','하고':'두고','하며':'두며','하셔야':'두셔야'}[m[1]],s)
    if '대관자'in env and re.search('시설|전시|공연|예약|청소|이용자|주차|강당',env) and not re.search(r'빌려 (?:쓰|쓴)|대관자[)란]|계약서|명단|연락처|기재|대표자|체육관장',s):
        def hirer(m):
            place=m[1]or'장소'
            return (place+('을'if(ord(place[-1])-44032)%28 else '를')+' 빌려 쓰는 사람'+
                    {'와':'과','는':'은','가':'이','를':'을'}.get(m[2],m[2]))
        s=re.sub(B+r'(?:([가-힣]{0,6}(?:전시실|전시장|공연장|강당|회의실|체육관|시설|운동장|무대|공간|극장|강의실)) )?대관자(와|는|가|를|의|에게|만|도)(?=[\s,.]|$)',hirer,s)
    if '서면' in env and not re.search('읍면|면사무소|서면역|서면로|서면동|서면리|주소',env):
        s=re.sub(B+r'서면으로 (?=제출|동의|답변|신청|통보|통지|보내|안내|접수|확인|알[리려]|작성)','문서로 ',s)
        s=re.sub(B+r'서면으로 게시(?=하|해|됩|되)','글로 적어 게시',s)if not re.search('적어|작성해',s)else s
    if '방면'in env and re.search('정류장|버스|종점|노선|교차로|방향|차로|우회|승차',env) and not re.search('여러 방면|다방면|각 방면|표지판|역명|명칭|노선명',s):
        s=re.sub(r'([가-힣0-9]) 방면(으로|에서|(?=[)）.,]|$))',r'\1 쪽\2',s)
    if '감면'in env and not re.search('세금|소득세|감면율|중복|면제와|과태료|신청서|할인|깎',s):
        s=re.sub(B+r'((?:[가-힣]{1,7}료|요금|비용|수업료)(?:를|을) \d{1,3}(?:\.\d+)?% )감면\s*받(?=을|아요|습니다|고|거나|지|는)',r'\1할인받',s)
    if re.search('환불|반환|환급|등록금|수업료|입학금|납부|납입',env) and not re.search('전액장학|전액 장학|전액면제|잔액확인|환급금|전액을? (?:모두|전부|다 )',s):
        s=re.sub(r'(등록금|입학금|사용료|수업료|수강료|신청비|참가비|이용료) 전액을 (?=돌려받|내[요야거지면세고]|냅니|환불받|환급받)',lambda m:m[1]+('을'if m[1].endswith('금')else '를')+' 모두 ',s)
        s=re.sub(B+r'전액 (?=내[요야거지면세고]|냅니|돌려받|환급받|환불받)','모두 ',s)if '모두'not in s else s
        s=re.sub(r'(수업료|등록금|입학금|수강료|참가비|이용료)([를을] 모두 )환[불급]받',r'\1\2돌려받',s)
    if '방염성능'in env and not re.search('불이|번지|인증서|검사|시험|증명|필증',s):
        s=re.sub(B+r'방염\s*성능이 있는 (?=제품|소재|물품|자재|것)','불이 번지는 것을 늦추거나 막는 ',s)
    if '불법점용'in env and re.search('하천|도로|토지|보도|부지|공원|구역',env)and not re.search('사용료|과태료|문의|신고센터|차지해|사용하는',s):
        s=re.sub(r'(구역|공원|보도|도로|하천|땅|토지|부지)의 불법\s*점용(과|을|이|은|도)(?=\s|[,.]|$)',
                 lambda m:m[1]+('을'if(ord(m[1][-1])-44032)%28 else '를')+' 법에 어긋나게 차지해 쓰는 일'+m[2],s)
    if '건강보험료' in env and '본인부담금'in env and not re.search('본인이 내|자신이 내|직접 내|증명서|영수증|직장가입자|기준표에|산정특례|면제|지원금|체납',s):
        s=re.sub(B+r'건강보험료 본인\s*부담금(?= (?:기준|금액))','본인이 내는 건강보험료',s)if '의 건강보험료'not in s else s
    if '표준주택' in env and re.search('인근주택|주택가격|개별주택',env)and not re.search('기준이 되|대표로|참고하는|설계|모형|종류|대상|가격표',s):
        if re.search(r'(?:같은|비슷한|닮은) 표준주택의 가격',s):
            if not re.search('표준주택이란|표준주택은|표준주택\\(',s):
                s=s.replace('표준주택의 가격','표준주택(집값을 비교할 때 기준이 되는 집)의 가격',1)
        else:
            s=re.sub(r'(^|[.?!] )표준주택(?=의 가격|과 (?:인근|주변))',r'\1집값을 정할 때 기준이 되는 표준주택',s,count=1)
    return s
