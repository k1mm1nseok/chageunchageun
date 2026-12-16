// A transparent lookup for mixed notices. No defaults for time, money,
// blank cells or weights. A merged box is shown once, under all its labels.
function postedDirectory(mast,result){
  const dir=result.rate_directory,passages=result.passages;
  if(!dir||dir.proof!=='two_readers_cell_match'||dir.currency!=='원'||!dir.refs?.length)return;
  const entries=[],flat=t=>t.replace(/\s+/g,''),clean=t=>t.replace(/\s+/g,' ').trim();
  const columns=passages[dir.refs[0]]?.printed_directory?.columns;
  if(!columns)return;
  for(const ref of dir.refs){
    const page=passages[ref],sheet=page?.printed_directory,spec=sheet?.spec;
    if(!spec?.prices?.length||!sheet.rows?.length||sheet.rows.length!==sheet.cell_boxes?.length||
       JSON.stringify(columns)!==JSON.stringify(sheet.columns))return;
    for(const [i,row] of sheet.rows.entries()){
      if(row.length!==columns.length||sheet.cell_boxes[i]?.length!==row.length||Number(flat(row[0]))!==entries.length+1)return;
      const label=clean(row[spec.name]),address=clean(row[spec.address]);
      const quote=columns.map((name,j)=>name+'\n'+row[j]).join('\n');
      entries.push({i,ref,spec,page:page.page,label,address,row,quote,boxes:sheet.cell_boxes[i],key:flat(label+address).toLowerCase()});
    }
  }
  if(entries.length!==dir.rows)return;
  const spec=entries[0].spec,unit=columns[spec.name].split(' / ').at(-1).replace(/(?:이름|명)$/,'');
  const term=c=>clean(c.split(' / ').at(-1)),terms=columns.map(term);
  const group=columns[spec.prices[0]].split(' / ').slice(0,-1).join(' / ');
  const same=group&&columns.every((c,i)=>i===0||i===spec.name||i===spec.address||!spec.prices.includes(i)||c.startsWith(group+' / '));
  const subName=unit.length&&unit.length<12?unit:'장소';
  const heading=element('h3',subName+'별 요금');heading.id='rates-title';
  const section=element('section');section.className='rate-book';section.setAttribute('aria-labelledby',heading.id);
  section.append(heading);
  const isRate=v=>!v.includes('\n')&&/^(?:\d+|\d{1,3}(?:,\d{3})+)(?:원)?$/.test(flat(v));
  const money=v=>isRate(v)?flat(v).replace(/원?$/,'원'):clean(v);
  const formatHead=s=>s.replace(/최초\s*(\d+)\s*분/g,'처음 $1분').replace(/(\d+분)\s+마다/,'$1마다')
    .replace('1일최대','하루 최대').replace('전일 정기권','종일 정기권');
  const priceTag=j=>formatHead(same&&columns[j].startsWith(group+' / ')?terms[j]:columns[j]);
  const start=terms.findIndex(x=>/^(최초|처음)\s*\d+\s*분\s*무료$/.test(x));
  if(same){
    const title=clean(group).replace(/개정\s*후/g,'바뀐 요금 ').replace(/(\d{4}\.\d+\.\d+\.?)(시행)/,'$1 $2');
    section.append(element('p',title));
  }
  const exceptions=start<0?[]:[...new Set(entries.map(t=>flat(t.row[start])).filter(t=>t&&t!=='무료'))];
  if(exceptions.length){
    const caption=element('p','무료 시간이 적용되지 않는 곳도 있어요. 이용할 곳을 찾아보세요.');
    if(!exceptions.some(v=>/^대상\s*외$|^유료$/.test(v)))caption.textContent='처음 내는 돈은 장소에 따라 달라요. 아래에서 이용할 곳을 찾아보세요.';
    section.append(caption);
  }
  const tools=element('div');tools.className='rates-tools';
  const label=element('label',subName+' 이름이나 주소로 찾기');label.htmlFor='rates-key';
  const search=element('input');search.type='search';search.id='rates-key';search.autocomplete='off';
  search.setAttribute('aria-controls','rates-list');
  tools.append(label,search);section.append(tools);
  const note=element('p');note.className='rates-note';note.setAttribute('role','status');note.setAttribute('aria-live','polite');
  const list=element('div');list.className='rates-list';list.id='rates-list';section.append(note,list);
  const rows=[];
  const filter=element('div');filter.className='rates-choices';
  let mode='',offset=0;
  const opts=[];
  const short=x=>x.replace(/^대상외$/,'무료 대상 아님').replace(/^(\d+)분회차$/,'$1분 회차');
  for(const x of (exceptions.length&&exceptions.length<=4?['',...exceptions]:[])){
    const txt=x?short(x):'전체',b=element('button',txt);
    b.type='button';b.setAttribute('aria-pressed',String(!x));opts.push([b,x]);filter.append(b);
    b.onclick=()=>{mode=x;offset=0;show()};
  }
  if(opts.length)tools.append(filter);
  for(const ent of entries){
    const {i,ref,page,label:place,quote,row,boxes}=ent;
    const wrap=element('article');wrap.className='rate-place';
    const header=element('div');header.className='rate-location';
    const title=element('h4',place),actions=element('div'),sheet=element('aside');
    sheet.locator={passages,refs:[ref],units:[quote],directoryRow:i,label:place};
    const pdfLink=element('a',page+'쪽 원본 PDF 열기');
    pdfLink.target='_blank';pdfLink.href=originalUrl+'#page='+page;pdfLink.rel='noopener';
    const details=element('blockquote',columns.map((c,j)=>c+'   '+(row[j]||'(빈칸)')).join('\n'));
    details.className='quoted-evidence';sheet.append(pdfLink,details);
    const b=sourceControl(actions,'원문 '+page+'쪽 보기',sheet,'directory-row-'+rows.length);
    b.setAttribute('aria-label',place+' 원문 '+page+'쪽 보기');
    header.append(title,actions);wrap.append(header,element('p',ent.address));
    const dl=element('dl');wrap.append(dl);
    const other=[];
    let hasTiers=false;
    const seen=new Set(), grouped=new Map();
    for(const [j,rect]of boxes.entries()){
      const tag=JSON.stringify(rect);if(!grouped.has(tag))grouped.set(tag,[]);grouped.get(tag).push(j);
    }
    const passes=spec.prices.filter(j=>terms[j].includes('정기권'));
    const noPass=passes.length>1&&passes.every(j=>row[j].trim()==='');
    for(const [j,c]of row.entries()){
      if(noPass&&passes.includes(j)&&j!==passes[0])continue;
      if(j===0||j===spec.name||j===spec.address)continue;
      const tag=JSON.stringify(boxes[j]);if(seen.has(tag))continue;
      seen.add(tag);
      const members=grouped.get(tag);
      if(j!==start&&!spec.prices.includes(j)){other.push(clean(columns[j])+' '+(c?clean(c):'빈칸'));continue}
      const frag=element('div');let name=members.map(priceTag).join(' / ');
      let text=c?clean(c):'금액이 적혀 있지 않아요';
      if(j===start){
        if(flat(c)==='무료'||flat(c)==='대상외')name=name.replace(/\s*무료$/,'');
        else name=/^\d+분회차$/.test(flat(c))?'돌아 나갈 때':name;
        text=short(flat(c))||'빈칸';
      }else if(members.length>1||c.includes('\n')&&!isRate(c)){
        if(members.length>1 && /시간|분/.test(c))name='이용 시간에 따른 요금';
        text=c.split('\n').filter(q=>q.trim()).map(s=>isRate(s)?money(s):clean(s).replace(/(^|\s)(\d{1,3}(?:,\d{3})+)$/,'$1$2원')).join('\n');
        frag.className='rates-bands';
      }else if(isRate(c))text=money(c);
      if(c.includes('\n')&&members.length===1&&
         entries.some(e=>e.ref===ref&&e.i!==i&&e.boxes[j].join(',')===boxes[j].join(',')))hasTiers=true;
      if(noPass&&j===passes[0])name='정기권 요금';
      frag.append(element('dt',name),element('dd',text));dl.append(frag);
    }
    if(hasTiers)wrap.insertBefore(element('p','여러 곳이 함께 쓰는 요금 칸이에요. 금액이 여러 개이므로 원문에서 적용 기준도 확인하세요.'),dl);
    if(other.length){const detail=element('details');detail.append(element('summary','원문에 적힌 분류'),element('small',other.join('   /   ')));wrap.append(detail)}
    list.append(wrap);rows.push(wrap);
  }
  const nav=element('div');nav.className='rates-choices rate-nav';
  const prev=element('button','이전 목록'),next=element('button','다음 목록');
  prev.type=next.type='button';
  const reset=element('button','전체 다시 보기');reset.type='button';
  reset.onclick=()=>{search.value='';offset=0;mode='';show();search.focus()};
  section.append(reset,nav);nav.append(prev,next);
  const count=4;
  function show(scroll){
    const query=search.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
    const ids=entries.map((e,i)=>query.every(q=>e.key.includes(q))&&(!mode||flat(e.row[start])===mode)?i:-1).filter(i=>i>=0);
    if(offset>=ids.length)offset=0;
    const shown=ids.slice(offset,offset+count);
    rows.forEach((r,i)=>{r.hidden=!shown.includes(i)});
    opts.forEach(([b,x])=>b.setAttribute('aria-pressed',String(mode===x)));
    prev.disabled=offset===0;next.disabled=offset+count>=ids.length;nav.hidden=ids.length<=count;
    reset.hidden=!mode&&!query.length;
    note.textContent=ids.length?(ids.length>count?ids.length+'곳 중 '+(offset+1)+'번째부터 '+(offset+shown.length)+'번째까지':ids.length+'곳'):'일치하는 곳이 없어요. 이름의 일부만 입력해 보세요.';
    if(scroll){note.tabIndex=-1;note.focus({preventScroll:true});note.scrollIntoView({block:'start'})}
  }
  prev.onclick=()=>{offset=Math.max(0,offset-count);show(true)};
  next.onclick=()=>{offset+=count;show(true)};
  search.oninput=()=>{offset=0;show()};
  show();
  (mast.querySelector('.verified-brief:not(.situations)')||mast.querySelector('.notice-brief')||mast).append(section);
}
