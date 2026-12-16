"""Recover shifted font baselines in prose, never guess a number.

Some PDF exports paint Korean characters and other glyphs at slightly
different vertical positions. One extractor then serializes the two
fonts one after the other. Require the same characters in the same order
in each font stream, an exact partition of source passages, agreement of
the physical words and the glyph transcript, and independent lines.
Store the original serialized text and exact positions for every change.
"""
import re
from collections import Counter,defaultdict
from source_bands import safe

def flat(t):return ''.join(t.split())
KR=re.compile(r'[가-힣ㄱ-ㅎㅏ-ㅣ□○●◎△▲▽▼■◇◆※▶☞]')
DIGIT=re.compile(r'\d+(?:[,.]\d+)*')
FORBIDDEN=re.compile(r'[\x00-\x08\x0e-\x1f\u202a-\u202e]|[=≤≥±<>]|[\-\+]\s*\d|\d\s*[–-]\s*\d')
START=re.compile(r'^[ㅇ○●□■◎◆▶]\s+\S')
NEW=re.compile(r'^([ㅇ○●□■◎◆▶※△▸*✓\-]|[가-힣0-9]{1,3}[.)]\s|[①-⑳])')
def eligible(raw,visible):
    raw=raw.strip()
    if not 6<=len(flat(visible))<=170 or len(KR.findall(visible))<5:return False
    if FORBIDDEN.search(visible)or re.search(r'https?://|www\.|@',visible):return False
    if flat(raw)==flat(visible):return False
    if DIGIT.findall(raw)!=DIGIT.findall(visible):return False
    k=''.join(KR.findall(visible))
    other=KR.sub('',flat(visible))
    if not other or not re.search(r'[0-9A-Za-z(),.‘’]',other):return False
    if flat(raw)not in(k+other,other+k):return False
    # No orphaned number, inferred sign, or change from one amount to
    # another. A list or a table full of numbers is never a sentence.
    if len(DIGIT.findall(visible))>9:return False
    for m in DIGIT.finditer(visible):
        before=visible[:m.start()].rstrip()
        after=visible[m.end():].lstrip()
        if re.match(r'(?:억원?|만원|천원|원|백만|만|년|월|일|시|분|초|회|호|주|세|순위|차|시간|곳|명|개|학기|학년|부|쪽|점|배|팀|인|건|권|개월|종|장|%|대|차례|차수|개소|구간|등급|단계|kg|㎞|km|㎡|~\s*\d)',after):continue
        if before.endswith('제')and re.match('조|항|호',after):continue
        return False
    return True
def single(row,rows,width,height):
    if any(row.get(k) for k in ('parallel_segments','reading_order_inferred','origin')):return False
    a,b,c,d=row['bbox']
    if not (.07*width<=c-a<=width and 4<d-b<.075*height and a>=0 and c<=width+1):return False
    for other in rows:
        if row is other:continue
        _,t,_,u=other['bbox']
        if min(d,u)-max(b,t)>.18*min(d-b,u-t):return False
    return True
def partition(records,rows):
    # Allow a passage to occupy several physical lines, never borrow
    # characters from a neighbor. Preserve unambiguous prefix/suffix lines.
    j=0;out=[]
    for k,q in records:
        s=q['text']
        size=len(flat(s));start=j
        if not size:return
        while j<len(rows) and size>0:
            size-=len(flat(rows[j]['text']));j+=1
        if size:return
        part=rows[start:j]
        if Counter(flat(s))!=Counter(''.join(flat(z['text'])for z in part)):return
        out.append((k,q,part))
    if j==len(rows):return out
def project(original,lines):
    blocks=[v for v in original.splitlines()if flat(v)]
    j=0;out=[];fixed=[]
    for row in lines:
        candidate=row['text'];size=len(flat(candidate));start=j
        while j<len(blocks)and size>0:
            size-=len(flat(blocks[j]));j+=1
        if size:return
        native='\n'.join(blocks[start:j])
        if flat(native)==flat(candidate):out.append(native);continue
        if not eligible(native,candidate):return
        fixed.append(candidate);out.append(candidate)
    if not fixed or j!=len(blocks):return
    return '\n'.join(out),fixed
