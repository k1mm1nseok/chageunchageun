"""One printed date line may be split between a PDF font and a raster year.

For an existing OCR supplement only. A native date with any digit, a date
in prose or an unlabeled, ambiguous blank stays untouched. Confirm the year
with two complete page readings and a tight independent crop pass. Keep
the original box, confidence, and the OCR warning on the owning line.
"""
from __future__ import annotations
from collections import Counter
import json,math,re,struct,subprocess,time
from raster_fields import flat,rect,corroborated

_TAG=re.compile(r'^(?:(?:\d{1,2}[.)]\s*)?([가-힣 ]{2,22})\s*[:：]?\s*)?((?:19|20)\d\d)년(?:\s*월\s*일)?$')
_BLANK=re.compile(r'([가-힣]{0,14})년월일$')
def locate(item,words):
    box=rect(item)
    m=_TAG.fullmatch(item.get('text','').strip())
    if not m or not box or item.get('alternate_disagrees'):return
    x,y,w,h=box
    if not .004<h<.043 or not .03<w<.8:return
    label=flat(m[1]or'')
    if label and not (re.search(r'(?:일자|날짜|년월일|월일|완료일|신청일|발급일|출력일|서명일|작성일|신고일|계약일|기준일|접수일|신청|접수|제출|신고|발급|작성|방문)$',label)and '월'in m[0]):return
    if re.search('기한|마감|출생|예시|생년|기간|까지|시작|변경|유효|예정|이후|이전|번호',label):return
    row=sorted([v for v in words if abs((v['box'][1]+v['box'][3])/2-y-h/2)<.52*h],
               key=lambda v:v['box'][0])
    if not 3<=len(row)<=13 or [v['text']for v in row[-3:]]!=['년','월','일']:return
    key=flat(''.join(v['text']for v in row))
    if not _BLANK.fullmatch(key)or key!=label+'년월일':return
    b,c,d=(q['box']for q in row[-3:])
    if not (x<row[0]['box'][0]+.007 and .003<b[2]-b[0]<.063 and
            .7*h < b[3]-b[1] < 1.5*h and b[2]+.006<c[0]<c[2]<d[0]-.006 and
            d[2]-b[0]<.45 and all(z['box'][2]<=q['box'][0]+.001 for z,q in zip(row,row[1:]))):return
    end=d[2]if '월'in m[0]else b[2]
    if abs(x+w-end)>.012 or b[0]-x<1.4*(b[2]-b[0]):return
    if label and b[0]-row[-4]['box'][2]<1.75*(b[2]-b[0]):return
    if not label and b[0]-x>4*(b[2]-b[0]):return
    return key,m[2],b

def reader(path,page,directory,binary,deadline):
    def check(b,year,n):
        try:
            def budget():
                left=deadline-time.monotonic()
                if left<.8:raise TimeoutError()
                return min(6,left)
            with (directory/f'ocr-{page}.png').open('rb')as inp:
                header=inp.read(24)
            if header[:8]!=b'\x89PNG\r\n\x1a\n':return False
            w,h=struct.unpack('>II',header[16:24])
            if min(w,h)<256 or max(w,h)>4300:return False
            scale=3328/max(w,h);w*=scale;h*=scale
            x,t,r,u=b;cw=r-x;ch=u-t
            left=int((x-2.67*cw)*w);top=int((t-.45*ch)*h)
            right=int((r+.65*cw)*w);bottom=int((u+.45*ch)*h)
            if not(0<left<right<=w and 0<top<bottom<=h):return False
            dest=directory/f'year-{page}-{n}'
            subprocess.run(['pdftoppm','-f',str(page),'-l',str(page),'-singlefile','-scale-to','3328',
                           '-x',str(left),'-y',str(top),'-W',str(right-left),'-H',str(bottom-top),
                           '-png',str(path),str(dest)],check=True,capture_output=True,timeout=budget())
            a=json.loads(subprocess.run([str(binary),str(dest)+'.png'],check=True,capture_output=True,timeout=budget()).stdout)['lines']
            return len(a)==1 and a[0].get('confidence',0)>=.80 and flat(a[0]['text'])==year+'년'
        except (IndexError,KeyError,TypeError,ValueError,AttributeError,struct.error,OSError,subprocess.SubprocessError):
            return False
    return check

def attach(native,words,good,alt,verify):
    keep=(native,good,[],[])
    if not alt or not words or len(good)>360 or len(words)>7000:return keep
    source=native.split('\n')
    blank=[flat(s)for s in source]
    if not any(_BLANK.fullmatch(b)for b in blank):return keep
    offered=[]
    for j,item in enumerate(good):
        hit=locate(item,words)
        if not hit or blank.count(hit[0])!=1:continue
        offered.append((blank.index(hit[0]),j,hit))
    if not 1<=len(offered)<=4:return keep
    counts=Counter(i for i,*_ in offered)
    kept=good[:];moved=[];changes=[]
    for i,j,(label,year,b) in offered:
        item=good[j]
        if counts[i]!=1 or not corroborated(item,alt)or not verify(b,year,j):continue
        old=source[i];lead=old[:len(old)-len(old.lstrip())]
        # Keep native spacing across the remaining blank month/day cells.
        if label=='년월일':
            src=lead+year+old.lstrip()
            if item['text'].strip()not in src:continue
        else:src=lead+item['text'].strip()
        source[i]=src
        val=dict(item,year_row=src.strip())
        kept[j]=val;moved.append(val)
        changes.append(dict(line=i+1,box=item['box'],method='form_year',confirmed=True,checks=3))
    return '\n'.join(source),kept,moved,changes
