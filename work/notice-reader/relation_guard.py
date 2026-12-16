"""Validate final, localized edits against the same source for both reading paths.

No provider requests. No basis for deleting rows or freeing citations. A
failed change cannot erase, demote or replace any part of the old response.
"""
import re
from condition_language import tight,clean,changed,direction,printed_declaration,request_deadline,parallel_limit
from event_edges import pass_checks,certify

BAD_LINKS=('unreadable_page','source_quality','unresolved_columns','ocr','incomplete_extraction','ambiguous_panel','diagram_context','source_missing')
def safe(u):
    return isinstance(u,dict)and not any(u.get(k)for k in BAD_LINKS)
def text(v):return v.get('text','')
def boundary(a,b):
    return all(a.get(k)==b.get(k)for k in ('page','column','article','section_owner','form_owner','list_ref','parent_id','panel_heading','layout_quality'))
def compatible(q):
    return (q.get('state')=='generated'and q.get('relation','plain')=='plain' and
       not any(q.get(k)for k in ('confirmation','coverage_warning','details','semantic_blocks','source_facts','typed_fields','missing_explanation','scope','linked_rule','table_rows','original_rows','meaning_uncertainty','source_quality'))and
       (not q.get('reading_structure')or q['reading_structure']==dict(lead=text(q),details=[],relation='plain')))
def propose(s,src):
    if not s or len(s)>1100 or sum(map(len,src))>5100:return s,[]
    v,reasons=changed(s,src)
    for f,tag in ((direction,'named_direction'),(printed_declaration,'printed_declaration'),(parallel_limit,'provider')):
        updated=f(v,src)
        if updated and updated!=v:v=updated;reasons.append(tag)
    return v,reasons
def sealed_cell(u,z):
    # A vertical caption can interrupt the stream even though it is in
    # a separate physical rectangle. Check that each printed line of
    # this same cell is present, in order, at a single source location.
    if u.get('kind')!='layout_cell'or not u.get('bbox'):return False
    a=[q for q in z.get('layout_cells',[])if q.get('bbox')==u['bbox']]
    if len(a)!=1 or tight(text(a[0]))!=tight(text(u)):return False
    source=tight(text(z));end=0
    blocks=[tight(v)for v in re.split(r'\n(?=\s*[○◦●])',text(a[0])) if tight(v)]
    if len(blocks)<2 or any(len(v)<7 for v in blocks):return False
    for chunk in blocks:
        start=source.find(chunk,end)
        if start<end or source.count(chunk)!=1:return False
        if end and start>end:
            split=source[end:start];l,t,r,b=u['bbox']
            if not re.fullmatch(r'유의사항|안내사항|참고|참고사항|주의사항|알림|참조|확인사항|비고|구분|기타',split):return False
            def beside(v):
                if tight(text(v))!=split or not v.get('bbox'):return False
                x,y,w,d=v['bbox']
                return (abs(t-y)<1 and abs(b-d)<1)and min(abs(l-w),abs(r-x))<1
            if sum(beside(q)for q in z['layout_cells'])!=1:return False
        end=start+len(chunk)
    return True

def literal_links(ids,units,result):
    ps=result.get('passages')or{}
    for k in ids:
        u=units.get(k)
        if not safe(u):return False
        z=ps.get(u.get('source'))
        if not z or z.get('page')!=u.get('page')or not safe(z) or not tight(text(u)):return False
        if tight(text(u))not in tight(text(z))and not sealed_cell(u,z):return False
    return True
def precedes(k,units,keys,pos):
    if k not in pos or pos[k]==0 or units[k].get('kind')!='text':return
    p=keys[pos[k]-1];u=units[p]
    if not safe(u)or u.get('kind')!='text':return
    if boundary(u,units[k]):return p
    # The exact same printed ordinal continues an unfinished qualifier.
    v=units[k]
    left=re.match(r'^([①-⑳])',text(u))
    if (not left or not text(v).startswith(left[1])or not u.get('list_ref') or v.get('list_ref')or
        u.get('source')!=v.get('source')or not boundary(dict(u,list_ref=None),v)):return
    if not re.search('(?:서비스|사업|제도) 중$',clean(text(u))):return
    a,b=u.get('layout_evidence',[]),v.get('layout_evidence',[])
    if len(a)!=1 or len(b)!=1:return
    c,d=a[0],b[0]
    if any(t.get('parallel_segments') or t.get('reading_order_inferred')for t in (c,d)):return
    x,y,r,z=c['bbox'];X,Y,R,Z=d['bbox']
    if abs(X-x)<=2 and y<Y and Y-z<=.6*(z-y)and r>X and R>x:return p
