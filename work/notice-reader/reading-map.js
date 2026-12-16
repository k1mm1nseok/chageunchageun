// A guide has its own quoted evidence. A jump into the prose is offered only
// when the same fact id actually reached the matching visible explanation.
function readerList(row,spans){
  const table=row.display_table;
  if(!table||!['addresses','amounts'].includes(table.kind)||!table.before||!table.passage||
    [table.before,table.passage,table.after].filter(Boolean).join(' ')!==row.text||
    !(table.columns?.length>1&&table.columns.length<=5)||!table.rows?.length||
    !table.rows.every(r=>r.cells?.length===table.columns.length&&spans.some(s=>s.id===r.id)))return null;
  const el=element('table');el.className='brief-dates reading-pairs '+table.kind;
  el.setAttribute('aria-label',row.role+' '+table.columns.join(', '));
  el.setAttribute('role','table');
  const head=el.createTHead(),body=el.createTBody(),tr=head.insertRow();
  head.setAttribute('role','rowgroup');body.setAttribute('role','rowgroup');tr.setAttribute('role','row');
  for(const name of table.columns){
    const h=element('th',name);h.scope='col';h.setAttribute('role','columnheader');tr.append(h);
  }
  for(const r of table.rows){
    const line=body.insertRow();line.setAttribute('role','row');
    const title=element('th',r.cells[0]);title.scope='row';title.setAttribute('role','rowheader');line.append(title);
    for(let i=1;i<table.columns.length;i++){
      const td=line.insertCell();td.setAttribute('role','cell');
      if(table.kind==='amounts'){
        const label=element('span',table.columns[i]);label.className='pair-heading';
        label.setAttribute('aria-hidden','true');td.append(label);
      }
      td.append(element('span',r.cells[i]));
    }
  }
  return {el,before:table.before,after:table.after};
}
// Derive navigation words from the action in the approved sentence.
// Leave the source, core order, anchors and official names untouched.
function readingLabel(row){
  const old=row.role;
  if(row.when_needed||row.subject_title||row.schedule_note||row.source_note||row.calendar||row.display_table||row.scope_disputed)return old;
  const s=String(row.text||'').replace(/\s+/gu,'');
  if(!s||s.length>195||/^(?:예를들어|다만|이때|그중|해당하는경우|이경우)/u.test(s))return old;
  const first=s.split(/(?<=[요다])[.?!]/u)[0];
  const time=/(?:\d+월\d+일|\d+[.\/]\d+[.\/]|\d+시|[0-2]?\d:\d\d|매주|매월|연중|평일|주말|부터|이내|마감|까지|전날|다음날)/u;
  if(['언제','기간','일정','내용','할 일','신청 기간'].includes(old)){
    if(!time.test(s)&&/(?:이용|참여|신청|지원받|등록|수강|발급받|가입)(?:했|하셨|했던|한|하던|중인)(?:사람|분|회원|학생|이용자|가족|이용자들|대상자)(?:도|이라도|역시|라도).{0,15}(?:다시|새로|신청해야|신청하셔야|재신청)/u.test(first)
       &&/신청(?:을)?(?:해야|하셔야|하세요)|재신청해야/u.test(first)&&!/(?:않|아니|없|제외|면제)/u.test(first))return '다시 신청';
    if(!time.test(s)&&/(?:신청|등록)(?:을)?(?:해야|하셔야|하세요)/u.test(first)
       &&!/(?:이전|이후|동안|부터|다음|일전|일안|접수일|신청일|기한|미리|않|없|중인|해당하는|몇월)/u.test(first))return '할 일';
    if(time.test(first)&&!/(?:처리|심의|통보를받|받은뒤|받고나서|신청한뒤|접수일로부터|신청을받은|받은후|신청한다음|처리기한|접수한날|다음날)/u.test(first)&&/(?:신청|접수)(?:을|를)?(?:받|해요|하세요|할수있|할때|하셔|기간은|기간이|하면)/u.test(first)
       &&!/(?:선정결과|접수한뒤|심사|수업|납부|반환|지급|환불|신청한사람|신청서류|취소|신고|신청내역|결과발표|이의신청|이의제기|문의|접수번호|발급|신청해야|뒤에|받은날|접수된날)/u.test(first))return '신청 기간';
    if(!time.test(first)&&/만기는|만기일은/u.test(first)&&/(?:대출|융자|갚|상환)/u.test(first))return '갚는 기간';
  }
  if(['신청 방법','신청 기간','신청 후','기간','결과','내용','할 일','언제','일정'].includes(old)){
    if(!/(?:모집공고|오디션|참석|참여하|교육일정|신청기간)/u.test(first)&&/(?:선정결과|합격결과|심사결과|합격자|당첨자|선정자|선발결과|당첨결과)(?:명단)?(?:를|을|는|은|에게|께|가|이|는|에대해)?.{0,35}(?:발표|문자로알|공개|문자메시지|통보|알려|누리집에|게시|공고해)/u.test(s)
       && !/(?:신청해야|신청하세요|신청할수있|신청을받|지원하세요|서류를내|제출해야|이의를|이의신청|등록해야|납부|발급받|사실과다르|제외|취소)/u.test(s))return '결과 발표';
    if(!/(?:준비|신청하세요|신청해야|신청할|제출|제외|문의|납부|접수할|신청을받|자격|등록해야|취소|박탈)/u.test(s)&&/(?:대상자|합격자|신청자|참가자|지원자|수상자)(?:을|를|는|은|중).{0,22}(?:뽑|선정해요|선발해요|정해요)/u.test(first))return '선정 방법';
  }
  if(old==='준비물' && /(?:서류|증명서|명부|증명원|내역서|확인서|등본|초본|서식|원부|대장|통지서|고지서|신고서|납부서|발급서|영수증|이수증|등록증명)/u.test(first)&&!/(?:통장|카드|개설|면허증|인증서발급)/u.test(first)&& /발급받|발급할|뽑을수|출력할수/u.test(first)&&
     /(?:에서|온라인|인터넷|홈페이지|로그인|창구|직접|무인발급기)/u.test(first)&&
     !/(?:준비|추가로내|발급받은|이내발급|발급일|확인할때|찾을수없|사본|원본)/u.test(first))return '서류 발급';
  if(old==='준비물' && /(?:을|를|은|는|도)추가로(?:내|준비|제출|가져)/u.test(first)&&!/(?:경우를제외|예외|말고|아니|없어|않아)/u.test(s))return '추가 서류';
  return old;
}
function readingNeighbour(a,b){
  if(!a||!b || a.role!==b.role || a.when_needed!==b.when_needed || a.subject_title!==b.subject_title ||
    a.subject!==b.subject || a.subject_key!==b.subject_key || JSON.stringify(a.programmes||[])!==JSON.stringify(b.programmes||[]))return false;
  if(['예외','주의할 점','조건','대상','내용','기간','언제','신청 기간','이용 시간','제출 기한','일정','결과 발표'].includes(a.role))return false;
  return [a,b].every(x=>!x.display_table&&!x.calendar&&!x.source_note&&!x.scope_disputed&&!x.field_witness&&
    x.text?.length<135&&!/^(?:다만|단,|그런데|그중|이때|이경우|이 경우)/u.test(x.text));
}
function readingMap(mast,result,rows,sections,jump){
  const plan=result?.reading_guide;
  if(!plan?.lines?.length)return false;
  const sources=result.passages,items=plan.lines.filter(x=>x.text&&x.spans?.length&&
    x.spans.every(s=>s.quote&&sources[s.ref]?.page===s.page))
    .map(row=>({...row,role:readingLabel(row)}));
  if(!items.length)return false;
  const roles={
    '서류 발급':['how','papers'],'추가 서류':['bringRule','papers'],'다시 신청':['action','papers'],'결과 발표':['result','date'],'갚는 기간':['when','money'],
    '대상':['who','person'],'조건':['eligibility','person'],'기간':['when','date'],'언제':['when','date'],
    '어디서':['place','place'],'신청 방법':['how','papers'],'할 일':['action','papers'],'준비물':['bringRule','papers'],
    '비용':['what','money'],'지원 내용':['what','wallet'],'바뀐 점':['change','papers'],'주의할 점':['caution','important'],
    '신청 기간':['when','date'],'이용 시간':['when','date'],'제출 기한':['when','date'],'교육 기간':['when','date'],
    '작성할 칸':['action','papers'],'제출 방법':['how','papers'],'예약 방법':['how','papers'],'신청 후':['action','papers'],
    '선정 방법':['how','papers'],'내는 곳':['place','place'],'내는 돈':['what','money'],'돈을 낼 때':['when','money'],
    '이용 방법':['how','papers'],'작성 방법':['how','papers'],'일정':['when','date'],'예외':['exception','important'],'문의':['contact','phone']
  };
  const panel=element('section');panel.className='notice-brief verified-brief';
  const h=element('h2','핵심 정리');h.id='brief-title';
  panel.setAttribute('aria-labelledby',h.id);
  const dl=element('dl');dl.className='guide-fields';
  const extra=element('section');extra.className='notice-brief verified-brief situations';
  const when=element('h2','상황별 안내');when.id='guide-scenarios';when.tabIndex=-1;
  extra.setAttribute('aria-labelledby',when.id);
  extra.append(when);
  const groups=new Map();
  function group(label){
    if(!label)return dl;
    if(groups.has(label))return groups.get(label);
    const list=element('dl');list.className='guide-fields';
    const name=element('h3',label);name.id='guide-scene-'+(groups.size+1);name.tabIndex=-1;
    name.className='situation-label';
    list.setAttribute('aria-labelledby',name.id);extra.append(name,list);groups.set(label,list);
    return list;
  }
  let lastSubject=null,subjectList=null,subjectCount=0;
  const grouped=items.some(x=>x.subject_title);
  panel.append(h);
  if(!grouped)panel.append(dl);
  function mainList(key){
    if(!grouped)return dl;
    // A distinct visual and accessible heading scopes the entire list.
    const title=key||'그 밖의 안내';
    if(subjectList&&lastSubject===title)return subjectList;
    const name=element('h3',title);name.tabIndex=-1;
    name.className='situation-label printed-subject';
    name.id='printed-topic-'+(++subjectCount);
    subjectList=element('dl');subjectList.className='guide-fields';
    subjectList.setAttribute('aria-labelledby',name.id);
    panel.append(name,subjectList);lastSubject=title;
    return subjectList;
  }
  for(const [index,{role:label,text,spans,programmes}] of items.entries()){
    const [role,icon]=roles[label]||['intro','papers'];
    const list=items[index].when_needed?group(items[index].when_needed):mainList(items[index].subject_title);
    const dd=addField(list,{label,text,role,icon});
    const field=dd.parentElement;
    field.dataset.guidePoint=String(index+1);
    const prev=field.previousElementSibling;
    if(prev&&prev.querySelector('dt')?.textContent===label){
      field.classList.add('related');
      if(readingNeighbour(items[index-1],items[index])){
        const pos=Number(prev.dataset.followNumber||1)+1;
        if(pos<=4){
          field.dataset.followNumber=String(pos);
          field.classList.add('same-step');
        }else field.dataset.followNumber='1';
      }
    }
    const words=dd.querySelector('.guide-words');
    words.replaceChildren();
    const owners=items[index].subject?[items[index].subject]:programmes;
    if(!items[index].subject_title&&owners?.length){
      const subject=element('span',owners.join(', '));
      subject.className='programme-owner';words.append(subject);
    }
    const parallel=readerList(items[index],spans);
    const lead=parallel?parallel.before:text;
    for(const piece of lead.split(/(?<=[요다죠음함]\.)\s+(?=[^\s])/u)){
      const sentence=element('span',piece+' ');sentence.className='map-sentence';words.append(sentence);
    }
    distinguishChoices(words,field.classList.contains('related')||
        (items[index+1]?.role===label&&items[index+1]?.when_needed===items[index].when_needed));
    emphasiseFacts(words);
    // The printed scenario is context in the viewer, never the proof
    // of a new number or an anchor for jumping to a different paragraph.
    const situations=Array.isArray(items[index].situation_context)?items[index].situation_context.filter(s=>
      s?.context_kind==='printed_question' && s.quote && sources[s.ref]?.page===s.page &&
      sources[s.ref].text?.replace(/\s+/g,'').includes(s.quote.replace(/\s+/g,''))):[];
    const linked=spans.concat(situations);
    // The question describes the setting of the answer. Keep this context
    // visible without using it as evidence for dates in the answer.
    const caseCaption=items[index].context_caption;
    if (caseCaption && Array.isArray(caseCaption.from) && caseCaption.from.length && caseCaption.text &&
         !items[index].subject_title && !owners?.length &&
         caseCaption.from.every(q=>q && linked.some(s=>s.id===q.id && s.quote===q.quote &&
           sources[s.ref]?.text?.replace(/\s+/g,'').includes(q.quote.replace(/\s+/g,''))))) {
      const context=element('span',caseCaption.text);
      context.className='programme-owner case-label';
      words.prepend(context);
    }
    const refs=[...new Set(linked.map(s=>s.ref))], pages=[...new Set(linked.map(s=>s.page))];
    const chosen=rows.map(r=>({r,n:spans.filter(s=>r.clause?.fact_ids?.includes(s.id)).length}))
      .filter(({r,n})=>n&&r.clause?.state==='generated'&&!r.clause?.missing_explanation&&r.row?.closest('.document-section'))
      .sort((a,b)=>b.n-a.n)[0]?.r;
    const dest=chosen?.row.closest('.reading-row'),pos=sections.indexOf(chosen?.row.closest('.document-section'));
    const inner=element(dest&&pos>=0?'a':'div');inner.className=dest&&pos>=0?'read-detail':'map-text';
    if(dest&&pos>=0){
      if(!dest.id)dest.id='guide-detail-'+index;
      dest.tabIndex=-1;inner.href='#'+dest.id;
      inner.setAttribute('aria-description',label+' 쉬운 풀이로 이동');
      inner.onclick=e=>{e.preventDefault();jump(pos,dest)};
    }
    inner.append(words);dd.append(inner);
    if(items[index].schedule_note){
      const note=element('span',items[index].schedule_note);note.className='schedule-context';words.prepend(note);
    }
    if(items[index].source_note){
      const note=element('p',items[index].source_note);note.className='calendar-clarify';inner.after(note);
      const stack=element('div');stack.className='guide-stack';inner.before(stack);stack.append(inner,note);
    }
    if(parallel){
      let parent=dd.querySelector('.guide-stack');
      if(!parent){
        parent=element('div');parent.className='guide-stack';inner.before(parent);parent.append(inner);
      }
      parent.classList.add('with-pairs');inner.after(parallel.el);
      if(parallel.after){
        const rest=element('p',parallel.after);rest.className='guide-words pair-note';emphasiseFacts(rest);
        parallel.el.after(rest);
      }
    }
    const dates=items[index].calendar_rows;
    if(dates?.rows?.length&&dates.rows.every(r=>spans.some(s=>s.id===r.id))){
      // A date table is part of the guide, not part of the jump link.
      const table=element('table');table.className='brief-dates';
      const thead=table.createTHead(),tr=thead.insertRow(),body=table.createTBody();
      for(const k of dates.columns){
        const th=element('th',k);th.scope='col';tr.append(th);
      }
      for(const row of dates.rows){
        const line=body.insertRow(),th=element('th',row.category);
        const td=element('td');
        if(row.period.includes('\n'))td.style.whiteSpace='pre-line';
        for(const value of row.period.split(/(?<=부터) /u)){
          if(td.childNodes.length)td.append(' ');
          td.append(element('span',value));
        }
        th.scope='row';line.append(th,td);
      }
      table.setAttribute('aria-label',dates.columns[0]+'에 따른 '+dates.columns[1]);
      let stack=dd.querySelector('.guide-stack');
      if(!stack){
        stack=element('div');stack.className='guide-stack';inner.before(stack);stack.append(inner);
      }
      stack.append(table);
    }
    const actions=element('div');actions.className='field-actions';
    const sheet=element('aside');
    sheet.locator={passages:sources,refs,units:linked.map(s=>s.quote),role,label,spans:linked};
    for(const page of pages){
      const link=element('a',page+'쪽 원본 PDF 열기');
      link.target='_blank';link.href=originalUrl+'#page='+page;link.rel='noopener';sheet.append(link);
      for(const ref of refs)if(sources[ref].page===page){
        const scenario=situations.filter(s=>s.ref===ref);
        if(scenario.length){
          const ask=element('blockquote');ask.className='quoted-evidence';
          ask.append(element('strong','원문에서 물어본 상황'),element('p',scenario.map(s=>s.quote).join('\n')));
          sheet.append(ask);
        }
        const local=spans.filter(s=>s.ref===ref);
        const cells=local.filter(s=>/:t\d+r\d+$/.test(s.id));
        const quotes=[...new Set(local.filter(s=>!cells.includes(s)).map(s=>s.quote))];
        if(quotes.length){
          const hit=element('blockquote',quotes.join('\n'));hit.className='quoted-evidence';sheet.append(hit);
        }
        if(cells.length){
          const cellText=element('div');cellText.className='quoted-evidence derived-grid-text';
          cellText.append(element('strong','표에서 읽은 내용'));
          for(const v of new Set(cells.map(s=>s.quote)))cellText.append(element('p',v.replaceAll('[표시 없음]','(빈칸)')));
          sheet.append(cellText);
        }
        const context=element('details');context.className='source-context';
        context.append(element('summary','앞뒤 내용 함께 읽기'));appendOriginal(context,sources[ref]);sheet.append(context);
      }
    }
    const caption=pages.length>3?'원문 '+pages.length+'곳 보기':'원문 '+pages.join(', ')+'쪽 보기';
    const b=sourceControl(actions,caption,sheet,'map-evidence-'+index);
    const sibling=items.some((other,j)=>j!==index&&other.role===label);
    b.setAttribute('aria-label',label+' '+caption+(sibling?' '+text.slice(0,24).trim():''));
    if(sibling && text.length>24)b.setAttribute('aria-description',text);
    dd.append(actions);
  }
  panel.classList.toggle("has-subjects",grouped);
  crossReadings(panel,plan.cross_views,sources);
  priceColumns(panel,plan.price_views,sources);
  referenceMatrix(panel,items,plan,sources);
  guidePointers(panel,items,result.title);
  mast.querySelector('.document-heading').after(panel);
  if(groups.size)panel.after(extra);
  return true;
}

