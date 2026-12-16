"""Explicit enumerations of parallel labelled money amounts in Korean.
Never infer an omitted unit from another line, column or unrelated field."""
import re
from decimal import Decimal
MONEY_FIELD=r'(?<![가-힣])(?:[가-힣]{0,9}(?:금액|요금|가격|비용|지원금|부담금|수당|이용료|수강료|참가비|입장료|회비))'
PAIR=r'([가-힣]{1,12})[ \t]+(\d{1,6})(?![.\d])'
SERIES=re.compile(MONEY_FIELD+r'[ \t]*[:：]?[ \t]+(?P<seq>(?:'+PAIR+r'[ \t]*[,，][ \t]*){1,9}'+PAIR+r')[ \t]*(?P<unit>만[ \t]*원|원)(?![가-힣]|[ \t]*(?:당|씩|이상|미만|초과|이하))')
UNSAFE=re.compile('금액|기준|연령|횟수|기간|정원|인원|개월|년|인당|월|연간|일당|구간|최대|최소|평균|한도|시간|비율|정도|각각|지원|신청')
def series(text):
    for m in SERIES.finditer(text):
        pairs=re.findall(PAIR,m['seq'])
        if len(set(label for label,n in pairs))!=len(pairs) or any(UNSAFE.search(label) for label,n in pairs):continue
        if any(len(label)==1 for label,n in pairs) and not all(len(label)==1 for label,n in pairs):continue
        yield m,pairs,''.join(m['unit'].split())

def expand(text):
    for m,pairs,unit in reversed(list(series(text))):
        start,end=m.span('seq')
        text=text[:start]+re.sub(r'\d+(?=[ \t]*[,，])',lambda v:v[0]+unit,m['seq'])+text[end:]
    return text

def mismatches(source,answer):
    errors=[]
    for _,pairs,unit in series(source):
        # An amount occurring elsewhere in this same paragraph is not proof.
        # A paraphrase that loses a label requires a label-preserving rewrite.
        for who,amount in pairs:
            rx=r'(?<![가-힣])'+re.escape(who)+r'(?:등학생|학생|학교|반|부)?(?:에게는|에게|의 경우|은|는|이|가|:|：)?\s*(\d+(?:\.\d+)?)\s*(만원|원)'
            values={(Decimal(n),u) for n,u in re.findall(rx,expand(answer))}
            if values!={(Decimal(amount),unit)}:
                errors.append('금액을 대상별로 나눠 확인해 주세요. '+who+' '+amount+unit)
    return errors
