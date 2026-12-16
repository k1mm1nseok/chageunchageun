// The server has already checked the field names and all values against a
// single physical row. Wording, amount and units are not generated here.
function showTableFields(row,clause){
  const item=clause.typed_fields;
  if(!item||!Array.isArray(item.fields)||clause.state!=='generated'||!clause.fact_ids?.length||
      !['calendar','directory','courses','paired','timetable','matrix','clock_grid','decision'].includes(item.kind)||clause.coverage_warning||
      clause.source_facts?.length||clause.confirmation||clause.details?.length||clause.meaning_uncertainty)return;
  if(!item.fields.every(pair=>Array.isArray(pair)&&pair.length===2&&pair.every(v=>typeof v==='string'&&v.trim())))return;
  const full=item.fields.map(([name,v])=>name+'  '+v).join('\n');
  if(matchKey(full)!==matchKey(clause.text))return;
  const dl=element('dl');dl.className='typed-set '+item.kind;
  for(const [name,v]of item.fields){
    const pair=element('div');
    if(v==='빈칸')pair.className='blank';
    pair.append(element('dt',name),element('dd',v));dl.append(pair);
  }
  const part=clause.fact_ids[0].match(/^(.*:t\d+)r\d+$/);
  if(!part&&item.kind!=='timetable')return;
  if(item.kind==='paired'){
    let last;
    for(const pair of dl.children){
      const title=pair.firstElementChild,fields=title.textContent.split(' / ');
      if(fields.length!==2){pair.classList.add('row-note');continue;}
      if(fields[0]!==last){
        pair.classList.add('first-of-pair');last=fields[0];
        const tag=element('b',fields[0]);tag.className='time-tag';
        title.replaceChildren(tag,document.createTextNode(' '+fields[1]));
      }else{
        const group=element('span',fields[0]+' ');group.className='visually-hidden-time';
        title.replaceChildren(group,document.createTextNode(fields[1]));
      }
    }
  }
  if(item.kind==='clock_grid'){
    let last='';
    for(const pair of Array.from(dl.children)){
      const title=pair.querySelector('dt'),parts=title.textContent.split(' / ');
      const side=parts.length>1?parts.slice(0,-1).join(' / '):'';
      if(side&&last!==side){
        pair.classList.add('first-clock');
        const heading=element('span',side+' ');heading.className='clock-band';
        title.replaceChildren(heading,document.createTextNode(parts.at(-1)));
      }else if(side){
        const hint=element('span',side+' ');hint.className='visually-hidden-time';
        title.replaceChildren(hint,document.createTextNode(parts.at(-1)));
      }
      if(title.textContent.includes('한 칸에 함께 적힌 내용')||pair.lastElementChild.textContent.length>16)pair.classList.add('clock-wide');
      last=side;
    }
  }
  if(item.kind==='decision'){
    const i=item.decision?.index,where=dl.children[i];
    if(!where||matchKey(where.querySelector('dt').textContent)!==matchKey(item.decision.header))return;
    where.classList.add('shown-as-printed');
    if(matchKey(where.querySelector('dd').textContent)===matchKey(item.decision.value))
      where.querySelector('dd').append(element('span',' (표 위와 다름)'));
    if(item.owner)row.dataset.printedSection=item.owner;
    for(let j=dl.children.length-1;j>0;j--){
      const p=dl.children[j],prev=dl.children[j-1];
      if(p.firstElementChild.textContent===prev.firstElementChild.textContent){
        prev.lastElementChild.append(document.createTextNode(' '+p.lastElementChild.textContent));
        p.remove();
      }
    }
  }
  if(item.kind==='matrix'){
    if(item.projection==='ordered_measures'&&Number.isInteger(item.key_columns)&&item.key_columns>0&&item.key_columns<dl.children.length){
      dl.classList.add('record-matrix');
      const keys=[];
      for(let i=0;i<item.key_columns;i++){
        dl.children[i].classList.add('record-key');
        keys.push(dl.children[i].lastElementChild.textContent.trim());
      }
      row.dataset.keyPath=keys.join(', ');
    }
    for(const pair of dl.children){
      const title=pair.firstElementChild,parts=title.textContent.split(' / ');
      if(parts.length===2&&parts[0]&&parts[1]){
        const parent=element('span',parts[0]+' ');parent.className='matrix-parent';
        title.replaceChildren(parent,document.createTextNode(parts[1]));
      }
    }
  }
  const lead=row.querySelector('.topic-lead');
  row.replaceChildren(...(lead?[lead]:[]),dl);
  row.dataset.fromGrid=part?part[1]:clause.fact_ids[0];
  if(clause.field_owner?.name)row.dataset.fieldOwner=clause.field_owner.name;
  row.dataset.tableKind=item.kind;
}