// Pointers in a long guide, never an alternative summary. Nothing is hidden,
// reordered or given a new scope. Names must exist in the actual title AND
// the opening words of the sentence. No classifier or external keywords.
function guidePointers(panel,items,title){
  const rows=[...panel.querySelectorAll('.guide-fields > div[data-guide-point]')]
    .map(node=>({node,row:items[Number(node.dataset.guidePoint)-1]})).filter(x=>x.row);
  if(rows.length<8||rows.some(x=>x.row.subject_title)||
     rows.reduce((n,x)=>n+x.row.text.length,0)<595)return;
  const runs=readingRuns(rows);
  const groups=String(title||'').match(/[가-힣]{2,10}(?:\s*[,·ㆍ/]\s*[가-힣]{2,10}){1,5}/gu)||[];
  const labels=[...new Set(groups.flatMap(g=>g.split(/\s*[,·ㆍ/]\s*/u)))]
    .filter(t=>t.length>=2&&!/^(?:기간|방법|시간|대상|관련|변경|접수|등|기타|또는|신청|공고|이용|시설|기간별|접수처|개요|제출|안내|모집|원칙|공통|지원|사업)$/.test(t));
  const focus=[];
  for(const t of labels){
    const rx=new RegExp('^'+t+'(?:[. ,·ㆍ/(:「]|은|는|을|를|이 |의 |가 |하려|할 |하실|신청|하면|한 |과 |와 |대상|기간|후 |$)','u');
    const i=rows.findIndex(({row})=>rx.test(row.text.trim()));
    if(i<0||focus.some(x=>x.i===i))continue;
    focus.push({i,text:t});
  }
  const route=[];
  if(focus.length>=2&&focus.length<=5){
    route.push(...focus);
  }else{
    // When subjects cannot be named safely, point at labels already printed
    // by the guide. Repeated labels lead to their first occurrence.
    const preferred=['신청 기간','제출 기한','신청 방법','제출 방법','작성 방법','할 일','준비물','신청 후','예약 방법','작성할 칸','내는 곳','조건','이용 방법','비용','수수료','내는 돈','지원 내용','바뀐 점','이용 시간','기간','어디서','대상','선정 방법','언제','교육 기간','일정','주의할 점','예외','결과'];
    const selected=[];
    // Give space in the short contents to longer, tangible tasks. A
    // repeated label must always take readers to its FIRST occurrence.
    const multi=runs.filter(r=>r.to-r.from>=2&&preferred.includes(r.text)&&r.text!=='주의할 점')
                    .map(r=>r.text);
    for(const label of new Set([...multi,...preferred])){
      const i=rows.findIndex(({row})=>row.role===label);
      if(i<1||selected.some(x=>Math.abs(x.i-i)<2))continue;
      selected.push({i,text:label});
      if(selected.length===5)break;
    }
    if(selected.length>=2)route.push(...selected);
  }
  for(const {i,text} of route){
    const node=rows[i].node;
    node.tabIndex=-1;node.id='guide-place-'+(i+1);
    node.dataset.guidePlace=text;
  }
}

