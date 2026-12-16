// Map only evidence already cited by the reader. Normalization tolerates spacing
// and soft line breaks, never changes digits, operators, or exemption wording.
function matchKey(text){return String(text||'').normalize('NFKC').replace(/[\s\u200b\u00ad\u0000\u0001]/gu,'')}
function validRect(b,w,h){
  return Array.isArray(b)&&b.length===4&&b.every(Number.isFinite)&&
    b[0]>=-1&&b[1]>=-1&&b[2]>b[0]&&b[3]>b[1]&&b[2]<=w+1&&b[3]<=h+1;
}
function boundsOf(lines){
  const boxes=lines.map(v=>v.bbox);
  return [Math.min(...boxes.map(b=>b[0])),Math.min(...boxes.map(b=>b[1])),
    Math.max(...boxes.map(b=>b[2])),Math.max(...boxes.map(b=>b[3]))];
}
// Group PDF.js runs on the same baseline. An exact recovered line can be
// missing from the stored boxes when a PDF put its date in several text runs.
function nativeLines(content,viewport,lib){
  const chunks=[];
  for(const item of content.items){
    if(!item.str?.trim()||!item.width)continue;
    const [a,b,c,d,x,y]=lib.Util.transform(viewport.transform,item.transform);
    if(Math.abs(b)>.03*Math.abs(a)||Math.abs(c)>.12*Math.abs(d)||a<=0)continue;
    const height=Math.hypot(c,d),width=item.width*viewport.scale;
    const asc=content.styles[item.fontName]?.ascent;
    const top=y-height*(asc>0&&asc<=1.25?asc:.85);
    chunks.push({text:item.str,bbox:[x,top,x+width,top+height],baseline:y});
  }
  const rows=[];
  for(const part of chunks.sort((a,b)=>a.baseline-b.baseline)){
    if(!rows.length||part.baseline-rows.at(-1)[0].baseline>2.6)rows.push([]);
    rows.at(-1).push(part);
  }
  const lines=[];
  for(const row of rows){
    let group=[];
    function flush(){
      if(group.length)lines.push({text:group.map(x=>x.text).join(' '),bbox:boundsOf(group),native:true});
      group=[];
    }
    for(const part of row.sort((a,b)=>a.bbox[0]-b.bbox[0])){
      if(group.length&&part.bbox[0]-group.at(-1).bbox[2]>viewport.width*.11)flush();
      group.push(part);
    }
    flush();
  }
  return lines;
}
// A single extracted paragraph can span parallel columns. Limit highlighting
// only when two distinct headings and an empty gutter establish their bounds.
function comparisonColumn(lines,role,width){
  if(!['income','assets','vehicle'].includes(role))return lines;
  const heading=prefix=>lines.filter(line=>prefix.test(matchKey(line.text)));
  const income=heading(/^(?:월평균)?소득(?:기준)?(?:$|\()/);
  const assets=heading(/^(?:자산|재산)(?:기준)?(?:$|\()/);
  if(income.length!==1||assets.length!==1)return lines;
  const [left,right]=[income[0],assets[0]].sort((a,b)=>a.bbox[0]-b.bbox[0]);
  const centerY=l=>(l.bbox[1]+l.bbox[3])/2;
  if(Math.abs(centerY(left)-centerY(right))>width*.025||right.bbox[0]-left.bbox[2]<width*.09)return lines;
  const split=(right.bbox[0]+left.bbox[2])/2;
  const start=Math.min(centerY(left),centerY(right))-2;
  const body=lines.filter(l=>centerY(l)>=start);
  if(body.some(l=>l.bbox[0]<split && l.bbox[2]>split))return lines;
  const target=role==='income'?income[0]:assets[0];
  let region=body.filter(l=>(l.bbox[2]<split)===(target===left));
  if(role!=='income'){
    const cars=region.filter(l=>/^(?:자동차|차량)(?:보유|가액|가격)?기준(?:$|\()/.test(matchKey(l.text)));
    if(cars.length===1){
      const boundary=centerY(cars[0])-1;
      region=region.filter(l=>role==='vehicle'?centerY(l)>=boundary:centerY(l)<boundary);
    }
  }
  return region.length>1&&region.some(l=>/\d[\d,]*\s*(?:%|만?원)/.test(matchKey(l.text)))?region:lines;
}
function locateSource(locator,num,view,extra=[]){
  if(!locator?.passages)return [];
  if(locator.photoPage===num&&Array.isArray(locator.photoRegions)){
    // These marks indicate uncertain PRINT, not evidence for a claim.
    // They use normalized coordinates independently of PDF text runs.
    const w=view.width,h=view.height;
    return locator.photoRegions.filter(v=>Array.isArray(v)&&v.length===4&&v.every(Number.isFinite))
      .map(([x,y,a,b])=>({bbox:[Math.max(0,x*w),Math.max(0,y*h),Math.min(w,(x+a)*w),Math.min(h,(y+b)*h)],evidence:'small-print'}))
      .filter(x=>validRect(x.bbox,w,h));
  }
  const {passages,refs,units=[],role,label='',field}=locator;
  const onPage=Object.values(passages).filter(p=>p.page===num);
  const targets=refs.map(id=>passages[id]).filter(p=>p?.page===num&&!p.ambiguous_panel&&!p.unreadable_page);
  const geom=onPage.find(p=>p.page_geometry)?.page_geometry;
  const {width:w,height:h}=view;
  const mapped=geom?.coordinate_system==='original_pdf_points_top_left'&&geom.width>0&&geom.height>0&&
    Math.abs((geom.width/geom.height)/(w/h)-1)<.008;
  const projected=line=>({...line,bbox:line.bbox.map((v,i)=>i%2?v*h/geom.height:v*w/geom.width)});
  if(Number.isInteger(locator.crossReading)){
    if(!mapped||refs.length!==1||targets.length!==1||units.length!==1)return [];
    const t=targets[0].cross_readings?.[locator.crossReading];
    if(t?.method!=='explicit_cross_reading_v1'||t.page!==num)return [];
    const cells=[...t.heading,...t.physical].filter(z=>z[1].trim());
    if(cells.map(z=>z[1]).join('\n')!==units[0]||!cells.every(z=>validRect(z[0],geom.width,geom.height)))return [];
    return cells.map(([bbox,text])=>projected({bbox,text,evidence:'grid-cell'}));
  }
  if(Array.isArray(locator.feeColumns)){
    if(!mapped||refs.length!==1||targets.length!==1||locator.feeColumns.length!==units.length)return [];
    const found=[],seen=new Set();
    for(const [i,index]of locator.feeColumns.entries()){
      const record=targets[0].price_boxes?.[index];
      if(!record||record.page!==num||record.method!=='panel_double_reading')return [];
      const cells=[['owner_box','owner_text'],['header','head'],['branch_box','branch'],['bbox','text']].filter(z=>record[z[1]]);
      if(cells.map(z=>record[z[1]]).join('\n')!==units[i])return [];
      for(const [key,term]of cells){
        const box=record[key];
        if(!validRect(box,geom.width,geom.height))return [];
        const k=box.join(',');
        if(seen.has(k))continue;seen.add(k);
        found.push(projected({bbox:box,text:record[term],evidence:'price-column'}));
      }
    }
    return found;
  }
  if(mapped&&Number.isInteger(locator.directoryRow)){
    if(targets.length!==1||refs.length!==1||units.length!==1)return [];
    const t=targets[0].printed_directory,i=locator.directoryRow;
    const row=t?.rows?.[i],boxes=t?.cell_boxes?.[i];
    if(!row||!boxes||boxes.length!==row.length||row.length!==t.columns.length||
      t.columns.map((c,j)=>c+'\n'+row[j]).join('\n')!==units[0])return [];
    const seen=new Set(),out=[];
    for(const [j,box]of boxes.entries()){
      if(!validRect(box,geom.width,geom.height))return [];
      if(seen.has(box.join(',')))continue;
      seen.add(box.join(','));out.push(projected({bbox:box,text:row[j],evidence:'directory-cell'}));
    }
    return out;
  }
  if(mapped&&Number.isInteger(locator.tariffIndex)){
    if(targets.length!==1||refs.length!==1||units.length!==1)return [];
    const p=targets[0],t=p.table_context?.[0],i=locator.tariffIndex;
    const row=t?.rows?.[i],rects=t?.cell_boxes?.[i];
    if(!p.verified_tariff||!row||!rects||rects.length!==row.length||row.length!==t.columns.length)return [];
    const seen=new Set(),target=[],words=[];
    for(const [j,box]of rects.entries()){
      const id=JSON.stringify(box);if(seen.has(id)||!row[j].trim())continue;
      if(!validRect(box,geom.width,geom.height))return [];
      seen.add(id);words.push(t.columns[j],row[j]);
      target.push(projected({bbox:box,text:row[j],evidence:'fee-cell'}));
    }
    if(matchKey(words.join(''))!==matchKey(units[0]))return [];
    return target;
  }
  if(mapped && Number.isInteger(locator.priceIndex)){
    const catalog=Object.values(passages).find(q=>q.priced_index)?.priced_index;
    const hit=catalog?.entries[locator.priceIndex];
    if(hit?.page===num && refs.length===1 && refs[0]===hit.ref && targets.length===1 &&
       validRect(hit.bbox,geom.width,geom.height) && matchKey(targets[0].text).includes(matchKey(hit.quote)) &&
       units.length===1 && matchKey(hit.quote)===matchKey(units[0])){
      return [projected({text:hit.quote,bbox:hit.bbox,evidence:'printed-price'})];
    }
    return [];
  }
  const byPassage=new Map();
  for(const p of onPage){
    const raw=mapped?[...(p.layout_evidence||[]),...(p.layout_cells||[])]:[];
    const lines=raw.filter(l=>validRect(l.bbox,geom.width,geom.height)).map(projected);
    // In a booklet, the same label often occurs in adjacent articles.
    // Only a real heading printed on this page can provide an article boundary.
    byPassage.set(p,lines);
  }
  const headings=[];
  for(const [p,lines] of byPassage){
    if(!p.article)continue;
    const matches=lines.filter(x=>matchKey(x.text)===matchKey(p.article));
    if(matches.length===1)headings.push({title:p.article,column:p.column,y:matches[0].bbox[1]});
  }
  let hits=[];
  for(const p of targets){
    const ref=refs.find(k=>passages[k]===p);
    const local=locator.spans?.filter(q=>q.page===num&&q.ref===ref)||[];
    if(locator.spans?.length&&!local.length)continue;
    const exact=mapped?sourceCellBoxes(p,ref,local,geom.width,geom.height):{boxes:[],matched:new Set()};
    hits.push(...exact.boxes.map(projected));
    if(local.length&&local.length===exact.matched.size)continue;
    const localUnits=local.length?local.filter(q=>!exact.matched.has(q)).map(q=>q.quote):units;
    const unitLines=localUnits.flatMap(u=>String(u).split('\n')).map(matchKey).filter(Boolean);
    const needles=unitLines.map(s=>s.replace(/^[가-힣]{1,18}[:：]/,'')).filter(s=>s.length>=4);
    const unitKey=unitLines.join('');
    const key=matchKey(p.text), corrected=(p.coordinate_reading_lines||[]).map(matchKey);
    const range=headings.filter(v=>v.title===p.article&&v.column===p.column);
    const start=range.length===1?range[0].y:0;
    const end=start?Math.min(h,...headings.filter(v=>v.column===p.column&&v.y>start+1).map(v=>v.y)):h;
    const candidates=[...byPassage.get(p)];
    const columns=(p.table_context||[]).flatMap(table=>table.columns||[]).map(matchKey);
    const hasRows=columns.some(c=>unitLines.some(line=>line.startsWith(c+':')));
    const columnBoxes=onPage.filter(other=>p.column&&p.column===other.column).flatMap(other=>byPassage.get(other));
    const columnRange=columnBoxes.length?boundsOf(columnBoxes):null;
    for(const l of extra){
      if(p.column&&(!columnRange||l.bbox[0]<columnRange[0]-4||l.bbox[2]>columnRange[2]+4))continue;
      const v=matchKey(l.text);
      if(v.length>=5&&(corrected.includes(v)||key.includes(v))&&validRect(l.bbox,w,h)&&
         !candidates.some(c=>matchKey(c.text)===v&&samePrintedLine(c.bbox,l.bbox)))candidates.push(l);
    }
    const possible=candidates.filter(x=>x.bbox[1]>=start-1&&x.bbox[1]<end&&x.bbox[2]-x.bbox[0]>.015*w);
    const across=spanningLines(p,localUnits,possible);
    for(const l of possible){
      const v=matchKey(l.text);
      if(v.length<3||(!key.includes(v)&&!corrected.includes(v)&&!l.native&&!(p.layout_cells||[]).some(c=>matchKey(c.text)===v)))continue;
      if(p.unresolved_columns?.some(t=>matchKey(t).includes(v)))continue;
      // Suppress ambiguous occurrences, even if they share the same page.
      if(possible.some(other=>matchKey(other.text)===v&&
        (Math.abs(other.bbox[1]-l.bbox[1])>5||Math.abs(other.bbox[0]-l.bbox[0])>8)))continue;
      if(hasRows && columns.includes(v))continue;
      if(field){
        const full=matchKey(field.key+field.source);
        if(!full.includes(v))continue;
      }else if(localUnits.length && !across.has(l) && !unitKey.includes(v) && !needles.some(t=>v.includes(t)))continue;
      if(l.origin&&l.origin.startsWith('ocr')&&p.ocr_lines?.some(x=>matchKey(x.text)===v&&x.confidence<.65))continue;
      hits.push(l);
    }
  }
  if(!field && !locator.spans && hits.length>1){
    const date=/기간|기한|일정|마감|언제|날짜/;
    const wanted=role==='when'?date:role==='how'?/방법|신청처|방문|온라인|신청서|제출처|접수처|신청 시/:null;
    const selected=wanted?hits.filter(l=>wanted.test(l.text)):[];
    // Only narrow a date to a row that actually includes a value.
    if(selected.length&&role==='when'&&selected.some(l=>/\d/.test(l.text)))
      hits=selected.filter(l=>/\d/.test(l.text));
    else if(selected.length && role==='how')hits=selected;
  }
  const unique=[];
  for(const l of hits.sort((a,b)=>a.bbox[1]-b.bbox[1]||a.bbox[0]-b.bbox[0])){
    if(!unique.some(x=>x.bbox.every((v,i)=>Math.abs(v-l.bbox[i])<3)))unique.push(l);
  }
  return targets.length===1 && !field && !locator.spans?.length ? comparisonColumn(unique,role,w) : unique;
}

// A cell is addressed by its extraction path and row ordinal, never by a
// recurring number alone. A merged cell can be taller than its neighbour.
function sourceCellBoxes(p,ref,spans,width,height){
  const boxes=[],matched=new Set();
  for(const s of spans){
    const name=String(s.id||'');
    if(!s.quote||!name.startsWith(ref+':'))continue;
    const tail=name.slice(ref.length+1);
    const grid=/^t(\d+)r(\d+)$/.exec(tail),index=/^cell(\d+)$/.exec(tail);
    if(index){
      const cell=p.layout_cells?.[+index[1]];
      if(cell&&validRect(cell.bbox,width,height)&&matchKey(cell.text).includes(matchKey(s.quote))){
        boxes.push({...cell,evidence:'layout-cell'});matched.add(s);
      }
    }
    if(!grid)continue;
    const t=p.table_context?.[+grid[1]], r=+grid[2];
    const row=t?.rows?.[r],bs=t?.cell_boxes?.[r];
    if(!Array.isArray(row)||!Array.isArray(bs)||row.length!==bs.length||row.length!==t.columns?.length)continue;
    const key=matchKey(s.quote);
    // Require some exact source characters from the row. A header by itself
    // does not uniquely establish a row, even with an identical column width.
    const present=row.map(v=>matchKey(v));
    const hasValue=present.some(v=>v&&((v.length>2&&key.includes(v))||(key.length>=4&&v.includes(key))||
       (/\d/.test(v)&&key.includes(':'+v))));
    if(!hasValue)continue;
    const lines=[];
    for(let j=0;j<bs.length;j++){
      if(!present[j]||!validRect(bs[j],width,height))continue;
      const omitted=p.unresolved_columns?.some(v=>matchKey(v).includes(present[j]));
      if(!omitted)lines.push({text:row[j],bbox:bs[j],evidence:'grid-row'});
    }
    if(r>0&&key.includes('/')&&lines.length){
      for(const [j,prev] of (t.rows[r-1]||[]).entries()){
        const cell=t.cell_boxes?.[r-1]?.[j];
        if(prev&&cell&&validRect(cell,width,height)&&key.includes(matchKey(t.columns[j]+' / '+prev+':')))
          lines.push({text:prev,bbox:cell,evidence:'grid-row'});
      }
    }
    if(lines.length){
      matched.add(s);
      // Horizontal neighbours with the same height belong to the same row.
      // Do not include a vertically merged parent in that rectangle.
      const blocks=[];
      for(const line of lines){
        const b=line.bbox,prev=blocks.at(-1),a=prev?.bbox;
        if(a&&Math.abs(b[0]-a[2])<1.1&&Math.abs(a[1]-b[1])<1.1&&Math.abs(a[3]-b[3])<1.1){
          prev.bbox=[a[0],a[1],b[2],a[3]];prev.text+=' '+line.text;
        }else blocks.push(line);
      }
      if(['physical_numeric_bands','physical_clock_paths'].includes(t.method)&&t.header_boxes?.length){
        const hs=t.header_boxes;
        if(hs.every(b=>validRect(b,width,height))){
          const rect=[Math.min(...hs.map(b=>b[0])),Math.min(...hs.map(b=>b[1])),Math.max(...hs.map(b=>b[2])),Math.max(...hs.map(b=>b[3]))];
          if(validRect(rect,width,height)&&rect[3]<=bs[0][1]+.6&&!boxes.some(q=>String(q.bbox)===String(rect)))
            blocks.push({text:t.columns.join(' '),bbox:rect,evidence:'grid-row'});
        }
      }
      const label=t.decision_caption;
      if(label&&validRect(label.bbox,width,height)&&key.includes(matchKey(label.header))&&
         !boxes.some(q=>String(q.bbox)===String(label.bbox))){
        blocks.push({text:label.header,bbox:label.bbox,evidence:'grid-row'});
      }
      boxes.push(...blocks);
    }
  }
  return {boxes,matched};
}

// For a long quote ending half-way across a printed line, keep every
// neighbouring printed line that a single unambiguous quote actually spans.
function spanningLines(p,units,lines){
  if(p.ocr||p.unresolved_columns?.length||p.ambiguous_panel)return new Set();
  const source=matchKey(p.text),chosen=new Set();
  for(const u of units){
    const needle=matchKey(u),i=source.indexOf(needle);
    if(needle.length<8||i<0||source.lastIndexOf(needle)!==i)continue;
    for(const line of lines){
      if(!line.text||line.origin?.startsWith('ocr')||line.parallel_segments||line.reading_order_inferred)continue;
      const v=matchKey(line.text),j=source.indexOf(v);
      if(j<0||v.length<3||source.lastIndexOf(v)!==j)continue;
      const overlap=Math.min(j+v.length,i+needle.length)-Math.max(i,j);
      if(overlap>=Math.min(7,v.length)&&overlap/v.length>.33)chosen.add(line);
    }
  }
  return chosen;
}

function evidenceForClauses(clauses,passages,refs){
  const spans=[];
  for(const c of clauses){
    const direct=c.direct_sources?.length?c.direct_sources:c.sources||[];
    const ids=c.fact_ids||[],rows=c.table_rows||[];
    // Context may live on another page. Keep its own quote and location.
    const linked=c.context_evidence;
    if(Array.isArray(linked)&&linked.length&&linked.every(x=>x.quote&&x.ref&&x.id&&
       x.id.startsWith(x.ref+':')&&refs.includes(x.ref)&&direct.includes(x.ref)&&
       passages[x.ref]?.page===x.page&&[...ids,...(c.context_ids||[])].includes(x.id))&&
       direct.every(ref=>linked.some(x=>x.ref===ref))){
      spans.push(...linked);
      continue;
    }
    for(const id of ids){
      const ref=direct.find(ref=>id.startsWith(ref+':'));
      const page=passages[ref]?.page;
      if(!ref||!page||!refs.includes(ref))continue;
      const grid=/^t(\d+)r(\d+)$/.exec(id.slice(ref.length+1));
      if(grid){
        const row=passages[ref].table_context?.[+grid[1]]?.rows?.[+grid[2]];
        if(!row)continue;
        const same=rows.find(x=>x.cells?.length===row.length&&row.every((s,i)=>matchKey(s)===matchKey(x.cells[i])));
        if(same)spans.push({id,ref,page,quote:row.filter(Boolean).join('\n')});
        else if(c.unit_evidence&&ids.length===1)spans.push({id,ref,page,quote:c.unit_evidence});
        continue;
      }
      if(c.unit_evidence)spans.push({id,ref,page,quote:c.unit_evidence});
    }
    if(c.unit_evidence&&!ids.length&&direct.length===1)spans.push({ref:direct[0],page:passages[direct[0]]?.page,quote:c.unit_evidence});
  }
  return spans;
}

// Font metrics from the embedded PDF and the text extractor use slightly
// different baselines. Only collapse two readings of the same ink.
function samePrintedLine(a,b){
  if(!a||!b)return false;
  const overlap=(i,j)=>(Math.min(a[j],b[j])-Math.max(a[i],b[i]))/Math.max(a[j]-a[i],b[j]-b[i],0.01);
  return overlap(0,2)>.83 && overlap(1,3)>.32;
}
