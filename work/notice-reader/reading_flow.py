"""Keep validated detail in reading order without conflating repeated labels.

A row's printed position belongs to its direct source. Quoted conditions
and captions can support the row, but do not relocate it. Reordering never
changes the claim, its state, its source ids or coverage.
"""
import re,math
from collections import defaultdict,Counter

def flat(s):return ''.join(s.split())
def anchor(c,units):
    return next((k for k in c.get('fact_ids',[])if k in units and not units[k].get('parent_id')),None)

def arrange(items,sections,units):
    rank={k:i for i,k in enumerate(k for k,v in units.items()if not v.get('parent_id'))}
    stream=[];later=[];out=[];titles=[]
    for item in items:
        parts=[]
        for c in item['clauses']:
            index=[rank[k]for k in c.get('fact_ids',[])if k in rank]
            if not index or c.get('missing_explanation'):
                parts.append(c);continue
            a,b=min(index),max(index)
            k=next(k for k in c['fact_ids'] if k in rank and rank[k]==a)
            u=units[k]
            # A multi-page list whose headers, cells and every page
            # have been matched by the catalog parser is one table.
            scope_key=('catalog',u['catalog_scope']) if u.get('catalog_scope') and u.get('printed_row') and u.get('kind')=='table_row' else ('page',u.get('page'))
            scope=(scope_key,u.get('section_owner'),u.get('form_owner'),u.get('article'),u.get('column'))
            stream.append((a,b,scope,item,c))
        if parts:later.append(dict(item,clauses=parts))
    if not stream:return items,sections
    previous=None;edge=-2
    for a,b,scope,item,c in sorted(stream,key=lambda x:x[0]):
        group=(item['group'],item['heading'],item.get('scope',''),scope)
        if a>edge+1 or previous!=group:
            key='section-'+str(len(titles))
            heading=item['heading']
            ref=units[next(k for k in c['fact_ids'] if rank.get(k)==a)]
            owner=ref.get('form_owner')
            if owner and a==b and valid_title(owner,ref.get('form_title',''),units):
                # Only headings are changed; a user can identify the
                # form without confusing two fields with the same name.
                name=ref['form_title']
                if flat(name)not in flat(heading):heading=name+'의 '+heading
            titles.append({'id':key,'title':heading})
            out.append(dict(item,group=key,heading=heading,clauses=[]))
        out[-1]['clauses'].append(c)
        previous=group;edge=b
    for item in later:
        key='section-'+str(len(titles))
        titles.append(dict(id=key,title=item['heading']))
        out.append(dict(item,group=key))
    assert Counter(id(c)for r in items for c in r['clauses'])==Counter(id(c)for r in out for c in r['clauses'])
    return out,titles

# Separate two forms printed on one sheet only with independent, centred,
# full headings and a complete printed repeat of the signature field.
_FORM=re.compile(r'^[가-힣A-Za-z(（)） ·ㆍ\-]{0,38}(?:요청서|신청서|신고서|확인서|청구서|영수증|동의서|서약서|위임장|접수증|증명서|승낙서|지급서|인수증|반환서)$')
_SIGN=re.compile(r'^([가-힣]{2,12})[（(]서명또는(인|날인|도장)[）)]$')
_BAD=re.compile('신청서류|위임장및|사본|방법|날인|제출|확인용|발급용|양식작성|구비|첨부|내는곳')
def valid(u):
    return u.get('kind')in ('section_heading','text') and not any(u.get(k)for k in ('source_quality','parent_id','unreadable_page','column','ocr','unresolved_columns','diagram_context','section_owner','article'))
def clean_box(line):
    rect=line.get('bbox')
    if rect and len(rect)==4 and all(isinstance(t,(int,float))and math.isfinite(t)for t in rect)and not any(line.get(x)for x in ('parallel_segments','reading_order_inferred','origin')):return rect