// Keep independent table columns in their printed scope. A data link is
// accepted only if the title, header, qualifier and full cell still match.
function priceColumns(panel,groups,passages){
  if(!Array.isArray(groups)||!groups.length)return;
  let dl=null;
  for(const [n,g] of groups.entries()){
    const p=passages[g.ref];if(!p||p.page!==g.page||!g.rows?.length)continue;
    const refs=g.rows.map(r=>p.price_boxes?.[r.index]);
    if(!refs.every((c,i)=>c?.method==='panel_double_reading'&&c.page===g.page&&c.owner===g.owner&&
      g.ref===g.rows[i].ref&&[c.owner_text,c.head,c.branch,c.text].filter(Boolean).join('\n')===g.rows[i].quote))continue;
    if(!dl){
      const header=element('h3','이용 요금');header.className='situation-label printed-subject';
      header.id='guide-charges';header.tabIndex=-1;
      dl=element('dl');dl.className='guide-fields price-columns';dl.setAttribute('aria-labelledby',header.id);
      panel.append(header,dl);
    }
    const dd=addField(dl,{label:g.owner,text:'',icon:'money',role:'what'});
    dd.replaceChildren();
    const box=element('div');box.className='guide-stack cell-groups';
    const grid=element('div');grid.className='price-entries';box.append(grid);
    const quotes=[];
    for(const [i,r] of g.rows.entries()){
      const table=element('table');table.className='brief-dates vertical-rate';
      const col=element('div');grid.append(col);col.append(table);
      const cap=table.createCaption();cap.append(r.title);
      const body=table.createTBody();
      let first=null;
      for(const v of (r.prices||r.details||[])){
        const [tag,key,t]=r.prices?v:['',...v];
        if(tag&&tag!==first){
          const h=element('th',tag);h.colSpan=2;h.className='rate-range';body.insertRow().append(h);
          first=tag;
        }
        const tr=body.insertRow(),h=element('th',key);
        h.scope='row';
        const td=element('td',t);td.style.whiteSpace='pre-line';
        tr.append(h,td);
        if(r.prices)table.classList.add('price-values');
      }
      if(r.note)col.append(element('p',r.note));
      quotes.push(r.quote);
    }
    const actions=element('div');actions.className='field-actions';
    const sheet=element('aside'),link=element('a',g.page+'쪽 원본 PDF 열기');
    link.target='_blank';link.href=originalUrl+'#page='+g.page;link.rel='noopener';sheet.append(link);
    for(const s of quotes){
      const block=element('blockquote',s);block.className='quoted-evidence';sheet.append(block);
    }
    sheet.locator={passages,refs:[g.ref],units:quotes,role:'what',label:g.owner,feeColumns:g.rows.map(row=>row.index)};
    const caption='원문 '+g.page+'쪽 보기';
    const show=sourceControl(actions,caption,sheet,'map-charge-'+n);
    show.setAttribute('aria-label',g.owner+' '+g.rows.map(r=>r.title).join(' ')+' '+caption);
    dd.append(box,actions);
  }
}

