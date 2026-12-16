"""Read ruled table row groups by PDF coordinates, including open side borders."""
import json,sys,re

def merged_grid(page, table, texts=None, *, limit=12):
    """Expand merged cells by their actual rectangle, never by forward filling.

    The deepest bottom edge of the top header cells defines the header band.
    A body value is inherited only when its source rectangle covers that row.
    """
    cells=list(dict.fromkeys(c for row in table.rows for c in row.cells if c))
    top=table.bbox[1]
    first=[c for c in cells if abs(c[1]-top)<1]
    if not first:return None
    header_bottom=max(c[3] for c in first)
    xs=sorted({round(x,3) for c in cells for x in (c[0],c[2])})
    ys=sorted({round(y,3) for c in cells for y in (c[1],c[3]) if y>=header_bottom-.1})
    if not 2<=len(xs)-1<=limit or len(ys)<2:return None
    if texts is None:texts={c:page.crop(c).extract_text() or '' for c in cells}
    columns=[]
    for a,b in zip(xs,xs[1:]):
        x=(a+b)/2
        headers=sorted([c for c in cells if c[0]<x<c[2] and c[3]<=header_bottom+.1],key=lambda c:c[1])
        labels=list(dict.fromkeys(texts[c].replace('\n',' ').strip() for c in headers if texts[c].strip()))
        if not labels:return None
        columns.append(' / '.join(labels))
    rows=[];evidence=[]
    for a,b in zip(ys,ys[1:]):
        if b-a<3:continue
        y=(a+b)/2;values=[];rects=[]
        for l,r in zip(xs,xs[1:]):
            x=(l+r)/2
            matches=[c for c in cells if c[0]<x<c[2] and c[1]<y<c[3] and c[1]>=header_bottom-.1]
            if len(matches)!=1:return None
            c=matches[0];values.append(texts[c]);rects.append(list(c))
        if any(v.strip() for v in values):rows.append(values);evidence.append(rects)
    if not rows or any(len(''.join(x.split()))>80 or
         (x.count(' / ')>=2 and re.search(r'기입|연락처|주\s*소|[☐□▢]',x)) for x in columns):return None
    return {'bbox':list(table.bbox),'columns':columns,'rows':rows,'cell_boxes':evidence,
        'method':'merged_cell_rectangles_and_header_paths'}


def warning(page_number,message,code):
    return {'page':page_number,'columns':[],'rows':[],'warning':message,'warning_code':code}

def inside_page(page,bbox):
    x0,y0,x1,y1=page.bbox
    a,b,c,d=bbox
    return x0<=a<c<=x1 and y0<=b<d<=y1

def table_records(page,table,page_number):
    if not inside_page(page,table.bbox):return [warning(page_number,"표의 일부가 페이지 경계를 벗어나 표 구조를 확인하지 못했어요.","table_outside_page")]
    cells=list(dict.fromkeys(c for row in table.rows for c in row.cells if c))
    current={c:page.crop(c).extract_text() or '' for c in cells}
    try:
        import glyph_owner
        cleaned=glyph_owner.restore(page,table,current)
    except (AttributeError,ValueError,KeyError,TypeError,IndexError,ArithmeticError):
        cleaned=None
    source=cleaned or current
    entries=_table_records(page,table,page_number,source,centres=bool(cleaned))
    for record in entries:
        if record.get('cell_boxes'):
            record['physical_text']=[source[c] for c in cells]
        if cleaned and (record.get('cells') or record.get('rows')):
            record['verified_cell_centres']=[list(c)for c in cleaned if current[c]!=cleaned[c]]
    return entries

