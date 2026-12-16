"""Keep the guiding label consistent with the retained text after a patch.

These are navigational labels. They do not create amounts, eligibility,
deadlines, recipients, obligations or other factual content.
"""
import re
def consistent(row):
    role=row['role'];text=row['text'];t=''.join(text.split())
    if role=='내는 곳':
        anchored=' '.join(z.get('quote','')for z in row.get('spans',[]))
        if re.search('받아가|받을수있|수령|나눠|받으세|찾아가|교부받|받는곳',t) and not re.search('제출|접수|내야|내세|납부|반납|신청|보내|발송|입금|송금',t):
            if re.search(r'배\s*부|수령|지급\s*처|교부|전달|지급\s*장소|지급\s*기관',anchored):return '어디서'
    if not t or row.get('calendar_rows') or row.get('schedule_note'):return role
    if role in ('신청 기간','제출 기한','기간','언제') and not re.search(r'기한|마감|기간|부터|까지|이내|날짜가|날짜는|지난뒤|전날|당일|이후|이전|요일|매주|매월|상시|개시|시간|때까지|\d(?:년|월|일|시|분|[/.]\d)',t):
        if re.search(r'(?:신청|작성|신고|제출|발급|접수)(?:한날|하는날|날짜|일자|일)(?:칸)?(?:을|를|에)?(?:적|기입|기재|쓰|써|표시)',t) and re.search(r'서명|도장|날인|작성|기재',t):
            return '작성할 칸'
    if role=='신청 기간':
        if re.search(r'(?:제안|의견)(?:서)?제출기간',t) and '신청'not in t:return '제출 기한'
        if re.search(r'신청할수있는기준|신청자격|신청요건|신청조건|자격이달라|(?:접수|신청)할수있는사람',t)and not re.search(r'(?:[0-9]월[0-9]+일|[0-9][.][0-9]|신청기간|마감|접수기간|까지|[0-9]시(?!간)|(?:부터|이후|이전)(?:만)?(?:신청|접수)|이내에신청)',t):return '조건'
        if not re.search(r'날짜|[0-9]|다음|전날|기한|기간|마감|때|부터|까지|이전|이후|[가-힣]월|동안|앞두|한해|언제|날|일부터|이내|시점|매일|수시|연중|상시|요일|매주|시작|종료|평일',t):
            if re.search('대상|자격|조건|제외',t):return '대상'
            if '신청'in t:return '신청 방법'
    if role=='제출 기한' and re.search('(?:등록금|회비|보험료|수강료|요금|학비|분담금|대금|수수료|보증금)(?:을|를)?(?:(?:다음|이번|지난)?(?:주|달|날|월말|분기)|[0-9]{1,4}[년월일시분]|기한|마감일|부터|이내|까지|에|안에){0,9}(?:내야|내세|낼수|납부|결제|지불)',t) and not re.search('서류|제출|서식|증명서|사본|영수증|보내야|제시',t):
        return '돈을 낼 때'
    if role=='제출 기한' and not re.search('제출|서류|발송|발급|선발|내야|전송|접수|신청|내세|내지|내면|보내|보고|신고|우편|업로드|서식',t):
        if re.search('등록금|사용료|대금|요금|납부|내는돈|결제',t) and re.search('내야|내세|낼수|납부|결제|지불',t):return '돈을 낼 때'
    if role=='문의'and not re.search(r'문의|상담|전화|연락|질의|담당|안내받|답변|물어|여쭤|[0-9]{3}[-.][0-9]{3,4}|@',t):
        if re.search(r'신청|접수',t) and re.search('누리집|인터넷|홈페이지|방문|우편|온라인',t):return '신청 방법'
        if re.search('설명|내용|이용|확인|열람|모집|신청',t):return '내용'
    return role