// Typographic landmarks, never a second generated summary. Leave every
// character, link, qualifier and spoken sentence in the approved order.
function distinguishChoices(words,related) {
  const choices=[];
  for(const span of words.querySelectorAll('.map-sentence')){
    const text=span.textContent;
    const clause=text.match(/^(?=.{2,26} (?:.{8,}))([가-힣A-Za-z·ㆍ ]{2,21}?(?:인 경우(?:에는|에|는)?|하는 경우(?:에는|에|는)?|할 때(?:는|에는)?|하면|이라면|하는 사람은|한 사람은|일 때는|받으면|라면|해야 하면))(?=[ ,])/u);
    const who=text.match(/^(([가-힣·ㆍ ]{0,24})(?:가구|세대|신청자|참가자|보호자|대리인|본인|소유자|학생|근로자|대상자|사람|가정|가족|사업자|어르신|장애인|외국인|이용자|단체|직원|회원|어린이|청소년|성인|고객|아동|기관|법인|부모)(?:은|는|만))(?= )/u);
    const label=(clause||who)?.[1]?.trim();
    if(!label||label.length>text.trim().length*.61||label.length<3||label==='한 사람은'||
       /^(?:다만|그리고|따라서|또한|그때|이 경우|이때|그 경우|그 밖|없으면|신청하면$|다른 경우)/.test(label))continue;
    choices.push({span,label});
  }
  if(!choices.length||(!related&&new Set(choices.map(t=>t.label)).size<2))return;
  for(const {span,label}of choices){
    const node=span.firstChild;
    if(!node||node.nodeType!==3||!node.textContent.startsWith(label))continue;
    const start=element('span',label);start.className='choice-lead';
    span.insertBefore(start,node);node.deleteData(0,label.length);
  }
}

