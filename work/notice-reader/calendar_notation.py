"""Calendar spans whose final dots are omitted in public tables.
Only convert both ends together after reading a time label or weekday.
This function never rewrites a displayed quote or supplies a missing year.
"""
from datetime import date
import re
_MONTH=re.compile(r'(?<![\d.,])((?:19|20)\d{2})\.[ \t]+(0?[1-9]|1[012])[ \t]*월(?=\s|[.·~(）)]|중|말|초|분|부터|까지|에|의|$)')
_HAN=re.compile(r'(?<![\d.,])(0?[1-9]|1[012])[ \t]*月')
_LABEL=re.compile(r'(?:[가-힣]{0,8}(?:기간|일정|시기|기한|기일|접수일|시행일|발급일|납부일|신청일|운영일|예정일|납기)|모집|수강신청|방문접수|인터넷접수)(?:은|는|중|변경전|변경후|당초|연장|예정|기존|종전|변경|추가|신규|최초|기한){0,2}[:：]?$')
_BLOCK=re.compile(r'세율|요율|이자|금리|비율|한도|곱하기|금액|점수|가산점|비용|사이즈|환율|인상률|소득|무게|요금|계수|인원|대출|평점|[××=ⓧ/＋+%]')
_DAY=r'(0?[1-9]|1[012])[ \t]*\.[ \t]*(0?[1-9]|[12]\d|3[01])([.]?)([ \t]*\([월화수목금토일](?:요일)?\))?'
_RANGE=re.compile(r'(?<![\d.,/])'+_DAY+r'([ \t]*[~∼～][ \t]*)'+_DAY+r'(?![\d./])')
def corroborated(text):
    if '月' in text:text=_HAN.sub(r'\1월',text)
    if '월' in text:text=_MONTH.sub(r'\1년 \2월',text)
    def substitute(m):
        m1,d1,_,w1,mid,m2,d2,_,w2=m.groups()
        try:
            a=date(2000,int(m1),int(d1))
            b=date(2000,int(m2),int(d2))
        except ValueError:return m[0]
        left=text[max(m.start()-40,0):m.start()].rsplit('\n',1)[-1]
        left=re.sub(r'[ \t]','',left)
        right=text[m.end():m.end()+23].split('\n',1)[0].lstrip()
        if re.match(r'(?:[.,]?\d|[%％℃㎍×xX]|만?원|천원|억원|억|톤|㎞|개|인분|kg|cm|점|배|명|세|개월|일간|시간|년|이하|미만|초과|이상|등급|단계|학점|분기|%p)',right,re.I):return m[0]
        # Leave a preceding YYYY. or YY. for the full year parser.
        if re.search(r"\d\.$",left) or _BLOCK.search(left[-11:]):return m[0]
        if not w1 and not w2:
            if not _LABEL.search(left):return m[0]
            if right and not re.match(r'^(?:부터|까지|동안|사이|중|평일|마감|신청|접수|제출|운영|기간|예정|연장|에|로|입니다|이에요|이며|이고|[、,;:。]|[(][^0-9]{0,12}[)])',right):return m[0]
            if a>b and (int(m1)<10 or int(m2)>3):return m[0]
        return f'{m1}월 {d1}일{w1 or ""}{mid}{m2}월 {d2}일{w2 or ""}'
    if '~' in text or '∼' in text or '～' in text:
        return _RANGE.sub(substitute,text)
    return text