def form_heading(u,p):
    if not valid(u):return
    width=(p.get('page_geometry')or{}).get('width')
    if not width or not u['text'].strip():return
    first=' '.join(u['text'].strip().splitlines()[0].split())
    if not _FORM.fullmatch(first) or _BAD.search(first):return
    boxes=[box for line in u.get('layout_evidence',[])if flat(line['text'])==flat(first) and(box:=clean_box(line))]
    if len(boxes)!=1:return
    x,y,r,b=boxes[0]
    if r-x<width*.18 or b-y<10 or abs((x+r)/(width*2)-.5)>.107:return
    return first,b
def scopes(units,passages):
    order=defaultdict(list)
    for k,u in units.items():
        if not u.get('parent_id'):order[u.get('page')].append(k)
    complete=[]
    for page,ks in order.items():
        heads=[(j,k,*a)for j,k in enumerate(ks)if(a:=form_heading(units[k],passages.get(units[k].get('source'),{})))]
        if not 2<=len(heads)<=5 or len({flat(t)for j,k,t,y in heads})!=len(heads):continue
        bounds=[y for j,k,t,y in heads]
        if any(q-p<70 for p,q in zip(bounds,bounds[1:])):continue
        groups=defaultdict(list)
        for num,(j,k,t,low) in enumerate(heads):
            high=bounds[num+1]-14 if num+1<len(heads)else 1e6
            sub=ks[j+1:heads[num+1][0]if num+1<len(heads)else len(ks)]
            for name in sub:
                u=units[name]
                if not valid(u):continue
                m=_SIGN.fullmatch(flat(u['text']))
                if not m or m[1]in ('이름','성명'):continue
                boxes=[(flat(z['text']),r)for z in u.get('layout_evidence',[])if(r:=clean_box(z))and low<r[1]and r[3]<high]
                markers=[(x,r)for x,r in boxes if x==m[0] or '서명또는'in x]
                if len(markers)!=1:continue
                phrase,stamp=markers[0]
                if phrase!=m[0] and not any(x==m[1]and abs(y[1]-stamp[1])<=13 and y[2]<stamp[0]for x,y in boxes):continue
                groups[m[0]].append(dict(heading=k,label=t,field=name,role=m[1],top=low,bottom=high,
                                             bounds=stamp))
        for cols in groups.values():
            if len(cols)!=len(set(x['heading']for x in cols))or len(cols)<2:continue
            complete.append(cols)
    return complete

def bind(units,passages):
    for forms in scopes(units,passages):
        for item in forms:
            k=item['field'];u=units[k];head=item['heading']
            u['form_owner']=head
            u['form_title']=item['label']
            # One identical role can be printed twice. If the extractor
            # included both, the field between these titles is the anchor.
            for v in [u]:
                if flat(v['text'])!=flat(u['text']):continue
                evidence=v.get('layout_evidence',[])
                rows=[a for a in evidence if clean_box(a) and item['top']<a['bbox'][1]and a['bbox'][3]<item['bottom']]
                if rows and flat(''.join(y['text']for y in rows))==flat(v['text']):
                    v['layout_evidence']=rows

def highlight(result,units):
    # Only the viewer receives the narrower layout. The extraction and
    # original PDF remain untouched.
    p=result.get('passages',{})
    for k,u in units.items():
        if not u.get('form_owner')or not u.get('layout_evidence'):continue
        ref=u['source']
        if ref not in p or flat(p[ref]['text'])!=flat(u['text']):continue
        if all(z in p[ref].get('layout_evidence',[])for z in u['layout_evidence'])and flat(''.join(z['text'] for z in u['layout_evidence']))==flat(u['text']):
            p[ref]=dict(p[ref],layout_evidence=u['layout_evidence'])

