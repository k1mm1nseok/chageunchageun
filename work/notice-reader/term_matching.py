"""Exact Korean term boundaries; no semantic or eligibility inference."""
import re

from functools import lru_cache

@lru_cache(maxsize=8192)
def _pattern(alias):
    token=r'\s*'.join(re.escape(c) for c in alias if not c.isspace())
    return re.compile(r'(?<![가-힣a-zA-Z0-9])'+token+r'(?:은|는|이|가|을|를|의|에|에서|으로|로|으로만|로만|까지|부터|에는|에서도|에게|에게는|께|께서|께서는|께서도|에게서|에게도|로부터|으로부터|로서는|으로서는|로도|으로도|로서|으로서|과는|와는|에도|에서는|에서만|에서의|에만|까지는|까지도|까지만|으로는|로는|이라도|에게만|마다|이나마|들이|들은|들을|들의|들에게|들만|와|과|란|이란|나|이나|도|만|이어야|여야|이면서|인|인 경우|이에요|예요|입니다|이므로|이라면|해요|해서|하세요|했어요|했습니다|해\s*야|하\s*여야|하며|하고|하는|하지|하면|하거나|할|한|하여|합니다|한다|한테|한테서|만큼|라서|라면|이어도|여도|이며|이고|이고요|이라고|라고|이거나|이다|하시면|하시는|하시기|하여야|되어|되기|되는|되면|해야만|하신|하시려면|하실|하면서|했습니다만|하셔야|하시고|하지는|하셔야만)?(?=$|[^\w])') if token else None

# A PDF heading like "신 청 기 간" is one label, not several words.
# Never bridge lines, table gaps, or adjacent ordinary mixed-length words.
SPACED_LABEL=re.compile(r'(?<![가-힣A-Za-z0-9])[가-힣](?:[ \u00a0][가-힣]){2,}(?![가-힣A-Za-z0-9])')
def lexical_text(text):
    return SPACED_LABEL.sub(lambda m:''.join(m[0].split()),text)

def matches_term(text,aliases):
    text=lexical_text(text)
    for alias in aliases:
        pattern=_pattern(alias)
        if pattern and pattern.search(text):
            return True
    return False

def context_allowed(text,record):
    compact=re.sub(r'\s+','',text.lower())
    return (all(re.search(p,compact) for p in record.get('required_context_patterns',[]))
        and not any(re.search(p,compact) for p in record.get('excluded_context_patterns',[])))


