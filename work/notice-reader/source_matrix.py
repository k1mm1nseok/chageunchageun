"""Additional evidence for compound headers and form writers.

Keep the physical grid intact in passages. Recover column names only when
the labelled first row is provably a second header; no value propagation.
"""
import re
from collections import Counter
def compact(value):return ''.join(value.split())

def paths(table):
    headers=table['columns'];rows=table['rows']
    if not rows or not table.get('cell_boxes') or len(rows)<3:return
    if len(rows[0])!=len(headers) or any(len(r)!=len(headers) for r in rows):return
    if len(set(headers))>=len(headers) or len(set(headers))<2:return
    if any(not h.strip() or len(h)>42 for h in headers):return
    sub=[s.strip() for s in rows[0]]
    # Repeated child headings under different contiguous parents are
    # structural evidence. A repeated first record is not.
    if any(not re.fullmatch(r'[가-힣a-zA-Z][가-힣a-zA-Z·%/ \-()]{0,27}',s) for s in sub):return
    if not any(re.search('구분|대상|시간|일시|금액|이름|장소|내용|비고|회차|항목|정원|인원|일자|번호|날짜|요금|단가|기간|방법|규모|횟수',s) for s in sub):return
    if len(set(zip(headers,sub)))<len(sub):return
    parents=list(dict.fromkeys(headers));groups=[[j for j,x in enumerate(headers) if x==p] for p in parents]
    if any(max(g)-min(g)+1!=len(g) for g in groups):return
    pairs=[set(sub[i] for i in g) for g in groups]
    if max((len(a&b) for i,a in enumerate(pairs) for b in pairs[i+1:]),default=0)<2:return
    return [a+' / '+b for a,b in zip(headers,sub)]

def local_paths(table,ri):
    """A local split of one column may have subheadings on the previous row.
    Require physical merged side cells spanning exactly both bands, equal
    horizontal tracks and short explicit role captions. Do not carry the
    subheadings to a different row group, even if the amounts are the same.
    """
    h=table['columns'];grid=table.get('cell_boxes')
    if ri<=0 or not grid or ri>=len(grid) or len(h)<3:return
    prev,row=grid[ri-1:ri+1]
    values=table['rows'][ri-1]
    if not len(h)==len(prev)==len(row)==len(values):return
    if any(not c or len(c)!=4 for c in prev+row):return
    changed=[j for j,(a,b)in enumerate(zip(prev,row))if a!=b]
    if not 2<=len(changed)<len(h) or 0 in changed:return
    if len({h[j]for j in changed})!=1 or max(changed)-min(changed)+1!=len(changed):return
    inside=[compact(values[j])for j in changed]
    if len(set(inside))!=len(inside) or not all(re.fullmatch(r'[가-힣]{1,16}',s)and
        re.search('본인|가족|유족|대리인|보호자|배우자|동거인|성인|청소년|어린이|아동|학생|일반인|어르신|입소자|당사자|미성년자|대상자|법정대리인|신청인|부모',s) for s in inside):return
    for j in changed:
        a,b=prev[j],row[j]
        if a[0]!=b[0] or a[2]!=b[2] or a[3]!=b[1] or a[1]!=prev[0][1] or b[3]!=prev[0][3]:return
    return [v+' / '+values[j].strip() if j in changed else v for j,v in enumerate(h)]

def table_rows(table):
    """Retain first header as locatable metadata. Give all values full paths."""
    full=paths(table)
    headers=table['columns']
    for ri,row in enumerate(table['rows']):
        local=local_paths(table,ri)
        labels=full if full and ri>0 else (local or headers)
        # Expanding rectangles can repeat the same value under the same
        # printed header. Do not double a fee or a document in the transcript.
        boxes=table.get('cell_boxes',[])
        if ri<len(boxes) and len(boxes[ri])==len(row)==len(labels):
            old=None;fields=[]
            for box,label,value in zip(boxes[ri],labels,row):
                if box and (box,label,value)==old:continue
                old=(box,label,value);fields.append((label,value))
            labels=[z[0] for z in fields];row=[z[1] for z in fields]
        no_value='[글자 확인 불가]' if table.get('method')=='single_row_partial_label' else '[표시 없음]'
        text='\n'.join(f'{k}: {v if v.strip() else no_value}' for k,v in zip(labels,row))
        unit=dict(text=text,kind='section_heading' if full and ri==0 else 'table_row',
                  table_cells=dict(columns=labels,cells=row))
        shared=[]
        for band in table.get('printed_unions',[]):
            if band['row']!=ri or row!=table['rows'][ri] or labels!=table['columns']:continue
            i,j=band['first'],band['end']
            if 1<=i<j-1< len(row) and all(row[q]==band['text'] for q in range(i,j)):
                shared.append(dict(columns=labels[i:j],value=band['text'],bbox=band['bbox']))
        if shared:unit['continuous_printed_cells']=shared
        if table.get('method')=='printed_responsibility_rows':
            import form_responsibility
            form_responsibility.describe(unit,table,ri)
        if table.get('decision_caption'):unit['decision_caption']=table['decision_caption']
        if table.get('printed_caption'):unit['printed_caption']=table['printed_caption']
        if table.get('method')=='vertical_form_areas':
            from form_columns import printed_fields
            parts=printed_fields(table,ri,text,labels)
            if parts:unit['printed_form_fields']=parts
        yield ri,unit