def points(result,units,keys,valid,core):
    from collections import defaultdict
    from ko_particles import particle
    forms=defaultdict(list)
    for k in keys:
        z=units[k]
        if z.get('form_owner') and z.get('form_title'):forms[flat(z['text'])].append(k)
    for stamp,positions in forms.items():
        if len(positions)<2 or len(positions)>4:continue
        role=_SIGN.fullmatch(stamp)
        if not role:continue
        covered={s['id']for z in valid for s in z['spans']if '서명' in z['text']}
        if not covered.intersection(positions):continue
        for old in valid:
            # The same row may cite identical fields in two forms but
            # cite only one heading. Add only the missing named caption.
            ids={s['id']for s in old['spans']}
            pairs=[(units[k]['form_owner'],units[k]['form_title']) for k in positions if k in ids]
            if len(pairs)<2 or not all(h in keys and valid_title(h,name,units)and
                    units[h]['source'] in result.get('passages',{}) and flat(name)in flat(old['text'])
                    for h,name in pairs):continue
            if not role[1] in old['text'] or '서명'not in old['text']:continue
            cited=[dict(i=keys.index(s['id'])+1,q=s['quote'])for s in old['spans']]
            add=[dict(i=keys.index(h)+1,q=name)for h,name in pairs if h not in ids]
            if not add:continue
            proof=sorted(cited+add,key=lambda x:x['i'])
            bound,bad=core.inspect(dict(role=old['role'],t=old['text'],support=proof),keys,units)
            if bound and not bad and bound['text']==old['text'] and ids|{h for h,_ in pairs}=={s['id']for s in bound['spans']}:
                old.update(bound)
        for k in positions:
            u=units[k];h=u['form_owner'];name=u['form_title']
            if h not in keys or not valid_title(h,name,units):continue
            if any(units[i]['source'] not in result.get('passages',{})for i in [h,k]):continue
            # Ground the title as well as the field. Do not infer when
            # to sign or that two forms must always be submitted together.
            source=[dict(i=keys.index(h)+1,q=name),dict(i=keys.index(k)+1,q=u['text'])]
            target=name+'에는 '+role[1]+particle(role[1],'이')+' 서명하거나 도장을 찍는 칸이 있어요.'
            line,err=core.inspect(dict(t=target,support=source,role='작성할 칸'),keys,units)
            if not line or err or {z['id']for z in line['spans']}!={h,k}:continue
            if k in covered:
                for old in valid:
                    proof={s['id']for s in old['spans']}
                    if proof!={k} or '서명'not in old['text'] or '도장' not in old['text']:continue
                    mentioned=re.findall(r'[가-힣]{1,10}(?:요청서|신청서|영수증|동의서|확인서|위임장|신고서|청구서)|요청서|신청서|영수증|동의서|확인서|위임장|신고서|청구서',old['text'])
                    if flat(name)in flat(old['text'])or (mentioned and all(t in flat(name)for t in mentioned)):
                        alternative=dict(t=old['text'],role=old['role'],support=source)
                        updated,bad=core.inspect(alternative,keys,units)
                        if updated and not bad and {s['id']for s in updated['spans']}=={h,k}:old.update(updated)
                        continue
                    if not mentioned and len(old['text'])<=40:
                        # The form name tells the two identical fields apart.
                        # Keep both original instruction and original role.
                        if ('칸'in old['text']and '서'in old['text'].partition('칸')[0]or
                            re.search(r'다음|기한|발급|동시에|반드시|해야|만 |제외|대신|경우|없|않|거나.*거나|전부|날짜|작성|미리|후에',old['text'])):continue
                        alternative=dict(t=name+'에서 '+old['text'],role=old['role'],support=source)
                        updated,bad=core.inspect(alternative,keys,units)
                        if updated and not bad:old.update(updated)
                continue
            pos=next((i for i,l in enumerate(valid)if l.get('when_needed')or l['role']=='문의'),len(valid))
            valid.insert(pos,line)
def valid_title(k,t,units):
    return bool(k in units and valid(units[k])and _FORM.fullmatch(t)and
          flat(t)==flat(units[k]['text'].strip().splitlines()[0]))
