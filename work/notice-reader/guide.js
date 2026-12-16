// One evidence surface, shared by the overview, detailed clauses and warnings.
// Keep the original DOM nodes and ids (including tables and actual PDF links).
const sideBySide=matchMedia('(min-width: 901px)');
let evidence=null;
function releaseGuide(){
  closeEvidence(false);
  readingDesk.unmount();
  currentPDF=null;pdfTask?.destroy().catch(()=>{});pdfTask=null;
  resultPanel.querySelector('.reader-layout')?.releaseTools?.();
  byId('listen')?.remove();
  resultPanel.classList.remove('guide','sample');
}
function placeEvidence(){
  if(!evidence)return;
  const {sheet}=evidence;
  resultPanel.classList.toggle('comparing',sideBySide.matches);
  document.querySelector('.page-index')?.resetMenu?.();
  resultPanel.append(sheet);
  readingDesk.compare(sheet);
  sheet.scrollTop=0;
}
function restoreY(button,y){
  if(!button.isConnected)return;
  const delta=button.getBoundingClientRect().top-y;
  if(Math.abs(delta)>1)window.scrollBy({top:delta,behavior:'instant'});
}
function closeEvidence(restore=true){
  if(!evidence)return;
  if(restore)readerNav.dismiss();
  const {button,sheet,slot,label,aria}=evidence;
  const {top,priorScroll,priorWidth}=evidence;
  evidence.render?.cancel();
  evidence.observer?.disconnect();
  const transcript=sheet.querySelector('.source-transcript');
  if(transcript)transcript.replaceWith(...Array.from(transcript.children).slice(1));
  sheet.querySelector('.page-preview')?.remove();
  sheet.hidden=true;
  slot.replaceWith(sheet);
  sheet.classList.remove('open-source');
  sheet.querySelector('.source-head')?.remove();
  button.textContent=label;button.setAttribute('aria-expanded','false');
  if(aria)button.setAttribute('aria-label',aria);
  resultPanel.classList.remove('comparing');
  document.querySelector('.page-index')?.resetMenu?.();
  evidence=null;
  readingDesk.compare(null);
  if(restore){
    button.focus({preventScroll:true});
    if(priorWidth===innerWidth && priorScroll!=null)window.scrollTo({top:priorScroll,behavior:'instant'});
    else restoreY(button,Math.min(Math.max(8,top),innerHeight-48));
  }
}
function openEvidence(button,sheet){
  if(evidence?.button===button){closeEvidence();return}
  readerNav.visit(()=>renderEvidence(button,sheet),{replace:!!evidence});
}
function renderEvidence(button,sheet){
  const top=button.getBoundingClientRect().top;
  const priorScroll=evidence?null:window.scrollY;
  closeEvidence(false);
  const slot=document.createComment('evidence');
  sheet.before(slot);
  const label=button.textContent,aria=button.getAttribute('aria-label');
  evidence={button,sheet,slot,label,aria,top,priorScroll,priorWidth:innerWidth};
  const pages=[...new Set([...sheet.querySelectorAll('a[href*="#page="]')].map(a=>a.hash.slice(6)))];
  const title=pages.length===1?'원문 '+pages[0]+'쪽':'관련 원문';
  const head=element('div');head.className='source-head';
  const close=element('button','닫기');close.type='button';close.setAttribute('aria-label','원문 닫기');
  close.onclick=()=>closeEvidence();
  head.append(element('h2',title),close);sheet.prepend(head);
  button.setAttribute('aria-expanded','true');button.textContent='원문 닫기';
  if(aria)button.setAttribute('aria-label',aria.replace(label,'원문 닫기'));
  sheet.classList.add('open-source');sheet.hidden=false;
  sheet.setAttribute('aria-label',title);sheet.tabIndex=-1;
  placeEvidence();pagePreview(sheet);
  if(sideBySide.matches && !resultPanel.classList.contains('sample')){
    const matrixRow=button.closest('.comparison-table tbody tr');
    if(sideBySide.matches&&matrixRow){
      const r=matrixRow.getBoundingClientRect();
      const y=Math.max(112,Math.min(r.top,innerHeight-r.height-55));
      if(Math.abs(r.top-y)>1)window.scrollBy({top:r.top-y,behavior:'instant'});
    }
    else if(sideBySide.matches && priorScroll===0 && button.closest('.notice-brief') && button.getBoundingClientRect().bottom<innerHeight)window.scrollTo(0,0);
    else restoreY(button,top);
  }
  else if(sideBySide.matches)window.scrollTo(0,0);

  sheet.focus({preventScroll:true});
}
sideBySide.addEventListener('change',placeEvidence);
document.addEventListener('keydown',e=>{
  if(e.key==='Escape' && evidence && !dialog.open){e.preventDefault();closeEvidence()}
});
function addField(list,field){
  const {label,text,role,icon,span}=field;
  const line=element('div');line.dataset.role=role;
  const dt=element('dt',label),dd=element('dd');
  if(icon && byId('benefit-'+icon)){
    const art=document.createElementNS('http://www.w3.org/2000/svg','svg');
    art.setAttribute('class','benefit-icon');
    art.setAttribute('viewBox','0 0 64 64');
    art.setAttribute('aria-hidden','true');
    const glyph=document.createElementNS(art.namespaceURI,'use');
    glyph.setAttribute('href','#benefit-'+icon);
    art.append(glyph);dt.prepend(art);
  }
  const words=element('span');words.className='guide-words';
  const emphasis=role==='when'?text.match(/\d+개월 안에|\d+월\s*\d+일까지/):text.match(/[\d,]+만?\s*원/);
  if(emphasis){
    words.append(text.slice(0,emphasis.index),element('strong',emphasis[0]),text.slice(emphasis.index+emphasis[0].length));
  }else words.textContent=text;
  dd.append(words);line.append(dt,dd);
  if(span){
    const period=element('div');period.className='residence-period';
    period.append(element('span',span[0]),element('span',span[1]));dd.append(period);
    line.classList.add('has-period');
  }
  if(text.length>52)line.classList.add('long-field');
  list.append(line);return dd;
}
function sourceControl(host,label,sheet,id){
  const b=element('button',label);b.type='button';b.className='guide-source source-button';
  b.setAttribute('aria-controls',id);b.setAttribute('aria-expanded','false');
  sheet.id=id;sheet.hidden=true;sheet.classList.add('evidence-sheet');
  b.onclick=()=>openEvidence(b,sheet);host.append(b,sheet);
  return b;
}
function mountGuide(paper,isExample){
  resultPanel.classList.add('guide');
  const listen=byId('listen');if(listen)document.querySelector('header .tools').append(listen);
  const layout=resultPanel.querySelector('.reader-layout');
  const actions=resultPanel.querySelector('.reader-actions');
  const mast=layout.querySelector('.reader-title');
  const print=element('button','인쇄');
  print.type='button';print.className='print-guide';
  print.setAttribute('aria-label','쉬운 안내 인쇄 또는 PDF로 저장');
  print.insertAdjacentHTML('afterbegin','<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M6 8V3h12v5M6 18H3V8h18v10h-3M6 14h12v7H6zM16 11h2"/></svg>');
  print.onclick=()=>window.print();
  if(actions){
    actions.querySelector('.reading-tools').append(print);
    mast.prepend(actions);
  }else{
    const bar=element('div');bar.className='reader-actions';
    const back=element('button','← 다른 문서 읽기');back.className='back-button';back.onclick=home;
    bar.append(back,print);mast.prepend(bar);
  }
  // Match the tab order to the visible order at both breakpoints.
  const label=layout.querySelector('.document-heading p');
  if(isExample && label)label.textContent='지난 공고 예시';
  const title=mast.querySelector('#brief-title');
  if(label && title){
    const group=element('div');group.className='brief-heading';
    title.before(group);
    group.append(title,label);
  }
  readingDesk.mount(layout);
}
function showGuideSample(sample){
  const bytes=Uint8Array.from(atob(sample.pdf),s=>s.charCodeAt(0));
  currentPDF=new Blob([bytes],{type:'application/pdf'});originalUrl=URL.createObjectURL(currentPDF);
  document.title=sample.title+' | 차근차근';
  byId('entry').hidden=true;example.hidden=true;byId('change-file').hidden=false;
  resultPanel.hidden=false;resultPanel.classList.add('sample');
  const layout=element('article');layout.className='reader-layout';
  const mast=element('div');mast.className='reader-title';
  const heading=element('div');heading.className='document-heading';
  const h1=element('h1',sample.title);h1.tabIndex=-1;
  heading.append(h1,element('p','지난 공고 예시'));
  const guide=element('section');guide.className='notice-brief';guide.setAttribute('aria-label','쉬운 설명');
  const list=element('dl');list.className='guide-fields';
  const aside=element('aside');aside.className='excerpt';
  const details=element('dl');
  const refs=Object.keys(sample.passages).filter(id=>sample.passages[id].article===sample.sourceTitle);
  aside.locator={passages:sample.passages,refs,fields:sample.fields,field:sample.fields.find(f=>f.span)||sample.fields[0]};
  for(const field of sample.fields){
    addField(list,field);
    const line=element('div'),v=element('dd');
    if(field.highlight && field.source.includes(field.highlight)){
      const [before,after]=field.source.split(field.highlight);
      v.append(before,element('mark',field.highlight),after);
    }else v.textContent=field.source;
    line.append(element('dt',field.key),v);details.append(line);
  }
  const contact=element('div');contact.append(element('dt','문의처'),element('dd',sample.contact));details.append(contact);
  const pdf=element('a','PDF '+sample.page+'쪽 열기');pdf.href=originalUrl+'#page='+sample.page;pdf.target='_blank';pdf.rel='noopener';
  aside.append(element('h3',sample.sourceTitle),details,pdf);
  const foot=element('div');foot.className='guide-foot';
  sourceControl(foot,'원문 '+sample.page+'쪽 보기',aside,'sample-source');
  guide.append(list,foot);mast.append(heading,guide);layout.append(mast);resultPanel.append(layout);
  addAudio(mast,layout);mountGuide(layout,true);
  window.scrollTo(0,0);h1.focus({preventScroll:true});
}