def _table_records(page,table,page_number,reading,centres):
    result=[]
    left,top,right,bottom=table.bbox
    if not inside_page(page,table.bbox):
        return [warning(page_number,"표의 일부가 페이지 경계를 벗어나 표 구조를 확인하지 못했어요.","table_outside_page")]
    unique=list(dict.fromkeys(c for row in table.rows for c in row.cells if c))
    text_by_cell=reading
    top_cells=[c for c in unique if abs(c[1]-top)<1]
    form_header=any(re.search(r'년\s*월\s*일|성\s*명|단체명|신청인|주\s*소',text_by_cell[c]) for c in top_cells)
    wide_paragraph=any(c[2]-c[0]>.7*(right-left) and len(text_by_cell[c])>120 for c in unique)
    from form_columns import form_blocks
    blocks=form_blocks(table,text_by_cell)
    if blocks:return [dict(blocks,page=page_number)]
    # A cell containing several fields, or a sentence of eligibility
    # criteria, must never be propagated as a column label to every applicant.
    field_paragraph=any(len(''.join(text_by_cell[c].split()))>38 and
        re.search('신청|우대|예외|해당|태도|관리|제한|합니다|사항|대상|기준|기재|작성|[▢☑□①-⑳]',text_by_cell[c])for c in top_cells)
    if form_header or wide_paragraph or field_paragraph:
        # A printed form is not necessarily a column-header table. Preserve
        # each physical rectangle once; never repeat a merged paragraph in
        # every imagined column or invent date fields as column headings.
        return [{'page':page_number,'kind':'cell_grid','bbox':list(table.bbox),
                 'cells':[{'bbox':list(c),'text':text_by_cell[c]} for c in sorted(unique,key=lambda c:(c[1],c[0])) if text_by_cell[c].strip()],
                 'header_relationships_inferred':False}]
    # A single physical row cannot provide both headings and values.
    # A small nested label or a border around a title is just printed text.
    if len(table.rows)==1:
        return [{'page':page_number,'kind':'cell_grid','bbox':list(table.bbox),
                 'cells':[{'bbox':list(c),'text':text_by_cell[c]} for c in unique if text_by_cell[c].strip()],
                 'header_relationships_inferred':False}]
    header=table.rows[0].cells
    if not 2<=len(header)<=12 or any(c is None for c in header):
        expanded=merged_grid(page,table,text_by_cell)
        if expanded:
            result.append({'page':page_number,**expanded});return result
        result.append({'page':page_number,'columns':[],'rows':[],
            'warning':'표의 합쳐진 제목 칸을 정확하게 나누지 못했어요. 원본 표도 확인해 주세요.'})
        return result
    # A complete header does not imply a rectangular body. The extractor
    # leaves holes below a row-spanning label. Expand only across the exact
    # scanned rectangle, never a blank cell with its own boundaries.
    if any(None in row.cells for row in table.rows[1:]):
        expanded=merged_grid(page,table,text_by_cell)
        if expanded and all(r[0].strip() for r in expanded['rows']):
            return [{'page':page_number,**expanded}]
    columns=[text_by_cell[c] for c in header]
    if any(not s.strip() or len(s)>120 for s in columns):
        result.append({'page':page_number,'columns':[],'rows':[],
            'warning':'표의 열 제목을 정확하게 읽지 못했어요. 원본 표도 확인해 주세요.'})
        return result
    xs=sorted({x for c in header for x in (c[0],c[2])})
    if len(xs)!=len(columns)+1:
        result.append({'page':page_number,'columns':[],'rows':[],
            'warning':'표의 열 경계를 확인하지 못했어요. 원본 표도 확인해 주세요.'})
        return result
    header_bottom=max(c[3] for c in header)
    ys=sorted({round(e['top'],2) for e in page.edges if e['orientation']=='h'
        and e['x0']<=left+2 and e['x1']>=right-2 and header_bottom+2<e['top']<=bottom+1})
    boundaries=[header_bottom]
    for y in ys:
        if y-boundaries[-1]>3:boundaries.append(y)
    if len(boundaries)<=2:
        boundaries=sorted({header_bottom,bottom,*[c[1] for row in table.rows[1:] for c in row.cells if c],
                           *[c[3] for row in table.rows[1:] for c in row.cells if c]})
        boundaries=[y for y in boundaries if y>=header_bottom-.5]
    if not boundaries or bottom-boundaries[-1]>3:boundaries.append(bottom)
    rows=[];bands=[]
    for y0,y1 in zip(boundaries,boundaries[1:]):
        if y1-y0<4:continue
        cells=[page.crop((x0+.2,y0+.2,x1-.2,y1-.2)).extract_text() or '' for x0,x1 in zip(xs,xs[1:])]
        if centres:
            # Preserve the proven ownership in the rectangular path too.
            rects=[(x0,y0,x1,y1) for x0,x1 in zip(xs,xs[1:])]
            matched=[[k for k in reading if all(abs(a-b)<.1 for a,b in zip(k,c))]for c in rects]
            if all(len(ls)==1 for ls in matched):
                cells=[reading[ls[0]]for ls in matched]
        if any(c.strip() for c in cells):rows.append(cells);bands.append((y0,y1))
    # One short row below one printed header occasionally starts with a
    # drawing instead of an extractable label. Other, independent columns
    # are still usable. Do not supply a guessed entity, zero or negative.
    if len(table.rows)==2 and len(rows)==1 and 3<=len(columns)<=8 and not rows[0][0].strip():
        norm=lambda v:''.join(v.split())
        labels=[norm(h) for h in columns]
        cells=table.rows[1].cells
        # pdfplumber.crop includes a glyph barely touching both cells.
        # Reconcile a second reading, where its centre uniquely owns it.
        exact=table.extract() if getattr(table,'extract',None) else []
        if len(exact)==2 and all(len(r)==len(columns) and all(isinstance(x,str)for x in r)for r in exact):
            from collections import Counter
            check=lambda s:Counter(norm(s))
            expected=check(''.join(c['text']for c in page.crop(table.bbox).chars))
            chars=check(''.join(v for r in exact for v in r))
            if (expected==chars and [norm(v)for v in exact[0]]==labels and not exact[1][0].strip() and
                all(len(norm(v))<=len(norm(w)) and norm(v)in norm(w) for v,w in zip(exact[1],rows[0])) and
                sum(len(norm(v))for v in rows[0])-sum(len(norm(v))for v in exact[1])<=2):
                rows[0]=exact[1]
                text_by_cell.update({c:v for c,v in zip(cells,exact[1]) if c})
            else:
                return [warning(page_number,'열의 경계에서 글자 위치를 확인하지 못했어요. 원본 표도 확인해 주세요.','ambiguous_edge')]
        if (len(cells)==len(columns) and len(set(labels))==len(labels) and
            all(re.fullmatch(r'[가-힣a-zA-Z() /·0-9%]{2,24}',s) for s in labels)
            and any(re.search('기간|구간|정류|구역|내역|금액|시간|범위|대상|한도|지역|내용|운행|비용|일시|변경|안내|자격|방법|품목|제한|수수료|담당|기준|문의',s)for s in labels)
            and all(c and abs(c[0]-h[0])<1 and abs(c[2]-h[2])<1 and abs(c[1]-h[3])<1 and
                    norm(text_by_cell[c])==norm(v) for c,h,v in zip(cells,header,rows[0]))
            and all(1<=len(norm(v))<=230 for v in rows[0][1:])):
            return [dict(page=page_number,columns=columns,rows=rows,bbox=list(table.bbox),
                         cell_boxes=[[list(c)for c in cells]],method='single_row_partial_label')]
    # An empty scope cell cannot be safely inferred from text order.
    if not rows or any(not r[0].strip() for r in rows):
        result.append({'page':page_number,'columns':[],'rows':[],
            'warning':'표에서 빈 칸이 어느 행에 속하는지 확인하지 못했어요. 원본 표도 확인해 주세요.'})
        return result
    data={'page':page_number,'bbox':list(table.bbox),'columns':columns,'rows':rows,
          'method':'pdf_coordinates_and_full_width_row_boundaries'}
    try:
        import horizontal_span
        shared=horizontal_span.recover(page,columns,rows,xs,bands)
    except (ValueError,ArithmeticError,TypeError,IndexError,KeyError,AttributeError):
        shared=[]
    if shared:
        data['printed_unions']=shared
        for joint in shared:
            for j in range(joint['first'],joint['end']):
                rows[joint['row']][j]=joint['text']
    result.append(data)
    return result