def column_notes(units):
    """Attach only verbatim, same-column notes with explicit general scope.
    They remain evidence for review, not independent assertions."""
    tables={}
    for k,u in units.items():
        m=re.fullmatch(r'(.+:t\d+)r(\d+)',k)
        if not m or not u.get('table_cells') or u.get('kind')!='table_row':continue
        tables.setdefault(m[1],[]).append((k,int(m[2]),u['table_cells']))
    notes=[]
    for items in tables.values():
        if len(items)<3:continue
        cols=items[0][2]['columns']
        if any(c['columns']!=cols or len(c['cells'])!=len(cols) for _,_,c in items):continue
        for j,col in enumerate(cols):
            if not re.fullmatch(r'(?:.+ / )?(?:비\s*고|참고(?:사항)?|유의사항|공통사항|특이사항)',col):continue
            parts=[(k,i,c['cells'][j].strip()) for k,i,c in items if c['cells'][j].strip()]
            if not 1<=len(parts)<=3 or parts[-1][1]-parts[0][1]+1!=len(parts):continue
            if not re.match(r'^(?:(?:모든|전체|전)\s*[가-힣]{1,14}|공통\s*[:：])',parts[0][2]):continue
            if len(parts)>1 and (re.search(r'[.!?。]|(?:함|다|요|됨|제외|불가|적용|이용|경유|마감)$',parts[0][2]) or
                any(re.search(r'^\d|제외|다만|대신|단,|※',p[2]) for p in parts[1:])):continue
            notes.append(dict(ids=[k for k,_,_ in parts],column=col,fragments=[v for _,_,v in parts]))
    return notes

def writer(source):
    """The noun phrase immediately before 작성란 specifies the writer."""
    m=re.search(r'(?:[(（]\s*※?\s*|※\s*)([가-힣][가-힣 \t\n]{0,26}?)\s*작성\s*(?:란|칸)(?=\s*([)）]|$))',source)
    if not m:return ''
    person=m[1].strip()
    if not re.search(r'교수|담당자|관리자|대리인|직원|대표자|책임자|보호자|기관장|확인자|신청인|신청자|교사|학생|본인|심사자|추천인|공무원|위원|학교장|의사|의료인|교직원|사업주|근로자|세대주|고용주|원장|부서장|수임인|기관|단체장$',person):return ''
    return ' '.join(person.split())
def writer_errors(source,body):
    who=writer(source)
    if not who:return []
    text=compact(body)
    if compact(who) not in text or not re.search(r'쓰|쓸|적|작성|기입|써|기재',text):
        return ['이 칸을 작성하는 사람과 내용을 함께 확인해야 해요.']
    if re.search(r'적으세요|쓰세요|써주세요|작성하세요|기입하세요',text) and not re.search(r'신청인|신청자|본인',who):
        return ['별도 작성자에게 맡긴 칸을 독자가 직접 쓰도록 안내할 수 없어요.']
    return []

