"""Local disambiguation for administrative word retrieval.

A dictionary entry can have a legitimate meaning and be the wrong
reading here. Inspect each occurrence near the alias itself. A positive
cue on another line or in another cell cannot supply the sense. A bare
job title is never enough evidence for a verb. Raw card files and
keep-original hints are not edited.
"""
from pathlib import Path
from functools import lru_cache
import re

@lru_cache(maxsize=1)
def rules():
    saved={}
    for r in Path(__file__).with_name('sense_rules.tsv').read_text().splitlines():
        if not r or r.startswith('#'):continue
        k,p,q=r.split('\t')
        if k in saved:raise ValueError('duplicate sense rule')
        saved[k]=(re.compile(p,re.I),re.compile(q,re.I))
    return saved

_SEP=re.compile(r'[\n\t;。?!|]|(?<=[다요음함])[.](?=\s|$)| {5,}')
# Known nominal action words with the same reading in administrative
# shorthand. Ambiguous stems instead require a verb and local evidence.
_NOMINAL=set('날인 소급 환불 양도 환급 파기 통첩 기재 구비 지참 횡령 환산 전재 변별 호명 편철 엄단 차출 쇄도 개소 유예 날조'.split())
_VERB=r'(?:하(?:[가-힣]*)|해(?:서|야|야만|요|도|주|주세요)?|했[가-힣]*|한(?:다|다면|다고|다는|다는지|다고요|다고는|뒤|후|바)?|할(?:까요|지|지도|수|때|경우)?|합(?:니다|니까|시다)|함(?:에|을|과|으로|으로써)?|될(?:까요|지)?|되[가-힣]*|된(?:다|다고|다는|다면|후)?|됐[가-힣]*|됩(?:니다|니까)|됨(?:을|에)?|시켰[가-힣]*|시킨|시키[가-힣]*|당하[가-힣]*|당한|당했[가-힣]*)'
_WORD=r'(?:의|이|만|도|에|에서|을|를|는|은|가|을때|이나|에게|까지|으로|로|나|와|과|란|라면|이란|에는|이며|입니다|인|부터|해야|일|하세요|지만|만으로|에도)?'
_DUAL='이엠에스,EMS'
@lru_cache(maxsize=512)
def pattern(term):
    aliases=term.split(',')
    forms=[]
    if term=='~함을요한다,요하다':
        return re.compile(r'(?:함을 *요한다|(?<![가-힣])요하(?:다|는|고|여|며|므로|지|면|거나))(?=$|[^가-힣a-zA-Z0-9])')
    if term.endswith('하다'):
        head=term[:-2]
        if len(head)<2:return re.compile(r'(?!)')
        forms.append(re.escape(head)+_VERB)
        if head in _NOMINAL:forms.append(re.escape(head)+_WORD)
    else:
        forms=[re.escape(a)+_WORD for a in aliases if len(a)>1]
        if term in {'전역','탈취'}:forms.append(re.escape(term)+_VERB)
    if not forms:return re.compile(r'(?!)')
    return re.compile(r'(?<![가-힣a-zA-Z0-9])(?:'+'|'.join(forms)+r')(?=$|[^가-힣A-Za-z0-9])')

def _ems(gloss):
    if '응급'in gloss and not re.search('전력|에너지|사용량',gloss):
        return re.compile(r'의료|환자|구급|응급|이송|병원'),re.compile(r'국제우편|우체국|국제특급|택배|운송장|난방|전력|에너지|전기|보일러')
    if re.search('전력|에너지|사용량',gloss) and '응급'not in gloss:
        return re.compile(r'에너지|전력|전기량|부하관리|수요관리'),re.compile(r'국제우편|우체국|국제특급|택배|운송장|구급|응급|환자')
    return None

def eligible(key,text,hint=''):
    if key==_DUAL:
        rule=_ems(hint)
        if not rule:return False
    else:rule=rules().get(key)
    if not rule and not key.endswith('하다'):return True
    found=False
    matcher=pattern(key)
    stem=key[:-2]if key.endswith('하다')and key[:-2]not in _NOMINAL else None
    for s in _SEP.split(text):
        if not s:continue
        part=re.sub('[ \u00a0]+',' ',s)
        # Restore spaces between ordinary words. Compact only phrases
        # whose letters were explicitly separated in the dictionary.
        if ',' in key:
            for alias in key.split(','):
                if len(alias)<3 or not re.search('[가-힣]',alias):continue
                part=re.sub(r'(?<![\w])'+r' *'.join(map(re.escape,alias)),alias,part)
        hits=list(matcher.finditer(part))
        # Broad lookup tolerates display spacing. A phrase such as
        # "후 문의" must not borrow the sense of a second real noun.
        if rule and len(key)==2 and re.fullmatch('[가-힣]+',key) and ' ' in part:
            if re.search(r'(?<![가-힣a-zA-Z0-9])'+key[0]+r' +'+key[1]+_WORD+r'(?=$|[^가-힣a-zA-Z0-9])',part):
                return False
        if stem and (re.search(r'(?<![가-힣A-Za-z0-9])'+re.escape(stem)+_WORD+r'(?=$|[^가-힣A-Za-z0-9])',part)):
            return False
        for m in hits:
            if rule:
                pos,neg=rule
                nearby=re.sub(r'\s+','',part[max(0,m.start()-52):m.end()+52])
                if not pos.search(nearby) or neg.search(nearby):return False
            found=True
    return found