def prior_exclusion(k,units,keys,pos):
    # A list note may explicitly name the programmes on the next page.
    # Require the exclusion heading, every intervening list line and an
    # unambiguous end mark. A nearby mention alone cannot supply the ban.
    s=units[k];source=s.get('page',0)
    if s.get('kind')!='text'or not re.match(r'^[·ㆍ]\s*중복\s*(수혜|지원|수급)\s*사업명\s*[:：]',text(s)):return
    chain=[];last=source
    for i in range(pos[k]-1,max(-1,pos[k]-7),-1):
        u=units[keys[i]]
        if (not safe(u)or u.get('kind')not in ('text','section_heading')or source-u.get('page',0) not in (0,1)or
            last-u.get('page',0)not in(0,1)or any(u.get(a)!=s.get(a)for a in ('column','section_owner','form_owner','article','list_ref'))):return
        q=tight(text(u))
        if re.fullmatch(r'[○□▪●]?(?:신청|지원|수혜|수급)?제외대상[(]중복(지원|수급|수혜)불가[)]',q):
            if chain:return [keys[i]]+chain
            return
        if not re.match(r'^[-•]\S{4,155}(?:자|가구|사람|기관|단체|사업)$',q) or re.search(r'불가|가능|예외|제외|단,|해당없음',q):return
        chain.insert(0,keys[i]);last=u['page']

def exact(old,new):
    return re.findall(r'\d+',old)==re.findall(r'\d+',new)
def protected(r):
    return any(r.get(k)for k in ('subject','scope_disputed','nav_table','when_needed','field_witness','notation_proof','original_rows','situation','printed_request','row_units','reviewed_bundle','structured_proof','subject_key','semantic_blocks'))
def body(result,units,keys,core,log):
    pos={k:i for i,k in enumerate(keys)}
    for j,block in enumerate(result.get('items',[])):
        for i,c in enumerate(block.get('clauses',[])):
            if not compatible(c)or c.get('context_ids'):continue
            ids=list(c.get('fact_ids',[]));old=text(c)
            if not ids or any(k not in pos or not safe(units[k])for k in ids):continue
            src=[text(units[k])for k in ids]
            if tight(''.join(src))!=tight(c.get('unit_evidence','')):continue
            new,why=propose(old,src)
            if not why and len(ids)==1 and (prev:=precedes(ids[0],units,keys,pos)):
                pair=[text(units[prev])]+src
                extension=request_deadline(old,*pair)
                reader=parallel_limit(old,pair)
                if extension or reader:
                    src=pair;ids.insert(0,prev);new=extension or reader
                    why=['permission'if extension else'provider']
            if not why and len(ids)==1 and re.fullmatch(r'중복\s*(수혜|지원|수급)\s*대상\s*사업은.+',old):
                prev=prior_exclusion(ids[0],units,keys,pos)
                if prev:
                    revised,checks=changed(old,[text(units[p])for p in prev]+src)
                    if checks==['exclusive_programs']:
                        new=revised;why=checks;ids=prev+ids;src=[text(units[p])for p in ids]
            if not why or old==new:continue
            joined='\n'.join(src)
            note=dict(path=['detail',j,i],before=old,after=new,reasons=why,units=ids,ok=False)
            log.append(note)
            if not exact(old,new)or not literal_links(ids,units,result):note['stop']='address';continue
            if not pass_checks(new,joined,core):note['stop']='verification';continue
            links=list(dict.fromkeys(units[k]['source']for k in ids))
            updated=dict(c,text=new,unit_evidence=joined,sources=links,direct_sources=links,context_ids=[a for a in ids if a not in c['fact_ids']])
            if c.get('reading_structure'):updated['reading_structure']=dict(c['reading_structure'],lead=new)
            if any(n.get('term') and n['term']not in new for n in c.get('reading_notes',[])):
                updated['reading_notes']=[n for n in c['reading_notes']if n.get('term','')in new]
            block['clauses'][i]=updated
            note['ok']=True
def primary(rows,units,keys,core,log):
    for j,row in enumerate(rows):
        e=row.get('spans',[])
        ids=[z.get('id') for z in e];s=text(row)
        if not ids or protected(row)or not all(k in keys and safe(units.get(k))for k in ids):continue
        new,why=propose(s,[v['quote'] for v in e])
        if not why or new==s:continue
        note=dict(path=['core',j],before=s,after=new,reasons=why,units=ids,ok=False);log.append(note)
        if not exact(s,new)or not certify(core,units,keys,row,new):note['stop']='verification';continue
        item=dict(row,text=new)
        if 'printed_declaration'in why and item['role']in ('할 일','작성할 칸','작성 방법'):item['role']='내용'
        rows[j]=item;note['ok']=True
def apply(result,rows,units,keys,core):
    log=[]
    # Copy the two mutable containers before attempting the bundle.
    # An exception must leave both views at their last good version.
    work=list(rows)
    clone=dict(result,items=[dict(it,clauses=list(it.get('clauses',[])))for it in result.get('items',[])])
    try:
        primary(work,units,keys,core,log)
        body(clone,units,keys,core,log)
    except (ValueError,KeyError,IndexError,TypeError,AttributeError,ArithmeticError)as exc:
        return [dict(ok=False,stop='transaction',error=type(exc).__name__)]
    if any(q['ok']for q in log):
        rows[:]=work
        for old,group in zip(result.get('items',[]),clone['items']):
            old['clauses']=group['clauses']
    return log
