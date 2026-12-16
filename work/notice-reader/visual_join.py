"""Repair reading order where the two pieces have physical proof.

Keep Poppler's actual glyphs. Only fill an otherwise empty punctuation row
with a corroborated OCR list. Leave inconclusive or unplaced ink available
as a supplement. No value in this module is inferred from a document topic.
"""
from __future__ import annotations
import re
from collections import Counter
from photo_integrity import rect,colleague

def flat(s):return re.sub(r'[\t \r\n]+','',s)
def _textline(s):
    return flat(s).replace('，',',')
def _gaps(native):
    return [(i,ln)for i,ln in enumerate(native.split('\n')) if re.fullmatch(r'[ \t]*[,，](?:[ \t]+[,，]){1,10}[ \t]*',ln)]
def wants_second_read(native,lines):
    return bool(_gaps(native) and any(l.get('text','').count(',')>=2 for l in lines))

def fill_inline(native,words,lines,alt):
    """Both engines must put a matching list on the same printed baseline.
    Two render sizes must agree on the letters and punctuation. No digital
    or symbol-only field gets rewritten and a bridge never owns a number."""
    if not alt or not lines or not words or len(words)>6600:return native,[],[]
    rows=native.split('\n');gaps=_gaps(native)
    if not gaps or len(gaps)>9:return native,[],[]
    candidates=[]
    for i,ln in gaps:
        if i==0 or not re.search(r'[가-힣]{2,}',rows[i-1]):continue
        n=len(_textline(ln))
        if n<2 or sum(len(_textline(z))==n for _,z in gaps)!=1:continue
        for a in lines:
            s=a['text'].strip()
            if not rect(a) or a.get('confidence',0)<.80 or not 10<=len(s)<=112:continue
            if flat(native).count(flat(s)) or re.search(r'[0-9%:/@\n]|제외|불가|※|예외|다만|없음|할수없',_textline(s)):continue
            parts=_textline(s).split(',')
            if len(parts)!=n+1 or any(not re.search('[가-힣]{2,}',v) for v in parts):continue
            x,y,w,h=a['box']
            if w<.09 or h>.085:continue
            match=colleague(a,alt)
            if not match or match[1].get('confidence',0)<.80 or _textline(match[1]['text'])!=_textline(s):continue
            band=[v for v in words if abs((v['box'][1]+v['box'][3])/2-(y+h/2))<h*.42 and v['box'][2]>=x-.012 and v['box'][0]<=x+w+.012]
            marks=[v for v in band if v['text'] in {',','，'}]
            if len(marks)!=n or len(band)!=n:continue
            # At least one unmistakeable native anchor above this list.
            prev=[v for v in words if 0<(y+h/2)-(v['box'][1]+v['box'][3])/2<2.5*h and
                     v['box'][3]<=y+h*.24 and len(flat(v['text']))>=2 and flat(v['text'])in flat(rows[i-1]) and v['box'][0]<=x+w and x<=v['box'][2]]
            if not prev or min(abs(z['box'][0]-x)for z in prev)>.045:continue
            coords=sorted((v['box'][0]+v['box'][2])/2 for v in marks)
            if any(j>=v for j,v in zip(coords,coords[1:])):continue
            # Distances in the native extraction and on paper must agree.
            off=[j for j,k in enumerate(ln)if k in ',，']
            if n>=3 and any(abs((v-coords[0])/(coords[-1]-coords[0])-(q-off[0])/(off[-1]-off[0]))>.10 for v,q in zip(coords[1:-1],off[1:-1])):continue
            candidates.append((i,a))
    c=Counter(i for i,a in candidates);d=Counter(a['text']for _,a in candidates)
    used=[];changes=[]
    for i,a in candidates:
        if c[i]!=1 or d[a['text']]!=1:continue
        indent=len(rows[i])-len(rows[i].lstrip(' '))
        rows[i]=' '*indent+a['text'].strip()
        used.append(a);changes.append(dict(line=i+1,box=a['box'],marks=_textline(gaps[[z[0]for z in gaps].index(i)][1]),confirmed=True))
    return '\n'.join(rows),used,changes

def _position(v):
    if any(v.get(k) for k in ('table_context','unreadable_page','ocr','column','incomplete_extraction','extraction_warnings','ambiguous_panel','unresolved_columns','independent_column')):return
    raw=v['text'].strip()
    if '\n'in raw or not raw:return
    matches=[a for a in v.get('layout_evidence',[])if flat(a['text'])==flat(raw)]
    if len(matches)!=1 or matches[0].get('parallel_segments'):return
    if any(flat(n)!=flat(raw)for n in v.get('coordinate_reading_lines',[])):return
    box=matches[0].get('bbox')
    if not box or len(box)!=4:return
    x,y,r,b=box
    # A coincidental multiword table-label hit elsewhere on the page is
    # not a continuation line, even if its date also occurs in this prose.
    for el in v.get('layout_cells',[]):
        e=el.get('bbox')
        if not e or not (b<e[1] or y>e[3]):return
    return matches[0]
