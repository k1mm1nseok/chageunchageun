const form = document.querySelector('#upload');
const picker = document.querySelector('#pdf');
const submitButton = document.querySelector('#analyze');
const statusMessage = document.querySelector('#status');
const resultPanel = document.querySelector('#result');
const example = document.querySelector('#example');
const token = document.querySelector('meta[name="reader-token"]').content;
let originalUrl;
const byId=id=>document.getElementById(id);
const examplesData=null; // Replaced with a local copy only for the single-file edition.
const pictureData={};
let selectedFile=null,reading=false;
if(examplesData){
  byId('local').removeAttribute('href');
  byId('local').href='#example';
  byId('local').textContent='예시 문서로 연습하기';
  byId('local').onclick=e=>{e.preventDefault();clearSelection();example.querySelector('button').focus()};
  byId('ex-title').textContent='예시 문서로 살펴보기';
  document.querySelector('.limits').textContent='체험판 · 예시 문서 3개를 읽을 수 있어요';
}
const dialog=document.querySelector('dialog');
document.querySelector('.skip').onclick=event=>{
  event.preventDefault();
  const target=resultPanel.hidden?byId('pick'):resultPanel.querySelector('h1');
  (target||byId('main')).focus();
};
byId('help').onclick=()=>readerNav.visit(()=>dialog.showModal());
byId('dismiss').onclick=()=>{if(!readerNav.dismiss())dialog.close()};
dialog.addEventListener('cancel',e=>{if(readerNav.dismiss())e.preventDefault()});
byId('demo').onclick=()=>readerNav.visit(()=>{
  dialog.close();example.querySelector('button').focus();
},{replace:true});
byId('size').onclick=()=>{
  const enabled=document.documentElement.classList.toggle('big');
  byId('size').setAttribute('aria-pressed',String(enabled));
  byId('size').lastElementChild.textContent=enabled?'기본 글씨':'큰 글씨';
};
function home(){
  if(picker.disabled||byId('pick').disabled)return;
  readerNav.show(null);
}
document.querySelector('.brand').onclick=e=>{e.preventDefault();home()};
function clearSelection(){
  picker.value='';byId('camera-input').value='';selectedFile=null;
  byId('selected').hidden=true;byId('choose').hidden=false;
  byId('filename').textContent='';submitButton.disabled=true;submitButton.textContent='쉬운 안내 만들기';
  form.querySelector('.limits').hidden=false;
  statusMessage.textContent='';statusMessage.classList.remove('completed');
}
function selectFile(file){
  if(!file||picker.disabled||byId('pick').disabled)return;
  clearSelection();
  if(!file.size || file.size>12*1024*1024 || !['application/pdf','image/jpeg','image/png'].includes(file.type)){
    statusMessage.textContent=!file.size?'빈 파일이에요. 내용이 있는 문서를 선택해 주세요.':
      file.size>12*1024*1024?'파일이 너무 커요. 12MB 이하인 파일을 선택해 주세요.':
      '이 파일은 읽을 수 없어요. PDF 문서나 JPG, PNG 사진을 선택해 주세요.';
    statusMessage.scrollIntoView({block:'nearest'});return;
  }
  selectedFile=file;
  byId('filename').textContent=file.name;
  byId('filesize').textContent=file.size>=1048576?(file.size/1048576).toFixed(1)+' MB':Math.ceil(file.size/1024)+' KB';
  submitButton.textContent=readerNav.match(file)?'만든 안내 다시 보기':'쉬운 안내 만들기';
  byId('choose').hidden=true;form.querySelector('.limits').hidden=true;
  byId('selected').hidden=false;submitButton.hidden=!token;submitButton.disabled=!token;
  byId('local').hidden=!!token;
  byId('selected').focus({preventScroll:true});
  byId('selected').scrollIntoView({block:'nearest'});
}
byId('pick').onclick=()=>picker.click();
byId('snap').onclick=()=>byId('camera-input').click();
byId('remove').onclick=()=>{clearSelection();byId('pick').focus()};
for(const input of [picker,byId('camera-input')]) input.onchange=()=>selectFile(input.files[0]);
// Dropping a file only selects it. Analysis still requires explicit confirmation.
const dropZone=byId('drop-zone'),dropLabel=byId('drop-label');
function acceptsDrop(event){
  if(!event.dataTransfer?.types.includes('Files'))return false;
  event.preventDefault();
  return !byId('entry').hidden && !picker.disabled && !byId('pick').disabled && !dialog.open;
}
window.addEventListener('dragover',event=>{
  const ready=acceptsDrop(event);
  if(!event.dataTransfer?.types.includes('Files'))return;
  const inside=ready && dropZone.contains(event.target);
  dropLabel.hidden=!inside;
  event.dataTransfer.dropEffect=inside?'copy':'none';
});
window.addEventListener('dragleave',event=>{
  if(!dropZone.contains(event.relatedTarget))dropLabel.hidden=true;
});
window.addEventListener('drop',event=>{
  dropLabel.hidden=true;
  if(!acceptsDrop(event)||!dropZone.contains(event.target))return;
  if(event.dataTransfer.files.length===1)selectFile(event.dataTransfer.files[0]);
  else{
    clearSelection();
    statusMessage.textContent='문서를 한 번에 하나씩 올려 주세요.';
    statusMessage.scrollIntoView({block:'nearest'});
  }
});
function stopSpeech(){
  if(!reading)return;
  reading=false;window.speechSynthesis?.cancel();
  const listen=byId('listen');
  if(listen){listen.lastChild.textContent='듣기';listen.removeAttribute('aria-pressed')}
}
function addAudio(tools,paper){
  if(!window.speechSynthesis||!window.SpeechSynthesisUtterance)return;
  const button=element('button');button.type='button';button.id='listen';
  button.innerHTML='<svg aria-hidden="true"><use href="#volume"/></svg><span>듣기</span>';
  button.onclick=()=>{
    if(reading){stopSpeech();return}
    const blocks=[...resultPanel.querySelectorAll('.document-heading,.reader-title>.incomplete-notice,.notice-brief,.document-section,.document-checks.review-open')].filter(el=>!el.closest('[hidden]'));
    // Read the explanation once, even where a source note is visible alongside it.
    const notes=[...resultPanel.querySelectorAll('.price-find:not([hidden]),.evidence-sheet:not([hidden]),.field-actions:not([hidden]),.guide-foot:not([hidden])')];
    notes.forEach(note=>note.hidden=true);
    const sentences=blocks.flatMap(el=>el.innerText.split(/\n+/)).map(s=>s.trim()).filter(s=>s&&!/^(원문.*보기|원문 닫기|PDF .+ 열기|원본 [0-9]+쪽)$/.test(s));
    notes.forEach(note=>note.hidden=false);
    if(resultPanel.querySelector('.missing-link[aria-label]'))sentences.push('일부 내용은 원문에서 확인해 주세요.');
    const serial=Symbol();reading=serial;button.lastChild.textContent='듣기 중지';
    button.setAttribute('aria-pressed','true');
    function speak(){
      if(reading!==serial)return;
      if(!sentences.length){stopSpeech();return}
      const utterance=new SpeechSynthesisUtterance(sentences.shift());
      utterance.lang='ko-KR';utterance.rate=.92;utterance.onend=speak;
      utterance.onerror=()=>{if(reading===serial){stopSpeech();statusMessage.classList.remove('completed');statusMessage.textContent='소리를 재생하지 못했어요. 기기의 한국어 음성 설정을 확인해 주세요.'}};
      window.speechSynthesis.speak(utterance);
    }
    speak();
  };
  tools.append(button);
}
window.addEventListener('pagehide',stopSpeech);

// Presentation only: do not ask a model to rewrite an already checked answer.
// Exact sentences can be shared only by the same subject with common evidence.
function readingItems(input) {
  const items=structuredClone(input), seen=[];
  const role=s=>({'평생교육이용권 이용자':'이용자','이용권 이용자':'이용자','평생교육이용권 사용기관':'사용기관'}[s]||s);
  for(const item of items){
    const kept=[];
    for(const clause of item.clauses){
      if(clause.state==='needs_review'||clause.details?.length||clause.reading_structure?.details?.length){kept.push(clause);continue;}
      const sentences=clause.text.split(/(?<=[가-힣][.!?])\s+/), remaining=[];
      for(const text of sentences){
        const key=text.replace(/\s+/g,'');
        const prior=seen.find(x=>x.key===key && x.heading===item.heading && x.role===role(item.scope) && x.kind===clause.kind && x.clause.sources.some(s=>clause.sources.includes(s)));
        if(prior){
          prior.clause.sources=[...new Set([...prior.clause.sources,...clause.sources])];
          prior.clause.fact_ids=[...new Set([...(prior.clause.fact_ids||[]),...(clause.fact_ids||[])])];
        }else {remaining.push(text);seen.push({key,heading:item.heading,role:role(item.scope),kind:clause.kind,clause});}
      }
      if(remaining.length){clause.text=remaining.join(' ');if(clause.reading_structure)clause.reading_structure.lead=clause.text;kept.push(clause);}
    }
    item.clauses=kept;
  }
  return items.filter(i=>i.clauses.length);
}

// Factor a literally identical consequence inside one subject group. Conditions
// stay verbatim, visible, and linked to the same original evidence.
function sharedConsequences(clauses) {
  const groups=new Map();
  for(const c of clauses){
    if(c.state==='needs_review'||c.details?.length||c.reading_structure?.details?.length)continue;
    const pos=c.text.lastIndexOf('면 ');if(pos<0)continue;
    const consequence=c.text.slice(pos+2), condition=c.text.slice(0,pos+1);
    if(consequence.length<12||condition.includes('. '))continue;
    if(!groups.has(consequence))groups.set(consequence,[]);
    groups.get(consequence).push({clause:c,condition});
  }
  const result=new Map();
  for(const [consequence,rows] of groups)if(rows.length>=3)for(const row of rows)result.set(row.clause,{consequence,condition:row.condition,first:rows[0].clause===row.clause});
  return result;
}

function element(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}

