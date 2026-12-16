// Presentation only. Keep the original clauses, ids, verified page locators and navigation stack.
const readingDesk=(()=>{
  const paths={
    book:'M12 6Q7 3 2 5v15q5-2 10 1 5-3 10-1V5q-5-2-10 1v15',
    other:'M12 21H5V3h9l5 5v4M14 3v6h5m-1 6v7m-3.5-3.5h7',
    font:'M4 7V4h16v3M12 4v16m-4 0h8',
    list:'M8 5h13M8 12h13M8 19h13M3 5h.4M3 12h.4M3 19h.4',
    find:'M16 16l5 5M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0',
    back:'M20 12H4m7-7-7 7 7 7'
  };
  const svg=k=>'<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[k]+'"/></svg>';
  let clean, sync, panel;
  const scales=[.92,1,1.14,1.3,1.55,1.8,2], spacing=[1.72,1.96,2.22];
  function button(label,cls,key,fn){
    const b=element('button');b.type='button';b.className=cls;
    if(key)b.innerHTML=svg(key);
    b.append(element('span',label));b.onclick=fn;return b;
  }
  function popup(title){
    const box=element('dialog');box.className='ink-popup';
    box.setAttribute('aria-labelledby','ink-modal-title');
    const line=element('div'), h=element('h2',title);h.id='ink-modal-title';line.className='ink-line';
    line.append(h,button('닫기','ink-quiet',null,()=>box.close()));
    box.append(line);document.body.append(box);panel=box;
    box.onclose=()=>{box.remove();if(panel===box)panel=null};
    box.onclick=e=>{
      const r=box.getBoundingClientRect();
      if(e.target===box&&(e.clientX<r.left||e.clientY<r.top||e.clientX>r.right||e.clientY>r.bottom))box.close();
    };
    return box;
  }
  function mount(layout){
    const root=document.body, head=document.querySelector('body>header'), tools=head.querySelector('.tools');
    const rail=layout.querySelector('.page-index:not([hidden])'), menu=rail?.querySelector('#topic-menu');
    const narrow=matchMedia('(max-width:900px)'), listen=byId('listen');
    const handle=new AbortController(),opts={signal:handle.signal};
    root.classList.add('ink-reading');
    const defaults={size:1,line:0,contrast:false};
    let pref={...defaults};
    try{
      const v=JSON.parse(localStorage.getItem('chageun.reading.v1'));
      if(scales[v?.size]&&spacing[v?.line])pref={size:v.size,line:v.line,contrast:v.contrast===true};
    }catch{}
    if(document.documentElement.classList.contains('big'))pref.size=Math.max(3,pref.size);
    function apply(){
      root.style.setProperty('--ink-size',scales[pref.size]);
      root.style.setProperty('--ink-lines',spacing[pref.line]);
      root.classList.toggle('ink-contrast',pref.contrast);
      root.classList.toggle('ink-large',pref.size>=3);
    }
    apply();
    function settings(){
      const box=popup('화면 설정'),sample=element('p','공공문서를 쉽게 읽어요.');sample.className='ink-sample';box.append(sample);
      const refresh=[], info=element('p');info.className='ink-info';info.setAttribute('role','status');
      function save(){
        const anchor=[...layout.querySelectorAll('.guide-fields>div,.reading-row')].find(e=>e.getBoundingClientRect().bottom>100);
        const top=anchor?.getBoundingClientRect().top;
        apply();refresh.forEach(f=>f());
        if(anchor&&scrollY>0)restoreY(anchor,top);
        try{localStorage.setItem('chageun.reading.v1',JSON.stringify(pref));info.textContent='이 브라우저에 설정을 저장했어요.'}
        catch{info.textContent='이 문서를 읽는 동안만 적용돼요.'}
      }
      function step(key,label,names){
        const row=element('div'),out=element('output');row.className='ink-step';
        const left=button('−','',null,()=>{pref[key]--;save()}),right=button('+','',null,()=>{pref[key]++;save()});
        left.setAttribute('aria-label',label+' 줄이기');right.setAttribute('aria-label',label+' 늘리기');
        row.append(element('b',label),left,out,right);box.append(row);
        refresh.push(()=>{out.textContent=names[pref[key]];left.disabled=pref[key]===0;right.disabled=pref[key]===names.length-1});
      }
      step('size','글자 크기',scales.map(n=>Math.round(n*100)+'%'));step('line','줄 간격',['기본','넓게','더 넓게']);
      const contrast=button('고대비 (검은 배경)','ink-switch',null,()=>{pref.contrast=!pref.contrast;save()});
      contrast.setAttribute('role','switch');const state=element('span');contrast.append(state);
      refresh.push(()=>{contrast.setAttribute('aria-checked',String(pref.contrast));state.textContent=pref.contrast?'켜짐':'꺼짐'});
      const line=element('div');line.className='ink-line';line.append(button('기본값으로','ink-quiet',null,()=>{pref={...defaults};save()}),button('완료','ink-done',null,()=>box.close()));
      box.append(contrast,info,line);refresh.forEach(f=>f());box.showModal();
    }
    function find(){
      const box=popup('쉬운 설명에서 찾기'),input=element('input'),results=element('div'),count=element('p');
      input.type='search';input.placeholder='찾을 말을 입력하세요';input.setAttribute('aria-label','찾을 말');input.autofocus=true;
      count.setAttribute('role','status');results.className='ink-hits';
      box.append(input,count,results);
      const blocks=[...layout.querySelectorAll('.guide-fields>div, .document-clause, .document-section-heading h3, .explanation-block h4')].filter(n=>!n.closest('[hidden]'));
      input.oninput=()=>{
        results.replaceChildren();const word=input.value.trim().toLowerCase();let n=0;
        if(word)for(const el of blocks){
          const s=el.innerText.replace(/\s+/g,' '), i=s.toLowerCase().indexOf(word);if(i<0)continue;
          n++;const b=button(s.slice(Math.max(0,i-15),i+word.length+40),'ink-hit',null,()=>{
            box.close();readerNav.visit(()=>{el.tabIndex=-1;el.focus({preventScroll:true});el.scrollIntoView({block:'center'})});
          });
          results.append(b);
        }
        count.textContent=word?n+'곳을 찾았어요.':'';
      };
      box.showModal();input.focus();
    }
    // The summary and every page button retain the engine's own evidence.
    const source=button('원문 보기','ink-source','book',()=>{
      if(evidence){closeEvidence();return}
      const links=[...layout.querySelectorAll('button[aria-controls]')].filter(b=>byId(b.getAttribute('aria-controls'))?.classList.contains('evidence-sheet')&&b.getClientRects().length);
      // The citation may sit below a long paragraph on a phone. Target the
      // paragraph crossing the reading line, not its nearest visible button.
      const line=innerHeight*.34;
      function distance(b){
        const row=b.closest('.guide-fields>div,.reading-row,tr,.guide-foot')||b;
        const r=row.getBoundingClientRect();
        return Math.max(0,r.top-line,line-r.bottom);
      }
      const best=links.sort((a,b)=>distance(a)-distance(b))[0];
      if(best)best.click();else if(originalUrl)window.open(originalUrl,'_blank','noopener');
    });
    const config=button('화면 설정','ink-settings','font',settings);
    const other=button('다른 문서','ink-other','other',home);
    const back=button('이전으로','ink-back','back',()=>{if(!readerNav.dismiss())home()});
    const bar=element('div');bar.className='ink-progress';bar.setAttribute('aria-hidden','true');
    head.append(other,bar);const dock=element('div');dock.className='ink-dock';document.body.append(dock);
    const search=button('찾기','ink-find','find',find);
    if(!rail)tools.prepend(search);
    const toggle=rail?.querySelector('.topic-toggle');
    if(rail){
      rail.prepend(back);rail.querySelector('h2').append(search);
      toggle.insertAdjacentHTML('afterbegin',svg('list'));
      menu.append(button('설명에서 찾기','ink-find-mobile','find',()=>{rail.resetMenu();find()}));
    }
    const label=layout.querySelector('.brief-heading p');
    if(label)layout.querySelector('.document-heading').append(label);
    const actions=layout.querySelector('.reader-actions');
    const footer=layout.querySelector('.document-footer');
    if(footer&&actions)footer.before(actions);
    if(!footer&&actions)layout.append(actions);
    const headText=element('span','원문 비교');headText.className='ink-mode';head.append(headText);
    const backToText=button('읽던 곳으로','ink-return','back',()=>closeEvidence());head.append(backToText);
    const homeBack=button('이전으로','ink-prev','back',back.onclick);head.prepend(homeBack);
    for(const b of layout.querySelectorAll('.source-button')){
      const m=b.textContent.match(/^원문 ([0-9, ]+쪽) 보기$/);
      if(m){b.dataset.cite=m[1];if(!b.hasAttribute('aria-label'))b.setAttribute('aria-label',b.textContent)}
    }
    function transition(sheet){
      const mobile=narrow.matches;
      root.classList.toggle('ink-proof',!!sheet);
      layout.inert=!!sheet&&mobile;
      if(sheet){
        sheet.setAttribute('role','region');
        if(mobile)stopSpeech();
      }
      const holder=mobile?dock:tools;
      // Keep the actual toggle inside the navigation landmark for outside-click handling.
      if(rail && mobile)dock.prepend(rail);
      else if(rail&&rail.parentNode!==layout)layout.prepend(rail);
      if(listen)holder.append(listen);
      holder.append(config,source);
      config.lastChild.textContent=mobile?'글자':'화면 설정';
      source.lastChild.textContent=mobile?'원문':'원문 보기';
      if(!rail)holder.prepend(search);
      if(!mobile&&sheet)headText.textContent='원문 비교　'+layout.querySelector('h1').textContent;
      else headText.textContent='원문 비교';
    }
    sync=transition;
    transition(null);
    narrow.addEventListener('change',()=>transition(evidence?.sheet),opts);
    function progress(){
      const h=document.documentElement.scrollHeight-innerHeight;
      bar.style.transform='scaleX('+(h>0?Math.min(1,Math.max(0,scrollY/h)):0)+')';
    }
    addEventListener('scroll',progress,{...opts,passive:true});addEventListener('resize',progress,opts);progress();
    clean=()=>{
      handle.abort();panel?.close();root.classList.remove('ink-reading','ink-proof','ink-contrast','ink-large');
      root.style.removeProperty('--ink-size');root.style.removeProperty('--ink-lines');
      for(const e of [other,bar,search,dock,config,source,headText,backToText,homeBack])e.remove();
    };
  }
  return {mount,compare:sheet=>sync?.(sheet),unmount(){clean?.();clean=sync=null}};
})();