def _bullet_at_end(v):
    # The last physical line can be the start of a new item in a longer
    # text box. Do not replace or project an earlier line. Every printed
    # letter and the order of its lines must agree with the native layer.
    raw=v['text'].strip().splitlines()
    if len(raw)<2:return
    if not re.match(r'^\s*[○□◆❍●▪◦•▲]\s*[가-힣]',raw[-1]):return
    rows=v.get('layout_evidence',[])
    if len(raw)!=len(rows) or any(a.get('origin')or a.get('reading_order_inferred')or a.get('parallel_segments')or
        flat(a.get('text',''))!=flat(b)or len(a.get('bbox',()))!=4 for a,b in zip(rows,raw)):return
    if any(a['bbox'][3]>b['bbox'][1]+.5 for a,b in zip(rows,rows[1:])):return
    if not all(sum(flat(q)==flat(r) for r in raw)==1 for q in v.get('coordinate_reading_lines',[])):return
    if any(v.get(k)for k in ('layout_cells','grid_ref','layout_role','non_grid_text','print_span','joined_lines')):return
    cut=dict(v,text=raw[-1],layout_evidence=rows[-1:])
    cut.pop('coordinate_reading_lines',None)
    return _position(cut)

def connect_paragraphs(passages):
    """Do not turn an artificial blank line halfway through a word into
    independent eligibility categories. Consecutive baselines, hanging
    indent, margins, type size, a continuing phrase and a final Korean
    predicate are all mandatory."""
    ordered=list(passages.items());i=0;out={}
    while i<len(ordered):
        key,v=ordered[i];i+=1;out[key]=v
        text=v['text'].strip()
        tail=_bullet_at_end(v) if '\n' in text else None
        if tail:text=text.splitlines()[-1].strip()
        if not (re.match(r'^[○□◆❍●▪◦•▲\-]\s*[가-힣]{2}',text)
                and re.search(r'에서$|으로$|에게$|므로$|하기위해$|을$|를$|은$|는$|이나$|거나$|에도$|있는$|없는$|참여|등록|확인|교육|방법|금지|통행|이용|입력|교통|행사|날짜|모집|지원|운영|인해|따라|해당|대상|경우|지역|신청|지정|조건|한해|원인|이유|[0-9]월|대하여|해당하는',flat(text))
                and re.search(r'[가-힣,]$',text)and len(flat(text))>=17):continue
        z=tail or _position(v)
        if not z:continue
        if z.get('reading_order_inferred') or z.get('origin'):continue
        x,y,r,base=z['bbox'];w=v.get('page_geometry',{}).get('width',0)
        h=base-y
        if not (w>0 and r-x>.59*w and h>0):continue
        probes=[];complete=False;left=None
        for j in range(i,min(i+4,len(ordered))):
            k,f=ordered[j]
            if f['page']!=v['page']:break
            mark=_position(f)
            s=f['text'].strip()
            if (not mark or not re.match(r'(?:[가-힣]{2}|[은는을를에와과이로도] +[가-힣]{2}|수\s+(?:있|없))',s)or re.match(r'^(?:붙임|첨부|참고|구분|대상|신청|방법|일시|접수)[ ]*[:：]',s)):break
            if mark.get('reading_order_inferred') or mark.get('origin'):break
            if re.match('위의|다만|단,|예외|참고사항|붙임|부칙|다음과같은',flat(s)):break
            a,t,c,d=mark['bbox']
            if not (.84*h<=d-t<=1.16*h and .52*h<a-x<3.2*h and c<=r+h and 0<=t-base<=1.53*h and (left is None or abs(left-a)<=.4*h)):break
            left=a;base=d
            probes.append((k,f,mark))
            if re.search(r'[가-힣]{2}(?:다|요|임|됨|함)[.。]$',s):
                complete=True;break
            if abs(r-c)>.95*h or re.search(r'[.。!?]$',s):break
        if not complete:continue
        merged=dict(v,text='\n'.join(z['text']for z in [v]+[p for k,p,m in probes]),
            layout_evidence=(v['layout_evidence'] if tail else [z])+[m for k,p,m in probes],joined_lines=1+len(probes))
        # Do not promote a nearby table cell into the repaired paragraph.
        merged.pop('coordinate_reading_lines',None)
        extra=[e for p in [v]+[p for k,p,m in probes]for e in p.get('layout_cells',[])]
        if extra:merged['layout_cells']=extra
        out[key]=merged;i+=len(probes)
    return out