def table_transcript_spans(unit,units):
    """Indices of exact plain-text duplicates of rows with structured fields.
    Only a complete, ordered row sequence is eligible. Its footnotes remain.
    """
    if unit['kind']!='text' or '\n' not in unit['text']:return set()
    groups={}
    for k,u in units.items():
        if u['source']!=unit['source'] or not u.get('table_cells'):continue
        groups.setdefault(k.rsplit('r',1)[0],[]).append(u)
    removed=set()
    lines=[compact(x) for x in unit['text'].splitlines()]
    for group in groups.values():
        if len(group)<3:continue
        rows=[compact(''.join(u['table_cells']['cells'])) for u in group]
        if not all(rows):continue
        starts=[i for i,l in enumerate(lines) if l==rows[0] and lines[i:i+len(rows)]==rows]
        if len(starts)!=1:continue
        start=starts[0]
        if start:
            heads=list(dict.fromkeys(group[0]['table_cells']['columns']))
            if lines[start-1] in [compact(''.join(h)) for h in [heads,group[0]['table_cells']['columns']]]:
                removed.add(start-1)
        removed.update(range(start,start+len(rows)))
    return removed

def table_claim_errors(spans,text,units,notes=None):
    """A page-level 'all' qualifier is binding for its own note, not other values.
    Also reject inferred arrivals/departures when the source gives times only.
    """
    if not spans:return []
    pages={s['ref'] for s in spans}
    relevant={k:u for k,u in units.items() if u['source'] in pages}
    issues=[]
    for row in column_notes(relevant) if notes is None else notes:
        if len(row['fragments'])<2:continue
        if not any(k in relevant for k in row['ids']):continue
        keyword=compact(row['fragments'][-1])
        labels=re.findall('[가-힣]{2,}',row['fragments'][-1])
        if not (keyword in compact(text) or (labels and len(labels[0])>=3 and labels[0] in compact(text))):continue
        root=compact(row['fragments'][0])
        unit=re.sub(r'^(?:모든|전|전체)','',root)
        if not re.search('모든|모두|전부|전체|항상|매번|매회|매일|매차|각각|마다|매회차|전'+re.escape(unit),compact(text)):
            issues.append('all_rows_scope')
        elif any(k not in {s['id'] for s in spans} for k in row['ids']):
            issues.append('note_source')
    t=' '.join(u['text'] for u in relevant.values())
    if any(u.get('table_cells') for u in relevant.values()) and re.search(r'\d{1,2}:\d{2}',t):
        for cue in ('도착','출발'):
            if cue in text and cue not in t and not re.search('출발지|도착지|발차|기점|종점',t):
                issues.append('inferred_time_role')
    return issues

def proof_text(u):
    """Identify displaced numbers only with a second physical line reading.

    A common export puts small Roman digits on a second line without their
    surrounding nouns. Only the PDF's own line at the same position can be
    used to put them back. Reject a reordered list, an inserted digit, an
    unassigned sign, an incomplete or ambiguous source, and all OCR text.
    The raw PDF extraction is kept for audit and the alternative is marked.
    """
    raw=u['text']
    if (u.get('kind')!='text' or any(u.get(k) for k in
           ('unresolved_columns','ocr','source_quality','table_cells','ambiguous_panel'))):return raw
    candidates=u.get('coordinate_reading_lines')
    if not candidates or len(candidates)!=1:return raw
    if u.get('proved_range_in_frame'):
        import page_frames
        restored=page_frames.corrected(u)
        if restored!=raw:return restored
    lines=[s.strip()for s in raw.splitlines()if s.strip()]
    # Another export orders the letters first and places numbers and
    # punctuation on a shifted baseline. Use *one* matching printed line,
    # identical characters, identical letter order and the same sequence
    # of digit groups. No joining across lines, table cells or captions.
    alt=candidates[0].strip()
    if ':' in alt and '(' in alt:
        from source_recovery import printed_time
        if printed_time(raw,alt):return alt
    if 1<len(lines)<=5 and not '\n' in alt and len(alt)<=180 and len(re.findall('[가-힣]',raw))>=4:
        fragments=[s for s in lines if re.search(r'\d',s) and not re.search(r'[가-힣A-Za-z]',s)]
        def chars(t):return re.sub(r'[^가-힣A-Za-z]','',t)
        if (fragments and Counter(compact(alt))==Counter(compact(raw)) and
            chars(alt)==chars(raw) and re.findall(r'\d+',alt)==re.findall(r'\d+',raw) and
            not re.search(r'전자우편|https?:|번지|법\s*제|예외|제외|[<>≤≥±]|[+-]\d',alt) and
            re.search(r'\d[ ]*(?:인|명|년|월|일|시|분|원|만|회|학년|학기|세|시간|개|팀|권|건|점|주|개월|부|호|곳|%)',alt) and
            not re.search(r'(?<!\d)\d{2,4}[-/]\d{1,4}[-/]\d{4}',alt)):
            return alt
    if len(lines)!=2:return raw
    if re.fullmatch(r'\d+(?:[ \t]+\d+)*',lines[0]):extra,words=lines
    elif re.fullmatch(r'\d+(?:[ \t]+\d+)*',lines[-1]):words,extra=lines
    else:return raw
    if len(re.findall('[가-힣]',words))<6 or len(extra.split())>7:return raw
    projected=candidates[0].strip()
    if '\n' in projected or re.findall(r'\d+',projected)!=re.findall(r'\d+',raw):return raw
    if re.sub(r'[\s\d]','',projected)!=re.sub(r'[\s\d]','',raw):return raw
    # Require an explicit adjacent label or unit for each displaced number.
    if any(not re.match(r'[ \t]*(?:인|명|년|월|일|시|분|원|천원|만원|회|개|권|점|세|팀|학기|학년|주|곳|시간|종|건|장|%)',projected[m.end():]) for m in re.finditer(r'\d+',projected)):return raw
    return projected