// Styling only: preserve every character and the server-owned logical scope.
function emphasiseFacts(container) {
  const walker=document.createTreeWalker(container,NodeFilter.SHOW_TEXT), nodes=[];
  while(walker.nextNode()){
    const node=walker.currentNode;
    if(!node.parentElement.closest('strong,.meaning-label,.word-note,.calculation'))nodes.push(node);
  }
  const pattern=/\d+억\s*[\d,]+만\s*원(?:\s*(?:이상|이하|초과|미만))?|(?:(?:\d{4}년\s*)?\d{1,2}월\s*\d{1,2}일|(?<![\d.])(?:(?:19|20)\d{2}\.\s*)?(?:0?[1-9]|1[012])\.\s*(?:0?[1-9]|[12]\d|3[01])\.(?=\s*(?:\([월화수목금토일]\)|\d{1,2}[:시]|~|부터|까지)))(?:\s*\([월화수목금토일](?:요일)?\))?(?:부터는|까지는|부터|까지|에는)?|(?<![\d:])(?:[01]?\d|2[0-3])(?:\s*시(?:\s*[0-5]?\d분)?|:[0-5]\d)(?![\d:])(?:부터는|까지는|부터|까지|에는)?|\d[\d,]*(?:\.\d+)?\s*(?:%|만\s*원|억\s*원|원|세)(?:\s*(?:이상|이하|초과|미만))?/g;
  for(const node of nodes){
    const text=node.textContent;let offset=0;const fragment=document.createDocumentFragment();
    for(const match of text.matchAll(pattern)){
      fragment.append(text.slice(offset,match.index));
      const strong=element('strong',match[0]);strong.className='key-fact';
      if(match[0].length<=19)strong.classList.add('fact-run');
      fragment.append(strong);
      offset=match.index+match[0].length;
    }
    if(offset){fragment.append(text.slice(offset));node.replaceWith(fragment);}
  }
}

function appendOriginal(container, passage) {
  for(const original of passage.table_context || []){
    const table=element('table');table.className='source-table';table.tabIndex=0;
    table.append(element('caption','원문의 표'));
    const head=element('thead');const header=element('tr');
    for(const title of original.columns){const cell=element('th',title);cell.scope='col';header.append(cell);}
    head.append(header);table.append(head);
    const body=element('tbody');
    for(const cells of original.rows){const row=element('tr');cells.forEach((value,index)=>{const cell=element(index===0?'th':'td',value);if(index===0)cell.scope='row';row.append(cell);});body.append(row);}
    table.append(body);container.append(table);
  }
  container.append(element('blockquote',passage.text));
  for(const cell of passage.layout_cells || []){
    if(!passage.text.replace(/\s/g,'').includes(cell.text.replace(/\s/g,''))){
      container.append(element('p','원본의 칸에서 읽은 내용'),element('blockquote',cell.text));
    }
  }
}

// The file remains in place while the server works. Only the finished
// explanation is displayed. Do not expose interim passages or page images.
async function readNotice(response){
  if(!response.headers.get('content-type')?.includes('application/x-ndjson'))return response.json();
  const reader=response.body.getReader(),decoder=new TextDecoder();
  let buffer='';
  try{
    for(;;){
      const {value,done}=await reader.read();
      buffer+=decoder.decode(value,{stream:!done});
      const lines=buffer.split('\n');
      buffer=done?'':lines.pop();
      for(const line of lines){
        if(!line.trim())continue;
        const event=JSON.parse(line);
        if(event.type==='preview'||event.type==='image'||event.type==='simple'){
          submitButton.textContent='쉽게 풀고 있어요';
        }
        if(event.type==='review')submitButton.textContent='원문과 맞춰 보고 있어요';
        if(event.type==='error')throw new Error(event.error);
        if(event.type==='done' && event.result)return event.result;
      }
      if(done)throw new Error('연결이 끊겨 쉬운 설명을 끝까지 받지 못했어요.');
    }
  }finally{reader.releaseLock();}
}
function resetResult() {
  releaseGuide();
  resultPanel.querySelector('.easy-document')?.releaseIndex?.();
  resultPanel.replaceChildren();
  if (originalUrl) URL.revokeObjectURL(originalUrl);
  originalUrl = null;
}

