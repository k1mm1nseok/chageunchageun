"""Plain Korean predicates. No imperative, obligation, action or negation is
added by this module. The callers still check the entire result against spans.
Skip names, unclear senses and menu actions. Work one clause at a time."""
import re
# Stem, polite, past, participle, prospective, connective.
_FORMS={
    '내':('내','냈','낸','낼','내'),
    '받':('받아','받았','받은','받을','받아'),
    '보내':('보내','보냈','보낸','보낼','보내'),
    '알리':('알려','알렸','알린','알릴','알려'),
    '적':('적어','적었','적은','적을','적어'),
    '합치':('합쳐','합쳤','합친','합칠','합쳐'),
    '지나':('지나','지났','지난','지날','지나'),
    '살':('살아','살았','산','살','살아'),
    '나누':('나눠','나눴','나눈','나눌','나눠'),
    '고르':('골라','골랐','고른','고를','골라'),
}
def render(base,suffix):
    h,past,part,future,verb=_FORMS[base];consonant=base in ('받','적')
    if suffix.startswith('해'):return h+suffix[1:]
    if suffix.startswith('했'):return past+suffix[1:]
    if suffix=='한':return part
    if suffix=='할':return future
    if suffix=='하여':return verb
    if suffix=='하셔야':return (base[:-1]+'사' if base=='살'else base)+('으'if consonant else '')+'셔야'
    if suffix in ('하세요','하면','하도록','해야','하는','하지','하고','하거나','하므로','하실','하시는','하세요','하더라도','하셔도','하신'):
        if suffix=='해야':return h+'야'
        tail=suffix[1:]
        if consonant and tail.startswith(('면','세','므','셔','실','시','신')):tail='으'+tail
        x=base[:-1]+'사'if base=='살' and tail.startswith(('세','는','셔','실','시','신')) else base
        return x+tail
    return ''