def scoped_sources(keys,units):
    data={}
    for i,k in enumerate(keys,1):
        u=units[k]
        raw=proof_text(u).replace('\x00',' ').replace('\x01',' ')
        if u['kind']=='text' and '\n' in raw:
            dup=table_transcript_spans(u,units)
            if dup:
                raw='\n'.join(line for j,line in enumerate(raw.splitlines()) if j not in dup)
        if raw.strip():data[i]=re.sub('[ \t]+',' ',raw).strip()
    return data

def physical_row_span(table,lines):
    """Reconcile interwoven multi-line cells without erasing any extra text.
    Requires: a single continuous block, same header, same set of physical
    characters, the same words and numbers in each physical row, plus the
    actual grid, including merged cells. No matching across two tables.
    """
    if table.get('method')=='physical_numeric_bands':
        from numeric_panels import span
        return span(table,lines)
    if table.get('method')=='vertical_form_areas':
        from form_columns import area_span
        return area_span(table,lines)
    if table.get('coordinate_transcript'):
        import matrix_sections
        section=matrix_sections.transcript(table,lines)
        if section:return section
    physical=table.get('physical_text')
    boxes=table.get('cell_boxes')
    if not boxes or not physical or not table.get('header_boxes'):return
    data={}
    for boxrow,row in zip(boxes,table['rows']):
        if len(boxrow)!=len(row):return
        for box,val in zip(boxrow,row):
            if data.setdefault(tuple(box),val)!=val:return
    if len(data)+len(table['header_boxes'])!=len(physical):return
    # Do not erase a subheading or footnote that isn't represented.
    if any(' / ' in label for label in table['columns']):return
    labels=[k for j,k in enumerate(table['columns']) if j==0 or table['columns'][j-1]!=k]
    header=compact(''.join(labels))
    body=compact(''.join(data.values()))
    if len(header)<3 or len(body)<10:return
    full=Counter(compact(''.join(physical)))
    if full!=Counter(header+body):return
    source=[compact(x) for x in lines]
    matches=[]
    for i,x in enumerate(source):
        if not x or x!=header:continue
        target=''
        for j in range(i+1,len(lines)):
            target+=source[j]
            if len(target)>len(body):break
            if len(target)<len(body):continue
            if Counter(target)!=Counter(body):break
            # Each cell line (including ordered numeric strings) must be
            # present in the printed transcript, in cell order. Cells on
            # the same physical row may be interleaved by the extractor.
            def match(v):
                pos=0
                for line in v.splitlines():
                    if not line.strip():continue
                    part=compact(line)
                    where=target.find(part,pos)
                    if where<0:return False
                    pos=where+len(part)
                return True
            # Some PDF fonts render an interpunct between adjacent words
            # as a baseline-shifted dot on the next physical line. Accept
            # this only if periods between digits and numeric runs also agree.
            if not all(match(v) for v in data.values()):
                digits=lambda txt:Counter(re.findall(r'\d+(?:[.]\d+)?',txt))
                if digits(target)!=sum((digits(compact(v)) for v in data.values()),Counter()):break
                target=target.replace('.','')
                if not all(match(v.replace('.','')) for v in data.values()):break
            matches.append((i,j+1))
            break
    if len(matches)==1:return matches[0]