def vertical(q,part,prev,width):
    if NEW.match(q['text'].lstrip()):return False
    if any(z.get('parallel_segments')for z in part):return False
    x,y,r,b=prev[-1]['bbox']
    a,t,c,d=part[0]['bbox']
    st=prev[0]['bbox'][0]
    if not (.78*(b-y)<=d-t<=1.23*(b-y) and -.1*(b-y)<=t-b<=.84*(b-y)):return False
    if not (st-.02*width<=a<=st+.10*width and r>.68*width):return False
    if len(prev)>1 and abs(a-prev[-1]['bbox'][0])>.032*width:return False
    return True
def recover(records,layout,reading):
    if layout.get('column_plan'):return
    rows=layout.get('lines',[])
    width=layout.get('width');height=layout.get('height')
    if not safe([0,0,width,height]) or not 4<=len(rows)<=165:return
    if any(not safe(r.get('bbox'))or not flat(r['text'])for r in rows):return
    if [flat(v['text'])for v in rows]!=[flat(t)for t in reading if flat(t)]:return
    def allowed(row):
        if not single(row,rows,width,height):return False
        a,t,r,b=row['bbox']
        for box in layout.get('embedded_panels',[]):
            if not isinstance(box,(tuple,list)) or len(box)!=4:return False
            x,y,w,h=box
            if not all(isinstance(n,(int,float))and 0<=n<=1 for n in box):return False
            if (x+w)*width>a and x*width<r and (y+h)*height>t and y*height<b:return False
        return True
    plan=partition(records,rows)
    if not plan:return
    candidates={}
    for k,q,part in plan:
        if len(part)>7:continue
        if any(not allowed(v)for v in part):continue
        if data:=project(q['text'],part):candidates[k]=data
    # The same two-layer defect must recur independently on this page.
    if sum(bool(re.search(r'\d',v))for _,fixes in candidates.values()for v in fixes)<2:return
    counts=Counter(flat(r['text'])for r in rows)
    out={};cursor=0
    while cursor<len(plan):
        k,q,part=plan[cursor];cursor+=1
        if k not in candidates or any(counts[flat(v['text'])]!=1 for v in part):
            out[k]=q;continue
        lines=candidates[k][0];blocks=[dict(id=k,raw=q['text'])];used=list(part)
        # Reassemble continuation lines under the same printed bullet.
        # Stop at any new entry, visible gap or uncertain arrangement.
        if START.match(lines):
            while cursor<len(plan)and len(used)<7:
                label,f,fpart=plan[cursor]
                if any(name not in ('text','page')for name in f):break
                if not vertical(f,fpart,used,width):break
                if any(not allowed(z)or counts[flat(z['text'])]!=1 for z in fpart):break
                if label in candidates:fresh=candidates[label][0]
                elif flat(f['text'])==''.join(flat(z['text'])for z in fpart):fresh=f['text']
                else:break
                if len(fresh)+len(lines)>400 or NEW.match(fresh.lstrip()):break
                used+=fpart;blocks.append(dict(id=label,raw=f['text']))
                lines+='\n'+fresh;cursor+=1
        out[k]=dict(q,text=lines,native_baselines=dict(parts=blocks,lines=used))
    if Counter(flat(''.join(q['text']for _,q in records)))!=Counter(flat(''.join(q['text']for q in out.values()))):return
    return out
def restore(passages,objects):
    bypage=defaultdict(list);registry=defaultdict(list)
    for k,q in passages.items():bypage[q['page']].append((k,q))
    for record in objects:registry[record.get('page')].append(record)
    changes={};replaced=set()
    for n,records in bypage.items():
        if any(any(q.get(w)for w in ('ocr','ocr_lines','column','print_span','unreadable_page','incomplete_extraction',
              'ambiguous_panel','layout_role','supplemental_image','unresolved_columns'))for k,q in records):continue
        if any(q.get('kind')not in ('layout_lines','reading_lines') and not (
              q.get('warning') and not any(q.get(k) for k in ('rows','cells','columns'))) for q in registry[n]):continue
        l=[v for v in registry[n]if v.get('kind')=='layout_lines']
        r=[v for v in registry[n]if v.get('kind')=='reading_lines']
        if len(l)!=1 or len(r)!=1:continue
        alt=recover(records,l[0],r[0]['lines'])
        if alt:
            changes.update(alt);replaced.update(k for k,q in records if k not in alt)
    return {k:changes.get(k,q)for k,q in passages.items()if k not in replaced}