# Only grammatical endings. An office title, e.g. 납부확인서, is not a verb.
_WORD=re.compile(r'(?<![가-힣])(?P<name>제출|납부|수령|송부|발송|통보|기재|합산|경과|거주|분할|선택)(?P<conj>하세요|하시는|하신|하실|하셔야|하셔도|하더라도|하도록|하거나|하므로|하여|하고|하는|한|하면|하지|할|해야|해요|해도|해서|해|했어요|했다면|했지만|했을|했거나)(?=[ .,!?。\n]|$)')
_NEXT=re.compile(r'(?<=[요다][.])(?=\s)|\n')
def safer_verbs(s):
    if not _WORD.search(s):return s
    def one(m):
        w,ending=m['name'],m['conj']
        left=_NEXT.split(s[:m.start()])[-1]
        right=_NEXT.split(s[m.end():])[0]
        # Changing the final verb in a coordination may orphan the other noun.
        if re.search(r'[·ㆍ‧/／&+]\s*$|[가-힣]{2,6}\s*및\s*$',left) or right.startswith((' 회사',' 기관',' 부서',' 업무',' 서비스',' 사업',' 장소',' 창구',' 양식',' 목록',' 양식',' 방법',' 기한',' 날인',' 사람 명단')):return m[0]
        if re.search(r'(?:메뉴|입력란|항목|동의란|눌러|선택란|누르|클릭|버튼|라고 쓰|이라고 적)',left[-35:]+right[:20]):return m[0]
        nearby=left[-75:]
        v=None
        if w=='제출' and re.search(r'서류|찰서|원서|증명|신청서|동의서|신고서|신분증|증빙|원본|사본|문서|계획서|양식|구비|이력서|자료|확인서|인증서|영수증|서식|파일|청구서|증거|증거물|증서|받은 것|사유서|출력물|서약서|증표|작품|사진|견적서|명단|증권',nearby):
            if not re.search('다시\\s+내|내는\\s+것|내고\\s+|납부|수수료|비용|온라인제출|제출해야\\s*하는\\s*경우',nearby) and not re.search('음성|표결|의견을',nearby):v='내'
        if w=='납부' and re.search(r'돈|세금|요금|비용|임대료|[가-힣](?:료|세|비|금)|금액|원(?:을|까지|씩|만|도|이상|이하)?\s|청구서',nearby):
            if not re.search('증명|영수증|서류|고지서|신청서',nearby[-14:]):v='내'
        if w=='수령' and re.search('우편|직접|본인|대리|상금|상품|결과|통지|고지|안내|카드|이용권|물품|제공|비용|지원금|급여|자격증|증서|배부|선물|증명서',nearby):
            if not re.search('받아\\s*$|대신\\s*받|수령한\\s*후',nearby[-10:]):v='받'
        if w in ('송부','발송')and re.search('전송|메시지|편지|우편|등기|번호|문자|연락|자료|파일|주소|이메일|메일|팩스|온라인|통지서|통보서|신청서|고지|서류|안내문',nearby):v='보내'
        if w=='통보' and re.search('결과|알림|안내|통지|선정|취소|탈락|개별|전화|문자|합격|불합격|메일|직접|본인|대상자|변경|연락',nearby):v='알리'
        if w=='기재'and re.search('주소|기록|전화|성명|이름|기간|사유|내용|이력|신청서|정보|신고서|동의서|연락처|양식|근무|번호|계좌|날짜|칸|사항',nearby):v='적'
        if w=='합산' and re.search('금액|비용|시간|점수|기간|액수|소득|수입|일수|횟수|실적|성적|총액|재산|자산|월급|배우자|가구원|급여',nearby) and not re.search('다시 합|합산액|합계',nearby):v='합치'
        if w=='경과'and re.search(r'\d+\s*(?:일|개월|분|달|년|시간|주)(?:이|가|을|를|도)?\s*$',nearby)and not re.search('을\\s*$|를\\s*$',nearby):v='지나'
        if w=='거주' and re.search(r'(?:에서|에|에는|에서만|에도)\s*(?:직접\s+|실제(?:로)?\s+|계속\s+)?$',nearby) and not re.search(r'해외|비거주자|거주자|거주기간|거주 의무|의무 거주|주소를 두고',nearby) and ending!='하셔야':v='살'
        if w=='분할' and re.search('회|개월|차례|나눠 내|번에|걸쳐',nearby) and right.lstrip().startswith(('납부','지급','내','받','나눠')):v='나누'
        if w=='선택' and re.search('둘 중|중 하나|중 한 가지|가운데|중에서',nearby):v='고르'
        if v:
            if w=='제출' and re.search(r'(?:방문|이메일|팩스|무인|우편|우체국|온라인|오프라인|서면|방문접수|택배|현장|파일|대리|전자|등기|디지털|인터넷|비대면|일괄|수기|재방문|현금)\s*$',nearby):
                return m[0]
            if w=='제출' and re.search('(?:이메일|메일|팩스|전자우편|우편|등기)(?:으로|로)\\s*$',nearby):v='보내'
            if w=='제출' and re.search('(?<!하여)해\\s*$',nearby):return m[0]
            if w=='분할' and ending not in ('해','해서','하여','하고'):return m[0]
            proposal=render(v,ending)
            if proposal and not (re.search(r'(?:직접 )?대신 (?:내|받아|적어)[ ]*$',nearby)or right.startswith((' 주체',' 주관',' 수단'))):return proposal
        return m[0]
    value=_WORD.sub(one,s)
    value=re.sub(r'돈을 냈는지는 (?:납부한|낸) (다음 날|다음날)',r'돈을 낸 기록은 \1',value)
    return value