# A sense must be supported next to the word. Do not borrow a cue from another
# paragraph, a previous sentence or an unrelated list item in the same passage.
_SEGMENT = re.compile(r'[\n!?。;]|(?<=[다요음함])\.(?=\s|$)')
_SENSES = {
    '공부': (r'공적장부|공적기록|지적|부동산|건축물|대장|토지|등기|등재|등록면적|지목',r'열심히|학습|학교|학년|독서|배우|교과|시험|공부방'),
    '공포': (r'조례|법률|시행|법규|시행령|부칙|규칙|의회|관보',r'불안|위협|무서|두려|영화|체험|증상'),
    '공모': (r'경진|참여|참가|모집|심사|선정|출품|지원사업|사업자|시상|신청|작품|제안|응모',r'범행|공범|주식|상장|공모채|공모가|투자|주주|채권|범죄|형사'),
    '사의': (r'감사|표합|노고|깊은|드립니다|심심한',r'퇴사|사직|사임|의사|표명|임기'),
    '수수': (r'금품|뇌물|비위|부패|대가|알선|향응',r'수수료|사탕수수|찰수수|옥수수|농작물'),
    '본인부담금':(r'진료|약국|외래|치료비|병원비|의료비',r'건강보험료|소득|보조금|사업비|기준중위'),
    '소요':(r'시간|분|예산|기간|비용|예정|일수',r'범죄|사태|시위|폭동'),
    '주관':(r'주최|기관|행사|운영|대회|축제|담당|부서',r'주관적|느낌|견해|주관식'),
    '공시':(r'정보|공개|관보|지가|가격|공시일|공시시점',r'수험|공무원시험'),
}
# Old records with legitimate dictionary meanings that are ambiguous as
# instructions or loose aliases. None of the raw dictionaries are changed.
_UNSAFE=frozenset(('가출','배치하다','하기','하기하다','시에스,CS','리더십,리더쉽*'))
_SENSES.update({
    '부상':(r'시상|상장|금상|은상|우수상|기념품|수여|상금|입상',r'사고|치료|보험|병원|다친|상해|사망|위험|재해|응급|안전'),
    '보수':(r'급여|임금|연봉|세전|세후|보수액|월급|인건비',r'시설|도로|건물|진보|정비|하자|점검|개수'),
    '연가':(r'휴가|복무|근무|이월|퇴직|휴직|휴가일수',r'노래|음반|시집|연주|행사|작품|공연'),
    '소인':(r'우체국|우편|발송|제출|마감|접수|유효',r'대인|유아|입장료|가격|초등|어린이|요금'),
    '동산':(r'부동산|담보|자산|재산',r'놀이|정원|나들이|꽃|공원'),
    '등본':(r'주민등록|호적|가족관계|전입|주소|가구',r'등기부|건축물|법인|등기사항'),
    '분양':(r'부동산|주택|아파트|입주|청약|토지',r'반려|유기견|식물|입양|강아지|고양이'),
    '복권':(r'자격|파산|사면|선고|선거',r'당첨|로또|판매|기금|행운'),
    '신고':(r'관서|기관|접수|신청|구청|시청|경찰|전화|민원|변경|세액|세금|소득|등록',r'신발을|운동화를|구두를|슬리퍼를|양말을|장화를|속도를|신고걷'),
    '회수':(r'반납|물품|철거|돌려|환수|리콜|수거',r'응시회수|회수제한|횟수|이용회수|출입회수|배수'),
    '이수':(r'학기|강좌|교육|강의|과목|학년|과정|수강|학점',r'이수역|이수동|치수|이수터널'),

    '경정': (r'경정청구|경정결정|세액|과세표준|세무서|신고오류|세금|신고내용|정정|오류|과오납',
           r'경마|경륜|소싸움|레저세|조정경기|보트|경찰|승진|계급|총경|경감|경위'),
    '경감': (r'세금|세액|요금|부담|비용|보험료|감면|벌금|과태료', r'경찰|계급|승진|경위|경정|총경'),
    '서면': (r'서류|작성|계약|제출|통지|접수|신청|요청|동의|증명|심사|질의|의견|답변|보고|안내', r'부산|서면역|서면동|서면로|서면시장|읍면'),
    '보증금': (r'전세|임대|월세|주택|계약|입찰|임차|전월세|이행보증',r'유리병|빈병|빈용기|일회용|플라스틱|음료|재활용|공병'),
    '공기': (r'공사기간|공기연장|공기단축|시공|착공|건설',r'호흡|산소|공기질|미세먼지|환기|오염|청정'),
})
def sense_allowed(term, text, hint=""):
    key=re.sub(r'\s+', '',term or '')
    if key in _UNSAFE:return False
    from sense_guard import eligible
    if not eligible(key,text,hint):return False
    if key=='이하' and re.search(r'(?:[（(]\s*이하|이하\s*[‘“「\x22\x27])',text):
        return False
    if key not in _SENSES:return True
    yes,no=_SENSES[key]
    hits=[re.sub(r'\s+','',part) for part in _SEGMENT.split(text) if matches_term(part,[term])]
    return bool(hits) and all(re.search(yes,p) and not re.search(no,p) for p in hits)

def local_match(record, text):
    term=record.get('term') or record.get('original_example','')
    if record.get('role')=='keep_original_name':return matches_term(text,record.get('aliases') or [term])
    if (term=='신청' and re.search('지원|급여',record.get('explanation',''))) or not sense_allowed(term,text,record.get('explanation')or record.get('easy_explanation')or ''):return False
    aliases=record.get('aliases') or [term]
    return any(matches_term(part,aliases) and context_allowed(part,record)
               for part in _SEGMENT.split(text))