// Lazy, local-only PDF rendering. A scan or a multi-column layout may not
// survive text extraction in reading order. Always keep the file link.
let currentPDF=null,pdfTask=null,pdfLib=null;
class LocalPdfData {
  async fetch({kind,filename}){
    if(kind!=='cMapUrl'||!Object.hasOwn(pdfModules.cmaps,filename))throw new Error('지원하지 않는 PDF 글꼴 자료');
    return Uint8Array.from(atob(pdfModules.cmaps[filename]),c=>c.charCodeAt(0));
  }
}
async function pdfModule(){
  const unpack=async encoded=>{
    const bytes=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
    const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
    return URL.createObjectURL(new Blob([await new Response(stream).arrayBuffer()],{type:'text/javascript'}));
  };
  const url=await unpack(pdfModules.main);
  try{
    const lib=await import(url);
    lib.GlobalWorkerOptions.workerSrc=await unpack(pdfModules.worker);
    return lib;
  }finally{URL.revokeObjectURL(url)}
}
// Render the original once. The transparent highlight layer follows the PDF
// in page coordinates when the user zooms, resizes, or changes the selection.
async function drawOriginal(sheet,link,area,toolbar,status){
  const file=currentPDF,session=evidence;
  const num=Number(link.hash.slice(6));
  const target=element('div','원문을 여는 중이에요.');area.replaceChildren(target);
  const expired=()=>file!==currentPDF || evidence!==session || !target.isConnected;
  try{
    const lib=await (pdfLib??=pdfModule());
    if(expired())return;
    if(!pdfTask){
      const data=await file.arrayBuffer();
      if(expired())return;
      pdfTask??=lib.getDocument({data,BinaryDataFactory:LocalPdfData,useWorkerFetch:false,isEvalSupported:false,useWasm:false,useSystemFonts:true,stopAtErrors:true});
    }
    const doc=await pdfTask.promise;
    if(expired())return;
    session.pageReady?.(num,doc.numPages);
    const page=await doc.getPage(num);
    if(expired())return;
    const base=page.getViewport({scale:1});
    const viewport=page.getViewport({scale:Math.min(2400/base.width,3000/base.height)});
    const canvas=element('canvas');canvas.width=Math.ceil(viewport.width);canvas.height=Math.ceil(viewport.height);
    canvas.setAttribute('role','img');canvas.setAttribute('aria-label','PDF 원문 '+num+'쪽');
    const render=page.render({canvasContext:canvas.getContext('2d'),viewport});session.render=render;
    const native=page.getTextContent().then(content=>nativeLines(content,base,lib)).catch(()=>[]);
    await render.promise;
    const lines=await native;
    if(expired())return;
    const surface=element('button');surface.type='button';surface.className='page-zoom';
    surface.append(canvas);target.replaceChildren(surface);
    let hits=[],zoom=1,mode='focus';
    const toggle=element('button','한 쪽 전체'),larger=element('button','확대'),smaller=element('button','축소');
    for(const b of [toggle,smaller,larger]){b.type='button';toolbar.append(b)}
    const locate=()=>{
      hits=locateSource(sheet.locator,num,base,lines);
      surface.querySelectorAll('.pdf-marker').forEach(el=>el.remove());
      for(const {bbox:[l,t,r,b],evidence:hitKind} of hits){
        const marker=element('span');marker.className='pdf-marker';marker.dataset.locator=hitKind||'text';marker.setAttribute('aria-hidden','true');
        const pad=Math.min(1.6,(b-t)*.12);
        Object.assign(marker.style,{left:(l-pad)/base.width*100+'%',top:(t-pad)/base.height*100+'%',
          width:(r-l+2*pad)/base.width*100+'%',height:(b-t+2*pad)/base.height*100+'%'});
        surface.append(marker);
      }
      let corrected=false;
      const seen=new Set(),key=s=>String(s||'').replace(/\s/g,'');
      for(const ref of sheet.locator?.refs||[]){
        const p=sheet.locator?.passages?.[ref],g=p?.page_geometry;
        if(!hits.length||p?.page!==num||!g||Math.abs((g.width/g.height)/(base.width/base.height)-1)>=.008)continue;
        const spans=sheet.locator.spans?.filter(s=>s.page===num&&s.ref===ref).map(s=>s.quote)||sheet.locator.units||[];
        for(const r of p.printed_revisions||[]){
          if(!spans.some(s=>key(s).includes(r.active))||seen.has(r.active)||!validRect(r.current_box,g.width,g.height))continue;
          const [a,b,c,d]=r.current_box;
          const center=[(a+c)*base.width/(2*g.width),(b+d)*base.height/(2*g.height)];
          if(!hits.some(({bbox:[x,y,u,v]})=>x<=center[0]&&center[0]<=u&&y<=center[1]&&center[1]<=v))continue;
          const marker=element('span');marker.className='pdf-marker';marker.dataset.locator='revised';
          marker.setAttribute('aria-hidden','true');
          Object.assign(marker.style,{left:a/g.width*100+'%',top:b/g.height*100+'%',
            width:(c-a)/g.width*100+'%',height:(d-b)/g.height*100+'%'});
          surface.append(marker);seen.add(r.active);corrected=true;
        }
      }
      status.textContent=corrected?'줄을 그어 지운 값 옆에 새로 적은 내용을 테두리로 표시했어요.':
        hits.length?'':'정확한 위치를 찾지 못해 해당 쪽 전체를 보여드려요.';
      if(session.browsing)status.textContent='근거가 있는 쪽을 벗어났어요. 근거로 돌아가면 설명에 해당하는 곳을 볼 수 있어요.';
      status.hidden=!session.browsing&&!!hits.length&&!corrected;
      surface.dataset.marked=String(hits.length);
    };
    function scaleTo(next,level=1,anchor){
      if(expired()||!area.clientWidth)return;
      mode=next;
      const {width:w,height:h}=base;
      let x=.5,y=.5;
      const fit=Math.min(1,parseFloat(getComputedStyle(area).maxHeight)*w/(h*area.clientWidth))||1;
      if(mode==='focus'&&hits.length){
        const [a,b,c,d]=boundsOf(hits);
        // Keep some surrounding text, including column labels and section titles.
        const minSpan=sheet.locator?.photoRegions?.length ? .25 : w>h?.405:.63;
        zoom=Math.min(3.6,1/Math.max(minSpan,(c-a)/w+(w>h?.102:.14)));
        x=(a+c)/2/w;
        y=(b+d)/2/h;
      }else if(mode==='manual'){
        [x,y]=anchor||[(area.scrollLeft+area.clientWidth/2)/surface.offsetWidth,(area.scrollTop+area.clientHeight/2)/surface.offsetHeight];
        zoom=Math.max(fit,Math.min(5,level));
      }else{
        mode='full';zoom=fit;
      }
      area.classList.toggle('show-excerpt',mode==='focus'&&hits.length>0);
      surface.style.width=zoom*100+'%';
      const sw=surface.offsetWidth,sh=surface.offsetHeight;
      const first=hits[0]?.bbox;
      let top=y*sh-area.clientHeight/2;
      if(mode==='focus'&&first)top=Math.min(top,first[1]/h*sh-area.clientHeight*.25);
      area.scrollTo({left:mode==='full'?0:sw*x-area.clientWidth/2,top:mode==='full'?0:top,behavior:'instant'});
      smaller.disabled=zoom<=fit+.01;larger.disabled=zoom>=4.99;
      toggle.textContent=mode==='full'?'표시 위치':'한 쪽 전체';
      toggle.disabled=mode==='full'&&!hits.length;
      surface.setAttribute('aria-label','PDF '+num+'쪽 '+(zoom>3.5?'축소':'확대'));
    }
    toggle.onclick=()=>scaleTo(mode==='full'?'focus':'full');
    smaller.onclick=()=>scaleTo('manual',zoom/1.4);
    larger.onclick=()=>scaleTo('manual',zoom*1.4);
    surface.onclick=e=>{
      const rect=surface.getBoundingClientRect();
      const pt=e.detail?[(e.clientX-rect.left)/rect.width,(e.clientY-rect.top)/rect.height]:null;
      if(zoom>3.5)scaleTo('focus');else scaleTo('manual',zoom*1.65,pt);
    };
    const mark=element('button','강조 끄기');mark.type='button';
    mark.onclick=()=>{
      const hide=surface.classList.toggle('ink-unmarked');
      mark.textContent=hide?'강조 켜기':'강조 끄기';
    };
    toolbar.append(mark);
    session.relocate=()=>{locate();mark.hidden=!hits.length;scaleTo('focus')};
    session.relocate();
    let width=area.clientWidth;
    session.observer=new ResizeObserver(()=>{
      if(width!==area.clientWidth){width=area.clientWidth;scaleTo(mode==='manual'?'focus':mode)}
    });
    session.observer.observe(area);
  }catch(err){
    if(!expired()){
      target.textContent='쪽을 표시하지 못했어요. 아래 PDF 열기로 확인해 주세요.';
      const transcript=sheet.querySelector('.source-transcript');if(transcript)transcript.open=true;
    }
  }
}
function pagePreview(sheet){
  const links=[...sheet.querySelectorAll('a[href*="#page="]')];
  if(!currentPDF||!links.length)return;
  const transcript=element('details');transcript.className='source-transcript';
  transcript.append(element('summary','원문을 글자로 읽기'));
  const head=sheet.querySelector('.source-head');
  for(const child of [...sheet.children])if(child!==head)transcript.append(child);
  const box=element('div');box.className='page-preview';
  const area=element('div');area.className='page-viewport';area.tabIndex=0;area.setAttribute('aria-label','PDF 원문 영역');
  const controls=element('div');controls.className='page-buttons';
  const toolbar=element('div');toolbar.className='pdf-controls';
  const status=element('p');status.setAttribute('role','status');status.hidden=true;
  const pdf=element('a');pdf.target='_blank';pdf.rel='noopener';pdf.className='open-file';
  box.append(controls,area,toolbar,status,pdf);
  sheet.append(box,transcript);
  const pages=[...new Map(links.map(a=>[a.hash,a])).values()];
  const session=evidence;
  const pageBar=element('div');pageBar.className='ink-pages';
  const prev=element('button','‹'),next=element('button','›'),pick=element('select'),count=element('span');
  prev.type=next.type='button';prev.setAttribute('aria-label','이전 원문 쪽');next.setAttribute('aria-label','다음 원문 쪽');
  pick.setAttribute('aria-label','원문 쪽 선택');
  const returnPage=element('button','근거로');returnPage.type='button';
  pageBar.append(prev,pick,count,next,returnPage);pageBar.hidden=true;
  const heading=head.querySelector('h2');heading.after(pageBar);
  let activePage=pages[0];
  const select=link=>{
    if(session!==evidence)return;
    session.browsing=!pages.some(p=>p.hash===link.hash);
    if(!session.browsing)activePage=link;
    session.pageNumber=Number(link.hash.slice(6));
    if(pages.length>1)Array.from(controls.children).forEach((el,i)=>el.setAttribute('aria-pressed',String(pages[i].hash===link.hash)));
    evidence.render?.cancel();evidence.render=null;evidence.relocate=null;
    evidence.observer?.disconnect();toolbar.replaceChildren();status.hidden=true;
    pdf.href=link.href;pdf.textContent='PDF '+link.hash.slice(6)+'쪽 열기';
    area.scrollTo(0,0);
    drawOriginal(sheet,link,area,toolbar,status);
  };
  session.pageReady=(num,total)=>{
    if(!pick.options.length){
      for(let i=1;i<=total;i++)pick.add(new Option(i+'쪽',String(i)));
      count.textContent='/ '+total;
    }
    pick.value=String(num);prev.disabled=num===1;next.disabled=num===total;
    heading.hidden=total>1;pageBar.hidden=total<=1;
    returnPage.hidden=!session.browsing;
    transcript.hidden=session.browsing;
    if(session.browsing)transcript.open=false;
  };
  session.gotoPage=n=>{
    if(!Number.isInteger(n)||n<1||n>40)return;
    if(pick.options.length&&n>pick.options.length)return;
    const link=activePage.cloneNode(false);link.hash='page='+n;
    select(link);
  };
  pick.onchange=()=>session.gotoPage(+pick.value);
  prev.onclick=()=>session.gotoPage(+pick.value-1);
  next.onclick=()=>session.gotoPage(+pick.value+1);
  returnPage.onclick=()=>select(activePage);
  const picker=(label,values,index,fn)=>{
    controls.setAttribute('role','group');controls.setAttribute('aria-label',label);
    values.forEach((name,i)=>{
      const b=element('button',name);b.type='button';b.setAttribute('aria-pressed',String(index===i));
      b.onclick=()=>{
        for(const el of controls.children)el.setAttribute('aria-pressed',String(el===b));
        fn(i);
      };controls.append(b);
    });
  };
  if(pages.length>1)picker('관련 원문 쪽',pages.map(a=>a.hash.slice(6)+'쪽'),0,i=>select(pages[i]));
  else if(sheet.locator?.fields){
    const data=sheet.locator;
    picker('원문에서 표시할 내용',data.fields.map(f=>f.label),data.fields.indexOf(data.field),i=>{
      data.field=data.fields[i];evidence.relocate?.();
    });
  }else controls.hidden=true;
  select(pages[0]);
}