function readingRuns(rows){
  // Only continuous items with the same printed label share a rhythm.
  // Their separate sources / labels remain available on touch and keyboard.
  let runs=[],at=0;
  for(let end=1;end<=rows.length;end++){
    if(end<rows.length&&rows[at].row.role===rows[end].row.role)continue;
    if(end-at>=2){
      const block=rows.slice(at,end);
      for(const [i,{node}]of block.entries()){
        node.classList.add(i?'map-follow':'map-band');
        if(i===block.length-1)node.classList.add('map-end');
      }
      const leads=block.flatMap(({node})=>[...node.querySelectorAll('.choice-lead')]);
      if(leads.length>1&&new Set(leads.map(x=>x.textContent)).size===1){
        for(const lead of leads)lead.replaceWith(document.createTextNode(lead.textContent));
      }
      runs.push({from:at,to:end-1,text:rows[at].row.role});
    }
    at=end;
  }
  return runs;
}

// Preserve the physical row and its own proof. No dot means zero, and
// a merged dimension cannot be interpreted as a new amount.
function referenceMatrix(panel,items,plan,sources){
  const view=plan.reference_matrix;
  if(!view || items.length!==plan.lines.length)return;
  const {ref,columns,records,replace,number_start:n,unit,page}=view;
  const passage=sources[ref],paper=passage?.table_context?.[0];
  const same=(x,y)=>typeof x==='string'&&typeof y==='string'&&x.replace(/\s+/g,'')===y.replace(/\s+/g,'');
  const seq=(a,b)=>a?.length===b?.length&&a.every((v,i)=>same(v,b[i]));
  if(!paper || passage.page!==page || paper.page!==page || !Array.isArray(columns) || !Array.isArray(records)
      || !Array.isArray(replace) || !Number.isInteger(n) || n<1 || n>3 || columns.length<n+2 || columns.length>7
      || !seq(columns,paper.columns) || records.length<3 || records.length!==paper.rows?.length ||
      !records.every((r,i)=>r.id===ref+':t0r'+i && r.cells?.length===columns.length && seq(r.cells,paper.rows[i]) &&
        same(r.quote,columns.map((v,j)=>v+':'+r.cells[j]).join(''))))return;
  if(unit&&(!unit.quote || !passage.text?.replace(/\s+/g,'').includes(unit.quote.replace(/\s+/g,'')) ||
      !unit.quote.replace(/\s+/g,'').includes('단위:'+unit.label.replace(/\s+/g,'')) && !unit.quote.replace(/\s+/g,'').includes('단위：'+unit.label.replace(/\s+/g,''))))return;
  const existing=[...panel.querySelectorAll('.guide-fields>div[data-guide-point]')];
  const moves=[];
  for(const i of replace){
    const row=items[i],s=row?.spans?.[0],r=records.find(v=>v.id===s?.id);
    const old=existing.find(v=>+v.dataset.guidePoint===i+1);
    if(!s||s.ref!==ref||s.page!==page||!old||!r||row.spans.length!==1||!same(s.quote,r.quote)||
       !same(row.text,columns.map((v,j)=>v+r.cells[j]).join('')))return;
    moves.push(old);
  }
  const host=element('section');host.className='reading-grid';
  const txt=x=>x.replace(/\s+/gu,'');
  const phrase=new Map([
    ['가구원수','가구원 수'],['세대원수','세대원 수'],['인원수','인원 수'],['소득기준','소득 기준'],
    ['신청자수','신청한 사람 수'],['신청유형','신청 구분'],['단지명','단지 이름'],['신청율','신청률'],
    ['건강보험료본인부담금','내가 내는 건강보험료'],['본인부담금','내가 내는 금액'],
    ['참가인원','참가하는 사람 수'],['모집인원','뽑는 인원'],['모집호수','모집하는 집 수'],
    ['납부금액','내야 하는 금액'],['이용금액','이용 금액'],['수강정원','수강 정원']
  ]);
  const flat=columns.map(txt);
  const home=flat.includes('모집호수')&&flat.includes('단지명');
  const people=/^(?:가구|세대|인)원수$/u.test(flat[0]);
  const rateAt=flat.findIndex(k=>/^(?:신청율|신청률)$/u.test(k));
  const numeric=(r,key)=>Number(r.cells[flat.indexOf(key)].replace(/,/g,''));
  const rate=home&&rateAt!==-1&&flat.includes('신청자수')&&records.every(r=>{
    const jobs=numeric(r,'모집호수'),people=numeric(r,'신청자수');
    const shown=r.cells[rateAt].replace(/\s+/g,'');
    return jobs>0 && /^\d+(?:\.\d+)?%$/.test(shown)&&Math.abs(100*people/jobs-parseFloat(shown))<=.501;
  });
  const label=x=>{
    if(txt(x)==='형별'&&home)return '주택형';
    if(txt(x)==='모집호수'&&!home||txt(x)==='신청유형'&&!home)return x;
    return phrase.get(txt(x))||x;
  };
  const parts=columns.map(v=>v.split(/\s+\/\s+/u));
  const last=parts.at(-1);
  let groupAt=columns.length;
  if(last.length===2)while(groupAt>n && parts[groupAt-1].length===2 &&
      txt(parts[groupAt-1][0])===txt(last[0]))groupAt--;
  if(groupAt===columns.length-1)groupAt=columns.length;
  const group=groupAt<columns.length?label(last[0]):'';
  const labels=parts.map((p,i)=>i>=groupAt?label(p[1]):label(columns[i]));
  const title=element('h3',people?labels[0]+'별 기준':home?'주택형별 신청 현황':labels[0]+'별로 보기');
  title.id='comparison-title';host.setAttribute('aria-labelledby',title.id);host.append(title);
  if(rate)host.append(element('p','신청률은 모집하는 집 수에 비해 얼마나 많은 사람이 신청했는지 보여 줘요.'));
  const table=element('table');table.className='comparison-table';
  table.setAttribute('role','table');table.setAttribute('aria-labelledby',title.id);
  const head=table.createTHead(),h=head.insertRow(),h2=group?head.insertRow():null;
  head.setAttribute('role','rowgroup');h.setAttribute('role','row');h2?.setAttribute('role','row');
  const th=(s,row=h,span=false)=>{
    const x=element('th',s);
    x.setAttribute('role','columnheader');x.scope='col';
    if(group&&span)x.rowSpan=2;
    row.append(x);return x;
  };
  for(let i=0;i<groupAt;i++)th(labels[i],h,true);
  if(group){
    const parent=th(group);parent.scope='colgroup';parent.colSpan=labels.length-groupAt;
    for(let i=groupAt;i<labels.length;i++)th(labels[i],h2);
  }
  th('원문',h,true);
  const body=table.createTBody();body.setAttribute('role','rowgroup');
  const status=element('p');status.className='comparison-meta';status.setAttribute('role','status');
  const show=(value,index)=>{
    if(typeof evidence!=='undefined'&&evidence?.button&&host.contains(evidence.button))closeEvidence();
    let count=0;
    [...body.rows].forEach((tr,i)=>{
      tr.hidden=value!==null && records[i].cells[0]!==value;
      if(!tr.hidden)count++;
    });
    const total=records.length;
    const note=value===null?'':value+' 항목 '+count+'개를 보여 드려요.';
    status.textContent=[note,unit?'단위는 '+unit.label+(/[원명건점]$/.test(unit.label)?'이에요.':'예요.'):''].filter(Boolean).join(' ');
    if(value===null)status.removeAttribute('aria-label');
    else status.setAttribute('aria-label','전체 '+total+'개 중 '+note);
    choice.querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',String(i===index)));
  };
  const tags=[...new Set(records.map(r=>r.cells[0]))];
  const choice=element('div');choice.className='comparison-choose';
  if(tags.length>=2&&tags.length<=14&&records.length>=6&&tags.every(v=>v.length<=14)){
    choice.setAttribute('role','group');choice.setAttribute('aria-label',labels[0]+'별로 보기');
    [null,...tags].forEach((v,i)=>{
      const b=element('button',v===null?'전체':v);
      b.type='button';b.addEventListener('click',()=>show(v,i));choice.append(b);
    });
    host.append(choice);
  }
  host.append(status);
  if(records.some(r=>r.cells.some(v=>/^[-–—−―－]$/u.test(v)))){
    const note=element('p','가로줄이 있는 칸은 원문에도 숫자가 없어요.');
    note.className='comparison-meta';host.append(note);
  }
  host.append(table);
  const marker=(s)=>{
    const label=element('span',s);label.className='comparison-key';label.setAttribute('aria-hidden','true');return label;
  };
  for(const [i,r] of records.entries()){
    const tr=body.insertRow();tr.setAttribute('role','row');
    const key=r.cells.slice(0,n).join(' ');
    for(let j=0;j<columns.length;j++){
      const c=element(j===0?'th':'td');
      c.setAttribute('role',j===0?'rowheader':'cell');
      if(!j)c.scope='row';
      if(j===groupAt&&group){const common=marker(group);common.classList.add('row-group-name');c.append(common)}
      if(!j)c.className='comparison-index';
      else if(j>=n)c.className='comparison-value';
      else c.className='comparison-category';
      c.append(marker(labels[j]),element('span',r.cells[j]));tr.append(c);
    }
    const dest=tr.insertCell();dest.className='comparison-source';dest.setAttribute('role','cell');
    const sheet=element('aside'),rowSpan={ref,id:r.id,quote:r.quote,page,offset:0};
    const spans=[rowSpan];if(unit)spans.push({id:unit.id,quote:unit.quote,ref,page,offset:0});
    sheet.locator={passages:sources,refs:[ref],spans,units:spans.map(s=>s.quote),label:key,role:'intro'};
    const anchor=element('a',page+'쪽 원본 PDF 열기');anchor.target='_blank';
    anchor.href=originalUrl+'#page='+page;anchor.rel='noopener';sheet.append(anchor);
    const quote=element('blockquote');quote.className='quoted-evidence derived-grid-text';
    quote.append(element('strong','표에서 읽은 내용'),element('p',r.quote));if(unit)quote.append(element('p',unit.quote));
    sheet.append(quote);
    const context=element('details');context.className='source-context';
    context.append(element('summary','앞뒤 내용 함께 읽기'));appendOriginal(context,passage);sheet.append(context);
    const caption='원문 '+page+'쪽',control=sourceControl(dest,caption,sheet,'comparison-evidence-'+i);
    control.setAttribute('aria-label',key+' '+caption);
  }
  show(null,0);
  // All substitutions are lossless and all targets are in place first.
  panel.append(host);
  moves.forEach(el=>el.remove());
}

