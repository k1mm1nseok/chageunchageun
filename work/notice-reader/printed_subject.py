"""Bind repeated agenda headings and annexes without transferring facts.

An item name does not authorise an amount or date. The extra quote is added
only after the reader's original evidence has passed. The map is based on
a recurring printed structure, never the document name or the institution.
"""
import re
from collections import defaultdict,Counter
def compact(s):return ''.join(s.split())
def clean(s):return ' '.join(s.split())
def safe(u):return not any(u.get(x) for x in ('source_quality','parent_id','unresolved_columns','column','diagram_context','ocr'))
_ORD=r'(?:([①-⑳])\s*|(?:제\s*)?([1-9]\d?)(?:[.）)]\s*|\s+))'
_NUMBER=re.compile('^'+_ORD+r'([가-힣A-Za-z0-9「【“‘（(\[].{3,77})$')
_LIAISON=re.compile(r'[\[（(【〔<〈]?\s*(?:업무\s*)?(?:담당(?:부서|자|팀)?|문의(?:처|전화)?|연락처|주관(?:부서)?|소관(?:부서)?)\s*(?::|：|☎|\d[0-9\-]{3})')
_ATTACH=re.compile(r'^(?:[<【\[]?\s*(붙임|별첨|첨부|참고\s*자료)\s*([1-9]\d?)[.】\]>]?\s+)(.+)$')
_PAGE=re.compile(r'(?:[.ㆍ·…∙]{2,}\s*)?(?:[pP]\s*\.?\s*\d+(?:\s*[~∼-]\s*\d+)?|\d+\s*쪽)\s*$')
_TOPIC=re.compile(r'사업|안내|공고|프로그램|알림|신청|지원|모집|행사|신고|수요조사|홍보|캠프|교육|이용|공모|채용|개최|임대|이전|허가|인허가|강좌|결과|예고|회원|공급|금융|프로젝트|운영|변경')
_STOP=re.compile(r'^(?:[Ⅰ-Ⅹ]\s*|제\s*\d+\s*[편장절]|[☐□○❍▢]?\s*(?:공통\s*(?:사항|유의|내용|조건)|전\s*사업\s*공통|모든\s*분야|기타\s*사항)\s*$|[가-힣 ]{2,20}(?:과|팀|국|처|본부|위원회|지원실)\s*$)')
def label(u):
    if not safe(u) or u.get('kind') not in ('section_heading','text'):return
    lines=[v.strip()for v in u['text'].splitlines() if v.strip()]
    if not lines:return
    m=_NUMBER.fullmatch(lines[0])
    if not m:return
    name=m[3];sep=_LIAISON.search(name)
    if sep:name=name[:sep.start()].strip()
    if not _TOPIC.search(compact(name))or not 5<=len(compact(name))<=62:return
    if re.search('[:：]|[0-9]년[0-9]*월[0-9]+일|[0-9]시[0-9]분|신청기간$|서류$|유의사항$|[니다요음함][.!]$|접수방법$|신청방법$|신청서$|신청대상$|지원대상$|대상자$|지원내용$|모집기간$|신청자격$|자격요건$|제출기한$',compact(name)):return
    has_contact=bool(sep or len(lines)==2 and _LIAISON.match(lines[1]))
    if len(lines)>1 and (not has_contact or len(lines)>2):return
    return (ord(m[1])-ord('①')+1 if m[1] else int(m[2]),name,has_contact)