function prepareTableRows(paper){
  const groups=new Map();
  for(const c of paper.querySelectorAll('.document-clause[data-from-grid]')){
    const wrap=c.closest('.reading-row');
    if(!wrap||wrap.querySelectorAll('.document-clause').length!==1)continue;
    const kind=c.dataset.tableKind,group=(kind==='paired'||kind==='decision')?kind+'#'+c.dataset.fromGrid:kind,block=wrap.closest('.explanation-block');
    wrap.dataset.catalog=kind;
    if(!groups.has(block))groups.set(block,new Map());
    const map=groups.get(block);
    if(!map.has(group))map.set(group,[]);
    map.get(group).push(wrap);
    const name=c.querySelector('dd')?.textContent;
    const btn=wrap.querySelector('.row-source');
    if(btn&&name){
      const title=kind==='clock_grid'?[...c.querySelectorAll('.typed-set>div')].slice(0,2).map(x=>x.textContent).join(', '):name;
      btn.setAttribute('aria-label',title+' '+btn.textContent);
    }
  }
  for(const kinds of groups.values())for(const [group,entries] of kinds){
    const kind=group.split('#')[0];
    if(kind==='decision'){
      const first=entries[0].querySelector('[data-table-kind="decision"]');
      const subject=first?.dataset.printedSection;
      if(subject&&entries.every(e=>e.querySelector('[data-table-kind="decision"]')?.dataset.printedSection===subject)){
        const header=element('h4',subject);header.className='decision-subject';
        entries[0].before(header);
      }
      const conflict=element('p','표 위에 적힌 말과 칸에 적힌 말이 다른 곳이 있어요. 담당자에게 먼저 확인하세요.');
      conflict.className='catalog-caption';
      entries[0].before(conflict);
      for(const e of entries){
        const row=e.querySelector('[data-table-kind="decision"]');
        const dest=e.querySelector('.row-source');
        if(!dest)continue;
        const text=[...row.querySelectorAll('.typed-set dd')].slice(0,2).map(x=>x.textContent).join(' ');
        dest.setAttribute('aria-label',[subject,text,dest.textContent].filter(Boolean).join(' '));
      }
      continue;
    }
    if(kind==='matrix'){
      const tags=entries.map(e=>e.querySelector('.typed-set dd')?.textContent);
      const field=entries[0].querySelector('.typed-set dt').textContent;
      const same=entries.every(e=>e.querySelector('.typed-set dt').textContent===field);
      const values=[...new Set(tags)];
      const title=element('p','표의 빈칸은 원문에도 값이 적혀 있지 않은 곳이에요.');
      title.className='catalog-caption';
      if(entries.some(e=>e.querySelector('.typed-set .blank')))entries[0].before(title);
      if(entries.some(e=>Array.from(e.querySelectorAll('.typed-set dd')).some(el=>/^[-–—−―－]$/.test(el.textContent.trim())))){
        const mark=element('p','가로줄은 원래 표에 금액이나 수치 대신 적힌 표시예요.');
        mark.className='catalog-caption';entries[0].before(mark);
      }
      if(same&&values.every(x=>x&&x.length<=13)&&values.length>=2&&values.length<=16&&entries.length>=6){
        const rows=entries.map(e=>[...e.querySelectorAll('.typed-set>div')]);
        const second=rows.map(r=>r[1]?.querySelector('dt')?.textContent.trim()||'');
        const rates=second.map(v=>/^(.{1,30}?)\s+(\d{1,3}(?:\.\d{1,2})?%)$/.exec(v));
        const state=element('p');state.className='matrix-summary';state.setAttribute('role','status');
        const options=[];
        function choose(label,choices){
          const form=element('div');form.className='matrix-choose';form.setAttribute('role','group');
          form.append(element('p',label));form.setAttribute('aria-label',label);
          const column={label,choices,value:null,buttons:[]};
          for(const v of [null,...new Set(choices)]){
            const b=element('button',v||'전체');b.type='button';
            b.addEventListener('click',()=>{column.value=v;show()});form.append(b);column.buttons.push([v,b]);
          }
          options.push(column);entries[0].before(form);
        }
        choose(field,tags);
        if(rates.every(m=>m&&m[1]===rates[0][1])){
          const col=rates.map(m=>m[2]),n=new Set(col).size;
          const rest=rows.map(r=>JSON.stringify(r.slice(2).map(p=>p.querySelector('dt').textContent)));
          // Offer a second choice only for a complete one-to-one grid of the
          // same printed measure. A missing panel must not look like a zero.
          if(n>=2&&n<=16&&n*values.length===entries.length&&new Set(rest).size===1
              &&new Set(col.map((p,i)=>JSON.stringify([p,tags[i]]))).size===entries.length){
            choose(rates[0][1],col);
          }
        }
        const show=()=>{
          let count=0;
          entries.forEach((e,i)=>{e.hidden=options.some(c=>c.value!==null&&c.choices[i]!==c.value);if(!e.hidden)count++});
          options.forEach(c=>c.buttons.forEach(([v,b])=>b.setAttribute('aria-pressed',String(c.value===v))));
          const selected=options.filter(c=>c.value!==null).map(c=>c.label+' '+c.value).join(', ');
          state.textContent=selected?selected+'에 해당하는 '+count+'줄':'전체 '+count+'줄';
        };
        entries.forEach((e,i)=>{
          e.clearFilter=()=>{if(e.hidden){options.forEach(c=>{if(c.value!==null)c.value=c.choices[i]});show()}};
          const btn=e.querySelector('.row-source');
          if(btn)btn.setAttribute('aria-label',(e.dataset.keyPath||tags[i]+' '+second[i])+' '+btn.textContent);
          // One shared visual heading plus programmatic names on every value.
          const rest=rows[i].slice(2),parents=rest.map(el=>el.querySelector('.matrix-parent'));
          if(parents.length>=2&&parents.every(t=>t&&t.textContent===parents[0].textContent)){
            const heading=element('div');heading.className='shared-matrix-title';heading.setAttribute('aria-hidden','true');
            heading.append(element('dt',parents[0].textContent.trim()),element('dd',''));
            rest[0].before(heading);parents.forEach(t=>t.classList.add('visually-hidden-time'));
            rows[i][0].parentElement.classList.add('grouped-matrix');
          }
        });
        entries[0].before(state);show();
      }
      continue;
    }
    if(kind==='paired'){
      const notes=entries.map(e=>e.querySelector('.typed-set .row-note'));
      if(notes.length>2&&notes.every(t=>t?.classList.contains('blank')&&t.querySelector('dt').textContent===notes[0].querySelector('dt').textContent)){
        const caption=element('p',notes[0].querySelector('dt').textContent+' 칸은 모두 비어 있어요.');
        caption.className='catalog-caption';entries[0].before(caption);
        notes.forEach(note=>note.classList.add('noted-blank'));
      }
      const owner=entries[0].querySelector('[data-field-owner]')?.dataset.fieldOwner;
      if(owner){
        const name=element('h4',owner);name.className='paired-owner';entries[0].before(name);
      }
    }
    if(kind==='calendar'){
      const header=element('p','날짜 아래의 시간은 원문에 적힌 그대로예요. 빈칸은 시간이 적히지 않은 곳이에요.');
      header.className='catalog-caption';entries[0].before(header);
    }
    if(entries.length<8||!['courses','directory','clock_grid'].includes(kind))continue;
    const form=element('div');form.className='catalog-filter';
    const label=element('label',kind==='clock_grid'?'시간이나 표에 적힌 말로 찾기':kind==='courses'?'수업 이름이나 요일로 찾기':'지역이나 담당 부서로 찾기');
    const input=element('input');input.type='search';input.autocomplete='off';
    const clear=element('button','모두 보기');clear.type='button';clear.hidden=true;
    const status=element('span');status.setAttribute('role','status');
    const keys=entries.map(e=>{
      const fields=[...e.querySelectorAll('.typed-set>div')];
      const values=fields.map(d=>kind==='clock_grid'?d.textContent:d.querySelector('dd')?.textContent||'');
      const dow=values[fields.findIndex(d=>d.querySelector('dt')?.textContent==='요일')]||'';
      return {all:values.map(v=>matchKey(v).toLowerCase()).join(' '),dow};
    });
    const reset=()=>{input.value='';filter();input.focus()};
    const filter=()=>{
      const match=input.value.trim().toLowerCase().split(/\s+/).filter(Boolean).map(k=>matchKey(k)).filter(Boolean);
      let found=0;
      entries.forEach((e,i)=>{
        e.hidden=!match.every(k=>kind==='courses'&&/^[월화수목금토일]요일$/.test(k)?keys[i].dow.includes(k[0]):keys[i].all.includes(k));
        if(!e.hidden)found++;
      });
      clear.hidden=!match.length;
      status.textContent=!match.length?entries.length+'개':found?entries.length+'개 중 '+found+'개':'해당하는 항목이 없어요.';
    };
    input.addEventListener('input',filter);
    clear.addEventListener('click',reset);
    input.addEventListener('keydown',e=>{if(e.key==='Escape'&&input.value){e.preventDefault();e.stopPropagation();reset()}});
    label.append(input);form.append(label,status,clear);entries[0].before(form);filter();
    for(const row of entries)row.clearFilter=()=>{if(row.hidden){input.value='';filter()}};
  }
}

