"""Resolve closed interior bands of tables with open outside borders.

Only the PDF's own strokes and glyphs can override the rectangular fallback.
No forward filling: if the internal rule is present (even a fragment), a row
cannot share values. A missing divider alone does not join a value either.
Both a continuous centred inscription *through* the cut and a full-width
top and bottom rule must be proved. Preserve all original coordinates.
"""
import re,math
from statistics import median
def compact(s):return ''.join(s.split())
def continuous(parts,l,r):
    high=l
    for a,b in sorted(parts):
        if a>high+.8:break
        high=max(high,b)
    return high>=r-.8
def matches(s,t):
    # Separate pdfplumber crops can both include a single boundary glyph.
    # No other interpolation, sorting or repair of digits is permitted.
    return s==t or (len(s)==len(t)+1 and any(s[:j]+s[j+1:]==t for j in range(1,len(s)) if s[j]==s[j-1]))
def inscription(page,box,cuts,parts):
    l,y,r,b=box
    patch=page.crop((l+.2,y+.2,r-.2,b-.2))
    if getattr(patch,'images',[]) or getattr(patch,'curves',[]):return
    chars=[c for c in patch.chars if c['text'].strip()]
    if not 3<=len(chars)<=118:return
    if any(len(c['text'])!=1 or c.get('upright') is False or c['x0']<l+.45 or c['x1']>r-.45 or
           c['top']<y+.4 or c['bottom']>b-.4 or c['bottom']<=c['top'] or c['x1']<=c['x0'] for c in chars):return
    size=median(c['bottom']-c['top'] for c in chars)
    mid=median((c['top']+c['bottom'])/2 for c in chars)
    if size<3 or max(abs((c['top']+c['bottom'])/2-mid) for c in chars)>max(.9,size*.18):return
    chars.sort(key=lambda c:c['x0'])
    if abs((chars[0]['x0']+chars[-1]['x1']-l-r)/2)>max(1,size*.56):return
    if any(a['x1']-d['x0']>size*.26 for a,d in zip(chars,chars[1:])):return
    for cut in cuts:
        left=[c for c in chars if c['x1']<cut+.1]
        right=[c for c in chars if c['x0']>cut-.1]
        if not left or not right:return
        if not any(c['x0']<cut-.3<cut+.3<c['x1']for c in chars):
            a,d=left[-1],right[0]
            if d['x0']-a['x1']>max(.3,size*.39):return
            if not (a['text']in '/:~∼(-,·ㆍ/' or d['text']in '/:~∼)-,·ㆍ' or d['x0']-a['x1']<size*.1):return
    text=(patch.extract_text() or '').strip()
    actual=''.join(c['text']for c in chars)
    if not text or '\n'in text or compact(text)!=actual:return
    if not matches(compact(''.join(parts)),actual):return
    return text
def recover(page,head,rows,xs,bands):
    if (not 3<=len(head)<=12 or len(rows)!=len(bands) or not 2<=len(rows)<=90 or
        len(xs)!=len(head)+1 or len({compact(v) for v in head})!=len(head) or
        any(not 1<=len(compact(v))<=70 for v in head) or
        any(len(v)!=len(head) for v in rows) or min(b-a for a,b in zip(xs,xs[1:]))<12):return []
    v=getattr(page,'vertical_edges',[])
    h=getattr(page,'horizontal_edges',[])
    if not v or not h or len(v)+len(h)>11000:return []
    # A table engine can average a rule with an unrelated rule at a
    # nearby height on a different panel. Measure only the local lines.
    def snapped(y):
        nearby=[e for e in h if e['x1']>xs[0] and e['x0']<xs[-1]and abs(e['top']-y)<=2.1]
        hits=[z for z in set(round(e['top'],2)for e in nearby)
            if continuous([(e['x0'],e['x1'])for e in nearby if abs(e['top']-z)<.35],xs[0]+.6,xs[-1]-.6)]
        if not hits or max(hits)-min(hits)>.5:return y
        return median(hits)
    bands=[(snapped(a),snapped(b)) for a,b in bands]
    def ruled(j,lo,hi):
        cuts=[(e['top'],e['bottom'])for e in v if abs(e['x0']-xs[j])<=1.5 and e['bottom']>lo+.8 and e['top']<hi-.8]
        if not cuts:return 0
        return 2 if continuous(cuts,lo+1,hi-1) else 1
    def bound(y,left,right):
        return continuous([(e['x0'],e['x1']) for e in h if abs(e['top']-y)<1.2],left+.6,right-.6)
    divs=[[2]+[ruled(j,y,b) for j in range(1,len(head))]+[2]for y,b in bands]
    res=[]
    for i,((y,b),states)in enumerate(zip(bands,divs)):
        if not 6<b-y<120 or 1 in states or states[1]!=2:continue
        for j in range(1,len(head)-1):
            if states[j]!=2 or states[j+1]!=0:continue
            end=states.index(2,j+1)
            if end-j>4:continue
            if not all(any(0<=k<len(divs) and divs[k][u]==2 for k in (i-1,i+1)) and ruled(u,bands[0][0]-5,bands[0][0])==2 for u in range(j+1,end)):continue
            l,r=xs[j],xs[end]
            if not bound(y,l,r) or not bound(b,l,r):continue
            parts=rows[i][j:end]
            if not (parts[0].strip() and parts[-1].strip()):continue
            text=inscription(page,(l,y,r,b),xs[j+1:end],parts)
            if text:res.append(dict(row=i,first=j,end=end,text=text,raw=parts[:],bbox=[l,y,r,b]))
    return res

def guidance(data,units,numbers,active):
    hints=[]
    for k,ids in numbers.items():
        if not ids or k not in active:continue
        u=units[k]
        if u.get('source_quality')or u.get('ocr'):continue
        for group in u.get('continuous_printed_cells',[]):
            # In abbreviated views the original row must still be fully present.
            labels=[compact(v)for v in group['columns']]
            text=compact(group['value'])
            if any(c not in compact(u['text'])for c in labels)or not text or text not in compact(u['text']):continue
            hints.append(dict(ids=ids,공통인열=group['columns'],같은칸=group['value']))
    if hints:
        data['인쇄된공통칸']=dict(행=hints,적용='같은칸의 문장 전체가 이 행의 공통인열 각각에 적용된다. 각 대상에 공통인 조건, 수치, 범위 전체를 그대로 연결한다. 옆 행은 따로 확인한다. 두 항목을 더하거나 값의 중간에서 나누지 않는다.')
