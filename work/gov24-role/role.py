"""Local classifier for administrative benefit fields. No eligibility decision."""
import re,sys,json,gzip,math,unicodedata,html
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/gov24-role'
LABELS=['지원대상','선정기준','지원내용','신청기한','신청방법','구비서류']
def scrub(s):
    s=unicodedata.normalize('NFKC',html.unescape(s or ''))
    s=re.sub(r'<[^<>]{1,180}>',' ',s)
    s=re.sub(r'(?:https?://|www\.)[^\s<>]+|[\w.+-]+@[\w.-]+|\b[a-zA-Z0-9_-]+(?:\.[a-zA-Z0-9_-]+)*\.(?:kr|com|org|net)(?:/\S*)?', ' 링크 ',s,flags=re.I)
    s=re.sub(r'(?<!\d)(?:\+?82[ .-]?)?(?:0\d{1,3}[-. )]+\d{3,4}[-. ]*\d{4}|1[568]\d{2}-\d{4}|\d{6}[- ]?[1-8]\d{6}|\d{2,6}(-\d{2,8}){2,})\b',' 연락 ',s)
    s=re.sub(r'(?m)^[\t 　]*(?:(?:[○●□■◇◆※＊*▶▷❍◦·ㆍ•▣\-]+|\(?\d{1,2}[.)](?!\d))\s*)+','',s)
    # Remove copied API keys/section captions, but not actual words in prose.
    s=re.sub(r'(?m)^\s*(?:지원\s*(?:대상|내용)|선정\s*기준|신청\s*(?:기한|방법)|구비\s*서류)\s*(?:[:：]|$)',' ',s)
    return re.sub(r'\s+',' ',s).strip()
def clean(s):
    return key(re.sub('[^가-힣a-z0-9]','',re.sub(r'\d+','0',scrub(s).lower())))
def key(s):
    # Suppress repeated lists and templates differing by dates, rates and amounts.
    return re.sub('0+','0',s)
def grams(s):
    return [s[i:i+n] for n in (2,3,4) for i in range(len(s)-n+1)]
def flags(s):
    tags=[]
    for tag,pat in [
        ('기준일',r'기준일|공고일현재|공고일기준|일현재|일기준|신청일기준'),
        ('신청기간',r'(?:신청|접수|모집)(?:기간|시기|기한|일시|마감)|(?:까지|부터)(?:신청|접수)'),
        ('다른 일정',r'사용기간|사용기한|발급기한|납부기간|납부기한|공고기간|공고일|발표|심사일|처리기간|운영시간|휴무|선정일|이용기간|지급일|납기일'),
        ('제한 또는 예외',r'제외|제한|다만|예외|중복|면제|생략|불가(?!피)|할수없|하지않|연장|마감될|소진'),
        ('연락처',r'^문의|^연락|전화번호|콜센터|담당자|^연락$')]:
        if re.search(pat,s):tags.append(tag)
    return tags
def load():
    with gzip.open(OUT/'weights.json.gz','rt',encoding='utf-8') as f:return json.load(f)
def scores(model,text):
    d=Counter(grams(clean(text)))
    w=model['features'];z=list(model['intercept']);s=[0.]*len(z);ss=0.
    for key,n in d.items():
        if key not in w:continue
        idf,*b=w[key];v=(1+math.log(n))*idf
        ss+=v*v
        for j,beta in enumerate(b):s[j]+=beta*v
    if ss:z=[b+v/math.sqrt(ss) for b,v in zip(z,s)]
    return z
def decide(model,text,z):
    s=clean(text);tags=flags(s)
    order=sorted(range(len(z)),key=lambda i:-z[i])
    idx=order[0];name=model['labels'][idx];gap=z[idx]-z[order[1]]
    cut=model['thresholds'][name]
    reason=''
    if len(s)<2 or s in ('문의','기타','링크','연락') or not re.search('[가-힣]',s):reason='정보 부족'
    elif len(tags) and '연락처' in tags:reason='문의 정보 확인'
    elif '다른 일정' in tags or '기준일' in tags:reason='날짜가 가리키는 일 확인'
    elif '제한 또는 예외' in tags:reason='제한이 적용되는 범위 확인'
    elif cut is None or gap<cut:reason='역할 판단 보류'
    return dict(candidate=name,role=None if reason else name,review=reason,tags=tags,margin=round(gap,5))
def predict(model,text):return decide(model,text,scores(model,text))
if __name__=='__main__':
    m=load()
    for text in sys.argv[1:] or sys.stdin:
        print(json.dumps(predict(m,text),ensure_ascii=False))
