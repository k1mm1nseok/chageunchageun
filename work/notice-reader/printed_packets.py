"""A bullet is one unit of evidence, including its indented qualifications.

A multi-page guide can contain a long two-column list under a single
printed caption. Do not validate the contents as one indivisible sentence,
or send both the interleaved plain copy and the same physical cells.
"""
from collections import defaultdict,Counter
import re
import cell_transcript as ct
from cell_transcript import tight
from source_bands import safe
_TITLE=re.compile(r'제출(?:해야할|할|대상|해야하는|하실|구비)?(?:서류|자료|목록|문서)|구비서류|신청서류|증빙(?:자료|서류)|(?:준비|필요|첨부|지참|추가|참고)서류|준비물|지참물|첨부파일')
_BAD=re.compile(r'불필요|미제출|내지않|해당없|못할|[?？]|예시|작성례|아님|아닌|반환(?:여부|방법)|미비')
_POINT=re.compile(r'^([⦁•●■◆○▣▶‣・·⁃◦□▪➊-➓①-⑳❶-❿]|\d{1,2}[.)])\s*(\S.*)')
_NEW=re.compile(r'^[-*※▶○◎☞□◆●▼▲◇▣▢]|^\d+[)]\s')
def caption(t):return _TITLE.search(tight(t)) and len(tight(t))<=39 and not _BAD.search(tight(t))
def groups(text):
    entries=[];marks=[]
    for t in (line.strip()for line in text.splitlines()):
        if not t:continue
        m=_POINT.fullmatch(t)
        if m:
            entries.append([t]);marks.append(m[1])
        elif entries:
            if _NEW.search(t):
                if not (t.startswith('-') and re.search(r'(?:증빙|확인|첨부|증명|입증|제출|구비)서류$|예시[):]?$|등$',tight(entries[-1][0])) and re.search('증|서|원본|사본|등$',t)):return
                if re.search('단,|다만|불가|이하|이상|이내|해당|전체|기한|마감|주의|예외|경우',t):return
            entries[-1].append(t)
        else:return
    if not 3<=len(entries)<=32:return
    if marks[0][0].isdigit() and marks[0][-1] in (')','.'):
        if marks!=[str(j)+marks[0][-1] for j in range(1,len(marks)+1)]:return
    elif len(marks[0])==1 and marks[0] in ('①','❶','➊'):
        if marks!=[chr(ord(marks[0])+j)for j in range(len(marks))]:return
    elif len(set(marks))!=1 or marks[0].isnumeric():return
    packed=['\n'.join(x)for x in entries]
    if len({tight(t)for t in packed})!=len(packed)or any(not 4<=len(tight(s))<=230 for s in packed):return
    if any(re.search(r'^(?:해당서류|위의|위서류|상기|단,|다만|또는|혹은|이중|아래|유의|주의|참고|필히|예외)',tight(_POINT.fullmatch(x[0])[2]))for x in entries):return
    if any(re.search(r'(?:중(?:택[일12]|하나|한가지)|(?:일괄|모두|전부)제출|택[일12]|하나를선택)$',tight(t))for t in packed):return
    if tight(''.join(packed))!=tight(text):return
    return packed
def in_cell(rect,c):
    if not safe(rect):return False
    x,y,r,b=rect;a,t,z,d=c
    return a-1<=x and r<=z+1 and t-1<=y and b<=d+1
def align(p,cell):
    lookup=defaultdict(list)
    for z in p.get('layout_evidence',[]):
        if not in_cell(z.get('bbox'),cell['bbox'])or z.get('origin')or z.get('reading_order_inferred'):continue
        if z not in lookup[tight(z['text'])]:lookup[tight(z['text'])].append(z)
    result=[]
    for line in cell['text'].splitlines():
        if not tight(line):continue
        entries=lookup[tight(line)]
        if len(entries)!=1:return
        result.append(entries[0])
    if any(a['bbox'][1]>=b['bbox'][1]for a,b in zip(result,result[1:])):return
    return result