// Show the actual costs of a labelled list. Promote a lookup only if
// every heading, original row, field and statement still agrees at render.
function printedPriceTable(result){
  if(result.semantic_review?.method!=='physical_position_and_literal' || result.delivery?.status!=='generated')return;
  const catalog=Object.values(result.passages).find(z=>z.priced_index)?.priced_index;
  if(!catalog?.entries?.length || !catalog.headers?.[0]?.fields || !catalog.unit)return;
  const tags=catalog.headers[0].fields,money=catalog.columns.money,name=catalog.columns.name;
  const all=result.items.flatMap(o=>o.clauses);
  if(all.length!==catalog.entries.length||!all.every((c,i)=>{
    const p=c.typed_fields,s=catalog.entries[i],src=result.passages[s.ref];
    if(c.state!=='generated'||c.confirmation||c.coverage_warning||c.meaning_uncertainty||p?.kind!=='priced_list'||
       c.fact_ids.length!==1||p.position!==i||src?.page!==s.page||c.direct_sources?.length!==1||
       c.direct_sources[0]!==s.ref||!matchKey(src.text).includes(matchKey(s.quote))||
       s.fields.length!==tags.length || matchKey(s.fields.join(''))!==matchKey(s.quote))return false;
    return p.fields.length===tags.length&&p.fields.every(([k,v],j)=>k===tags[j] && v===s.fields[j])
      && matchKey(p.fields.map(q=>q.join(' ')).join(' '))===matchKey(c.text);
  }))return;
  return function render(paper,seen){
    const section=element('section');section.id='topic-0';
    section.className='document-section price-sheet';
    section.dataset.priority='primary';
    const heading=element('div');heading.className='document-section-heading';
    heading.append(element('h3','목록에서 찾기'));
    const body=element('div');body.className='document-section-body';
    section.append(heading,body);paper.append(section);
    const form=element('div');form.className='price-find';
    form.setAttribute('role','search');form.setAttribute('aria-label','목록에서 찾기');
    const label=element('label',(tags[name]==='제품명'?'제품 이름':tags[name])+' 또는 번호로 찾기');
    const query=element('input');query.type='search';query.maxLength=120;query.autocomplete='off';
    query.setAttribute('aria-controls','prices');
    const reset=element('button','전체 보기');reset.type='button';
    const line=element('div');line.className='price-search';label.append(query);line.append(label,reset);
    const status=element('p');status.className='price-status';status.setAttribute('role','status');
    status.setAttribute('aria-atomic','true');
    form.append(line);body.append(form);
    const categories=Object.keys(catalog.counts||{});
    const group=categories.length>1 && categories.length<=8?
      tags.findIndex((v,k)=>k!==0&&catalog.entries.every(s=>categories.includes(matchKey(s.fields[k])))):-1;
    let choice='';const buttons=[];
    if(group>0){
      const filters=element('div');filters.className='price-choices';
      filters.setAttribute('role','group');filters.setAttribute('aria-label',tags[group]+' 선택');
      if(categories.length===3)filters.classList.add('two-across');
      for(const cat of ['',...categories]){
        const b=element('button',cat?catalog.entries.find(v=>matchKey(v.fields[group])===cat).fields[group]:'모두');
        b.type='button';b.dataset.group=cat;b.setAttribute('aria-pressed',String(cat===''));
        b.onclick=()=>{choice=cat;apply()};buttons.push(b);filters.append(b);
      }
      form.append(filters);
    }
    form.append(status);
    const wrapper=element('div');wrapper.className='explanation-block price-list';wrapper.id='prices';
    body.append(wrapper);
    const normalize=s=>matchKey(s).toLowerCase().replace(/[()_·/,\-.]/gu,'');
    const searches=[];const elements=[];
    const asLabel=t=>{
      const compact=matchKey(t);
      const m=compact.match(/^(?:개인|본인)부담금[(（]([^）)]+)[)）]?$/u);
      const alt={'개인부담금':'내가 낼 돈','본인부담금':'내가 낼 돈','제품가격':'제품 가격','납품업체':'공급하는 회사','내구연한':'내구연한'};
      if(!m)return alt[compact]||t;
      const role={'기초수급차상위':'기초수급자 또는 차상위계층','일반':'일반'}[m[1]]||m[1];
      return role+' 부담금';
    };
    catalog.entries.forEach((s,i)=>{
      const clause=all[i],record=element('div');record.className='reading-row price-record';
      const parent=element('div');parent.className='price-columns';
      const content=element('div');content.className='explanation-text';
      const row=element('div');row.className='document-clause price-line';
      row.dataset.facts=JSON.stringify(clause.fact_ids);seen.set(row,[clause]);
      const title=element('h4');
      title.append(element('span',s.fields[0]+'번 '),document.createTextNode(s.fields[name]));
      row.append(title);
      const details=element('dl');details.className='price-spec';
      const charges=element('dl');charges.className='price-amounts';
      tags.forEach((label,j)=>{
        if(j===0 || j===name)return;
        const val=s.fields[j],pair=element('div'),amount=money.includes(j);
        const term=element('dt',asLabel(label));
        const value=element('dd',amount && !val.endsWith('원')?val+catalog.unit:val);
        if(!amount&&matchKey(label)==='내구연한'&&/^[1-9]\d?$/u.test(val))value.append('년');
        pair.append(term,value);(amount?charges:details).append(pair);
      });
      row.append(charges,details);
      content.append(row);
      const note=element('div');note.className='annotation';
      const evidence=element('aside');
      const link=element('a',s.page+'쪽 원본 PDF 열기');
      link.target='_blank';link.rel='noopener';link.href=originalUrl+'#page='+s.page;
      evidence.append(link,element('blockquote',s.quote));
      const context=element('details');context.className='source-context';
      context.append(element('summary','앞뒤 내용 함께 읽기'));appendOriginal(context,result.passages[s.ref]);evidence.append(context);
      evidence.locator={passages:result.passages,refs:[s.ref],units:[s.quote],priceIndex:i,label:s.fields[name]};
      const b=sourceControl(note,'원문 '+s.page+'쪽 보기',evidence,'price-source-'+i);
      b.classList.add('row-source');b.setAttribute('aria-label',s.fields[0]+'번 '+s.fields[name]+' '+b.textContent);
      parent.append(content,note);record.append(parent);wrapper.append(record);
      elements.push(record);
      searches.push(s.fields.map(normalize));
    });
    function apply(){
      const keywords=query.value.trim().split(/\s+/u).map(normalize).filter(Boolean);
      let count=0;
      buttons.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.group===choice)));
      elements.forEach((node,i)=>{
        const cells=searches[i];
        const hit=(!choice || matchKey(catalog.entries[i].fields[group])===choice) && keywords.every(w=>
          /^\d+번$/u.test(w)?cells[0]===w.slice(0,-1):cells.some((v,j)=>v.includes(w)&&(!/^\d+$/u.test(w)||j===name||j===0)));
        if(!hit && node.querySelector('[aria-expanded="true"]'))node.querySelector('[aria-expanded="true"]').click();
        node.hidden=!hit;if(hit)count++;
      });
      status.textContent=count===all.length?'전체 '+count+'개':count?all.length+'개 중 '+count+'개':'맞는 항목이 없어요. 이름의 일부만 입력해 보세요.';
      reset.disabled=!query.value&&!choice;
      if(typeof stopSpeech==='function')stopSpeech();
    }
    reset.addEventListener('click',()=>{choice='';query.value='';apply();query.focus()});
    query.addEventListener('input',apply);
    apply();
  };
}