def plain(s):
    # Street/office jurisdiction means the responsible office, never nearest.
    s=re.sub(r'(?<![가-힣])((?:사업장|토지|농지|주택|학교|건물|공장|근무지|등록지|부동산|재산|시설))\s*소재지를\s*관할하는\s+',r'\1이 있는 곳을 담당하는 ',s)
    s=re.sub(r'(?<![가-힣])농지이 있는 곳',r'농지가 있는 곳',s)
    s=re.sub(r'(?<![가-힣])(토지|학교|근무지|등록지)이 있는 곳',r'\1가 있는 곳',s)
    s=re.sub(r'(?<![가-힣])((?:주민등록(?:표)?상\s*)?주소지|거주지|사업장|등록지|근무지|주소)(를|을)\s*관할하는\s+',r'\1\2 담당하는 ',s)
    s=re.sub(r'(?<![가-힣/·])(?<!직접 )방문\s+제출(?=해야|하세요|할\s|해요|하면|하고|한\s|하는\s|했|하거나|하여|해서|해도|하지|하시)',r'직접 가서 제출',s) if not re.search(r'(?:또는|혹은|이나|거나|와|과|나|및|/|[·,])\s*방문\s*제출',s) else s
    s=re.sub(r'(?<![가-힣])(작성|선택|준비|압축|복사|저장)해\s+제출(?=해야|하세요|할\s|해요|하면)',r'\1해서 제출',s)
    s=re.sub(r'(?<![가-힣])((?:\d{4}년\s*)?\d{1,2}월\s*\d{1,2}일)\s+공고일\s*현재(?= )',r'공고가 난 \1을 기준으로',s)
    s=re.sub(r'(?<![가-힣])공고일\s*현재(?=[, ]|$)',r'공고가 난 날을 기준으로',s)
    s=re.sub(r'(?<![가-힣])공고일\s*기준으로(?!는)',r'공고가 난 날을 기준으로',s)
    s=re.sub(r'(?<![가-힣])소정의\s*양식(을|에|이|으로)',r'정해진 양식\1',s)
    s=re.sub(r'(?<![가-힣])(\S{1,12}(?:을|를))\s+(?:전부\s+)?구비해야\s+해요[.]',lambda m:m[1]+(' 모두' if '전부' in m[0] else '')+' 준비해야 해요.',s)
    s=re.sub(r'(?<![가-힣])부담해야\s*하는\s*금액인\s*본인부담금','직접 내야 하는 돈인 본인부담금',s)
    return re.sub(r'(?<![가-힣])개별 (?=알려|알리|보내|받아|받을)', '따로 ', safer_verbs(s))

def complexity(t,hard):
    """Keep long *sentences* and unresolved jargon, not the length of a
    paragraph of simple sentences. Lists of names are not rewrite targets."""
    from expression_bank import PROTECTED
    bare=PROTECTED.sub(' ',t)
    long=any(len(x)>=72 and re.search('경우|관련|연계|대상|통해|지원|여부|위하여|따라|이며|하고|한 뒤|거나|으로|하며|지만|있는|는데|\\s시\\s|해야|하면|에서|까지|신청|는 |이고|다면|이면서',x)
             or len(x)>=102 for x in re.split(r'(?<=[요다죠함][.?!])(?:\s|$)',bare))
    labels=[]
    for x in hard:
        if x=='열거':
            # A chain of actions calls for unpacking. Proper names and
            # a list of form titles cannot simply be substituted away.
            if not long and not re.search(r'(?:납부|등록|운영|접수|지급|보관|처리|심사|응시|회수|배정|수령|지원|납입|조회|검사|참가|선정|제출|확인|신청|접수|제공|수집|이용|통지|발급|발송|제작|작성|전송|승인)[·ㆍ‧]',bare):continue
        if x=='사본' and re.search('복사한|복사해|복사본|사본\\(복사',bare):continue
        if x in ('출품','출품작') and re.search('공모전에\\s*낸|공모전에\\s*내는|작품을 내',bare):continue
        if x=='납부'and not re.search('납부(?!서|기록표|필증|확인서|증명서|자번호|고지서)',bare):continue
        labels.append(x)
    ordering=bool(re.search(r'(?<![가-힣])(?:구비|귀속|수반|담보|자부담|수임인|위임인|기산|면책|기표|일괄|차감|배상|배분|집행|체류자격|환수|발급처|수취인|피부양자|부양가족|가구원|합산액|시행일|시행령|결격|접수순|감면|안분|산정|공제|이첩|재원|수익자|제척|제외사유|과세표준)(?:액|자|기준|일|을|를|이|가|의|된|한|하고|는|은|에|와|과|하면|해야|할|해|$|\s)',bare)
                  and not re.search('뜻|말해요|예를 들|다시 말|쉽게 말|란 |즉,|이를 |말하는 |말합니다|말이에요|빼는|말해요|이런|하는 거예요|라고 해요',bare))
    return (labels or (['전문 표현']if ordering else [])),long