def index(units):
    rows=[(k,u) for k,u in units.items()if not u.get('parent_id')]
    if len(rows)<6:return
    # Existing, stronger hierarchy should retain priority.
    if any(v.get('section_owner') for _,v in rows):return
    candidates=[]
    for i,(k,u) in enumerate(rows):
        x=label(u)
        if x:candidates.append((i,k,*x))
    if len(candidates)<2:return
    counts=Counter(compact(v) for _,_,_,v,_ in candidates)
    sections={};take=[];aliases=defaultdict(list);anns=defaultdict(list)
    for j,(i,k,seq,title,contact)in enumerate(candidates):
        before=candidates[j-1][2] if j else 0
        after=candidates[j+1][2] if j+1<len(candidates) else 0
        contact_proof=contact and sum(x[-1] for x in candidates)>=2
        if not contact_proof and not (len(candidates)>=3 and (before+1==seq or seq+1==after)):continue
        if counts[compact(title)]!=1:continue
        base=rows[i][1].get('page')
        end=candidates[j+1][0] if j+1<len(candidates) else len(rows)
        group=[];types=set();ann=[]
        for p,(a,v) in enumerate(rows[i+1:min(end,i+70)]):
            raw=v['text'].strip()
            if not safe(v) or v.get('page') not in (base,base+1) or not raw:break
            if re.fullmatch(r'[-–]\s*\d+\s*[-–]',raw):continue
            first=raw.splitlines()[0].strip()
            link=_ATTACH.fullmatch(first)
            if link:
                page=_PAGE.search(link[3])
                if page:ann.append(((compact(link[1]),link[2]),compact(link[3][:page.start()]).strip('.ㆍ·…∙')))
                break
            if re.match('^(?:붙임|첨부|별첨|별지|서식)[ 0-9]',raw):break
            if _NUMBER.fullmatch(first) or _STOP.match(first):break
            if v.get('page')!=base:break
            if v.get('kind')=='section_heading' and not re.match(r'^[□○❍◦▢]',raw) and not v.get('table_cells'):break
            for field in re.findall(r'(?m)^[ ㆍ□⚫◇○◦●▢❍◆\-▫▪◇]*(?:[가-힣]{1,4})?(기간|방법|대상|절차|장소|내용|일시|시간|서류|지역|조건|자격|기한|접수|일정|요금|금액|인원|규모|혜택|단가|일자|문의)[:：]',compact(first)):types.add(field)
            group.append(a)
        if not group or (not contact_proof and (len(types)<2 or len(group)<2)):continue
        sections[k]=[k]+group
        take.append((k,title,contact_proof,types))
        for key,txt in ann:aliases[key].append((k,txt))
    if len(take)<2:return
    strong=sum(1 for _,_,e,_ in take if e)>=2
    # Multiple repeated, structured fields in matching siblings when
    # an explicit contact line is absent.
    if not strong and (len(take)<3 or len(set.intersection(*(types for _,_,_,types in take)))<2):return
    for k,title,_,_ in take:
        units[k]['printed_subject']=title
        for a in sections[k]:
            units[a]['section_owner']=k
    if not aliases:return
    for i,(a,v) in enumerate(rows):
        if 'section_owner'in v or not safe(v):continue
        first=v['text'].strip().split('\n')[0].strip()
        link=_ATTACH.fullmatch(first)
        if link and not _PAGE.search(link[3]):anns[compact(link[1]),link[2]].append((i,link[3]))
    for key,refs in aliases.items():
        if len(refs)!=1 or len(anns[key])!=1:continue
        k,mentioned=refs[0];pos,t=anns[key][0];title=compact(t)
        # An annex number alone, a conflicting vintage, or a similar
        # topic elsewhere cannot attach a different programme's rules.
        years=set(re.findall(r'(?:19|20)\d\d(?=년)',units[k]['printed_subject']))
        ann_years=set(re.findall(r'(?:19|20)\d\d(?=년)',title))
        if years and ann_years and years!=ann_years:continue
        if len(mentioned)<4 or mentioned not in title:continue
        for j,(a,v)in enumerate(rows[pos:pos+64]):
            if not safe(v)or v.get('section_owner') or v.get('page')!=rows[pos][1]['page']:break
            first=v['text'].strip().split('\n')[0].strip()
            if j and (_ATTACH.fullmatch(first) or label(v) or _STOP.match(first)):break
            v.update(section_owner=k,subject_annex=rows[pos][0])

def roots(keys,units):
    return set(v.get('section_owner') for k in keys if (v:=units.get(k,{}))
               and units.get(v.get('section_owner'),{}).get('printed_subject'))

def ownership_errors(refs,units):
    if len(roots(refs,units))>1:
        return ['서로 다른 주제의 날짜나 조건을 한 항목에 넣었어요. 각각 제목과 근거를 맞춰서 따로 안내하세요.']
    return []

def scope_run(groups,units):
    """Don't let a body correction relabel rows from a neighbouring topic."""
    if not any(u.get('printed_subject') for u in units.values()):return groups
    out=[]
    for g in groups:
        part=[]
        for n in g:
            if part and units[part[-1]].get('section_owner')!=units[n].get('section_owner'):
                out.append(part);part=[]
            part.append(n)
        if part:out.append(part)
    return out

def label_quote(root,units):
    return units[root].get('printed_subject',units[root]['text'])

def arrange(result,units,keys,rows,core):
    """Stable order within every programme, neutral headings for common
    material. The heading alone can never prove another field's text."""
    if not rows:return rows
    ranked={k:n for n,k in enumerate(keys)}
    ordered=defaultdict(list)
    for row in rows:
        refs={s['id'] for s in row['spans']}
        own={units[k].get('section_owner') for k in refs}
        if len(own)!=1:continue
        key=next(iter(own))
        if key not in ranked:continue
        title=label_quote(key,units)
        if not units[key].get('printed_subject'):
            title=re.sub(r'^(?:[①-⑳]|\d+[.)])\s*','',title.strip())
        if len(clean(title))>80:continue
        quoted=core.original_spans([dict(i=ranked[key]+1,q=title)],keys,units)
        if len(quoted)!=1 or quoted[0]['ref'] not in result['passages']:continue
        if not any(s['id']==key and compact(title) in compact(s['quote'])for s in row['spans']):
            row['spans'].extend(quoted)
        row['subject_key']=key
        row['subject']=clean(title)
        ordered[key].append(row)
    if len(ordered)<2:return rows
    named=Counter(items[0]['subject'] for items in ordered.values())
    out=[]
    for later in (False,True):
        portion=[x for x in rows if bool(x.get('when_needed'))==later]
        if later:
            out.extend(portion);continue
        blocks=defaultdict(list);order=[]
        # Print the sections in the document's own order. Within one
        # heading keep the previous reader's action order intact.
        for x in portion:
            k=x.get('subject_key')
            if k in ordered and named[x['subject']]==1:
                rank=ranked[k];x['subject_title']=x['subject']
            else:
                # Untagged items never inherit the preceding programme.
                # One neutral list avoids indistinguishable navigation links.
                rank=len(keys)+1
            if not blocks[rank]:order.append(rank)
            blocks[rank].append(x)
        for rank in sorted(order):out.extend(blocks[rank])
    assert len(out)==len(rows)
    return out