def mark_links(page, lines):
    """Keep geometry only. Never store link destinations or follow them."""
    try:
        boxes=[(a['x0'],a['top'],a['x1'],a['bottom']) for a in page.annots
               if a.get('uri') or 'Dest' in a.get('data',{}) or 'A' in a.get('data',{})]
        if not boxes or len(boxes)*len(lines)>300000:return
        for line in lines:
            l,t,r,b=line['bbox']
            if any(y0<=(t+b)/2<=y1 and min(x1,r)-max(x0,l)>=.75*(r-l)
                   for x0,y0,x1,y1 in boxes):
                line['is_link']=True
    except (AttributeError,KeyError,TypeError,ValueError):
        return


def read(path,start=0,end=None):
    import pdfplumber
    result=[]
    with pdfplumber.open(path) as document:
        for page_number,page in enumerate(document.pages[start:end],start+1):
            try:
                result.append({'page':page_number,'kind':'reading_lines','lines':(page.extract_text() or '').splitlines()})
                from ruled_tables import recover,dotted,visible_rules
                tables=visible_rules(page,recover(page,dotted(page,page.find_tables())))
                from ruled_tables import uncovered_scopes
                tables=uncovered_scopes(page,tables)
                from ruled_tables import reunited
                tables=reunited(page,tables)
                import physical_edges
                tables=physical_edges.repair(page,tables)
                if hasattr(page,'extract_words'):
                    try:
                        from layout_evidence import word_lines,column_plan,booklet_plan
                        words=page.extract_words()
                        plan=booklet_plan(words,float(page.width),tables) or column_plan(words,float(page.width),tables)
                        lines=word_lines(words,float(page.width))
                        mark_links(page,lines)
                        rec={'page':page_number,'kind':'layout_lines','width':float(page.width),'height':float(page.height),
                             'lines':lines,'column_plan':plan}
                        if not plan:
                            try:
                                from inset_columns import collect as insets
                                if box:=insets(page):rec['inset_proof']=box
                            except (ValueError,TypeError,KeyError,IndexError,AttributeError,ArithmeticError):
                                pass
                            try:
                                from printed_zones import observe
                                if zones:=observe(page,words,lines):rec['form_zones']=zones
                            except (AttributeError,ValueError,IndexError,ArithmeticError,TypeError,KeyError):
                                # Never turn an unreadable form cue into an instruction.
                                pass
                        try:
                            from embedded_graphics import panels
                            if graphics:=panels(page):rec['embedded_panels']=graphics
                        except (AttributeError,ValueError,IndexError,ArithmeticError,TypeError,KeyError):
                            pass
                        if not plan:
                            try:
                                from paper_catalog import trace
                                if data:=trace(page,words):rec['printed_rows']=data
                            except (AttributeError,ValueError,IndexError,ArithmeticError,TypeError,KeyError):
                                # Projection is optional. Never lose normal table coordinates.
                                pass
                        if not plan:
                            try:
                                from painted_scope import panel_shapes
                                if bands:=panel_shapes(page,lines):rec['amount_panels']=bands
                            except (ValueError,IndexError,TypeError,KeyError,AttributeError,ArithmeticError):
                                pass
                        try:
                            from printed_revisions import detect
                            if changes:=detect(page):rec['strike_pairs']=changes
                        except (ValueError,AttributeError,IndexError,KeyError,TypeError,ArithmeticError):
                            pass
                        try:
                            from spread_geometry import trace as proof
                            if spread:=proof(page,tables):rec['gutter_proof']=spread
                        except (ValueError,AttributeError,IndexError,KeyError,ArithmeticError,TypeError):
                            pass
                        if not plan:
                            try:
                                import tariff_grid, directory_grid
                                if roster:=directory_grid.probe(page,tables):rec['dir_probe']=roster
                                if fees:=tariff_grid.sample(page,tables):rec['fee_probe']=fees
                            except (ValueError,AttributeError,TypeError,IndexError,ArithmeticError,KeyError):
                                pass
                        try:
                            import fee_panels
                            if cards:=fee_panels.collect(page,tables):rec['cell_panels']=cards
                        except (ValueError,AttributeError,TypeError,IndexError,ArithmeticError,KeyError):
                            pass
                        try:
                            from step_frames import detect as frames
                            if steps:=frames(page,' '.join(x['text'] for x in lines)):rec['step_frames']=steps
                        except (AttributeError,ArithmeticError,TypeError,KeyError,IndexError,ValueError):pass
                        try:
                            from arrow_paths import detect as paths
                            if chains:=paths(page,' '.join(x['text']for x in lines)):rec['arrow_paths']=chains
                        except (AttributeError,ArithmeticError,TypeError,KeyError,IndexError,ValueError):pass
                        try:
                            from referenced_lists import scan as collect_lists
                            if pairs:=collect_lists(page,' '.join(x['text'] for x in lines)):rec['references_grid']=pairs
                        except (AttributeError,ArithmeticError,TypeError,KeyError,IndexError,ValueError):pass
                        try:
                            from cross_cells import detect as verify_grids
                            if cells:=verify_grids(page,lines):rec['cross_cells']=cells
                        except (AttributeError,ArithmeticError,TypeError,KeyError,IndexError,ValueError):pass
                        result.append(rec)
                    except Exception:
                        result.append(warning(page_number,'글자 위치를 확인하지 못했어요. 원문 쪽을 함께 확인해 주세요.','layout_coordinates_unavailable'))
            except Exception as exc:
                result.append(warning(page_number,'이 쪽의 표 구조를 읽지 못했어요. 원본 표를 확인해 주세요.',type(exc).__name__))
                continue
            try:
                from clock_grid import probe
                projected=probe(page,page_number,next(x['lines'] for x in result if x['page']==page_number and x.get('kind')=='reading_lines'))
                if projected:result.append(projected)
            except Exception:
                projected=None
            for table in tables:
                try:
                    # Reject out-of-page rectangles rather than silently clipping
                    # their content into an unrelated cell.
                    cells=[c for row in table.rows for c in row.cells if c]
                    if not cells or any(not inside_page(page,c) for c in cells):
                        result.append(warning(page_number,'표의 일부가 페이지 경계를 벗어나 표 구조를 확인하지 못했어요.','cell_outside_page'))
                        continue
                    from numeric_panels import read_numeric
                    grid=read_numeric(page,table,page_number)
                    if grid:
                        result.extend(grid)
                        continue
                    entries=table_records(page,table,page_number)
                    for record in entries:
                        if record.get('kind')=='cell_grid':
                            try:
                                import source_bands
                                if seq:=source_bands.flow(page,record.get('cells',[])):record['process_boxes']=seq
                            except (ValueError,TypeError,AttributeError,KeyError,IndexError,ArithmeticError):
                                pass
                        if not record.get('rows'):continue
                        for edge in ('shared_open_column','outside_label_band'):
                            if getattr(table,edge,False):record[edge]=True
                        if getattr(table,'reunited',False):record['header_rejoined']=True
                        if getattr(table,'resolved_flanks',False):record['resolved_flanks']=True
                        if getattr(table,'physical_strokes',False):record['physical_strokes']=True
                        if getattr(table,'line_header',False):record['line_header']=True
                        if getattr(table,'dotted_edges',False):record['dotted_edges']=True
                        if getattr(table,'matched_outer_edges',False):record['matched_outer_edges']=True
                        # Keep the physical transcript for character reconciliation.
                        # Shared cell rectangles count just once, including headers.
                        if record.get('cell_boxes'):
                            cells=list(dict.fromkeys(cells))
                            if record.get('method')=='single_row_partial_label':
                                record['physical_text']=[*record['columns'],*record['rows'][0]]
                            else:
                                record['physical_text']=record.get('physical_text') or [page.crop(c).extract_text() or '' for c in cells]
                            record['header_boxes']=[list(c) for c in cells if abs(c[1]-table.bbox[1])<1]
                    if projected:
                        for record in entries:record['clock_fallback_bbox']=list(table.bbox)
                    result.extend(entries)
                except Exception as exc:
                    result.append(warning(page_number,'이 표의 행과 열을 읽지 못했어요. 원본 표를 확인해 주세요.',type(exc).__name__))
    return result

if __name__=='__main__':print(json.dumps(read(sys.argv[1],*map(int,sys.argv[2:])),ensure_ascii=False))
