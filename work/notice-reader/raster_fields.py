"""Recognise PDFs whose printed text is a mixture of fonts and strips.

This is for documents with a sparse numeric layer and many small raster
strips. Never replace a native digit. Only bridge entire printed lines
with the same word skeleton and blank quantity positions. Keep OCR
provenance and exact rectangles, including for qualifying footnotes.
"""
from collections import defaultdict,Counter
import re
from photo_integrity import rect,colleague

def flat(t):return re.sub(r'\s+','',t)
def strips(output):
    grouped=defaultdict(list)
    for line in output.splitlines():
        a=line.split()
        if len(a)<14 or not a[0].isdigit() or a[2]!='image':continue
        try:
            dx,dy=float(a[12]),float(a[13]);w,h=int(a[3])/dx,int(a[4])/dy
            if .028<h<.48 and w>=.055 and min(dx,dy)>=180:
                grouped[int(a[0])].append((a[10],w))
        except (ValueError,OverflowError,ZeroDivisionError):continue
    return {page for page,data in grouped.items()if len(data)>=6 and
        len({v for v,w in data})>=5 and sum(w>.65 for v,w in data)>=2}

def relevant(native):
    n=len(re.findall('[가-힣]',native))
    digits=len(re.findall(r'\d',native))
    # Do not pay the cost of a second OCR on routine image icons.
    if n<18 or n>11000 or digits>max(2,.010*n):return False
    return not digits or bool(re.search(r'년\s+월\s+일|(?:필수|선택|기한|제출|지급|최대|최소|준비|한도|매월|납부|금액|비용).{0,38}\s(?:장|부|원|회|개|명|시간|건)(?![가-힣])',native))

def same(a,b):
    # Spaces and printing variants of mid-line separators may vary.
    # Never discard a decimal point, range sign, negation or comparator.
    return re.sub('[‧ㆍ·•]','·',flat(a))==re.sub('[‧ㆍ·•]','·',flat(b))
def corroborated(item,alt,high=False):
    if not rect(item):return False
    hit=colleague(item,alt)
    if not hit:return False
    b=hit[1]
    score=[v.get('confidence',0)for v in (item,b)]
    if min(score)<.48 or (high and max(score)<.80):return False
    return same(item['text'],b['text'])

def band(item,words):
    x,y,w,h=rect(item)
    local=[v for v in words if abs((v['box'][1]+v['box'][3])/2-y-h/2)<.52*h]
    if any(z['box'][0]<x-.026 or z['box'][2]>x+w+.026 for z in local):return
    return sorted(local,key=lambda v:v['box'][0])

UNIT=r'(?:개월|시간|천원|만원|회분|매|부|장|차|통|개|건|명|세|개월|인|년|일|월|분|회|시간|원|곳|%|점|주)'
def anchored(s,native):
    if re.search(r'[0-9０-９]',native) or len(flat(native))<7 or len(s)>192:return False
    if re.search(r'[-+<>~≤≥≦≧–∼:/]\s*[\d,]+(?:[.]\d+)?\s*'+UNIT,s):return False
    # Discard a numbered *field label* only for alignment. The displayed
    # OCR line retains the field number, separators and native characters.
    after=re.sub(r'^\s*\d{1,2}\s*[.)]\s+','',s)
    if re.search(r'년\s*월\s*일|월\s*일\s*시|시\s*분',native):return False
    if re.search(r'주소|계좌|등록번호|전화|연락처|이메일|주민번호|학번|핸드폰|발행번호|식별번호',after):return False
    digits=re.findall(r'\d+',after)
    if not 1<=len(digits)<=5 or any(len(z)>4 or z[0]=='0' for z in digits):return False
    without=re.sub(r'(?<![\d,.])\d{1,4}(?=\s*'+UNIT+r'(?:\s|$|[,.،)、(]|\b|이상|이하|미만|이내|제출|까지|부터|씩|만|의|을|를))','',after)
    # Punctuation can be printed as a raster font alongside the amount.
    if re.search(r'\d',without) or re.search('[0-9][.]|[0-9],[0-9]',after):return False
    def plain(t):return re.sub(r'[\s(),:：]','',t)
    if plain(without)!=plain(native):return False
    if len(plain(without))<.6*len(flat(s)):return False
    return True

def join(native,words,lines,alt,kept):
    if not words or not alt or len(lines)>750 or len(words)>9000:return native,kept,[],[],[]
    src=native.split('\n');sites=defaultdict(list);added=[];used=[];ch=[];flags=[]
    for i,t in enumerate(src):
        if 7<=len(flat(t))<=192:sites[flat(t)].append(i)
    offered=[];ordered=sorted((v for v in lines if rect(v)),key=lambda v:v['box'][1])
    for j,a in enumerate(ordered):
        if not re.search(r'\d',a['text']) or rect(a)[2]<.225:continue
        row=band(a,words)
        if not row or len(row)<2:continue
        compact=flat(''.join(z['text'] for z in row))
        if len(sites[compact])!=1:continue
        i=sites[compact][0]
        if not anchored(a['text'],src[i]):continue
        if not corroborated(a,alt,True):
            flags.append(dict(box=a['box'],reason='number_disagreement'));continue
        offered.append((i,j))
    counts=Counter(i for i,j in offered)
    for i,j in offered:
        if counts[i]!=1:continue
        a=ordered[j]
        # A separately printed qualification must not be attached to a
        # nearby but different column or a row of a form. It must be a
        # new full-width note, directly below the verified line.
        chain=[];x,y,w,h=rect(a)
        if j+1<len(ordered) and re.match(r'^\s*(?:※|\*|주[:.)]|단[,，]|다만[,，])',ordered[j+1]['text']):
            for b in ordered[j+1:j+6]:
                l,t,width,height=rect(b);p=rect(chain[-1]) if chain else rect(a)
                if (t-p[1]<.65*p[3] or t-p[1]-p[3]>.78*max(height,p[3]) or
                  l<x-.025 or l>x+.085 or l+width>x+w+.045 or width<(.60 if not chain else .24)*w):break
                if band(b,words)!=[] or b not in kept or len(flat(b['text']))<7:break
                chain.append(b)
        if chain:
            follows=ordered[j+1+len(chain):j+2+len(chain)]
            # A footnote with a broken tail or disputed content cannot
            # borrow the authority of the preceding native field.
            if (follows and follows[0]['box'][1]-sum(rect(chain[-1])[1::2])<h*.78 or
                any(not corroborated(z,alt,bool(re.search(r'\d',z['text'])))for z in chain) or
                not any(re.search('필수|이상|이하|경우|단,|제외|예외|제출|포함|기한|의무|금지|해당|준비',z['text'])for z in chain)):
                chain=[]
        group=[a]+chain
        prefix=src[i][:len(src[i])-len(src[i].lstrip())]
        src[i]=prefix+'\n'.join(b['text']for b in group)
        used.extend(group)
        ch.append(dict(line=i+1,box=a['box'],confirmed=True,method='mixed_font',notes=len(chain)))
    if not flags and not used:return native,kept,[],[],[]
    for item in kept+used:
        if item in added or any(v['box']==item.get('box')for v in flags):continue
        if item not in used and item.get('text','').strip() in (':','：'):continue
        added.append(item)
    return '\n'.join(src),added,used,ch,flags