# Numbered captions are sometimes drawn with a custom font. The resulting
# private-use character has NO numerical meaning. Require repeated physical
# topic lines followed by independently marked contacts instead.
_EMBLEM=re.compile(r'^[\ue000-\uf8ff◆●▶❍○◐■▣□◈◎▪◉❑◇◼]\s+(.{5,76})$')
def liaison_heading(u,styles=()):
    if not safe(u)or u.get('kind')not in('section_heading','text'):return
    lines=[q.strip()for q in u['text'].splitlines()if q.strip()]
    if len(lines)<2:return
    if _STOP.fullmatch(lines[0])or re.fullmatch(r'[Ⅰ-ⅩⅪⅫ]+[ .:：]*[가-힣 ]{2,25}',lines[0]):lines=lines[1:]
    if len(lines)<2 or not (m:=_EMBLEM.fullmatch(lines[0])):return
    if not _LIAISON.match(lines[1])or not re.search(r'☏|☎|[0-9]{3}[-.][0-9]{4}',lines[1]):return
    name=clean(m[1]).rstrip('（(').strip()
    if _STOP.match(name)or not re.search(r'[가-힣]{2}',name) or not re.search(r'공모|교육|안내|홍보|지원|모집|조회|신고|제도|신청|접수|현황|알림|등록|사업|운영|캠페인|서비스|행사|이용|실시|조사|변경|참여|접종|방제|발급|접수|통제|안전|수칙|공지|예방|개최',name):return
    if re.search(r'주소|☎|☏|[0-9]{2,4}-[0-9]{4}|[.!?]$|[0-9]월[0-9]일|대상:|에서만|신청방법$|사업내용$|문의사항$',compact(name)):return
    ev=u.get('layout_evidence')or[]
    def line_proof(s,after=None):
        opts=[r for r in ev if compact(r.get('text',''))==compact(s)and not any(r.get(k)for k in ('parallel_segments','reading_order_inferred','origin'))]
        if after:opts=[r for r in opts if len(r.get('bbox',[]))==4 and after[1]<r['bbox'][1]<=after[3]+50]
        if len(opts)==1 and len(opts[0].get('bbox',[]))==4:return opts[0]['bbox']
    a=line_proof(lines[0]);b=line_proof(lines[1],a)
    if not a and lines[0][0]in styles and any(compact(x.get('text',''))==compact(lines[1])for x in ev):
        # Heading may use a different font for a parenthetical qualifier.
        # Retain the full native line only if at least three geometrically
        # confirmed siblings use the same mark and contact caption.
        return name
    if not a or not b or a[1]>=b[1] or b[1]-a[3]>50 or a[3]-a[1]<b[3]-b[1]-1:return
    return name
def liaison_index(units):
    if any(u.get('section_owner')for u in units.values()):return
    seq=[(k,u)for k,u in units.items()if not u.get('parent_id')]
    heads=[(i,k,v)for i,(k,u)in enumerate(seq)if(v:=liaison_heading(u))]
    if len(heads)<2:return
    marks=Counter(next(s.strip()[0]for s in units[k]['text'].splitlines()if _EMBLEM.fullmatch(s.strip())) for _,k,_ in heads)
    styles={x for x,count in marks.items()if count>=3}
    if styles:heads=[(i,k,v)for i,(k,u)in enumerate(seq)if (v:=liaison_heading(u,styles))]
    tally=Counter(compact(name)for _,_,name in heads)
    if sum(n==1 for n in tally.values())<2:return
    for offset,(i,k,title)in enumerate(heads):
        if tally[compact(title)]!=1:continue
        units[k]['printed_subject']=title
        units[k]['section_owner']=k
        nxt=heads[offset+1][0]if offset+1<len(heads)else len(seq)
        for key,u in seq[i+1:nxt]:
            if u['page']!=units[k]['page']or not safe(u)or u.get('section_owner'):break
            t=u['text'].strip()
            if not t:break
            if re.fullmatch(r'[\-–]\s*\d+\s*[\-–]',t):break
            fst=t.splitlines()[0].strip()
            # Never attach a section, uncertain sibling, contact headline
            # or annex to the previous programme by proximity.
            if (_STOP.match(fst)or _EMBLEM.match(fst)or _ATTACH.fullmatch(fst)or
                re.match(r'^(?:목차|붙임|별지|별첨|[Ⅰ-Ⅹ])',fst)or
                any(_LIAISON.match(z.strip())for z in t.splitlines()[1:3])):break
            u['section_owner']=k