def field_owner(text):
    """One marked form area with its own written caption and explicit owner.
    Do not use a person elsewhere in the row or fill in a missing word.
    """
    m=re.search(r'[(（][ \t]*※?[ \t]*([가-힣][가-힣 \t\n]{0,26}?)[ \t]*작성\s*(?:란|칸)\s*[)）]',text)
    if m and (who:=writer(m[0])):
        prev=[s for s in text[:m.start()].rstrip().splitlines() if s.strip()]
        if prev:
            label=re.split(r'[ \t]{3,}',prev[-1].strip())
            if len(label)==1 and re.fullmatch(r'[가-힣][가-힣 ]{1,15}',label[0]) and not re.search(r'입력|불가|다음|해당|참고|경우|아래|대리|하여|제출|확인해|예시|쓰지|없이|제외',label[0]):
                if re.search(r'(요지|결과|의견|이유|사유|날짜|평가|판정|서명|소견|내용|선택|확인|기준|점수|내역|여부|동의|추천|심사|기입|정보|조치|사항|신청|이름|성명)$',label[0]):
                    return label[0],who,[label[0],m[0]]
    # Separate column headings intervene in a text extraction. Only join
    # the first field in each physical line, and cite each fragment verbatim.
    cols=[re.split(r'[ \t]{4,}',l.strip()) for l in text.splitlines() if l.strip()]
    if len(cols)<3:return
    for j in range(2,len(cols)):
        label,a,b=(cols[x][0] for x in range(j-2,j+1))
        if not re.fullmatch('[가-힣 ]{2,13}(?:결과|의견|요지|평가|확인|서명|내용)',label):continue
        if not re.fullmatch(r'[(（]※[가-힣 ]{2,18}',a) or not re.fullmatch(r'[가-힣 ]{2,18}작성\s*(란|칸)[)）]',b):continue
        who=writer(a+' '+b)
        if who and who.split()[-1] in text and sum(len(cols[x])>1 for x in range(j-2,j+1))>=2:return label,who,[label,a,b]

def combine_printed_grid(passages):
    """Rejoin one physically continuous dotted table broken by PDF pagination.

    The page and column must be identical. Each complete table has to match
    exactly one header-to-bottom interval in text, by physical_row_span.
    Paragraphs above and below the table stay intact. Never compact a
    scanned or partially extracted passage or guess a missing row.
    """
    groups={}
    for ref,p in passages.items():groups.setdefault((p['page'],p.get('column')),[]).append(ref)
    out=passages.copy()
    for refs in groups.values():
        if len(refs)<2:continue
        tables=[(k,t)for k in refs for t in passages[k].get('table_context',()) if t.get('dotted_edges') or t.get('method')=='vertical_form_areas']
        if not tables:continue
        lines=[];where=[]
        for i,ref in enumerate(refs):
            ls=passages[ref]['text'].splitlines()
            lines.extend(ls);where.extend([i]*len(ls))
        spans=[]
        for owner,t in tables:
            match=physical_row_span(t,lines)
            if not match:continue
            lo,hi=match
            if where[lo]!=where[hi-1]:spans.append((where[lo],where[hi-1]))
        if not spans:continue
        if len(set(spans))>1 and any(t.get('method')=='vertical_form_areas' for _,t in tables):
            isolated=sorted(set(spans))
            if all(a>b0 for (a0,b0),(a,b) in zip(isolated,isolated[1:])):
                for lo,hi in isolated:
                    sub={key:passages[key] for key in refs[lo:hi+1]}
                    changed=combine_printed_grid(sub)
                    for k in sub:
                        if k in changed:out[k]=changed[k]
                        else:out.pop(k,None)
                continue
        a=min(x for x,y in spans);b=max(y for x,y in spans)
        tojoin=refs[a:b+1]
        if any(ref not in tojoin for ref,t in tables):continue
        parts=[passages[k] for k in tojoin]
        if any(p.get(k) for p in parts for k in ('article','layout_role','ocr','unreadable_page','incomplete_extraction','extraction_warnings','layout_cells','unresolved_columns','ambiguous_panel')):continue
        if sum(len(p['text']) for p in parts)>14000:continue
        joined=dict(parts[0],text='\n'.join(p['text']for p in parts),printed_parts=tojoin)
        if any(p.get('layout_quality') for p in parts):
            joined['layout_quality']=dict(parallel_text_regions=True,reading_order_verified=False)
        for attr in ('table_context','layout_evidence','coordinate_reading_lines'):
            if any(p.get(attr) for p in parts):
                joined[attr]=[v for p in parts for v in p.get(attr,())]
        out[tojoin[0]]=joined
        for k in tojoin[1:]:del out[k]
    return out
