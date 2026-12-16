// Resolve the reader's task before choosing dates, addresses or qualifications.
// Source IDs survive topic regrouping. Never reuse one program's fields in another.
const actionBrief=(()=>{
 const flat=s=>String(s||'').replace(/\s+/g,'');
 const late=new Set(['appeal','post','assessment','response']);
 const excluded=/이의신청|이의제기|회신할|회신기한|반환청구|결과발표|처리기간|열람기간|제출서류반환|서식.{0,10}적용|합격자.{0,12}제출|면접일정|평가위원|최고점|최저점/;
 const placeholder=/아래요건을모두|다음과같|여러가지혜택|에관한내용이에요|별지제?\d+호|[을를]적는칸이에요|내용이일부변경될수/;
 const date=/\d+월|\d+:\d\d|\d+[.]\d+[.]|[월화수목금토일]요일|상시|연중|매주/;
 const windowRe=/(신청|접수|공모|모집|지원서|원서|제출).{0,8}(기한|기간|기간과방법|일시|일정|마감)|마감(일|시간|시각)|접수해야|도착해야/;
 function prepare(result){
   const plan=result.action_plan||{records:{},quotes:[]};
   const intro=flat(result.title+Object.values(result.passages||{}).slice(0,16).map(p=>p.text).join('')).slice(0,900);
   let mode=plan.mode||'';
   if(/채용공고|채용모집|공개채용|채용직종|직원채용|신규채용/.test(intro))mode='hire';
   else if(/안전수칙|스미싱|행동요령|예방수칙|국민행동/.test(intro))mode='safety';
   else if(/경진대회|접수방법|응모자격|참가자격|신청자격|참여자모집|입주자모집|신청기간|공모전|모집계획|모집공고|접수기간|공모사업|입주예술가모집/.test(intro))mode='application';
   else if(/교통통제|이용중단|운행중단|임시폐쇄|통행제한|통행금지|통제구간|이용변경/.test(intro))mode='access';
   else if(/전시기간|전시개요|전시장소|특별전.{0,32}(개최|관람|폐막)|관람기회|행사기간|행사일시/.test(intro))mode='event';
   else if(/강의계획서|수업계획서/.test(intro))mode='course';
   else if(/별지.{0,12}서식|작성용서식/.test(intro))mode='form';
   const ctx={mode,groups:new Map()};
   if(result.blankForm)ctx.mode='form';
   for(const x of Object.values(plan.records))if(x.block)ctx.groups.set(x.block,x.label);
   for(const i of result.items)for(const c of i.clauses){
     const ids=c.fact_ids||[],parts=ids.map(id=>plan.records[id]).filter(Boolean);
     const blocks=new Set(parts.map(p=>p.block));
     c.action={ctx,block:blocks.size===1?parts[0].block:'',mixed:blocks.size>1,
        stages:new Set(parts.map(p=>p.stage)),heading:i.heading,scope:i.scope};
   }
   // If one list of choices continues in the next source, never present
   // the first fragment as the exclusive set. Do not infer an exhaustive list.
   const facts=result.items.flatMap(i=>i.clauses).filter(c=>isPlainClause(c)&&!c.action.mixed&&!c.exception_context);
   const pos=Object.keys(result.passages);
   for(const c of facts){
     const match=c.text.match(/((?:신청|공모|지원|참가|응모) 분야)는 ([^.!?]{2,115}) 중에서 선택할 수 있어요\./);
     if(!match||!match[2].includes(',')||/한정|하나만|택일|제외/.test(c.text))continue;
     const near=facts.find(b=>b!==c&&c.action.block===b.action.block&&b.text.includes(match[1]+'에는 ')&&
        /포함돼요/.test(b.text)&&pos.indexOf(b.sources[0])===pos.indexOf(c.sources[0])+1&&
        result.passages[b.sources[0]]?.page===result.passages[c.sources[0]]?.page);
     if(!near||c.reading_structure?.lead&&c.reading_structure.lead!==c.text)continue;
     c.text=c.text.replace(match[0],match[1]+'에 '+match[2]+' 등이 있어요.');
     if(c.reading_structure)c.reading_structure.lead=c.text;
     c.action.continues=true;near.action.continuation=true;
   }
   const seen=new Set(),items=[];
   for(const q of plan.quotes){
     if(!result.passages[q.ref]||seen.has(q.role+q.ref+flat(q.text||'')))continue;
     seen.add(q.role+q.ref+flat(q.text||''));
     const text=q.text||q.cells.map(r=>r.join(' ')).join('\n');
     items.push({group:'direct-evidence',heading:q.label,clauses:[{state:'source_only',kind:'원문',
       text,sources:[q.ref],unit_evidence:q.role==='verify'?result.passages[q.ref].text:text,rawAction:q,
       action:{ctx,block:plan.records[q.id]?.block||'',stages:new Set(),heading:q.label}}]});
   }
   if(items.length)return {...result,items:[...items,...result.items],sections:[
     {id:'direct-evidence',title:'원문에서 확인할 내용'},...result.sections]};
   return result;
 }
 function displayLiteral(q){
   const lines=q.text.split('\n');
   if(q.role==='apply'&&lines.length===3&&/^\s*[~∼～]/.test(lines[2]))
     return [lines[0]+' '+lines[2],lines[1]].join('\n');
   return q.text;
 }
 function renderSource(row,q){
   if(q.role==='verify'){row.append(element('p',q.text));return}
   if(q.role!=='grid'){
     const box=element('div',displayLiteral(q));box.className='action-quote';row.append(box);
   }else{
     const wrap=element('div');wrap.className='action-grid';wrap.tabIndex=0;
     wrap.setAttribute('role','region');wrap.setAttribute('aria-label',q.label+' 원문 표');
     const table=element('table'),head=table.createTHead().insertRow(),body=table.createTBody();
     for(const name of q.columns){const th=element('th',name);th.scope='col';head.append(th)}
     for(const cells of q.cells){
       const tr=body.insertRow();
       cells.forEach((x,i)=>{const cell=element(i?'td':'th',x);if(!i)cell.scope='row';tr.append(cell)});
     }
     wrap.append(table);row.append(wrap);
   }
   row.append(element('small','쉬운 설명으로 확인하지 못해 원문 표기를 그대로 보여 드려요.'));
 }
 function select(rows,initial){
   const ctx=rows.find(r=>r.action)?.action.ctx;
   if(!ctx)return initial;
   const {mode,groups}=ctx;
   const lookup=new Map(rows.map(r=>[r.row,r]));
   const question=/[?？]$/;
   const info=r=>flat([r.action?.heading,r.heading,r.clause.text].filter(Boolean).join(' '));
   const head=r=>flat(r.action?.heading+' '+r.heading);
   const safe=rows.filter(r=>r.action&&!r.action.mixed&&!r.action.scope&&
      (isPlainClause(r.clause)||(r.clause.table_rows?.length===1&&isPlainClause({...r.clause,table_rows:[]})))&&!r.clause.exception_context&&!r.clause.contextScope&&
      !question.test(r.clause.text)&&r.clause.text.length<=290&&!placeholder.test(flat(r.clause.text))&&
      r.row.closest('.reading-row')?.querySelector('.row-source'));
   const entry=(r,role,label,text=r.clause.text)=>({row:r.row,role,label,text,
       refs:r.clause.direct_sources?.length?r.clause.direct_sources:r.clause.sources,units:[r.clause.unit_evidence||r.clause.text]});
   const out=[];
   function push(e){
     if(!e||!e.text?.trim()||out.some(a=>a.row===e.row&&a.role===e.role||flat(a.text)===flat(e.text)))return;
     out.push(e);
   }
   function pick(role,label,predicate,list=safe){
     const r=list.find(x=>!out.some(o=>o.row===x.row)&&predicate(head(x),flat(x.clause.text),x));
     if(r){
       const sentences=r.clause.text.split(/(?<=요[.!?])\s+/);
       let text=r.clause.text;
       if(/서식 용도/.test(label)&&sentences.length>1&&/조|법/.test(sentences[1]))text=sentences[0];
       if(/대상과 모집 일정/.test(label)&&sentences.length>1)
         text=sentences.filter(t=>/선착순|모집|진행해요|대상|참여할 수/.test(t)).join(' ')||text;
       push(entry(r,role,label||r.heading,text));
     }
   }
   const literal=rows.filter(r=>r.clause.rawAction);
   const grid=literal.find(r=>r.clause.rawAction.role==='grid');
   if(grid){
     const q=grid.clause.rawAction;
     push(entry(grid,'what',q.label+' (원문)',q.cells.map(c=>c.join('　')).join('\n')));
     if(q.cells.length>=3&&!groups.size)return out;
   }
   if(groups.size>1){
     // One self-contained line per program, with its actual title. No global
     // slots: a missing date must not be filled from a neighbouring program.
     for(const [key,name] of groups){
       const members=safe.filter(r=>r.action.block===key && !excluded.test(info(r)) &&
         !/전화번호|공고번호|담당자|위치도|소요예산|수상실적/.test(head(r)));
       const rank=r=>{
         const h=head(r),t=flat(r.clause.text);
         if(/별도신청없이|따로신청하지|다시신청|별도로신청/.test(t))return 10;
         if(mode==='course'&&/대상/.test(t)&&date.test(t))return 9;
         if(/신청|접수/.test(h)&&date.test(t))return 9;
         if(/기간|일시|일정|운영시간|강의개요/.test(h)&&date.test(t))return 8;
         if(/신청|연장|면제/.test(h)&&/신청|연장|면제/.test(t))return 7;
         if(/대상|자격|내용|방법/.test(h)&&/대상|자격|해요|있어요/.test(t))return 6;
         return 0;
       };
       const r=members.filter(rank).sort((a,b)=>rank(b)-rank(a))[0];
       if(r){
         let text=r.clause.text;
         if(mode==='course')text=text.split(/(?<=요[.!?])\s+/).filter(t=>!/^(강의명은|수업명은)/.test(t)).join(' ')||text;
         push(entry(r,'what',name,text));
       }else if(mode==='course'){
         const title=members.find(r=>flat(r.clause.text)===flat(name));
         if(title)push(entry(title,'what',name,'대상과 시간은 이 강좌의 원문에서 확인해 주세요.'));
       }
       const pending=literal.find(a=>a.action.block===key&&a.clause.rawAction.role==='verify');
       if(pending)push(entry(pending,'caution',name+' 신청 확인'));
     }
     return out;
   }
   const isLate=r=>[...r.action.stages].some(s=>late.has(s))||excluded.test(info(r));
   const recruiting=['application','hire'].includes(mode)||['application','recruitment'].includes(rows[0]?.purpose);
   const viable=safe.filter(r=>!isLate(r));
   const refs=literal.filter(r=>['apply','capacity'].includes(r.clause.rawAction.role));
   const periods=refs.filter(r=>r.clause.rawAction.role==='apply'&&date.test(flat(r.clause.text)));
   for(const r of refs){
     const q=r.clause.rawAction;
     const url=q.text.match(/https?:\/\/[^)\s]+/)?.[0];
     if(q.role==='apply'&&(mode==='form'||excluded.test(flat(q.text))||
          (!periods.includes(r)&&url&&periods.some(p=>p.clause.text.includes(url)))))continue;
     push(entry(r,q.role==='apply'?'when':'who',q.label+' (원문)'));
   }
   if(mode==='event'||mode==='access'){
     const event=mode==='event';
     if(!event){
       pick('when','통제 시간',(h,t)=>/일시|통제시간/.test(h)&&/\d+:\d+/.test(t)&&/통제|집회|교통/.test(h+t));
       pick('place','통제 구간과 방법',(h,t)=>/통제구간/.test(h)&&/차로|구간|통제해요/.test(t));
       if(out.some(e=>e.label==='통제 구간과 방법'))return out;
     }
     pick('when',event?'관람 기간':'이용 제한 시간',(h,t)=>
       (event?/전시기간|행사기간|관람기간|개최기간|행사일시|폐막/.test(h)||/전시.{0,26}(끝나요|막을내려요|열려요)/.test(t)
             :/폐쇄|통제|일시|제한시간|운행중단/.test(h+t)&&!/안내$/.test(t))&&date.test(t)&&!/배포|보도시점|지난해/.test(h+t));
     pick('place',event?'장소':'이용 대상과 범위',(h,t)=>event?/전시장소|전시장$|행사장소|전시실위치|관람장소/.test(h):/구간|노선|레인|도로|대여소|폐쇄/.test(h+t)&&/부터|까지|전용|총\d+개|변경후/.test(t));
     pick('caution',event?'쉬는 날과 예약':'이용할 때',(h,t)=>event?/휴관|예약없이|관람료|무료관람/.test(t):/차로|복귀|우회|레인만/.test(t));
     if(out.length||ctx.blank)return out;
   }
   if(mode==='safety'||rows[0]?.purpose==='warning'){
     pick('caution','주의할 행동',(_,t)=>/누르지|클릭하지|하지마세요|피하세요|대피하세요/.test(t));
     pick('contact','도움을 받을 곳',(_,t)=>/\d{3,}/.test(t)&&/신고|상담|콜센터|국번없이|긴급전화/.test(t)&&!/과장|담당자|보도|사무관/.test(t));
     if(out.length)return out;
   }
   function tidy(e){
     const r=lookup.get(e.row),t=flat(e.text);
     if(!r||r.action?.mixed||placeholder.test(t)||/수상자에게만.{0,8}해당|별도의평가나의견/.test(t))return;
     if(ctx.mode==='form'&&(/서식.{0,25}적용|서식번호|시행규칙|별지/.test(t)||e.role==='when'&&/적용|처리기간/.test(t)))return;
     if(recruiting){
       if(isLate(r)||/제3자제공|고득점|평가위원|멘토링은|점수들의평균/.test(t))return;
       if(['when','window','how','place'].includes(e.role)&&/합격|선발후|운영팀|결과|방문일|입사일|입주일|입주기간|등록금|납부기간/.test(info(r)))return;
       if(periods.length&&(['when','window'].includes(e.role)||['how','place'].includes(e.role)&&periods.some(p=>/https?:|@|방\s*법|온라인|방문/.test(p.clause.text))))return;
       if(/신청기간|접수기간|신청기한/.test(flat(e.label))&&!windowRe.test(info(r))&&!/신청은|신청을|접수는|접수를|모집해요/.test(t))return;
       if(mode==='hire'&&/대상|자격|조건/.test(e.label)&&/급|직종|직무|경력/.test(t))e={...e,label:'직무별 자격 예시'};
     }
     if(/(?:진행하는|운영하는)프로그램이에요[.]?$/.test(t)&&out.length)return;
     const sentences=e.text.split(/(?<=요[.!?])\s+|\n+/);
     if(r.action.continues&&/중에서 선택할 수 있어요/.test(e.text))e={...e,text:r.clause.text};
     if(/책임은지원자|본인에게있어요/.test(t)&&sentences.length>1)
       e={...e,text:sentences.filter(x=>!/책임은지원자|본인에게있어요/.test(flat(x))).join('\n')};
     const lines=e.text.split('\n').filter((s,i,a)=>!a.slice(0,i).some(prev=>flat(prev)===flat(s)||
       flat(prev).replace(/대상에서|대상으로/g,'')===flat(s).replace(/대상에서|대상으로/g,'')));
     let text=lines.join('\n').trim();
     const route=sentences.filter(x=>/신청하려면|온라인으로접수|제출해야/.test(flat(x))&&/https?:|QR|누리집|온라인|이메일/.test(x));
     if(route.length===1&&/지원과신청방법|혜택과신청방법/.test(flat(e.label))&&!/다만|제외|조건|해당자/.test(t)){
       text=route[0];e={...e,label:'신청 방법'};
     }
     if(flat(text).startsWith(flat(e.label))&&text.trimStart().startsWith(e.label+' '))text=text.trimStart().slice(e.label.length+1);
     if(/신청기간|모집기간|접수기간/.test(flat(e.label))&&viable.includes(r)&&r.clause.text.length<160&&
         /\d+:\d+|\d+시/.test(r.clause.text)&&!/\d+:\d+|\d+시/.test(text)&&flat(r.clause.text).includes(flat(text)))
       text=r.clause.text;
     return {...e,text};
   }
   const kept=initial.map(tidy).filter(Boolean);
   if(!kept.length&&!out.length&&ctx.mode!=='form')pick('what','서식 용도',(_,t)=>/^이서식은/.test(t));
   if(kept.length<=2&&kept.some(e=>/오는\d+일/.test(flat(e.text))))
     pick('who','대상과 모집 일정',(_,t)=>/선착순/.test(t)&&/\d+월/.test(t));
   if(ctx.mode==='form'){
     pick('what','서식 용도',(_,t)=>/^이서식은/.test(t));
     pick('how','작성할 때',(_,t)=>/작성하지않|작성하지마|작성할필요|보호자.{0,20}동의/.test(t));
   }
   if(recruiting){
     const deadline=viable.filter(r=>windowRe.test(info(r))&&date.test(flat(r.clause.text))&&
       /\d{1,2}:\d\d|\d+시|상시(모집|접수)/.test(flat(r.clause.text))&&!/운영시간|문의시간|발표|변경신청|공연기간/.test(info(r)));
     const extra=viable.filter(r=>/예산.{0,18}(마감|소진|다쓰면)|외국인등록|국내거소신고|시제품.{0,12}완료|법정대리인.{0,25}동의/.test(flat(r.clause.text)));
     for(const e of kept){
       if(/^(who|eligibility)$/.test(e.role)&&out.some(o=>/^(who|eligibility)$/.test(o.role)&&flat(o.text).slice(0,18)===flat(e.text).slice(0,18)))continue;
       push(e);
     }
     if(!periods.length){
       const before=out.find(e=>e.role==='when'||/접수기간|신청기간/.test(flat(e.label)));
       // Never borrow a cutoff from an unrelated stage just because the
       // month/day matches. The expanded text must keep the original citation.
       if(before){
         const same=deadline.find(r=>r.row===before.row&&r.clause.text.length<=170&&
           flat(r.clause.text).includes(flat(before.text)));
         if(same)before.text=same.clause.text;
         else if(!/\d+:\d+|\d+시/.test(flat(before.text))&&flat(before.text).length>=18){
           // A table may repeat the exact lead sentence in the same section,
           // then add a time. Use the complete row and its own PDF reference.
           const src=lookup.get(before.row);
           const full=deadline.filter(r=>src && r.action.block===src.action.block&&head(r)===head(src)
             &&r.clause.text.length<170&&flat(r.clause.text).startsWith(flat(before.text))
             &&/마감일|접수마감|까지접수/.test(flat(r.clause.text).slice(flat(before.text).length)));
           if(full.length===1)out.splice(out.indexOf(before),1,entry(full[0],'when',before.label));
         }
       }else{
         const d=deadline.find(r=>/^(?:신청|모집|공모|접수)/.test(head(r)));
         if(d)push(entry(d,'when','접수 일정'));
       }
       if(!out.some(e=>e.role==='when'))pick('when','모집 일정',(h,t)=>/공모전일정|공모기간|접수일정/.test(h)&&date.test(t),viable);
     
     }
     for(const r of extra.slice(0,2)){
       const t=flat(r.clause.text);
       if(!out.some(e=>flat(e.text).includes(t)||flat(e.text).length>14&&t.startsWith(flat(e.text).slice(0,15))||/시제품/.test(t)&&/시제품/.test(e.text)&&t.slice(0,11)===flat(e.text).slice(0,11)))push(entry(r,'eligibility',r.heading));
     }
     if(safe.some(r=>r.action.continues)){
       for(const r of viable.filter(r=>r.action.continuation)){
         const line=r.clause.text.split(/(?<=요[.!?])\s+/).find(t=>/분야에는.{0,110}포함돼요/.test(t));
         if(line)push(entry(r,'what','추가 신청 분야',line));
       }
     }
     if(!out.some(e=>e.role==='who'&&/나이|만\d+세|국적/.test(flat(e.text))))
       pick('who','참가 조건',(_,t)=>/국적.{0,16}만\d+세|만\d+~\d+세|최근\d+년.{0,24}참여한이력이없/.test(t)&&!/우대/.test(t),viable);
     if(!out.some(e=>/공동전시팀|공동신청/.test(flat(e.text))))
       pick('who','단체로 신청할 때',(_,t)=>/단체는.{0,55}\d+명.{0,18}팀/.test(t),viable);
     return out;
   }
   for(const e of kept)push(e);
   return out;
 }
 return {prepare,select,renderSource,displayLiteral};
})();