// Reading a table is a lookup task. Keep unlike times, variants, and
// units separate even if the names happen to match.
function printedCharges(result){
  if(result.semantic_review?.method!=='printed_fee_cells'||result.delivery?.status!=='generated')return;
  const pages=Object.entries(result.passages);
  const all=result.items.flatMap(v=>v.clauses),blocks=[];
  const norm=t=>matchKey(t).replace(/[\s·,.\-()※~∼/]/gu,'').toLowerCase();
  let cursor=0;
  for(const [ref,p]of pages){
    const t=p.table_context?.[0],spec=t?.spec;
    if(!p.verified_tariff||!spec||!Array.isArray(t.rows)||!Array.isArray(t.cell_boxes))return;
    const list=[];
    const offset=spec.kind==='bands'?spec.start:0;
    if(offset!==0&&(offset!==1||t.rows[0][0].trim()!==String(t.rows.length-1)||t.rows[0].slice(1).some(x=>x.trim())))return;
    for(let i=offset;i<t.rows.length;i++){
      const clause=all[cursor++],b=clause?.typed_fields,f=b?.fields,v=t.rows[i],boxes=t.cell_boxes[i];
      if(!clause||clause.state!=='generated'||clause.confirmation||clause.coverage_warning||clause.meaning_uncertainty||
          b?.kind!=='fee_schedule'||b.position!==i||b.ref!==ref||b.sheet!==p.page||b.statement!==clause.text||
          clause.fact_ids?.length!==1||clause.fact_ids[0]!==ref+':t0r'+i||clause.direct_sources?.[0]!==ref||
          !f||f.kind!==spec.kind||f.fees.length!==spec.charge.length||!boxes||boxes.length!==v.length||
          matchKey(clause.unit_evidence)!==matchKey(b.quote))return;
      const originals=new Set(),shown=[];
      v.forEach((value,j)=>{
        const a=JSON.stringify(boxes[j]);if(!originals.has(a)&&value.trim())shown.push(t.columns[j],value);
        originals.add(a);
      });
      if(matchKey(shown.join(''))!==matchKey(b.quote))return;
      const expected=(indexes)=>{
        const unique=new Map();indexes.forEach(j=>unique.set(JSON.stringify(boxes[j]),matchKey(v[j])));
        return [...unique.values()];
      };
      const want=expected(spec.identity);
      if(spec.variants?.includes(i))want.push(matchKey(v[spec.note]));
      const eq=(a,b)=>a.length===b.length&&a.every((val,q)=>matchKey(val)===matchKey(b[q]));
      if(!eq(want,f.who)||!eq(expected(spec.when),f.when)||!f.fees.every(([name,val],q)=>{
        const a=spec.charge[q];return matchKey(t.columns[a])===matchKey(name)&&matchKey(v[a])===matchKey(val);
      }))return;
      if(f.kind==='marked'){
        const flags=spec.columns.filter(j=>matchKey(v[j])===spec.mark);
        if(spec.mark!==f.mark||!eq(flags.map(j=>t.columns[j].replaceAll(' / ',' ')),f.locations)||
            (f.note && matchKey(f.note)!==matchKey(v[spec.note]))||
            (f.condition && matchKey(f.condition)!==matchKey(v[spec.columns[0]])))return;
      }
      list.push({clause,b,f,ref,p,t,i});
    }
    blocks.push({title:t.title,spec,list});
  }
  if(!all.length||cursor!==all.length)return;
  return function render(paper,seen){
    const main=element('section');main.className='document-section price-sheet tariff-page';main.id='topic-0';main.dataset.priority='primary';
    const header=element('div');header.className='document-section-heading';header.append(element('h3','요금 찾기'));
    const body=element('div');body.className='document-section-body';
    main.append(header,body);paper.append(main);
    const choices=element('div');choices.className='price-find';choices.setAttribute('role','search');
    const anyRates=blocks.some(t=>t.spec.kind==='rates'),anyExtra=blocks.some(t=>t.spec.kind==='marked');
    const line=element('div');line.className='price-search';
    const text=blocks.every(b=>b.spec.kind==='bands')?'이름이나 인원으로 찾기':anyRates&&anyExtra?'장소나 물품 이름으로 찾기':anyRates?'장소 이름으로 찾기':'물품이나 시설 이름으로 찾기';
    const label=element('label',text),query=element('input');
    query.type='search';query.autocomplete='off';query.maxLength=120;
    query.placeholder=blocks[0].list[0].f.who.slice(-1)[0].split(/[※\n(]/u)[0].trim().slice(0,25);
    if(query.placeholder)query.placeholder='예를 들어 '+query.placeholder;
    const reset=element('button','지우기');reset.type='button';reset.disabled=true;label.append(query);line.append(label,reset);choices.append(line);
    const status=element('p');status.className='price-status';status.setAttribute('role','status');
    const byKind=element('div');byKind.className='price-choices';byKind.setAttribute('role','group');byKind.setAttribute('aria-label','표 고르기');
    const titles=[...new Set(blocks.map(z=>z.title))],controls=[];
    let choice='';
    if(titles.length>1&&titles.length<=6){
      for(const name of ['',...titles]){
        const b=element('button',name||'모두');b.type='button';b.dataset.name=name;
        b.onclick=()=>{choice=name;apply()};controls.push(b);byKind.append(b);
      }
      choices.append(byKind);
    }
    choices.append(status);body.append(choices);
    const list=element('div');list.id='tariffs';list.className='explanation-block price-list';body.append(list);query.setAttribute('aria-controls',list.id);
    const rows=[],sets=[],topics=[];
    function clock(text){
      return text.replace(/\b(\d{1,2}):([0-5]\d)\b/gu,(_,h,m)=>{
        const n=Number(h);if(n===24||n===0)return _;
        if(n===12&&m==='00')return '낮 12시';
        return (n<12?'오전 ':'오후 ')+(n>12?n-12:n)+'시'+(m==='00'?'':' '+Number(m)+'분');
      });
    }
    function timeOfDay(f){
      const range=f.when.find(x=>x.includes(':'));if(!range)return f.when.join(' ');
      const s=clock(range).replace(/[∼～]/gu,'~');
      const span=f.when.filter(x=>x!==range).join(' ');
      if(!span||s.startsWith(span+' '))return s;
      return s+' ('+span+')';
    }
    let id=0;
    const day=v=>({'토·공휴일':'토요일과 공휴일','토ㆍ공휴일':'토요일과 공휴일','토/공휴일':'토요일과 공휴일'}[v]||v);
    const duration=v=>v.replace(/^1회\s*\/\s*(\d+)(대|개|벌|세트)$/u,'한 번에 $1$2 기준').replace(/^1회$/u,'한 번 이용').replace(/^1시간$/u,'한 시간 이용');
    for(const block of blocks){
      const top=element('section');top.className='tariff-topic';
      const title=element('h3',block.title);top.append(title);
      const description=block.spec.kind==='bands'?'':block.spec.kind==='rates'?'장소별로 이용할 시간과 요일을 함께 보세요.':
        '원문에 '+block.spec.mark+' 표시가 있는 장소를 적었어요. 빈칸은 이용할 수 있는지 알 수 없어요.';
      if(description)top.append(element('p',description));
      list.append(top);let prev='',group;
      const members=[];topics.push({top,members});
      for(const {p,ref,b,f,clause,t,i} of block.list){
        const rates=f.kind==='rates',bands=f.kind==='bands';
        const name=(rates?f.who:bands?f.who.slice(0,Math.max(1,f.who.length-1)):f.who.slice(0,1)).join('   /   ');
        const k=String(name);
        if(!group||k!==prev||(!rates&&f.who.length<2)){
          prev=k;const node=element('section');node.className='tariff-set';
          const h=element('h4',b.group_note?name.split(/[*※]/u)[0].trim():name);node.append(h);
          if(rates&&/※\s*냉[·ㆍ]?난방\s*포함$/u.test(name)){
            h.textContent=name.replace(/\s*※\s*냉[·ㆍ]?난방\s*포함$/u,'');
            const explain=element('p','이 금액에 냉방과 난방 비용도 들어 있어요.');explain.className='tariff-note';node.append(explain);
          }
          if(b.group_note){
            const context=element('p',b.group_note);context.className='tariff-note';node.append(context);
          }
          if(rates){
            const marks=element('div');marks.className='tariff-columns tariff-days';marks.setAttribute('aria-hidden','true');
            marks.append(element('span','이용 시간'),...f.fees.map(([tag])=>element('span',day(tag))));
            marks.style.setProperty('--days',String(f.fees.length));node.append(marks);
          }
          top.append(node);group={node,items:[]};sets.push(group);
        }
        const outer=element('div');outer.className='reading-row tariff-row '+(rates?'tariff-timed':'tariff-extra');
        const parent=element('div');parent.className='tariff-grid';
        const content=element('div');content.className='explanation-text';
        const row=element('div');row.className='document-clause tariff-line';row.dataset.facts=JSON.stringify(clause.fact_ids);seen.set(row,[clause]);
        const time=rates?timeOfDay(f):f.when.map(duration).join(' ');
        if(bands){
          const cap=element('div');cap.className='band-name';
          if(f.who.length>1)cap.append(element('strong',f.who.at(-1)));
          f.when.forEach((v,j)=>{
            const label=t.columns[block.spec.when[j]].replace(/\s/g,'');
            cap.append(element('span',(/^최대(?:수용)?인원/.test(label)?'최대':label)+' '+v));
          });
          row.append(cap);
          const prices=element('dl');prices.className='band-fees';
          for(const [tag,val] of f.fees){
            const pair=element('div');
            pair.append(element('dt',day(tag)),element('dd',val));
            prices.append(pair);
          }
          row.append(prices);
        }else if(rates){
          const columns=element('div');columns.className='tariff-columns';columns.style.setProperty('--days',String(f.fees.length));
          const clock=element('span',time);clock.className='tariff-clock';columns.append(clock);
          for(const [tag,val]of f.fees){
            const value=element('span');value.className='tariff-value';
            value.append(element('span',day(tag)+' '),element('b',val));columns.append(value);
          }
          row.append(columns);
        }else{
          const name=f.who.slice(1).join('   /   '),first=element('div');first.className='tariff-quote';
          if(name)first.append(element('strong',name));
          first.append(element('span',time),element('b',f.fees[0][1]));row.append(first);
          if(b.note_text)row.append(element('p',b.note_text));
          if(f.condition)row.append(element('p',f.condition));
          if(f.locations.length){
            const places=element('p',f.mark+' '+f.locations.join(', '));places.className='tariff-places';row.append(places);
          }
        }
        content.append(row);
        const note=element('div');note.className='annotation';
        const evidence=element('aside'),link=element('a',p.page+'쪽 원본 PDF 열기');
        link.target='_blank';link.rel='noopener';link.href=originalUrl+'#page='+p.page;
        evidence.append(link,element('blockquote',b.quote));
        evidence.locator={passages:result.passages,refs:[ref],units:[b.quote],tariffIndex:i,label:f.who.join(' ')};
        const button=sourceControl(note,'원문 '+p.page+'쪽',evidence,'tariff-source-'+(++id));
        button.classList.add('row-source');button.setAttribute('aria-label',f.who.join(' ')+' '+time+' 원문 '+p.page+'쪽 보기');
        parent.append(content,note);outer.append(parent);group.node.append(outer);
        rows.push({outer,name:block.title,line:norm([block.title,f.who.join(' '),clause.text,time,b.note_text].join(' '))});
        members.push(outer);group.items.push(outer);
      }
    }
    function apply(){
      const needles=query.value.trim().split(/\s+/u).map(norm).filter(Boolean);
      controls.forEach(a=>a.setAttribute('aria-pressed',String(a.dataset.name===choice)));
      let count=0;
      for(const r of rows){
        const hit=(!choice||choice===r.name)&&needles.every(q=>r.line.includes(q));
        if(!hit)r.outer.querySelector('.source-button[aria-expanded=true]')?.click();
        r.outer.hidden=!hit;if(hit)count++;
      }
      for(const group of sets)group.node.hidden=group.items.every(n=>n.hidden);
      for(const topic of topics)topic.top.hidden=topic.members.every(n=>n.hidden);
      status.textContent=count===rows.length?'전체 '+count+'개':count?count+'개를 찾았어요.':'맞는 항목이 없어요. 이름의 일부만 입력해 보세요.';
      reset.disabled=!choice&&!query.value;
      if(typeof stopSpeech==='function')stopSpeech();
    }
    reset.onclick=()=>{choice='';query.value='';apply();query.focus()};query.oninput=apply;apply();
  };
}
