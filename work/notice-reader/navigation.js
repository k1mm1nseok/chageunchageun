// History entries contain only an opaque tab key and a position. Documents,
// chosen files and scroll positions stay in this page's memory, never in
// history.state, storage or a URL. Restoring a result never submits a file.
const readerNav=(()=>{
  const session=crypto.randomUUID?.() || Math.random().toString(36);
  const entries=[];
  const recent=new Map();
  const match=file=>recent.get(file);
  function renderRecent(){
    const panel=byId('recent'),list=panel.querySelector('ul');
    panel.hidden=recent.size===0;
    list.replaceChildren();
    for(const item of [...recent.values()].reverse()){
      const li=element('li'),button=element('button');
      button.type='button';
      button.innerHTML='<svg aria-hidden="true"><use href="#sheet"/></svg>';
      const label=element('span');
      const title=noticeTitle(item.result,item.upload.name);
      label.append(element('strong',title));
      if(!item.upload.name.normalize('NFC').startsWith(title))label.append(element('small',item.upload.name));
      button.append(label);
      button.insertAdjacentHTML('beforeend','<svg aria-hidden="true"><use href="#right"/></svg>');
      button.onclick=()=>{if(!pending)show(item)};
      li.append(button);list.append(li);
    }
  }
  function clearRecent(){
    if(pending)return;
    // Discard tab-local results and their matching file selections together.
    for(const entry of entries){
      if(entry.doc?.upload)Object.assign(entry,{doc:null,source:null,y:0});
      if(match(entry.file))entry.file=null;
    }
    if(match(selectedFile))clearSelection();
    recent.clear();renderRecent();byId('pick').focus();
  }
  let pending=null,afterBack=null;
  let current=0,doc=null,restoring=false,backPending=false;
  const exampleNames=['yeongju','tax','jeonbuk'];
  const url=new URL(location.href);
  function address(){
    if(url.protocol==='file:')return location.href;
    const next=new URL(url);
    next.searchParams.delete('example');
    if(doc?.example)next.searchParams.set('example',doc.example);
    next.hash='';
    return next.href;
  }
  function paper(){return resultPanel.querySelector('.easy-document')}
  function capture(){
    const index=paper()?.readingPosition?.();
    const sheet=evidence?.sheet;
    return {doc,y:scrollY,index,help:dialog.open,file:!doc?selectedFile:null,
      source:sheet?.id,pdfPage:evidence?.pageNumber,page:sheet?.querySelector('.page-buttons [aria-pressed=true]')?.textContent,
      review:byId('review-notes')?.hidden===false,
      focus:document.activeElement?.id||null,
      control:document.activeElement?.getAttribute('aria-controls'),
      exampleButton:document.activeElement?.dataset.example,
      recentButton:[...document.querySelectorAll('#recent li button')].indexOf(document.activeElement)};
  }
  function write(replace){
    const next=replace?current:current+1;
    const state={reader:session,position:next};
    if(replace)history.replaceState(state,'',address());
    else history.pushState(state,'',address());
    current=next;
    entries[current]=capture();
    if(!replace)entries.length=current+1;
  }
  function visit(change,{replace=false}={}){
    if(restoring){change();return}
    if(backPending){
      afterBack=()=>visit(change,{replace});
      return;
    }
    const prev=entries[current]=capture();
    change();
    const next=capture();
    if(prev.doc===next.doc && prev.source===next.source && prev.help===next.help &&
        prev.review===next.review && prev.index?.paged===next.index?.paged &&
        prev.index?.active===next.index?.active && Math.abs(prev.y-next.y)<2 && prev.file===next.file){
      entries[current]=next;return;
    }
    write(replace);
  }
  function display(item){
    stopSpeech();resetResult();clearSelection();
    doc=item;
    if(!item){
      document.title='차근차근 · 공문서 쉽게 읽기';
      byId('entry').hidden=false;byId('change-file').hidden=true;
      resultPanel.hidden=true;example.hidden=false;
      window.scrollTo(0,0);byId('pick').focus({preventScroll:true});
    }else if(item.example==='yeongju')showGuideSample(guideSample);
    else {
      showNotice(item.result,item.pdf,!!item.example,item.upload?.name);
      if(item.upload && !match(item.upload)){
        recent.set(item.upload,item);
        renderRecent();
      }
    }
  }
  function show(item,replace=false){visit(()=>display(item),{replace})}
  // Claim the destination on the click, not on the eventual response.
  // Otherwise Back during a slow read could leave the site or be overridden.
  function begin(replace=false){
    entries[current]=capture();
    write(replace);
    const controller=new AbortController();
    pending=controller;
    byId('help').disabled=true;
    return {
      signal:controller.signal,
      complete(item){
        if(pending===controller)show(item,true);
      },
      finish(){
        if(pending===controller){
          pending=null;
          byId('help').disabled=false;
        }
      }
    };
  }
  function dismiss(){
    if(restoring||backPending||!current)return false;
    const state=history.state;
    if(state?.reader!==session||state.position!==current)return false;
    entries[current]=capture();
    backPending=true;history.back();return true;
  }
  function restore(saved){
    restoring=true;
    try{
      stopSpeech();
      if(dialog.open)dialog.close();
      closeEvidence(false);
      if(doc!==saved.doc)display(saved.doc);
      if(!doc && selectedFile!==saved.file){
        if(saved.file)selectFile(saved.file);else clearSelection();
      }
      const article=paper();
      article?.restorePosition?.(saved.index);
      byId('document-checks')?.showReview?.(saved.review);
      if(saved.source){
        const sheet=byId(saved.source);
        const trigger=resultPanel.querySelector('button[aria-controls="'+CSS.escape(saved.source)+'"]');
        if(sheet && trigger){
          openEvidence(trigger,sheet);
          const picked=[...sheet.querySelectorAll('.page-buttons button')].find(b=>b.textContent===saved.page);
          if(picked?.getAttribute('aria-pressed')==='false')picked.click();
          if(saved.pdfPage&&saved.pdfPage!==evidence?.pageNumber)evidence?.gotoPage?.(saved.pdfPage);
        }
      }
      if(saved.help)dialog.showModal();
      if(!saved.help && !evidence){
        const focus=(saved.focus && byId(saved.focus)) ||
          (saved.recentButton>=0 && document.querySelectorAll('#recent li button')[saved.recentButton]) ||
          (saved.control && document.querySelector('button[aria-controls="'+CSS.escape(saved.control)+'"]')) ||
          (saved.exampleButton && document.querySelector('[data-example="'+CSS.escape(saved.exampleButton)+'"]'));
        if(focus?.getClientRects().length)focus.focus({preventScroll:true});
        else if(doc)resultPanel.querySelector('h1')?.focus({preventScroll:true});
      }
      window.scrollTo({top:saved.y,behavior:'instant'});
    }finally{restoring=false}
  }
  function init(){
    byId('forget').onclick=clearRecent;
    history.scrollRestoration='manual';
    const requested=url.searchParams.get('example');
    const reload=history.state?.reader && exampleNames.includes(requested);
    write(true);
    window.addEventListener('popstate',event=>{
      if(pending){
        pending.abort();
        pending=null;
        byId('help').disabled=false;
        statusMessage.textContent='';
      }
      const dismissing=backPending;
      backPending=false;
      const next=afterBack;
      afterBack=null;
      const state=event.state;
      if(state?.reader!==session||!entries[state.position]){
        // A history fragment, or an entry from before reload. An expired
        // upload cannot be reconstructed from a browser history record.
        if(location.hash && !state?.reader)return;
        const name=new URL(location.href).searchParams.get('example');
        if(doc)display(null);
        if(dialog.open)dialog.close();
        current=0;write(true);
        if(exampleNames.includes(name))openSavedExample(name,true);
        return;
      }
      if(!dismissing)entries[current]=capture();
      current=state.position;
      restore(entries[current]);
      if(dismissing)next?.();
    });
    if(exampleNames.includes(requested))openSavedExample(requested,!!reload);
  }
  return {init,visit,show,dismiss,begin,match};
})();
