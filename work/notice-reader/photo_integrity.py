"""Do not turn faint glyphs in a diagram into an invented deadline.

This uses a second rasterization with the *same* local OCR engine. Differing
digits, negation or application conditions are not fixed by spelling guesses.
The original image and the affected coordinates stay available to the reader.
"""
from difflib import SequenceMatcher
from pathlib import Path
import json,math,re,subprocess,time

def rect(line):
    v=line.get('box')
    if not isinstance(v,(list,tuple)) or len(v)!=4:return
    if not all(isinstance(a,(int,float)) and math.isfinite(a) for a in v):return
    x,y,w,h=v
    if min(x,y)<-.01 or x+w>1.01 or y+h>1.01 or min(w,h)<=0:return
    return x,y,w,h

def risk(a):
    b=rect(a)
    if not b or not isinstance(a.get("text"),str):return False
    s=a['text'];conf=a.get('confidence',1)
    if not isinstance(conf,(int,float)) or conf>=.70 or len(s)>480:return False
    if (conf<.45 and len(re.findall('[가-힣]',s))>=9):return True
    # Smaller than about 20 px on the long side of the initial raster.
    return bool(b[3]<=.0108 and re.search('[가-힣]',s) and
                (re.search(r'\d|금지|신청|허용|불가|이상|해당|제외|반드시|이용|취소|이내|마감|제한|환불',s)))

def key(t):return re.sub('[^가-힣0-9a-zA-Z%]','',t).lower()
def signatures(t):
    # Preserve order, the decimal point and scale, exempting thousands separators.
    v=re.sub(r'(?<=\d),(?=\d{3}($|\D))','',re.sub(r'\s+','',t))
    qty=tuple(re.findall(r'\d+(?:[.]\d+)?(?:만원|억원|원|개월|시간|명|회|월|분|%|일|주|년|시)?',v))
    scope=tuple(re.findall(r'초과|미만|이상|이하|이내|이후|이전|필수|의무|금지|불가|제외|불허|불가능|않으|않는|않아|안됩|취소|신청|납부|무료|환불|없습|예외',v))
    return qty,scope

def colleague(line,variants):
    x,y,w,h=rect(line);possible=[]
    for other in variants:
        if not isinstance(other,dict) or not rect(other) or not isinstance(other.get('text'),str):continue
        a,b,c,d=other['box']
        if min(h,d)/max(h,d)<.4 or abs((y+h/2)-(b+d/2))>.50*max(d,h):continue
        hor=max(0,min(x+w,a+c)-max(x,a))
        if hor<.81*max(w,c):continue
        score=SequenceMatcher(None,key(line['text']),key(other['text'][:600]),autojunk=False).ratio()
        possible.append((score,other))
    if not possible:return
    possible.sort(key=lambda t:-t[0])
    if len(possible)>1 and possible[0][0]-possible[1][0]<.1:return
    return possible[0]

def compare(primary,other):
    kept=[];hold=[]
    for line in primary:
        if not risk(line):
            kept.append(line);continue
        match=colleague(line,other)
        reason=None
        if match:
            score,second=match
            n,m=signatures(line['text']);n2,m2=signatures(second['text'])
            if n!=n2:reason='number_disagreement'
            elif m!=m2:reason='condition_disagreement'
            elif score<.72 and (n or m or line['confidence']<.45):reason='text_disagreement'
        elif line.get('confidence',1)<.45 and any(signatures(line['text'])):
            reason='weak_unmatched'
        if reason:
            # Never concatenate an unconfirmed reading to a confirmed line.
            # The raw variants are held in memory solely for diagnostics.
            hold.append(dict(box=line['box'],reason=reason,primary=line['text'],
                             alternate=match[1]['text'] if match else None))
        else:kept.append(line)
    return kept,hold

def revisit(pdf_path,page,lines,directory,binary,deadline,*,corroboration=None):
    if corroboration is None and not any(risk(x)for x in lines):return lines,[],False
    prefix=Path(directory)/f'ocr-second-{page}'
    alt=[];ok=False
    try:
        def budget():
            remaining=deadline-time.monotonic()
            if remaining<4.5:raise TimeoutError()
            return min(12,remaining-3)
        # One page at a time. Limit the long side and prevent an extremely
        # large raster or second-pass failure from blocking primary reading.
        subprocess.run(['pdftoppm','-f',str(page),'-l',str(page),'-scale-to','3328','-singlefile','-png',str(pdf_path),str(prefix)],
                       check=True,capture_output=True,timeout=budget())
        result=subprocess.run([str(binary),str(prefix)+'.png'],check=True,capture_output=True,timeout=budget())
        candidate=json.loads(result.stdout)['lines']
        if isinstance(candidate,list) and 0<len(candidate)<=2200:alt=candidate;ok=True
    except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError):pass
    if ok and corroboration is not None:corroboration.extend(alt)
    good,review=compare(lines,alt)
    if ok:
        uncertain=[]
        for row in good:
            if (row.get('confidence',1)<=.55 and rect(row) and len(row.get('text',''))<=50
                and (partner:=colleague(row,alt)) and partner[0]<.86):
                row=dict(row,alternate_disagrees=True)
            uncertain.append(row)
        good=uncertain
    return good,review,ok
