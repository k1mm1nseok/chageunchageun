"""Recover the *printed* lead headline of a release, never its filename.

Large single lines can be split into two units by punctuation. Conversely
a single unit can contain two equally prominent lines of the same title.
Work in first-page geometry, not a guessed lexical suffix. Link both parts
back to their exact text, and prefer abstention to choosing a slogan,
a subtitle or another press item.
"""
import math,re,statistics
from collections import defaultdict

def key(s):return ''.join(s.split())
def text(s):return ' '.join(s.split())
_DATE=re.compile(r'^(?:보도(?:자료|시점|일시|참고자료|설명자료)|배포(?:일시|일자)|언론보도자료|언론배포자료|보도용자료|브리핑자료|자료제공)$')
_APPEND=re.compile(r'^(?:붙임|별첨|붙인자료|참고자료|첨부|별지)(?:[0-9가-힣.()\[\]:ⅠⅡⅢ\-])')
_SKIP=re.compile(r'^(?:[※#○●□■*▲◆•◦△\-–ㆍ]|보도(?:자료|시점|일시|참고자료|설명자료)|배포|담당|취재|전화|제공|부서|공고[0-9]|제[0-9]+호$|https?|www\.)')
_BLOCK=['ocr','ocr_lines','unreadable_page','unresolved_columns','source_quality','incomplete_extraction','extraction_warnings','ambiguous_panel','diagram_context','table_cells','parent_id']
def certified(qseq,j,ix,us,core,keys):
    # Native rows must be a literal interval of the passage. No keyword
    # matching or borrowing a missing fragment from a different column.
    blob=key(''.join(qseq))
    if not 8<=len(blob)<=88:return
    links=[]
    for a,k in ix:
        u=us[k]
        if u.get('kind')not in ('text','section_heading')or any(u.get(t)for t in _BLOCK):break
        q=text(u.get('text',''))
        if not q or u.get('page')!=1 or u['source']!=j:break
        used=''.join(key(v['q']) for v in links)
        remain=blob[len(used):]
        if key(q).startswith(remain):
            if key(q)!=remain:
                # The original heading line MUST end where the layout
                # line ends. No clipping the second half of a sentence.
                head='';parts=[]
                for row in u['text'].splitlines():
                    head+=key(row);parts.append(text(row))
                    if head==remain:break
                if head!=remain:return
                q=text(' '.join(parts))
            links.append(dict(i=a,q=q));break
        if not remain.startswith(key(q)):return
        links.append(dict(i=a,q=q))
        if len(links)>4:return
    if not links or len(links)>4 or ''.join(key(v['q'])for v in links)!=blob:return
    proposed=core.title_from(links,keys,us)
    if not proposed:return
    if key(proposed['text'])!=blob:
        # The normal document front matter gate cuts prose after a heading.
        # Two native sentence units may also occupy exactly the SAME
        # physical headline row. Certify the full row through the same gate
        # as an unsplit line, then map both literal spans independently.
        if len(qseq)!=1 or len(links)!=2:return
        proxy=dict(us[keys[links[0]['i']-1]],text=qseq[0])
        whole=core.title_from([dict(i=1,q=qseq[0])],['row'],{'row':proxy})
        if not whole or key(whole['text'])!=blob:return
        pieces=[core.title_from([c],keys,us) for c in links]
        if any(not a or len(a['spans'])!=1 or key(a['text'])!=key(c['q']) for a,c in zip(pieces,links)):return
        proposed=dict(text=whole['text'],spans=[a['spans'][0]for a in pieces])
    if [(s['id'],key(s['quote']))for s in proposed['spans']]!=[(keys[v['i']-1],key(v['q']))for v in links]:return
    return proposed

def recover(p,keys,us,core,prev):
    if not p or not keys or (prev or {}).get('multiple'):return
    if not re.search('보도|배포|브리핑|자료제공',key(' '.join(a.get('text','')[:400] for a in list(p.values())[:4]))):return
    idx=defaultdict(list)
    for i,k in enumerate(keys,1):
        u=us[k]
        if u.get('page')==1 and u.get('source')in p:idx[u['source']].append((i,k))
    rows=[];mast=[];app=[];size=None
    for j,x in p.items():
        if x.get('page')!=1:continue
        # An undeciphered table cell cannot be a title. An intact,
        # graphically separate masthead can still identify the document
        # type. Never return this row as evidence for the repaired title.
        if any(x.get(k) for k in _BLOCK if k!='extraction_warnings'):continue
        geom=x.get('page_geometry')or{}
        w=geom.get('width');h=geom.get('height')
        if not w or not h or w<=0 or h<=0:continue
        if size and size!=(w,h):return
        size=(w,h)
        for row in x.get('layout_evidence',[]):
            if any(row.get(k) for k in ('origin','parallel_segments','reading_order_inferred')):continue
            b=row.get('bbox')or[]
            if len(b)!=4 or not all(type(v)in (int,float)and math.isfinite(v) for v in b):continue
            l,y,r,d=b
            if not (0<=l<r<=w and 0<=y<d<=h):continue
            q=text(row.get('text',''));s=key(q)
            if not s or s not in key(x.get('text','')):continue
            mid=(l+r)/2/w
            if _APPEND.search(s):app.append((s,j))
            if _DATE.fullmatch(s) and y<.26*h:mast.append((mid,d/h));continue
            if x.get("extraction_warnings") or len(s)<4 or r-l<.12*w:continue
            rows.append((d-y,j,mid,y/h,d/h,q))
    if not size or not mast or len(rows)<4:return
    w,h=size
    centers=[.5]+([.25]if w/h>1.18 else [])
    faces=[]
    for c in centers:
        # Letterhead in the first panel, attachment on the right.
        if not any(abs(a-c)<(.16 if c==.5 else .12) for a,b in mast):continue
        col=[r for r in rows if r[2]<.49 or c==.5]
        if len(col)<4:continue
        base=statistics.median(r[0]for r in col)
        peak=max(r[0]for r in col)
        if peak<max(base*1.30,h*.021):continue
        big=sorted([r for r in col if r[0]>=peak*.935],key=lambda a:a[3])
        if not 1<=len(big)<=3 or len({a[1]for a in big})!=1:continue
        if not any(abs(a-c)<(.16 if c==.5 else .12) and b<=big[0][3]+.004 for a,b in mast):continue
        if any(abs(r[2]-c)>(.082 if c==.5 else .047) or r[4]>.40 or _SKIP.search(key(r[5])) or _APPEND.search(key(r[5])) for r in big):continue
        if any(not -.003<=b[3]-a[4]<=.97*peak/h or abs(a[2]-b[2])>.037 for a,b in zip(big,big[1:])):continue
        j=big[0][1];qs=[r[5]for r in big];s=key(''.join(qs))
        if key(p[j]['text']).count(s)!=1:continue
        if sum(key(x['text']).count(s)for x in p.values() if x.get('page')==1)!=1:continue
        if prev:
            old=key(prev['text'])
            if old==s:return
            # Restore a shortened heading or move off a clearly marked
            # attachment. Never silently override a competing title.
            if not(old and old in s and all(v.get('ref')==j for v in prev.get('spans',[]))):
                if not any(old in t and all(v.get('ref')==a for v in prev.get('spans',[])) for t,a in app):continue
        item=certified(qs,j,idx[j],us,core,keys)
        if item:faces.append(item)
    if len(faces)==1:return faces[0]