// Preserve the two printed axes instead of serialising the grid into a
// list of sentences. The same coordinates open the corresponding paper.
function gridDates(numbers){
  const ranges=[];
  for(const day of numbers){
    const end=ranges.at(-1);
    if(end && end[1]===day-1)end[1]=day;
    else ranges.push([day,day]);
  }
  return ranges.map(([a,b])=>a===b?a+'일':a+'~'+b+'일').join(', ');
}
function gridNote(printed){
  // Full-clause templates only. Never generalise one row's discount to another.
  const t=printed.replace(/^ *\d{1,2}\. +/u,'').trim();
  const u=t.replace(/\s/gu,'');
  let m;
  if(m=u.match(/^(\d+)회단가\(부가세포함\)$/u))return m[1]+'번 쓸 때 내는 돈이에요. 부가가치세도 들어 있어요.';
  if(m=u.match(/^([가-힣]{2,10})을위한([가-힣]{2,10})사용은기준액의(\d{1,3})%금액적용$/u)){
    const subject=t.split(/을\s*위한/u)[0].trim();
    return subject+'을 위해 '+m[2]+((m[2].charCodeAt(m[2].length-1)-44032)%28?'을':'를')+' 쓰면 기본 요금의 '+m[3]+'%를 내요.';
  }
  if(m=u.match(/^기본사용시간을초과할경우,?(\d+)(분|시간)당기준액의(\d{1,3})%추가부과$/u))
    return '정해진 시간을 넘기면 '+m[1]+m[2]+'마다 기본 요금의 '+m[3]+'%를 더 내요.';
  if(m=t.match(/^(.{1,32}?)(?:을|를) 위한 사전\s*사용 시에도 (.{1,14}?)는 할인 불가$/u))
    return m[1]+' 때문에 미리 써도 '+m[2]+'는 깎아 주지 않아요.';
  if(m=t.match(/^(.{1,36}?) 동일 적용$/u))return m[1]+'에 모두 같은 요금이 적용돼요.';
  return t;
}
function smallGridTitle(s){
  const nouns={'대관':'장소를 빌릴','대여':'빌릴','이용':'이용할','방문':'방문할','관람':'관람할',
    '예약':'예약할','체험':'체험할','신청':'신청할','등록':'등록할','접수':'접수할'};
  const fees={'대관료':'장소를 빌리는 비용','대여료':'빌리는 비용','입장료':'들어갈 때 내는 돈','수강료':'수업을 들을 때 내는 돈'};
  const days=s.match(/^([가-힣]{2})\s*가능\s*(?:일정|일|날짜)$/u);
  if(days&&Object.hasOwn(nouns,days[1]))return nouns[days[1]]+' 수 있는 날';
  return Object.hasOwn(fees,s)?fees[s]:s;
}
function crossReadings(panel,views,passages){
  if(!Array.isArray(views))return;
  for(const [n,g] of views.entries()){
    const p=passages[g.ref],e=p?.cross_readings?.[g.index],d=e?.display;
    if(!d||e.method!=='explicit_cross_reading_v1'||e.page!==g.page||p.page!==g.page||g.kind!==d.kind||
       !g.which?.length||!g.which.every(j=>Number.isInteger(j)&&d.data[j]))continue;
    const calendar=d.kind==='calendar',title=smallGridTitle(e.title);
    const dl=element('dl');dl.className='guide-fields source-grid';
    const dd=addField(dl,{label:title,text:'',icon:calendar?'calendar':'money',role:calendar?'when':'what'});
    const box=element('div');box.className='guide-stack cell-groups';
    const group=(name,cols)=>{
      const tbl=element('table');tbl.className='brief-dates simple-grid';
      const cap=tbl.createCaption();cap.textContent=name;
      tbl.setAttribute('role','table');
      if(cols && cols.length>3)tbl.classList.add('many-charges');
      if(cols){
        const tr=tbl.createTHead().insertRow();
        for(const col of cols){
          const th=element('th',col);th.scope='col';tr.append(th);
        }
      }
      const body=tbl.createTBody();
      body.setAttribute('role','rowgroup');box.append(tbl);
      return body;
    };
    const addRow=(body,key,values)=>{
      const row=body.insertRow(),th=element('th',key);
      th.scope='row';row.setAttribute('role','row');th.setAttribute('role','rowheader');row.append(th);
      const clock=key.match(/^(.*?)(\(?\d{1,2}:\d\d\s*[~∼〜–-])\s*(\d{1,2}:\d\d\)?)$/u);
      if(clock){
        th.replaceChildren(clock[1],element('span',clock[2]),element('wbr'),element('span',clock[3]));
        th.classList.add('clock-range');
      }
      for(const [i,v]of values.entries()){
        const td=row.insertCell();td.setAttribute('role','cell');td.textContent=v;
        if(!calendar)td.dataset.day=body.closest('table').tHead.rows[0].cells[i+1].textContent;
      }
    };
    if(calendar){
      for(const j of g.which){
        const [name,days]=d.data[j],body=group(name);
        for(const [i,row]of days.entries())if(row.length)addRow(body,d.months[i]+'월',[gridDates(row)]);
      }
      dl.classList.add('days-grid');
    }else{
      const runs=[];
      for(const j of g.which){
        const [owner,price,note]=d.data[j],key=owner.length===2?owner[0]:'';
        const prev=runs.at(-1);
        if(!prev||prev.key!==key||prev.note!==note)runs.push({key,note,records:[]});
        runs.at(-1).records.push([owner.at(-1),price,j]);
      }
      const colHeads=d.values.map(path=>path.filter(x=>!(/^(사용료|요금|이용료|가격|금액)\(단위[:：]원\)$/u.test(x.replace(/\s/g,''))&&path.length>1)).join(' '));
      const shared=d.values.length>1&&d.data.every((r,i)=>{
        const cells=e.indexes[e.indexes.length-d.data.length+i].slice(d.axes.length,d.axes.length+d.values.length);
        return new Set(cells).size===1&&new Set(r[1]).size===1;
      });
      for(const run of runs){
        const hdr=d.axes.at(-1).join(' '),body=group(run.key||e.title,[hdr,...(shared?[colHeads.join(', ')]:colHeads)]);
        for(const [key,charges]of run.records)addRow(body,key,shared?[charges[0]]:charges);
        if(run.note!=null){
          for(const part of d.notes[run.note].split(/\s+(?=\d{1,2}\.\s)/u)){
            const note=element('p',gridNote(part));note.className='slot-remark';box.append(note);
          }
        }
      }
    }
    const cells=[...e.heading,...e.physical].filter(q=>q[1].trim());
    const actions=element('div');actions.className='field-actions';
    const quote=cells.map(q=>q[1]).join('\n');
    const sheet=element('aside'),link=element('a',g.page+'쪽 원본 PDF 열기');
    link.target='_blank';link.href=originalUrl+'#page='+g.page;link.rel='noopener';sheet.append(link);
    const context=element('blockquote');context.className='quoted-evidence';
    const cap=element('p',e.heading.map(v=>v[1]).join(' '));context.append(cap);
    const raw=element('table');raw.className='grid-original';
    for(const [i,row] of e.indexes.entries()){
      const tr=raw.insertRow();
      for(const [j,idx]of row.entries()){
        const h=element(i&&j?'td':'th',e.physical[idx][1]);tr.append(h);
      }
    }
    context.append(raw);sheet.append(context);
    sheet.locator={passages,refs:[g.ref],units:[quote],role:calendar?'when':'what',label:title,crossReading:g.index};
    const caption='원문 '+g.page+'쪽 보기';
    const show=sourceControl(actions,caption,sheet,'map-grid-'+n);
    show.setAttribute('aria-label',title+' '+caption);
    dd.replaceChildren(box,actions);
    panel.append(dl);
  }
}