def extract(ref,p):
    if not ct.eligible(p) or p.get('grid_ref')or p.get('article')or p.get('verified_reading_band'):return
    cells=p.get('layout_cells',[])
    if len(cells)!=2 or any(not safe(c.get('bbox')) or not c.get('text')for c in cells):return
    side,block=sorted(cells,key=lambda x:x['bbox'][0])
    a,y,x,b=side['bbox'];l,t,r,d=block['bbox']
    if not (abs(y-t)<1 and abs(d-b)<1 and abs(l-x)<1 and (x-a)<.83*(r-l) and
            49<=len(tight(block['text']))<=1250 and caption(side['text'])):return
    geometry=p['page_geometry']
    w,h=geometry.get('width') or 0,geometry.get('height') or 0
    if not (0<=a<x<=w and 0<=l<r<=w and 0<=y<b<=h and 0<=t<d<=h):return
    parts=groups(block['text'])
    if not parts:return
    raw=p.get('text','').strip()
    # A caption may sit above the two cells. Do not absorb a footnote,
    # nearby instruction, table title from another section, or side text.
    heading=None
    if not ct.same([p],cells):
        title,_,rest=raw.partition('\n')
        if not caption(title) or not ct.same([dict(text=rest)],cells):return
        boxes=[z for z in p.get('layout_evidence',[])if safe(z.get('bbox'))and z['bbox'][3]<=y+.4 and tight(z['text'])==tight(title)]
        if len(boxes)!=1 or boxes[0].get('parallel_segments')or boxes[0].get('origin'):return
        heading=dict(source=ref,page=p['page'],kind='section_heading',text=title,layout_evidence=boxes)
    lines=align(p,block);meta=align(p,side)
    if not lines or not meta:return
    starts={tight(e.splitlines()[0])for e in parts}
    marked=[z for z in lines if tight(z['text']) in starts]
    if len(marked)!=len(parts)or max(z['bbox'][0]for z in marked)-min(z['bbox'][0]for z in marked)>5:return
    packet={};owner=ref+':cell0'
    if heading:packet[ref+':listheading']=heading
    packet[owner]=dict(source=ref,page=p['page'],kind='layout_cell',text=side['text'],layout_evidence=meta,
                         bbox=side['bbox'],header_relationships_inferred=False,verified_band=True)
    index=0
    for j,item in enumerate(parts,1):
        end=index+len(item.splitlines());boxes=lines[index:end]
        if not boxes or tight(item)!=tight(''.join(b['text']for b in boxes)):return
        if any(v['bbox'][0]<boxes[0]['bbox'][0]-2 for v in boxes[1:]):return
        if any(v['text'].strip().startswith('-') and v['bbox'][0]<=boxes[0]['bbox'][0]+1 for v in boxes[1:]):return
        index=end
        packet[ref+':entry'+str(j)]=dict(source=ref,page=p['page'],kind='layout_cell',text=item,
                 layout_evidence=boxes,header_relationships_inferred=False,verified_band=True,
                 packet_label=side['text'],packet_head=owner,packet_index=j,packet_count=len(parts),
                 bbox=[min(z['bbox'][i]for z in boxes)for i in (0,1)]+[max(z['bbox'][i]for z in boxes)for i in (2,3)])
    if index!=len(lines) or Counter(tight(''.join(z['text']for z in packet.values())))!=Counter(tight(raw)):return
    return packet
def packets(units):
    bins=defaultdict(list)
    for k,u in units.items():
        if 'packet_head'in u:bins[u['packet_head']].append(k)
    for head,keys in bins.items():
        if head not in units or len(keys)!=units[keys[0]].get('packet_count'):continue
        if any(units[k]['source']!=units[head]['source'] or units[k].get('packet_index')!=n for n,k in enumerate(keys,1)):continue
        yield head,keys
def prompt(data,units,index,active):
    ledger=[]
    for head,rows in packets(units):
        entries=[index[k]for k in rows if k in active and index.get(k)]
        if entries:ledger.append(dict(표시=units[head]['text'],머리말=index.get(head,[]) if head in active else [],항목=entries))
    if ledger:
        data['서류목록']=dict(묶음=ledger,정리='같은 때 필요한 서류는 모아서 알려 준다. 여러 항목을 합치더라도 뒤쪽 목록을 빼지 않는다. 각 서류의 발급 기한, 기간, 대상과 가릴 정보가 다른 서류에 붙지 않도록 한다. 선택지와 예외는 해당 항목에 붙인다. 다른 단계에만 필요한 서류는 분리한다.')