function datePeriod(text) {
  const m = text.match(/^신청은 (\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.\s*\(([월화수목금토일])\)\s*(\d{1,2}):(\d{2})부터 (\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.\s*\(([월화수목금토일])\)\s*(\d{1,2}):(\d{2})까지입니다\.$/);
  if (!m) return null;
  const period = element('div');period.className = 'application-period';period.dataset.originalText = text;
  for (const [offset, label] of [[1,'신청 시작'],[7,'신청 마감']]) {
    const point = element('div');point.className = 'period-point';
    point.append(element('span', label),element('small', m[offset] + '년'),element('strong', Number(m[offset+1]) + '월 ' + Number(m[offset+2]) + '일'),element('p', '(' + m[offset+3] + ') ' + m[offset+4] + ':' + m[offset+5]));
    period.append(point);
  }
  return period;
}

// Condense only an exact pair of affirmative actions with the SAME full deadline.
// Keep the original clause and all citations. Never apply to a partial or uncertain statement.
function clarifyDeadline(row){
  if(row.classList.contains('needs-review')||row.classList.contains('exception-clause'))return;
  const group=row.querySelector(':scope > [data-relation="if_then"]');
  if(!group||group.children.length!==2)return;
  const list=group.querySelector(':scope > [data-relation="condition"] > [data-relation="all"] > ul');
  const outcome=group.querySelector(':scope > [data-relation="consequence"]');
  if(!list||!outcome||list.children.length!==2||list.parentElement.parentElement.children.length!==1)return;
  if(list.querySelectorAll(':scope > li > p:only-child').length!==2||group.querySelector('[data-relation="exception"]'))return;
  const [first,second]=[...list.children].map(el=>el.textContent);
  const match=first.match(/^(\d{4}년 \d{1,2}월 \d{1,2}일)까지 신청해요\.$/);
  if(!match||second!==match[1]+'까지 돈을 내요.')return;
  const label=list.previousElementSibling;
  if(!label||label.textContent!=='다음 조건이 모두 맞는 경우예요.')return;
  label.replaceChildren(element('strong',match[1]+'까지'),' 두 가지를 모두 해야 해요.');
  label.firstChild.className='key-fact deadline';
  const actions=list.querySelectorAll('li>p');
  actions.forEach((p,i)=>{p.textContent=i===0?'신청해요.':'돈을 내요.'});
  const sentence=outcome.querySelector('p[data-role="amount"]');
  const annual=sentence?.textContent.match(/^연세액, 즉 1년 동안 내는 세금의 금액에서 (\d+(?:\.\d+)?%)를 할인받을 수 있어요\.$/);
  if(annual && row.closest('article')?.querySelector('h1')?.textContent==='자동차세 연납 안내'){
    actions[0].textContent='자동차세 연납을 신청해요.';
    actions[1].textContent='자동차세를 내요.';
    const rate=element('strong',annual[1]);rate.className='key-fact';
    sentence.replaceChildren('1년 동안 내는 자동차세(연세액)의 ',rate,'를 할인받을 수 있어요.');
  }
  if(outcome.firstElementChild?.className==='meaning-label')outcome.firstElementChild.textContent='두 가지를 모두 하면';
}
// Topic navigation keeps the source units intact. Headings alone decide grouping.
function arrangeSections(paper){
  const sections=[...paper.querySelectorAll(':scope > .document-section')];
  const heading=s=>s.querySelector('h3').textContent.trim();
  const schedule=sections.filter(s=>/^\d{1,2}월 연납$/.test(heading(s)));
  function collect(parts,topic,navName,mode=''){
    if(!parts.length)return;
    const first=parts[0],combined=element('section');
    combined.id=first.id;combined.className='document-section '+mode;
    combined.dataset.short=navName;
    const head=element('div');head.className='document-section-heading';head.append(element('h3',topic));
    const body=element('div');body.className='document-section-body';
    first.before(combined);combined.append(head,body);
    for(const section of parts){
      const block=element('div');block.className='topic-part';
      block.append(element('h4',heading(section)),...section.querySelector('.document-section-body').children);
      body.append(block);section.remove();
    }
  }
  if(schedule.length>1)collect(schedule,'월별로 언제 내고 얼마나 할인받나요?','월별 납부 일정','schedule');
  const payment=sections.filter(s=>/^(신청하는 방법|신청했지만 내지 않은 경우|\d{4}년 연납 차량)$/.test(heading(s)));
  if(payment.length>1)collect(payment,'어떻게 신청하나요?','신청 방법과 유의사항');
  const labels=new Map([
    ['문의할 곳',['어디에 물어보면 되나요?','문의처']],
    ['신청 및 문의',['언제, 어떻게 신청하나요?','신청 기간과 방법']],
    ['이용자 선정 및 통지',['선정 결과는 어떻게 확인하나요?','선정과 결과 확인']],
    ['선정포기',['선정을 포기하려면 어떻게 하나요?','선정 포기']],
    ['사용방법 및 기간',['언제, 어디에서 쓸 수 있나요?','사용 방법과 기간']],
    ['신청 관련 유의사항',['무엇을 주의해야 하나요?','주의사항']],
    ['쉬운 설명을 만들지 못한 부분',['원문에서 확인할 내용','설명이 빠진 부분']]
  ]);
  for(const section of sections.filter(s=>s.parentNode===paper)){
    const title=heading(section),body=section.querySelector('.document-section-body');
    let pair=labels.get(title);
    if(/^\d+월 \d+일까지 내면 할인돼요$/.test(title)&&schedule.length>1)
      pair=['할인을 받으려면 어떻게 해야 하나요?','할인 조건'];
    if(/신청서류$/.test(title)&&title.length>18) pair=['어떤 서류가 필요한가요?','신청 서류'];
    const blocks=[...body.querySelectorAll(':scope > .explanation-block')];
    const named=label=>blocks.find(block=>block.querySelector('h4')?.textContent.trim()===label);
    const common=named('신청할 수 있는 사람'),exclude=named('신청할 수 없는 경우와 중복 지원');
    if(title==='지원개요' && common && exclude){
      pair=['누가 신청할 수 있나요?','신청 조건과 제외 대상'];
      common.after(exclude);exclude.classList.add('restriction');
      common.querySelector('h4').textContent='공통 조건';
      const benefit=named('지원 금액과 사용 범위');
      if(benefit){
        const extra=element('section');extra.className='document-section';extra.id=section.id+'-benefit';
        extra.dataset.short='지원 금액과 사용처';
        const h=element('div');h.className='document-section-heading';
        h.append(element('h3','얼마를 받고 어디에 쓸 수 있나요?'));
        const b=element('div');b.className='document-section-body';
        b.append(benefit);const org=named('이용할 수 있는 기관');if(org)b.append(org);
        extra.append(h,b);section.after(extra);
      }
    }
    if(pair){section.dataset.short=pair[1];section.querySelector('h3').textContent=pair[0];}
  }
  // Move administrative publication details only for a notice with a distinct overview.
  const intro=sections.find(s=>heading(s)==='문서 안내');
  if(intro && intro.querySelector('h4')?.textContent==='공고 정보' &&
     intro.querySelectorAll('.explanation-block').length===1 && paper.querySelector('.restriction')){
    const last=sections.filter(s=>s.parentNode===paper && s.dataset.short!=='설명이 빠진 부분').at(-1);
    if(last && last!==intro)last.after(intro);
  }
}
// Long files can contain one section per sentence. Use page boundaries only
// for navigation. Keep the original titles, clause trees and evidence intact.
function groupShortSections(paper){
  const parts=[...paper.querySelectorAll(':scope > .document-section')];
  if(parts.length<13)return;
  let run=[],page;
  function finish(){
    if(run.length<3)return;
    const group=element('section');group.className='document-section page-chapter';group.id=run[0].id;
    const heading=element('div');heading.className='document-section-heading';
    const names=run.map(p=>p.querySelector('h3').textContent);
    const title='원문 '+page+'쪽';
    heading.append(element('h3',title));
    const useful=names.filter(s=>!/^원문(?:을|에서| |$)|^\d+쪽/.test(s));
    const nav=useful[0]||names[0];
    group.dataset.short=nav.length<12&&useful.length>1&&useful[1].length<11&&useful[1]!==nav?nav+' / '+useful[1]:nav;
    if(parts.some(s=>s!==run[0]&&s.querySelector('h3')?.textContent===nav))group.dataset.short+=' ('+page+'쪽)';
    const body=element('div');body.className='document-section-body';
    group.append(heading,body);run[0].before(group);
    run.forEach((p,i)=>{
      const part=element('div');part.className='topic-part';
      const title=element('h4',names[i]);
      part.append(title,...p.querySelector('.document-section-body').children);
      // A short index line can be read as the heading itself. Keep its
      // fact-bearing node and source button together, even on narrow screens.
      const claims=part.querySelectorAll('.document-clause');
      if(claims.length===1&&claims[0].matches(':not(.needs-review,.exception-clause,.condition-clause)')&&
         claims[0].querySelector(':scope > p:only-child')&&!part.querySelector('.reading-picture img')){
        const claim=claims[0],line=claim.innerText.trim();
        const lead=line.match(/^이 항목은 (.+?)(?:을|를) 안내해요\.$/);
        const clean=s=>s.replace(/\s|및|과|와/g,'');
        const repeated=line.replace(/\s+/g,'')===title.textContent.replace(/\s+/g,'')||
                       lead&&clean(lead[1])===clean(title.textContent);
        const pointer=/^(?:지원|신청|참여|접수)은 다음 안내에 따라 해요\.$/.test(line)||
          /^(?:.{1,10}할 때 내야 하는 서류|문의 방법|준비물|제출 서류)(?:는|은) 다음 항목에 (?:나와|적혀|안내돼) 있어요\.$/.test(line);
        if(repeated||pointer&&/안내|서류|준비물|문의/.test(title.textContent))claim.replaceChildren(title);
      }
      body.append(part);p.remove();
    });
  }
  for(const part of parts){
    const sheets=[...part.querySelectorAll('.evidence-sheet')];
    const pages=new Set(sheets.flatMap(s=>s.locator.refs.map(r=>s.locator.passages[r]?.page)));
    const key=pages.size===1&&part.querySelectorAll('.reading-row').length<=3&&!part.dataset.short?[...pages][0]:null;
    if(!key||key!==page){finish();run=[];page=key}
    if(key)run.push(part);
  }
  finish();
}

// Keep the full diagnostic in its own source sheet. The reading view groups
// boilerplate by page, never collapsing a specific omission into a generic one.
function reviewPages(paper,result,originalUrl){
  const alert=paper.querySelector('.incomplete-notice');
  const groups=new Map();
  const short=new Map([
    ['수치와 단위가 설명에 모두 반영됐는지 확인이 필요해요.','숫자와 단위'],
    ['날짜가 설명에 모두 반영됐는지 확인이 필요해요.','날짜'],
    ['연락처, 주소 또는 시각이 빠졌는지 확인이 필요해요.','연락처와 주소, 시각'],
    ['이 부분의 쉬운 설명을 만들지 못했어요.','빠진 설명'],
    ['원문 일부의 확인 기록이 없습니다.','확인하지 못한 내용'],
    ['이 부분의 안내가 충분한지 확인하지 못했어요.','설명이 부족할 수 있는 부분'],
    ['표의 일부가 페이지 경계를 벗어나 표 구조를 확인하지 못했어요.','표의 행과 열'],
    ['사진에서 읽은 글자예요. 숫자와 표의 내용은 원본과 함께 확인해 주세요.','사진 속 숫자와 표'],
    ['설명에 적힌 숫자를 연결된 원문에서 찾지 못했어요.','원문에서 찾지 못한 숫자'],
    ['의무, 허용, 금지 또는 권고의 뜻이 달라졌습니다.','꼭 해야 하는 일과 해도 되는 일, 하면 안 되는 일의 구분이 원문과 달라요. 이 부분은 반드시 원문을 읽어 주세요.']
  ]);
  const get=key=>{
    if(!groups.has(key))groups.set(key,{refs:new Set(),messages:new Set(),tags:new Set(),specific:new Set(),omissions:[]});
    return groups.get(key);
  };
  function add(refs,message){
    const sources=refs.filter(r=>result.passages[r]);
    const pages=[...new Set(sources.map(r=>result.passages[r].page).filter(Boolean))].sort((a,b)=>a-b);
    const group=get(pages.join(', '));
    sources.forEach(r=>group.refs.add(r));
    group.messages.add(message);
    const parts=message.split(/(?<=\.)\s+/);
    if(parts.every(s=>short.has(s)))parts.forEach(s=>{
      const summary=short.get(s);
      if(summary.endsWith('.'))group.specific.add(summary);
      else group.tags.add(summary);
    });
    else group.specific.add(readableSource(message));
    return group;
  }
  for(const issue of result.issues||[]){
    if(issue.code==='source_ambiguity')continue;
    add(issue.sources||[],issue.message);
  }
  const missing=[...paper.querySelectorAll('.document-section')].find(s=>s.querySelector('h3').textContent==='쉬운 설명을 만들지 못한 부분');
  if(missing){
    for(const row of missing.querySelectorAll('.reading-row')){
      const c=row.querySelector('.document-clause'),refs=row.querySelector('.evidence-sheet')?.locator?.refs;
      if(!refs?.length||row.querySelectorAll('.document-clause').length!==1||!c.classList.contains('page-only'))continue;
      const group=add(refs,'이 부분의 쉬운 설명을 만들지 못했어요.');
      c.textContent='원문에서 읽을 부분';group.omissions.push(c);
      row.remove();
    }
    if(!missing.querySelector('.reading-row'))missing.remove();
  }
  if(!alert&&!groups.size&&!missing)return;
  const checks=element('section');checks.id='document-checks';checks.className='document-checks';
  const reviewTitle=element('h3','원문에서 확인할 부분');
  checks.append(reviewTitle);
  const continued=new Set(result.items.flatMap(item=>item.clauses.flatMap(c=>c.relatedSources?.slice(1)||[])));
  const recovered=continued.size && result.issues?.length && !result.delivery?.incomplete_extraction_pages?.length &&
    result.issues.every(i=>i.code==='unit_coverage'&&i.sources?.length&&i.sources.every(id=>continued.has(id)));
  if(alert)checks.append(element('p',recovered?'두 쪽에 걸친 조건은 이어서 풀어 썼어요. 아래 원문과 함께 확인해 주세요.':alert.querySelector('h2').textContent));
  if(missing?.parentNode){
    const body=missing.querySelector('.document-section-body');
    body.classList.add('missing-parts');checks.append(body);missing.remove();
  }
  if(alert){
    const pages=alert.querySelector('.incomplete-pages');
    for(const a of [...pages.children]){
      const page=a.hash.slice(6);
      if(page && groups.get(page)?.refs.size)a.remove();
    }
    if(pages.childElementCount){pages.prepend(element('strong','원본 파일에서 확인하기'));checks.append(pages)}
    else pages.remove();
  }
  const list=element('ul');list.className='page-reviews';
  for(const [key,group] of [...groups].sort(([a],[b])=>parseInt(a)-parseInt(b))){
    const li=element('li'),text=element('div');
    const page=key?key+'쪽':'';
    if(page)li.dataset.printPage='원문 '+page;
    const tags=group.tags;
    if(recovered && tags.delete('빠진 설명'))tags.add('다음 쪽으로 이어진 조건');
    if(tags.has('빠진 설명'))tags.delete('확인하지 못한 내용');
    if(group.omissions.length){
      tags.delete('빠진 설명');
      text.append(...group.omissions);
    }
    if(tags.size)text.append(element('strong',[...tags].join(', ')));
    for(const msg of group.specific)text.append(element('p',msg));
    li.append(text);
    const sources=[...group.refs];
    if(sources.length){
      const title=page?'원문 '+page+' 보기':'관련 원문 보기';
      const button=element('button',title);button.type='button';button.className='source-button';
      if(group.omissions.length)button.classList.add('row-source');
      const detail=element('div');detail.hidden=true;detail.className='evidence-sheet';detail.id='check-evidence-'+list.children.length;
      button.setAttribute('aria-controls',detail.id);button.setAttribute('aria-expanded','false');
      detail.locator={passages:result.passages,refs:sources,units:[],label:title};
      const diagnostics=element('div');diagnostics.className='check-notes';
      diagnostics.append(element('strong','이 부분을 확인하는 이유'));
      for(const m of group.messages)diagnostics.append(element('p',m));
      detail.append(diagnostics);
      for(const ref of sources){
        const p=result.passages[ref],a=element('a','PDF '+p.page+'쪽 열기');
        a.href=originalUrl+'#page='+p.page;a.target='_blank';a.rel='noopener';detail.append(a);appendOriginal(detail,p);
      }
      button.onclick=()=>openEvidence(button,detail);li.append(button,detail);
    }
    list.append(li);
  }
  if(list.children.length)checks.append(list);
  // Keep the audit log separate from the public notice and from read-aloud.
  const notes=element('div');notes.id='review-notes';notes.className='review-notes';
  notes.append(...[...checks.children].filter(n=>n!==reviewTitle));
  const more=element('button',reviewTitle.textContent);
  more.type='button';more.className='review-toggle';
  more.setAttribute('aria-controls',notes.id);
  reviewTitle.replaceChildren(more);checks.append(notes);
  checks.showReview=open=>{
    checks.classList.toggle('review-open',open);
    more.setAttribute('aria-expanded',String(open));
    notes.hidden=!open;
  };
  more.onclick=()=>readerNav.visit(()=>{closeEvidence(false);stopSpeech();checks.showReview(notes.hidden)});
  checks.showReview(!paper.querySelector('.document-section'));
  paper.append(checks);
}
function readableSource(text){
  return text.replace(/\bp(\d+)\.\d+(?=[의은는이가을를에,\s]|$)/g,'원문 $1쪽');
}

function readingIndex(paper,general,rows,result){
  if(general&&!paper.dataset.topical)arrangeSections(paper);
  // Repeated qualification headings form a comparison within a chapter.
  // Only consecutive siblings with the very same last two words qualify.
  for(const body of paper.querySelectorAll('.document-section-body')){
    let run=[],last;
    function flush(){
      if(run.length<3)return;
      const group=element('div');group.className='parallel-rules';
      const title=element('h4',last);run[0].before(group);group.append(title);
      for(const block of run){
        const h=block.querySelector(':scope > h4');
        const sub=element('h5',h.textContent.slice(0,-last.length).trim());sub.setAttribute('aria-level','4');
        h.replaceWith(sub);group.append(block);
      }
    }
    for(const block of [...body.children]){
      const name=block.querySelector(':scope > h4')?.textContent;
      const suffix=name?.match(/^.+ (\S+ (?:기준|신청자격|자격|요건|제출서류|준비물))$/)?.[1];
      if(!suffix||suffix!==last){flush();run=[];last=suffix}
      if(suffix)run.push(block);
    }
    flush();
  }
  if(!paper.dataset.topical)groupShortSections(paper);
  for(const section of paper.querySelectorAll('.document-section')){
    // A definition can appear repeatedly in adjacent clauses. Keep it at
    // first use within each section. Never collapse different meanings.
    const defined=new Set();
    for(const note of section.querySelectorAll('.document-clause > .inline-word-note')){
      const key=JSON.stringify([...note.children].map(n=>n.textContent));
      if(defined.has(key))note.remove();
      else defined.add(key);
    }
  }
  for(const row of paper.querySelectorAll('.document-clause')){
    clarifyDeadline(row);
    if(!row.classList.contains('needs-review'))bodyGroups(row);
  }
  // Put the topic illustration next to its title when the first paragraph owns it.
  for(const section of paper.querySelectorAll(':scope > .document-section')){
    const first=section.querySelector('.reading-row');
    const picture=first?.querySelector('.reading-picture:has(img)');
    const head=section.querySelector('.document-section-heading');
    if(picture && head){head.append(picture);first.classList.add('no-picture');}
  }
  illustrateBody(paper);
  const layout=element('div');layout.className='reader-layout';
  const mast=element('div');mast.className='reader-title';
  const title=paper.querySelector('.document-heading'),tools=resultPanel.querySelector('.reading-tools');
  const back=tools.firstElementChild;back.className='back-button';
  const actions=element('div');actions.className='reader-actions';
  actions.append(back,tools);paper.before(actions,layout);
  mast.append(title);
  const warning=paper.querySelector('.incomplete-notice');
  layout.append(mast);
  for(const h of paper.querySelectorAll('h4'))h.setAttribute('aria-level','3');
  const rail=element('nav');rail.className='page-index';rail.setAttribute('aria-label','문서 목차');
  const sections=[...paper.querySelectorAll(':scope > .document-section,:scope > .document-checks,:scope > .reading-glossary')];
  const glossary=paper.querySelector('.reading-glossary');
  if(glossary){glossary.id='reading-glossary';glossary.dataset.short='용어 풀이 출처';}
  const toggle=element('button');toggle.type='button';toggle.className='topic-toggle';
  toggle.setAttribute('aria-controls','topic-menu');
  const current=element('span');current.className='now-reading';toggle.append(element('b','목차'),current);
  const menu=element('div');menu.id='topic-menu';
  const narrow=matchMedia('(max-width: 900px)');
  const compact=()=>narrow.matches||resultPanel.classList.contains('comparing');
  function expand(open){
    menu.hidden=compact()&&!open;
    toggle.hidden=!compact();
    toggle.setAttribute('aria-expanded',String(!menu.hidden));
  }
  const resize=()=>expand(false);
  rail.resetMenu=resize;
  rail.append(element('h2','목차'),toggle,menu);
  layout.prepend(rail);layout.append(paper);resize();
  if(!sections.length){rail.hidden=true;return}
  const summaryLink=element('a','핵심 정리');
  summaryLink.href='#brief-title';summaryLink.className='summary-link';
  menu.prepend(summaryLink);
  const names=sections.map(s=>s.dataset.short||s.querySelector('h3').textContent);
  const buttons=sections.map((s,i)=>{
    const heading=s.querySelector('h3');heading.tabIndex=-1;heading.setAttribute('role','heading');heading.setAttribute('aria-level','2');
    const index=String(i+1).padStart(2,'0');
    heading.dataset.ordinal=index;
    const anchor=element('a');anchor.className='page-index-button';anchor.href='#'+s.id;
    const number=element('span',index);number.setAttribute('aria-hidden','true');
    anchor.append(number,element('span',names[i]));
    anchor.addEventListener('click',e=>{e.preventDefault();jump(i)});
    menu.append(anchor);return anchor;
  });
  const scenes=[];
  let active=-1,paged=false,inSummary=false,activeScene=null;
  function addScenes(){
    const extra=mast.querySelector('.situations');
    const topics=Array.from(mast.querySelectorAll('h3.printed-subject'));
    const quick=[...mast.querySelectorAll('[data-guide-place]')];
    if(!topics.length&&!extra&&!quick.length)return;
    const group=element('div');group.className='scene-links';
    summaryLink.after(group);
    function contents(hs,title,kind){
      if(!hs.length)return;
      const note=element('span',title);note.className='scene-caption';group.append(note);
      for(const [i,h]of hs.entries()){
        const a=element('a',h.dataset.guidePlace||h.textContent);a.href='#'+h.id;a.className='scene-link';
        a.id=kind+'-jump-'+(i+1);
        a.onclick=e=>{
          e.preventDefault();
          readerNav.visit(()=>{
            closeEvidence(false);stopSpeech();expand(false);
            h.focus({preventScroll:true});h.scrollIntoView({block:'start'});update();
          });
        };
        group.append(a);scenes.push({a,h});
      }
    }
    contents(quick,'바로 찾기','place');
    contents(topics,'주제별로 찾기','subject');
    const links=scenes.filter(z=>!extra?.contains(z.h));
    if(links.length>=2 && links.length<=6 && links.every(z=>z.a.textContent.length<=12)){
      const guide=mast.querySelector('.verified-brief:not(.situations)');
      if(guide){
        const move=element('nav');move.className='scene-shortcuts guide-pointers';
        move.setAttribute('aria-label','핵심 정리에서 바로 찾기');
        for(const {a} of links){
          const link=element('a',a.textContent);link.href=a.getAttribute('href');
          link.id='mobile-'+a.id;link.onclick=a.onclick;move.append(link);
        }
        guide.querySelector('h2').after(move);
      }
    }
    if(extra)contents([...extra.querySelectorAll('h3')],'상황별 안내','scene');
    if(buttons.length)group.append(Object.assign(element('span','원문을 쉽게 풀어 읽기'),{className:'scene-caption'}));
    const extraTopics=scenes.filter(s=>extra?.contains(s.h));
    if(extraTopics.length>2){
      const shortcuts=element('nav');shortcuts.className='scene-shortcuts';
      shortcuts.setAttribute('aria-label','상황별 안내에서 찾기');
      for(const {a} of extraTopics){
        const link=element('a',a.textContent);link.href=a.getAttribute('href');link.onclick=a.onclick;shortcuts.append(link);
      }
      extra.querySelector('h2').after(shortcuts);
    }
  }
  const pager=element('nav');pager.className='topic-pager';pager.setAttribute('aria-label','항목 이동');
  const ends=element('nav');ends.className='topic-ends';ends.setAttribute('aria-label','이어 읽기');
  function control(owner,text,fn){
    const b=element('button',text);b.type='button';b.onclick=fn;owner.append(b);return b;
  }
  const prev=control(pager,'← 이전',()=>jump(active-1));
  const counter=element('span');counter.setAttribute('aria-live','polite');pager.append(counter);
  const next=control(pager,'다음 →',()=>jump(active+1));
  const mode=control(pager,'전체 보기',()=>jump(active,null,!paged));
  const before=control(ends,'',()=>jump(active-1)),after=control(ends,'',()=>jump(active+1));
  if(sections.length>1){
    paper.prepend(pager);
    paper.querySelector('.document-footer').before(ends);
  }
  function paginate(i){
    paper.classList.toggle('paged',paged);
    sections.forEach((s,j)=>s.hidden=paged&&j!==i);
    prev.disabled=before.disabled=i===0;
    next.disabled=after.disabled=i===sections.length-1;
    before.hidden=prev.disabled;after.hidden=next.disabled;
    before.textContent=prev.disabled?'':'← '+names[i-1];
    after.textContent=next.disabled?'':'다음은 '+names[i+1]+' →';
    ends.hidden=!paged;
    bodyTitle.hidden=paged;
    mode.textContent=paged?'전체 보기':'항목별 보기';
    for(const part of [prev,next,counter])part.hidden=!paged;
    counter.textContent=(i+1)+' / '+sections.length;
    counter.setAttribute('aria-label','전체 '+sections.length+'개 중 '+(i+1)+'번째 항목');
  }
  function activate(i){
    if(i===active&&!inSummary)return;
    inSummary=false;summaryLink.removeAttribute('aria-current');
    activeScene?.a.removeAttribute('aria-current');activeScene=null;
    active=i;paginate(i);
    buttons.forEach((b,j)=>{if(i===j)b.setAttribute('aria-current','location');else b.removeAttribute('aria-current')});
    current.textContent=names[i];
    if(!compact() && menu.scrollHeight>menu.clientHeight){
      const row=buttons[i],top=row.getBoundingClientRect().top-menu.getBoundingClientRect().top;
      if(top<0||top+row.offsetHeight>menu.clientHeight)menu.scrollTop+=top;
    }
  }
  const bodyTitle=element('h2','원문을 쉽게 풀어 읽기');bodyTitle.className='full-reading-title';
  if(sections.length>1)pager.prepend(bodyTitle);else paper.prepend(bodyTitle);
  paper.readingPosition=()=>({active,paged});
  paper.restorePosition=position=>{
    expand(false);
    if(!position || !sections[position.active])return;
    paged=position.paged;
    if(position.active===active)paginate(active);else activate(position.active);
  };
  function jump(i,target,asPages=paged){
    if(!sections[i])return;
    readerNav.visit(()=>goToSection(i,target,asPages));
  }
  function goToSection(i,target,asPages){
    target?.closest?.('.reading-row')?.clearFilter?.();
    closeEvidence(false);stopSpeech();expand(false);paged=asPages;
    if(i===active&&!inSummary)paginate(i);else activate(i);
    sections[i].showReview?.(true);
    if(target){
      target.focus({preventScroll:true});
      target.scrollIntoView({block:'start'});
      return;
    }
    sections[i].querySelector('h3').focus({preventScroll:true});
    (paged?pager:sections[i]).scrollIntoView({block:'start'});
  }
  toggle.onclick=()=>expand(menu.hidden);
  rail.onkeydown=e=>{if(e.key==='Escape'&&compact()&&!menu.hidden){e.stopPropagation();expand(false);toggle.focus()}};
  function closeOutside(e){if(!rail.contains(e.target))expand(false)}
  function track(){
    if(!summaryLink.hidden && (window.scrollY<2 || paper.getBoundingClientRect().top>innerHeight*.42)){
      const scene=scenes.filter(({h})=>{
        const box=h.getBoundingClientRect();
        return box.top<innerHeight*.42&&(!h.dataset.guidePlace||box.bottom>innerHeight*.42);
      }).pop()||null;
      if(!inSummary || activeScene!==scene){
        inSummary=true;
        activeScene?.a.removeAttribute('aria-current');activeScene=scene;
        current.textContent=scene?scene.a.textContent:'핵심 정리';
        buttons.forEach(b=>b.removeAttribute('aria-current'));
        summaryLink.removeAttribute('aria-current');
        const link=scene?.a||summaryLink;
        link.setAttribute('aria-current','location');
        if(!compact()){
          const top=link.getBoundingClientRect().top-menu.getBoundingClientRect().top;
          if(!scene)menu.scrollTop=0;
          else if(top<0||top+link.offsetHeight>menu.clientHeight)menu.scrollTop+=top;
        }
      }
      return;
    }
    if(paged){if(inSummary)activate(active);return}
    const guide=compact()?toggle.getBoundingClientRect().height+36:90;
    const y=sections.findIndex(s=>s.getBoundingClientRect().top>guide);
    const bottom=window.innerHeight+window.scrollY>=document.documentElement.scrollHeight-2;
    activate(bottom||y<0?sections.length-1:Math.max(0,y-1));
  }
  const topButton=element('button','↑ 맨 위로');topButton.type='button';topButton.className='to-top';
  topButton.onclick=()=>readerNav.visit(()=>{closeEvidence(false);stopSpeech();expand(false);window.scrollTo(0,0);title.querySelector('h1').focus({preventScroll:true})});
  summaryLink.onclick=e=>{e.preventDefault();topButton.click()};
  paper.append(topButton);
  let frame=0;
  function update(){if(!frame)frame=requestAnimationFrame(()=>{frame=0;track()})}
  window.addEventListener('scroll',update,{passive:true});
  window.addEventListener('resize',update);
  document.addEventListener('pointerdown',closeOutside);
  document.addEventListener('focusin',closeOutside);
  narrow.addEventListener?.('change',resize);
  const watch=typeof ResizeObserver==='function'?new ResizeObserver(update):null;
  watch?.observe(paper);
  paper.releaseIndex=()=>{
    window.removeEventListener('scroll',update);window.removeEventListener('resize',update);
    document.removeEventListener('pointerdown',closeOutside);document.removeEventListener('focusin',closeOutside);
    narrow.removeEventListener?.('change',resize);watch?.disconnect();if(frame)cancelAnimationFrame(frame);
  };
  const checks=sections.findIndex(s=>s.id==='document-checks');

  if(checks>=0){
    const link=element('a',warning?'원문 확인할 곳':'원문 참고');
    link.href='#document-checks';link.className='missing-link';
    link.onclick=e=>{e.preventDefault();jump(checks)};
    if(warning)link.setAttribute('aria-label','일부 내용은 원문 확인이 필요해요. 원문 확인할 곳 보기');
    tools.prepend(link);
  }
  warning?.remove();
  if(typeof readingMap==='undefined'||!readingMap(mast,result,rows,sections,jump))
    addOverview(mast,rows.filter(r=>!r.clause?.diagram_only),sections,jump,paper.dataset.guideOnly==='true');
  if(result.rate_directory&&typeof postedDirectory==='function')postedDirectory(mast,result);
  summaryLink.hidden=!mast.querySelector('.notice-brief');
  addScenes();
  activate(0);update();
}

// Join only consecutive labels with the very same check marks, wording
// and source. Never turn a list into a range or add individual amounts.
function collectTableLabels(clauses,merged){
  function describe(c){
    if(c.state!=='generated'||c.kind!=='안내'||c.relation!=='plain'||c.scope||
       c.coverage_warning||c.meaning_uncertainty||c.semantic_blocks?.length||
       c.checks?.length||c.reading_notes?.length||c.details?.length||c.source_facts?.length||
       c.reading_structure?.details?.length||c.table_rows?.length!==1||c.fact_ids?.length!==1)return;
    const m=c.text.match(/^([가-힣]{1,12} )(\d{1,3})([가-힣]{1,6})([은는] 표에 [\s\S]+표시[\s\S]+)$/);
    const id=c.fact_ids[0].match(/^(.*:t\d+r)(\d+)$/);
    if(!m||!id)return;
    const table=c.table_rows[0],cells=table.cells;
    if(!cells||!table.columns||cells.length!==table.columns.length||cells[1]!==m[2]||
       !cells[0]||!m[1].startsWith(cells[0])||!cells.slice(2).some(v=>v==='○'))return;
    return {key:JSON.stringify([m[1],m[3],m[4],id[1],c.sources,c.direct_sources,table.columns,cells[0],cells.slice(2)]),
            index:Number(id[2]),prefix:m[1],label:m[2]+m[3],body:m[4]};
  }
  const rows=[];
  for(let i=0;i<clauses.length;){
    const c=clauses[i++],first=describe(c);
    if(!first){rows.push(c);continue;}
    const labels=[first.label],group=[c];
    while(i<clauses.length){
      const next=describe(clauses[i]);
      if(!next||next.key!==first.key||next.index!==first.index+group.length||labels.includes(next.label))break;
      labels.push(next.label);group.push(clauses[i++]);
    }
    if(group.length===1){rows.push(c);continue;}
    const text=first.prefix+labels.join(', ')+first.body;
    rows.push({...c,text,reading_structure:null,table_rows:group.flatMap(r=>r.table_rows),
      unit_evidence:group.map(r=>r.unit_evidence).join('\n'),fact_ids:group.flatMap(r=>r.fact_ids)});
    merged.set(rows.at(-1),group);
  }
  return rows;
}

// Check the rendered DOM after grouping and layout. IDs must still have
// visible text and a control leading to their own source page.
function auditRenderedFacts(paper,result,originalUrl,rendered){
  const shown=new Map(),missing=new Set();
  for(const row of paper.querySelectorAll('.document-clause[data-facts]')){
    if(!row.innerText.trim() || !row.getClientRects().length)continue;
    const detail=row.closest('.explanation-text')?.parentElement.querySelector('.evidence-sheet');
    const pages=new Set([...detail?.querySelectorAll('a[href*="#page="]')||[]].map(a=>Number(a.hash.slice(6))));
    // One fact can support several explanations with different context pages.
    // Only evidence attached to this particular rendering counts.
    const ids=new Set(JSON.parse(row.dataset.facts));
    for(const clause of rendered.get(row)||[])shown.set(clause,{ids,pages});
  }
  for(const item of result.items)for(const clause of item.clauses){
    if(clause.state!=='generated')continue;
    const refs=clause.direct_sources?.length?clause.direct_sources:clause.sources||[];
    const evidence=shown.get(clause);
    for(const id of clause.fact_ids||[])for(const ref of refs){
      const page=result.passages[ref]?.page;
      if(page && (!evidence?.ids.has(id)||!evidence.pages.has(page)))missing.add(page);
    }
  }
  paper.dataset.unrenderedPages=[...missing].join(',');
  if(!missing.size)return;
  const warning=element('section');warning.className='incomplete-notice';warning.setAttribute('role','alert');
  warning.append(element('h2','화면에 보이지 않는 설명이나 근거가 있어요.'));
  for(const n of missing){
    const link=element('a',n+'쪽 원문 보기 ');link.href=originalUrl+'#page='+n;
    link.target='_blank';link.rel='noopener';warning.append(link);
  }
  resultPanel.querySelector('.document-heading').after(warning);
}

function showNotice(result, file, isExample=false, uploadName=file?.name) {
  const general=result.presentation==='general_document';
  result={...result,items:general?structuredClone(result.items):readingItems(result.items)};
  const priceGrid=general&&(printedCharges(result)||printedPriceTable(result));
  if(general&&!priceGrid)result=readingPlan(result);
  currentPDF = new Blob([file], {type: 'application/pdf'});
  originalUrl = URL.createObjectURL(currentPDF);
  const mainTitle=result.cover_label?.text || result.printed_title?.text || noticeTitle(result,uploadName);
  result={...result,title:mainTitle};
  const overviewRows=[];
  const merged=new WeakMap(),rendered=new WeakMap();
  const purpose=readingPurpose(result);
  if(general&&!priceGrid)result=readingTopics.prepare(readingFocus.prepare(result),purpose);
  if(general&&!priceGrid && typeof actionBrief!=='undefined')result=actionBrief.prepare(result);
  document.title=mainTitle+' · 차근차근';document.querySelector('#entry').hidden = true;
  document.querySelector('#change-file').hidden = false;
  resultPanel.hidden = false;example.hidden = true;
  const paper = element('article');paper.className = 'easy-document';
  const docHeader = element('div');docHeader.className = 'document-heading';
  const heading = element('h1',mainTitle);heading.tabIndex = -1;
  const incomplete=result.delivery?.status==='incomplete';
  const excerptOnly=general && result.items.some(i=>i.clauses.some(c=>c.state==='source_only')) &&
    !result.items.some(i=>i.clauses.some(c=>c.state==='generated'));
  docHeader.append(heading,element('p',result.noContent?'문서 내용을 읽지 못했어요. 아래에서 원본을 볼 수 있어요.':result.blankForm?'날짜가 비어 있는 작성용 서식이에요.':excerptOnly?'쉬운 설명을 만들지 못해 원문에서 읽은 내용을 보여 드려요.':isExample?'지난 공고 예시 · AI가 풀어 쓴 안내':(priceGrid||result.semantic_review?.status==='local_template')?'원문에서 정리한 안내':'AI가 풀어 쓴 안내'));
  const readingTools=element('div');readingTools.className='reading-tools';
  const originalTop=element('a','원본 PDF');originalTop.setAttribute('aria-label','원본 PDF 새 탭에서 열기');originalTop.insertAdjacentHTML('afterbegin','<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M5 2h9l5 5v15H5zM14 2v6h5M9 12h6M9 16h4"/></svg>');originalTop.href=originalUrl;originalTop.target='_blank';originalTop.rel='noopener';
  const back=element('button','← 다른 문서 읽기');back.onclick=home;
  readingTools.append(back);addAudio(readingTools,paper);
  // Do not include the addressee roster in the explanation or speech.
  // Readers can still check the original distribution list and contact block.
  const dispatchPages=new Set((result.source_filter||[]).filter(r=>r.role==='dispatch').map(r=>r.page));
  for(const page of dispatchPages){
    const jump=element('a','받는 기관과 연락처 '+page+'쪽');
    jump.href=originalUrl+'#page='+page;jump.target='_blank';jump.rel='noopener';
    readingTools.append(jump);
  }
  readingTools.append(originalTop);resultPanel.append(readingTools);
  paper.dataset.purpose=purpose;
  if(priceGrid||result.topical)paper.dataset.topical='true';
  if(result.guideOnly)paper.dataset.guideOnly='true';
  // A disputed reading should not silently become an instruction. Supply
  // the untouched image in the ordinary source viewer, at the actual line.
  const faded=Object.entries(result.passages||{}).filter(([,p])=>p?.photo_review?.length);
  if(faded.length){
    const box=element('div');box.className='photo-recheck';
    box.append(element('strong','작은 글씨를 다 읽지 못했어요. 표시한 곳을 확인해 주세요.'));
    const actions=element('div');box.append(actions);
    const flagged=new Map();
    for(const [ref,p] of faded){
      if(!flagged.has(p.page))flagged.set(p.page,[]);
      flagged.get(p.page).push([ref,p]);
    }
    for(const [page,items] of flagged){
      const detail=element('div');
      const link=element('a','원본 '+page+'쪽 열기');
      link.href=originalUrl+'#page='+page;link.target='_blank';link.rel='noopener';
      detail.append(link,element('p','표시된 줄은 글자나 숫자를 정확히 읽기 어려워요. 원본을 확대해 보세요.'));
      detail.locator={passages:result.passages,refs:items.map(x=>x[0]),units:[],label:'작은 글씨',photoPage:page,
        photoRegions:items.flatMap(([,p])=>p.photo_review.map(v=>v.box))};
      sourceControl(actions,'원문 '+page+'쪽 보기',detail,'photo-observe-'+page);
    }
    docHeader.append(box);
  }
  paper.append(docHeader);
  if(incomplete){
    const notice=element('section');notice.className='incomplete-notice';notice.setAttribute('aria-labelledby','incomplete-title');
    const pendingOnly=result.delivery.review_pending_count>0 && !result.delivery.unavailable_explanation_count
      && !result.delivery.missing_unit_count && !result.delivery.incomplete_extraction_pages?.length;
    const title=element('h2',pendingOnly?'다음 내용은 뜻이 분명하지 않아 원문과 함께 확인해 주세요.':'쉬운 설명에 담지 못한 내용이 있어요. 아래에서 해당 쪽을 확인할 수 있어요.');title.id='incomplete-title';
    notice.append(title);
    const pages=element('div');pages.className='incomplete-pages';
    for(const number of result.delivery.affected_pages||[]){
      const link=element('a',number+'쪽');link.setAttribute('aria-label','원본 '+number+'쪽 열기');link.href=originalUrl+'#page='+number;link.target='_blank';link.rel='noopener';pages.append(link);
    }
    if(!pages.children.length){const link=element('a','원본 전체 보기');link.href=originalUrl;link.target='_blank';link.rel='noopener';pages.append(link);}
    notice.append(pages);paper.append(notice);
  }
  const groups = general?result.sections.map(s=>[s.id,s.title,null]):[
    ['신청 기간과 날짜','신청 일정','calendar'],
    ['신청 대상과 조건','신청 대상과 조건','people'],
    ['준비서류와 절차','신청 방법과 준비서류','document'],
    ['지원 내용','받을 수 있는 지원','support'],
    ['그 밖의 안내','사용 방법과 주의사항','info']
  ];
  const shownTerms=new Set(),definedWords=new Set();
  const shownPictures=new Set();
  const glossary=element('section');glossary.className='reading-glossary';glossary.setAttribute('aria-label','어려운 말 풀이');
  glossary.append(element('h3','용어 풀이에 참고한 자료'));
  if(priceGrid)priceGrid(paper,rendered);
  else groups.forEach(([group,label],index)=>{
    const items=result.items.filter(item=>item.group===group);if(!items.length)return;
    const compactFacts=items.some(item=>item.topic);
    const section=element('section');section.className='document-section';section.id='topic-'+index;
    const priority=general?readingRole(label,items,purpose):'primary';
    section.dataset.priority=priority;
    const sectionHead=element('div');sectionHead.className='document-section-heading';
    const h=element('h3',general?plainHeading(label):label);sectionHead.append(h);
    const refs=[...new Set(items.flatMap(item=>item.clauses.flatMap(c=>c.sources||[])))];
    section.append(sectionHead);
    const sectionBody=element('div');sectionBody.className='document-section-body';section.append(sectionBody);
    if(compactFacts && group==='신청 대상과 조건' && items.some(i=>i.topic==='common') && items.some(i=>i.topic==='eligibility')){
      const relation=element('p','공통 조건을 먼저 확인하세요. 신청할 유형의 추가 조건도 함께 맞아야 해요.');
      relation.className='scope-guide';sectionBody.append(relation);
    }
    const terms=(result.references_used||[]).filter(r=>r.role==='term_explanation_candidate' &&
      r.eligible_source_ids.some(ref=>refs.includes(ref)) && items.some(item=>item.clauses.some(c=>c.text.includes(r.term))));
    let sectionPictureShown=false;
    let previousTopic=null;
    for(const [itemIndex,item] of items.entries()){
      const block=element('div');block.className='explanation-block';
      if(general && item.heading!==label){
        block.append(element('h4',item.heading));
      }
      if(general && item.scope){
        const scope=element(item.heading!==label?'p':'h4',item.scope);scope.className='applies-to';block.append(scope);
      }else if(!general && items.length>1){
        const label=compactFacts && previousTopic===item.topic && item.scope!=='모두'?item.scope:item.heading;
        block.append(element('h4',label));
      }
      previousTopic=item.topic;
      // Keep the original clause order and qualification boundaries intact.
      // Chunking is presentation only: no conditions are removed or rewritten.
      const chunks=item.together?[item.clauses]:general?collectTableLabels(item.clauses,merged).map(c=>[c]):compactFacts?[item.clauses]:[];
      for(const clause of general||compactFacts?[]:item.clauses){
        const previous=chunks[chunks.length-1];
        if(previous && previous.length<2 && previous[0].kind===clause.kind && previous[0].state===clause.state) previous.push(clause);
        else chunks.push([clause]);
      }
      let art=null;
      if(group==='신청 기간과 날짜')art=['calendar','달력에서 날짜를 확인하는 사람'];
      else if(group==='신청 대상과 조건')art=['people','서로 다른 나이의 성인들'];
      else if(group==='준비서류와 절차')art=['document','서류를 준비하고 작성하는 사람'];
      else if(group==='지원 내용' && /교육|강좌|학습/.test(item.clauses.map(c=>c.text).join(' ')))art=['learning','책을 읽으며 배우는 성인들'];
      else if(/결제|카드/.test(item.heading))art=['card','카드를 단말기에 대고 결제하는 모습'];
      if(general){
        const words=item.clauses.map(c=>c.text).join(' ');
        art=null;
        if(/기간|일정|기한|날짜|마감|접수/.test(item.heading+' '+label) && /\d{1,2}월\s*\d{1,2}일|\d{4}[.-]\s*\d{1,2}/.test(words))art=['calendar','달력에서 날짜를 확인하는 모습'];
        else if(/서류|신청서|동의서/.test(words))art=['document','서류를 준비하고 작성하는 모습'];
        else if(/카드.{0,10}결제|카드로/.test(words))art=['card','카드를 단말기에 대고 결제하는 모습'];
        else if(/수업|강좌|교재/.test(words))art=['learning','책을 읽으며 배우는 모습'];
      }
      if(item.clauses.some(c=>c.meaning_rule_id)){
        const visual=item.clauses.find(c=>c.illustration && c.state!=='needs_review')?.illustration;
        art=visual && ['calendar','document','card','learning'].includes(visual.asset)?[visual.asset,visual.alt]:null;
      }
      if(!art && /신청 대상|지원 대상|신청 자격|누가 신청|참여 대상|신청할 수 있는 사람/.test(label+' '+item.heading))
        art=['people','여러 나이대의 사람들'];
      let pictureShown=false;
      const explainedTerms=new Set();
      for(const [chunkIndex,clauses] of chunks.entries()){
        const readingRow=element('div');readingRow.className='reading-row';
        if(compactFacts)readingRow.classList.add('compact-reading');
        const picture=element('figure');picture.className='reading-picture';
        const chunkText=clauses.map(c=>c.text).join(' ');
        const matchesArt=art && (art[0]==='card'?/카드|결제/.test(chunkText):art[0]==='learning'?/강좌|교육비|교재/.test(chunkText):art[0]==='document'?/신청서|서류/.test(chunkText):true);
        if(matchesArt && !clauses.some(c=>c.state==='needs_review') && !pictureShown && !shownPictures.has(art[0]) && (!compactFacts || !sectionPictureShown)){
          pictureShown=true;
          sectionPictureShown=true;
          shownPictures.add(art[0]);
          const img=element('img');img.src=pictureData[art[0]]||(location.protocol==='file:'?'./assets/':'/assets/')+art[0]+'.png';img.alt=art[1];img.width=240;img.height=160;img.decoding='async';
          if(index>0)img.loading='lazy';picture.append(img);
        }else {readingRow.classList.add('no-picture');picture.setAttribute('aria-hidden','true');}
        const copy=element('div');copy.className='reading-copy';readingRow.append(picture,copy);
        const factList=compactFacts&&!general?element('ul'):null;
        if(factList){factList.className='fact-list';copy.append(factList);}
        const commonOutcomes=general?new Map():sharedConsequences(clauses);
        const outcomeLists=new Map();
        let priorScope='';
        for(const clause of clauses){
          const shared=commonOutcomes.get(clause);
          if(shared?.first){
            const note=element('li');note.className='shared-consequence';note.append(element('p','아래 내용에 해당하면 '+shared.consequence));
            const list=element('ul');note.append(list);outcomeLists.set(shared.consequence,list);(factList||copy).append(note);
          }
          const row=element(compactFacts&&!general?'li':'div');row.className='document-clause';row.dataset.originalText=clause.originalExplanation||clause.text;
          if(general && clause.fact_ids?.length){
            row.dataset.facts=JSON.stringify(clause.fact_ids);
            rendered.set(row,merged.get(clause)||[clause]);
          }
          if(clause.contextFields || !item.scope && !['background','legend'].includes(priority))
            overviewRows.push({row,clause,action:clause.action,heading:clause.topicHeading||item.heading||label,priority,purpose});
          if(clause.topicBullet)row.classList.add('topic-bullet');
          if(clause.topicLabel){const sub=element('strong',clause.topicLabel);sub.className='topic-lead';row.append(sub)}
          if(clause.state==='needs_review')row.classList.add('needs-review');
          if(clause.kind==='예외')row.append(element('strong','예외'));
          if(clause.state==='needs_review'){
            const type=clause.confirmation?.type;
            const warning=result.noContent?'':type==='coverage'?'원문과 함께 보세요.':
              type==='missing_explanation'||type==='generation_error'&&clause.confirmation.action===clause.text||
              type==='source_ambiguity'&&clause.meaning_uncertainty?'':(clause.confirmation?.title||'원문을 확인해 주세요.');
            if(type==='coverage' && (clause.direct_sources?.length||clause.sources?.length)){
              row.classList.add('partial-summary');
            }else if(warning)row.append(element('strong',warning));
          }
          for(const original of clause.original_rows||[]){
            const box=element('section');box.className='literal-row';
            box.append(element('strong','원문 표에서 옮긴 내용'),element('p',original));
            row.append(box);
          }
          if(clause.missing_explanation && !clause.exception_context && clause.source_excerpt?.length){
            const box=element('section');box.className='literal-row source-excerpt';
            box.append(element('strong','공고 원문'));
            for(const part of clause.source_excerpt)box.append(element('p',part.text));
            row.append(box);
          }
          if(clause.meaning_uncertainty){
            const reason=element('p',readableSource(clause.meaning_uncertainty));
            reason.className='review-reason';row.append(reason);
          }
          const period=clause.state!=='needs_review'&&!clause.linked_rule&&group==='신청 기간과 날짜'?datePeriod(clause.text):null;
          if(clause.rawAction){
            actionBrief.renderSource(row,clause.rawAction);
          }else if(clause.state==='source_only'&&clause.sourceGroup){
            // The heading already identifies this as a literal excerpt.
            const parts=clause.text.split('\n').slice(1).map(s=>s.trim()).filter(Boolean);
            for(const line of parts){
              const branch=/^[❶-❿①-⑳]|^\d+[.)]\s/.test(line);
              if(!branch&&!/^[◦○•-]/.test(line)&&row.lastElementChild)row.lastElementChild.append(' '+line);
              else row.append(element(branch?'strong':'p',line));
            }
          }else if(shared){row.append(element('p',shared.condition));}
          else if(clause.semantic_blocks?.length){
            // The server owns logical nesting. Never flatten all/any/exception
            // groups or infer their relationship from rewritten prose.
            const appendMeaning=(host,blocks)=>{
              for(const b of blocks){
                if(b.type==='text'){
                  const paragraph=element('p',b.text);
                  paragraph.dataset.role=b.role||'';
                  if(b.modality==='prohibited')paragraph.className='prohibition';
                  host.append(paragraph);continue;
                }
                const group=element('div');group.className='meaning-group';
                group.dataset.relation=b.relation;
                if(b.label){
                  const words={'아래 내용이 모두 맞으면':'다음 조건이 모두 맞는 경우예요.','다음 조건이 모두 맞아야 해요.':'모두 해당해야 해요.'};
                  const label=element('p',words[b.label]||b.label);label.className='meaning-label';group.append(label);
                }
                if(['all','any','sequence'].includes(b.relation)){
                  const list=element(b.relation==='sequence'?'ol':'ul');list.className='meaning-list';
                  for(const child of b.children||[]){const li=element('li');appendMeaning(li,[child]);list.append(li);}
                  group.append(list);
                }else appendMeaning(group,b.children||[]);
                host.append(group);
              }
            };
            appendMeaning(row,clause.semantic_blocks);
          }
          else if(clause.reading_structure){
            const structure=clause.reading_structure;
            for(const sentence of structure.lead.split(/(?<=[가-힣][.!?])\s+/)){
              if(/소득/.test(item.heading)&&/자산|재산/.test(item.heading)){
                if(/^\d{4}년에는 가구원 수가 같은/.test(sentence))row.append(element('strong','어떤 소득을 보는지'));
                if(/^\d{4}년에는 세대의 부동산/.test(sentence))row.append(element('strong','재산을 계산하는 방법'));
                if(/^자동차는 한 대당/.test(sentence))row.append(element('strong','자동차 가격과 예외'));
              }
              for(const line of explainReadingSentence(sentence,structure.lead)){
                const part=element('p',line);
                if(/^계산 예시로 |^예를 들어 /.test(line))part.className='reading-example';
                row.append(part);
              }
            }
            if(structure.details.length){
              const labels={all:'이 목록의 내용이 모두 필요해요.',any:'이 목록에서는 하나 이상에 해당해야 해요.',sequence:'진행 순서예요.'};
              if(labels[structure.relation])row.append(element('p',labels[structure.relation]));
              const list=element(structure.relation==='sequence'?'ol':'ul');list.className='easy-details';
              structure.details.forEach(text=>list.append(element('li',text)));row.append(list);
            }
          }else if(period)row.append(period);else {
            for(const sentence of clause.text.split(/(?<=[가-힣][.!?])\s+/))row.append(element('p',sentence));
          }
          if(clause.vehicleTerms){
            const {terms,amount,law}=clause.vehicleTerms;
            row.append(element('p',terms),element('p',amount),element('small',law));
          }
          if(clause.linked_rule && clause.state==='generated'){
            for(const p of row.querySelectorAll('p')){
              if(/^(다만[ ,，]|단[,，]|예외|그러나|하지만)/.test(p.textContent.trim())) p.classList.add('linked-exception');
            }
          }
          if(clause.kind==='예외')row.classList.add('exception-clause');
          if(clause.kind==='조건')row.classList.add('condition-clause');
          if(clause.state==='needs_review' && clause.confirmation?.type==='missing_explanation' &&
              /^원본 \d+쪽에서 설명하지 못한 내용이 있어요\. 해당 쪽의 원문을 확인해 주세요\.$/.test(clause.text) &&
              row.children.length===2 && [...row.children].every(p=>p.tagName==='P')){
            row.classList.add('page-only');
          }
          // A failed explanation can consist solely of a system message.
          // Keep the topic and a direct source link. Never replace a real rule,
          // an exception, a source excerpt or the only available explanation.
          if(clause.state==='needs_review' && clause.confirmation?.type==='generation_error' &&
             clause.text===clause.confirmation.action && (clause.direct_sources?.length||clause.sources?.length) &&
             !clause.original_rows?.length && !clause.source_excerpt?.length && !clause.exception_context &&
             !clause.semantic_blocks?.length && !clause.reading_structure && clause.kind!=='예외' &&
             /^(이 설명을 뒷받침하는 근거를 확인하지 못했어요\. 해당 내용을 기관에 문의해 주세요\.|이 설명이 누구에게 적용되는지 확인하지 못했어요\. 아래 원문에서 대상을 확인해 주세요\.|숫자가 원문과 맞는지 확인하지 못했어요\. 아래 원문의 수치를 확인해 주세요\.)$/.test(clause.text)){
            const reason=row.querySelector('.review-reason');
            row.replaceChildren(element('p',/문의/.test(clause.text)?'정확한 내용은 담당 기관에 문의하세요.':
              /숫자/.test(clause.text)?'숫자는 원문에서 확인하세요.':'해당하는 사람은 원문에서 확인하세요.'));
            if(reason)row.append(reason);
          }else if(clause.confirmation?.type==='source_ambiguity'){
            const reason=row.querySelector('.review-reason');
            if(reason)row.append(reason);
          }
          formatBody(row,clause);
          readingProse.write(row,clause);
          emphasiseFacts(row);
          if(clause.programme && clause.programme!==priorScope){
            const subject=element('span',clause.programme);
            subject.className='programme-owner';row.prepend(subject);
          }
          priorScope=clause.programme||'';
          for(const fact of clause.source_facts||[]){
            const note=element('div');note.className='word-note';
            note.append(element('strong','원문 표에 표시된 방법'),element('span',fact));row.append(note);
          }
          const notes=readingWords.select(clause,row.textContent,result.passages,terms,definedWords);
          for(const term of notes){
            const termKey=term.term.replace(/\s+/g,'')+'\n'+term.explanation;
            if(!explainedTerms.has(termKey)){
              // Keep only scope and unit safeguards inline. Definitions with
              // a source remain available in the reference section.
              if(!shownTerms.has(termKey)){
                if(!readingWords.special(term))definedWords.add(readingWords.key(term.term));
                if(readingWords.special(term)){
                  const inlineNote=element('p');inlineNote.className='inline-word-note';
                  inlineNote.append(element('strong',term.term+' '),element('span',term.explanation));row.append(inlineNote);
                }
              }
              const note=element('div');note.className='word-note';note.append(element('strong',term.term),element('span',term.explanation));
              if(!shownTerms.has(termKey) && term.source_url && /^https:\/\//.test(term.source_url)){
                const link=element('a','풀이 출처');link.href=term.source_url;link.target='_blank';link.rel='noopener noreferrer';note.append(link);glossary.append(note);
              }
              explainedTerms.add(termKey);shownTerms.add(termKey);
            }
          }
          if(clause.typed_fields)showTableFields(row,clause);
          if(clause.source_note){
            const note=element('p',clause.source_note);note.className='calendar-clarify';row.append(note);
          }
          (shared?outcomeLists.get(shared.consequence):(factList||copy)).append(row);
        }
        const chunkRefs=[...new Set(clauses.flatMap(c=>[...(c.relatedSources||(c.direct_sources?.length?c.direct_sources:c.sources||[])),...(c.programme_source?[c.programme_source]:[])]))];
        if(chunkRefs.length){
          const pageNos=[...new Set(chunkRefs.map(ref=>result.passages[ref]?.page).filter(Boolean))];
          const prefix=copy.querySelector('.partial-summary')?'전체 원문 ':'원문 ';
          const caption=prefix+(pageNos.length===1?pageNos[0]+'쪽 ':'')+'보기';
          const context=item.heading||label;
          const source=element('button',caption);source.type='button';source.className='source-button row-source';source.setAttribute('aria-label',context+' '+caption);
          const sourceId='source-'+index+'-'+itemIndex+'-'+chunkIndex;source.setAttribute('aria-controls',sourceId);source.setAttribute('aria-expanded','false');
          const detail=element('aside');detail.id=sourceId;detail.className='evidence-sheet';detail.hidden=true;detail.setAttribute('aria-label','이 설명의 근거 원문');
          const units=clauses.flatMap(c=>[c.unit_evidence,...(c.relatedSources?.slice(1)||[]).map(id=>result.passages[id]?.text)]).filter(Boolean);
          const evidenceSpans=evidenceForClauses(clauses,result.passages,chunkRefs);
          detail.locator={passages:result.passages,refs:chunkRefs,units,label:context,spans:evidenceSpans.length?evidenceSpans:undefined};
          let lastSourcePage=null;for(const ref of chunkRefs){const passage=result.passages[ref];if(passage){
            const pageLink=element('a','PDF '+passage.page+'쪽 열기');pageLink.href=originalUrl+'#page='+passage.page;pageLink.target='_blank';pageLink.rel='noopener';
            if(lastSourcePage!==passage.page)detail.append(pageLink);lastSourcePage=passage.page;appendOriginal(detail,passage);
          }}
          const body=element('div');body.className='explanation-text';
          body.append(...copy.childNodes);
          const note=element('div');note.className='annotation';
          source.onclick=()=>{openEvidence(source,detail)};
          note.append(source,detail);
          copy.append(body,note);
        }
        block.append(readingRow);
      }
      sectionBody.append(block);
    }
    paper.append(section);
  });
  if(general&&!result.topical&&!priceGrid)placeReadingContext(paper);
  for(const h of paper.querySelectorAll('.document-section h3,.document-section h4')){
    if(!h.children.length&&h.closest('.document-section').querySelector('.document-clause:not(.needs-review)'))h.textContent=readingProse.heading(h.textContent);
  }
  if(glossary.children.length>1)paper.append(glossary);
  prepareTableRows(paper);
  reviewPages(paper,result,originalUrl);
  const foot=element('footer');foot.className='document-footer';
  const original=element('a','PDF 원본 전체 보기');original.href=originalUrl;original.target='_blank';original.rel='noopener';
  foot.append(original,element('p',priceGrid?'원문 표에서 읽은 값이에요. 각 줄에서 원문을 확인할 수 있어요.':'원문을 바탕으로 AI가 풀어 썼어요. 날짜와 금액, 꼭 지켜야 할 내용은 원문과 함께 확인해 주세요.'));
  paper.append(foot);resultPanel.append(paper);readingIndex(paper,general,overviewRows,result);
  if(general)auditRenderedFacts(paper,result,originalUrl,rendered);
  mountGuide(paper,isExample);
  window.scrollTo(0,0);heading.focus({preventScroll:true});
}

byId('change-file').onclick=home;

async function openSavedExample(name,replace=false){
  if(name==='yeongju'){readerNav.show({example:name},replace);return}
  if(!['tax','jeonbuk'].includes(name))return;
  const load=readerNav.begin(replace);
  const buttons=[...document.querySelectorAll('[data-example]')];buttons.forEach(b=>b.disabled=true);
  if(selectedFile)clearSelection();statusMessage.classList.remove('completed');
  byId('pick').disabled=byId('snap').disabled=true;
  statusMessage.textContent='예시 문서를 열고 있어요.';
  try{
    let result,file;
    if(examplesData){
      result=examplesData[name].result;
      file=new File([Uint8Array.from(atob(examplesData[name].pdf),x=>x.charCodeAt(0))],name+'.pdf',{type:'application/pdf'});
    }else{
    const [resultResponse,pdfResponse]=await Promise.all([fetch('/examples/'+name+'.json',{signal:load.signal}),fetch('/examples/'+name+'.pdf',{signal:load.signal})]);
    if(!resultResponse.ok||!pdfResponse.ok)throw new Error('저장된 예시를 불러오지 못했어요. 다른 문서를 선택해 주세요.');
    result=await resultResponse.json();file=new File([await pdfResponse.blob()],name+'.pdf',{type:'application/pdf'});
    }
    if(load.signal.aborted)return;
    load.complete({example:name,result,pdf:file});
    statusMessage.textContent='';
    statusMessage.classList.add('completed');
  }catch(error){if(!load.signal.aborted)statusMessage.textContent=error.message;}
  finally{load.finish();buttons.forEach(b=>b.disabled=false);byId('pick').disabled=byId('snap').disabled=false;}
}
document.querySelectorAll('[data-example]').forEach(button=>button.addEventListener('click',()=>openSavedExample(button.dataset.example)));
readerNav.init();

form.addEventListener('submit', async event => {
  event.preventDefault();
  let file = selectedFile;
  if (!token || !file || submitButton.disabled) return;
  const previous=readerNav.match(file);
  if(previous){readerNav.show(previous);return}
  resetResult();
  if (file.size > 12 * 1024 * 1024 || file.size === 0) {
    statusMessage.textContent = '내용이 있는 12MB 이하의 PDF나 사진을 선택해 주세요.';
    return;
  }
  const load=readerNav.begin();
  picker.disabled = true;example.hidden=true;byId('remove').disabled=true;byId('demo').disabled=true;
  form.setAttribute('aria-busy','true');
  submitButton.textContent='문서를 읽고 있어요';
  submitButton.disabled=true;
  resultPanel.setAttribute('aria-busy','true');
  statusMessage.classList.remove('completed');
  statusMessage.textContent='';
  try {
    if(['image/jpeg','image/png'].includes(file.type)){
      submitButton.textContent='사진을 읽고 있어요';
      const prepared=await fetch('/api/prepare',{signal:load.signal,method:'POST',headers:{'Content-Type':file.type,'X-Reader-Token':token},body:file});
      if(!prepared.ok){const error=await prepared.json();throw new Error(error.error||'사진을 열지 못했습니다.');}
      file=new File([await prepared.blob()],file.name+'.pdf',{type:'application/pdf'});
    }
    submitButton.textContent='문서를 읽고 있어요';
    const response=await fetch('/api/notice',{signal:load.signal,method:'POST',headers:{
      'Content-Type':'application/pdf','X-Reader-Token':token,'X-Reader-Cache':'reuse',
      'Accept':'application/x-ndjson'
    },body:file});
    const result = await readNotice(response);
    if (!response.ok) throw new Error(result.error || '문서를 처리하지 못했습니다.');
    if(load.signal.aborted)return;
    load.complete({result,pdf:file,upload:selectedFile});
    statusMessage.textContent = '';
    statusMessage.classList.add('completed');
  } catch (err) {
    if(load.signal.aborted)return;
    statusMessage.classList.remove('completed');
    if(err instanceof TypeError){
      statusMessage.textContent='문서를 읽지 못했어요. 연결을 확인하고 다시 시도해 주세요.';
    }else if(/API|결제 설정|모델 접근 권한/i.test(err.message)){
      statusMessage.textContent='지금은 쉬운 안내를 만들 수 없어요. 잠시 후 다시 시도해 주세요.';
    }else{
      statusMessage.textContent=err.message;
    }
  } finally {
    load.finish();
    form.removeAttribute('aria-busy');
    picker.disabled = false;byId('remove').disabled=false;byId('demo').disabled=false;example.hidden=byId('entry').hidden;
    submitButton.textContent=readerNav.match(selectedFile)?'만든 안내 다시 보기':'쉬운 안내 만들기';
    submitButton.disabled = !selectedFile;
    resultPanel.setAttribute('aria-busy', 'false');
    if(statusMessage.textContent)statusMessage.scrollIntoView({block:'nearest'});
  }
});
