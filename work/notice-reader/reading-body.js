// Display only. Keep a clause's evidence, scope, original text and review state
// on the enclosing row. Never combine rows, even if they sound alike.
function bodyWording(text){
  return text
    .replace(/신청일 기준 주민등록 주소가 ([가-힣]+도)로 되어 있는 도민이어야 해요\./g,'신청하는 날 주민등록에 적힌 주소가 $1에 있어야 해요.')
    .replace(/해당 유형의 신청 기준도 충족해야 해요\./g,'신청할 종류에 맞는 조건도 갖춰야 해요.')
    .replace(/선정 포기나 카드 미발급 여부와 관계없이/g,'포기했거나 카드를 받지 않았어도')
    .replace(/발급받지 않으면 해당돼요\./g,'발급받지 않은 경우예요.')
    .replace(/유효기간 만료 등에 따른 재발급도 포함돼요\./g,'사용 기한이 끝나는 등의 이유로 다시 발급받는 경우도 포함돼요.')
    .replace(/선정 결과를 통보받은 날부터/g,'선정 결과를 안내받은 날부터')
    .replace(/카드 유효기간이 끝나 재발급받는 경우에도/g,'카드를 쓸 수 있는 기간이 끝나 다시 발급받을 때도')
    .replace(/지원금은 부여되지 않고 0원으로 처리돼요\./g,'지원금을 받지 못해요. 지원금은 0원이에요.')
    .replace(/신청 완료 여부를 확인하지 않아/g,'신청이 끝났는지 확인하지 않아')
    .replace(/준수사항과/g,'지켜야 할 사항과')
    .replace(/마감 시한이 지난 뒤에는/g,'마감 시간이 지나면')
    .replace(/사용한 이력이 확인되면/g,'사용한 기록이 있으면')
    .replace(/신분증을 지참해야 해요\./g,'신분증을 가지고 가야 해요.')
    .replace(/해당 자격을 가지고 있는지 확인해요\./g,'그 자격이 있는지 확인해요.');
}

// Use a complete conditional ending only. Labels supplied by the document,
// multiple alternatives and conditional groups with nested rules stay intact.
function bodyPair(group){
  const [when,then]=group.children;
  if(group.children.length!==2 || when.dataset.relation!=='condition' || then.dataset.relation!=='consequence')return;
  const first=when.querySelector(':scope > .meaning-label');
  const second=then.querySelector(':scope > .meaning-label');
  if((first && first.textContent!=='이 경우에는') || (second && second.textContent!=='그러면'))return;
  if(!first && second && when.querySelector(':scope > [data-relation=all],:scope > [data-relation=any]')){
    second.remove();group.classList.add('stacked-pair');return;
  }
  const condition=when.querySelector(':scope > p[data-role]');
  if(!condition || when.children.length!==(first?2:1))return;
  if(first)first.remove();
  if(second)second.remove();
  const text=condition.textContent;
  if(text.length>34){
    group.classList.add('long-condition');
    // Emphasize the result of a long condition only when it is short.
    const result=then.querySelector(':scope > p[data-role]:only-child');
    if(result && result.textContent.length<=40)result.classList.add('short-outcome');
  }
  const joined=/(?:면|경우에는|때에는|때는|경우|때)$/.test(text);
  if(joined && then.children.length===1 && then.firstElementChild.matches('p[data-role]')){
    group.classList.add('flow-pair');
    when.after(document.createTextNode(' '));
  }else{
    if(!joined){
      const tail=condition.lastChild;
      if(tail?.nodeType===Node.TEXT_NODE)
        tail.data=tail.data.replace(/ 경우에 해당돼요\.$| 경우예요\.$/,' 경우').replace(/면 해당돼요\.$/,'면');
    }
    group.classList.add('stacked-pair');
    if(/[.!?]$/.test(condition.textContent))then.prepend(Object.assign(element('span','이때는 '),{className:'result-link'}));
  }
}

function bodyGroups(row){
  for(const group of row.querySelectorAll('.meaning-group')){
    const relation=group.dataset.relation;
    const label=group.querySelector(':scope > .meaning-label');
    if(relation==='if_then'){bodyPair(group);continue;}
    if(!label)continue;
    if(relation==='base' && label.textContent==='기본 내용')label.remove();
    if(relation==='exception' && label.textContent==='바로 위 내용의 예외'){
      label.textContent='예외';
      if(group.children.length===2 && group.lastElementChild.matches('p[data-role]'))group.classList.add('exception-line');
    }
    if(relation==='sequence' && label.textContent==='다음 순서로 진행해요.')label.textContent='진행 순서';
    if(relation!=='all')continue;
    const list=group.querySelector(':scope > ul');
    if(!list)continue;
    const items=Array.from(list.children);
    const single=items.map(li=>li.querySelector(':scope > p[data-role]:only-child'));
    // A dependent phrase and its continuation are one sentence, not two tasks.
    if(items.length===2 && single[0]?.dataset.role==='condition' && /면$/.test(single[0].textContent)
      && single[1]?.dataset.role==='action' && group.parentElement.closest('[data-relation=all]')
      && label.textContent==='모두 해당해야 해요.'){
      group.classList.add('flow-pair');
      group.replaceChildren(single[0],' ',single[1]);
      continue;
    }
    if(label.textContent==='모두 해당해야 해요.'){
      const conditions=single.every(p=>p?.dataset.role==='condition') ||
        (single.some(p=>p?.dataset.role==='condition') && single.every(p=>['condition','actor','amount','time'].includes(p?.dataset.role)));
      label.textContent=conditions?(items.length===2?'두 조건을 모두 갖춰야 해요.':'아래 조건을 모두 갖춰야 해요.'):'모두 확인할 내용';
      if(!conditions){
        group.classList.add('fact-group');
        const heading=row.closest('.explanation-block')?.querySelector(':scope > h4');
        if(heading && group===row.firstElementChild && !row.querySelector('[data-relation=any],[data-relation=not]') &&
           row.closest('.explanation-block').querySelectorAll('.document-clause').length===1){
          const cue=element('span','모두 확인');cue.className='all-cue';
          heading.append(' ',cue);label.remove();
        }else if(single.every(p=>p?.dataset.role==='action')){
          label.textContent='모두 확인할 일';
        }
      }
    }
    if(label.textContent==='아래 내용을 모두 확인하세요.'){
      // A descriptive checklist (dates, channels, explanatory notes)
      // is not a list of eligibility requirements.
      if(single.every(p=>p?.dataset.role==='action'))label.textContent='모두 확인할 일';
      else if(group.closest('[data-relation=consequence]'))label.textContent='모두 확인하세요.';
      else {list.setAttribute('aria-label',label.textContent);label.remove();}
      group.classList.add('fact-group');
    }
  }
}

// A short, explicit subject can act as the left column of a comparison.
// Preserve the particle, the entire predicate, the order and all numbers.
function comparisonSubject(line){
  const m=line.match(/^((?:\d+인 가구|맞벌이 (?:부부|가구)|[가-힣]{2,10}신청|(?:[가-힣 ]{1,16})있는 사람|(?:[가-힣 ]{1,16})받는 사람|청년|대학생|어르신|한부모가족|신혼부부)(?:은|는))\s+(.+)$/);
  if(!m){
    const topic=line.match(/^([가-힣]{2,10}(?: [가-힣]{2,10})?[은는])\s+(.+)$/);
    if(!topic||/^(?:다음|여기|그중|그 외|하지만|또|해당|이때|이 경우|그 밖|위 |아래|또는)/.test(topic[1]))return null;
    if(!/지원|대상|혜택|제공|요금|금액|시간|신청|접수|이용/.test(topic[2]))return null;
    return {kind:'topic',head:topic[1],body:topic[2]};
  }
  const kind=/가구|부부/.test(m[1])?'household':/신청[은는]$/.test(m[1])?'application':'person';
  return {kind,head:m[1],body:m[2]};
}
function bodyComparisons(row){
  let run=[];
  function finish(){
    if(run.length>=(run[0]?.kind==='topic'?3:2) && new Set(run.map(v=>v.head)).size===run.length){
      const dl=element('dl');dl.className='body-comparison';run[0].p.before(dl);
      for(const {p,head,body} of run){
        const entry=element('div');
        const description=element('dd',body);
        const rate=body.match(/^(\d+%에 \d+%포인트를 더해 )(\d+%를 적용해요\.)$/);
        if(rate){
          const calculation=element('span',rate[1]);calculation.className='calculation';
          description.replaceChildren(calculation,element('strong',rate[2]));
        }
        entry.append(element('dt',head),description);dl.append(entry);p.remove();
      }
    }
    run=[];
  }
  for(const p of Array.from(row.children)){
    const bits=p.matches('p:not([class]):not([data-role])')&&!p.children.length&&comparisonSubject(p.textContent);
    if(!bits || bits.kind!==run[0]?.kind)finish();
    if(bits)run.push({...bits,p});
  }
  finish();
}

// Only a self-contained interval. A qualification, a second period,
// an uncertain date or any other suffix keeps the original sentence.
function bodyPeriod(p){
  const date=String.raw`(?:\d{4}년 )?\d{1,2}월 \d{1,2}일(?:\([월화수목금토일]\)| [월화수목금토일]요일)?(?: (?:오전 |오후 )?(?:\d{1,2}시(?: \d{1,2}분)?|\d{1,2}:\d{2}))?`;
  const match=p.textContent.match(new RegExp('^(신청|접수|등록|제출|납부|사용|이용|지원) 기간은 ('+date+')부터 ('+date+')까지(?:예요|입니다)\\.$'));
  if(!match)return false;
  const period=element('span');period.className='body-period';
  for(const [i,label] of [[2,' 시작'],[3,' 마감']]){
    const line=element('span');
    line.append(element('span',match[1]+(i===3 && !/신청|접수|등록|제출|납부/.test(match[1])?' 종료':label)), ' ',element('strong',match[i]));
    period.append(line);
  }
  p.replaceChildren(period);p.classList.add('period-line');return true;
}

function formatBody(row,clause){
  if(clause.state!=='generated'||clause.meaning_uncertainty||clause.missing_explanation||clause.original_rows?.length)return;
  if(clause.semantic_blocks?.length){
    for(const p of row.querySelectorAll('p[data-role]')){
      if(!p.children.length)p.textContent=bodyWording(p.textContent);
    }
  }else if(clause.reading_structure?.relation==='plain' && !clause.linked_rule && !clause.reading_structure.details?.length){
    bodyComparisons(row);
  }
  // Mark where a new case starts. Do not insert inferred advice or change
  // whether the instruction is optional, compulsory, or prohibited.
  const paras=row.querySelectorAll(':scope > p, .meaning-group p[data-role]');
  for(const p of paras){
    if(p.children.length||p.matches('.meaning-label,.review-reason,.reading-example')||p.closest('.flow-pair,.stacked-pair,[data-relation=condition],[data-relation=exception]'))continue;
    if(!clause.linked_rule && !p.closest('[data-relation=not],[data-relation=any],[data-relation=if_then]') && bodyPeriod(p))continue;
    const s=p.textContent;
    const topic=s.match(/^((?:다만,?|단,|예외적으로|반면,?|또는|하지만,?)|(?:[^.,!?\n]{2,32}(?:인 경우에는|한 경우에는|는 경우에는|했다면|받았다면|있으면|없으면|할 때는|신청하면|지난 뒤에는|끝나면|지나면|겹치면|넘으면|해당하면))|(?:신청|등록|납부|접수|지원|사용|지급|이용|제출)\s*(?:기간|기한|장소|금액|대상|방법|마감일|시간|한도)(?:은|는))(?=\s)/);
    if(topic && topic[1].length<=22){
      const head=element('strong',topic[1]);head.className='case-lead';
      p.replaceChildren(head,s.slice(topic[1].length));
      p.classList.add('case-start');
    }
    if(!p.classList.contains('case-start') && /(?:해야 해요|해 주세요|하세요|할 수 없어요|하면 안 돼요|받을 수 없어요|되지 않아요|하면 안 됩니다)\.$/.test(s)){
      const last=p.lastChild;
      if(last?.nodeType!==Node.TEXT_NODE)continue;
      const end=last.data.match(/(?:^|\s)([가-힣]{1,10}(?:해야 해요|해 주세요|하세요|할 수 없어요|하면 안 돼요|받을 수 없어요|되지 않아요|하면 안 됩니다)\.)$/);
      if(end){
        const action=element('strong',end[1]);action.className='action-end';
        last.data=last.data.slice(0,-end[1].length);p.append(action);
      }
    }
  }
}

// The text remains the source of meaning. Use only local symbols and never
// generate a status, a new action or a number from the illustration.
function bodySymbol(name){
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('class','body-symbol');
  svg.setAttribute('viewBox','0 0 64 64');
  svg.setAttribute('aria-hidden','true');
  svg.setAttribute('focusable','false');
  const use=document.createElementNS(svg.namespaceURI,'use');
  use.setAttribute('href','#benefit-'+name);
  svg.append(use);
  return svg;
}
function bodyHint(p){
  if(p.classList.contains('period-line'))return 'date';
  const text=p.textContent;
  if(/본인\s*확인|본인\s*인증|간편인증|공동인증서/.test(text))return 'identity';
  if(/제출\s*서류|구비\s*서류|준비할 서류|내야 할 서류|신청서와|신분증을/.test(text))return 'papers';
  if(/(?:온라인|인터넷|홈페이지|모바일|누리집).{0,25}(신청|접수|로그인)|로그인.{0,22}확인/.test(text))return 'web';
  if(/(?:전화|상담센터|고객센터|문의).{0,28}\d{2,4}-\d{3,4}/.test(text))return 'phone';
  if(/(?:주민센터|행정복지센터|구청|시청|군청|읍사무소|면사무소).{0,20}(신청|방문|접수|가서|찾아)/.test(text))return 'place';
  if(/(?:신청|접수|사용|등록|지원|모집)\s*(?:기간|기한|마감일)/.test(text) && /\d+월/.test(text))return 'date';
  if(/지원\s*금액|\d[\d,]*\s*만?\s*원.{0,14}(?:지원|지급)/.test(text))return 'money';
  return '';
}
function markBodyTopics(lines){
  const hints=lines.map(bodyHint);
  const kinds=new Set(hints.filter(Boolean));
  // Never attach an unrelated sentence to an icon merely because it follows it.
  if(!lines.length||kinds.size<2||hints.some(h=>!h))return;
  lines.forEach((p,i)=>{
    const item=p.parentElement.matches('li')?p.parentElement:p;
    item.classList.add('illustrated-fact');
    if(hints[i]===hints[i-1])item.classList.add('fact-continuation');
    else item.prepend(bodySymbol(hints[i]));
  });
}
function splitBodySentences(p){
  // Keep inline emphasis, table rows, source selection and spoken order intact.
  if(p.textContent.length<48||p.closest('.flow-pair,.stacked-pair,.literal-row,.exception-line')||
     p.matches('.inline-word-note,.review-reason,.period-line,.meaning-label'))return;
  for(const node of Array.from(p.childNodes)){
    if(node.nodeType!==Node.TEXT_NODE)continue;
    const parts=node.data.split(/(?<=[요다죠]\.)\s+(?=\S)/u);
    if(parts.length===1)continue;
    const lines=[parts.shift()];
    for(const part of parts)lines.push(element('br'),' ',part);
    node.replaceWith(...lines);
  }
}
function illustrateBody(paper){
  const labels=[
    [/자동차|차량/,'car'],[/재산|자산/,'wallet'],[/소득|임대료|지원 금액|지원금액|내는 금액/,'money'],
    [/^(?:접수|모집|신청|등록|방문 접수) ?(?:기간|기한|마감|시간)$/,'date'],
    [/^(?:필수|공통|기본|지원|신청|참여) ?(?:자격|자격 요건|대상)$/,'person'],
    [/제출 ?서류|신청 ?서류|준비서류|준비물/,'papers'],[/신청 완료 확인|온라인 신청 방법/,'web'],
    [/문의하는 곳|문의처|물어볼 곳/,'phone'],[/거주 기간|머무는 기간|살 수 있는 가장 긴 기간/,'home']
  ];
  for(const row of paper.querySelectorAll('.document-section .document-clause:not(.needs-review)')){
    for(const list of row.querySelectorAll(':scope > [data-relation=all].fact-group > ul')){
      const lines=Array.from(list.children,li=>li.querySelector(':scope > p[data-role]:only-child'));
      if(lines.every(Boolean))markBodyTopics(lines);
    }
    const plain=Array.from(row.querySelectorAll(':scope > p:not(.inline-word-note,.review-reason)'));
    if(!row.querySelector('.meaning-group,.literal-row,.body-comparison,.easy-details,:scope > strong'))markBodyTopics(plain);
    for(const p of row.querySelectorAll('.period-line:not(.illustrated-fact)')){
      if(!p.closest('.illustrated-fact,ol,[data-relation=any]')){
        p.prepend(bodySymbol('date'));p.classList.add('illustrated-fact');
      }
    }
    for(const dl of row.querySelectorAll('.body-comparison')){
      const terms=Array.from(dl.querySelectorAll('dt'));
      const icons=terms.map(t=>/^1인 가구[는은]$/.test(t.textContent)?'person':/^2인 가구[는은]$/.test(t.textContent)?'duo':
        /^맞벌이 (부부|가구)[는은]$/.test(t.textContent)?'work':'');
      if(icons.every(Boolean)){
        dl.classList.add('household-comparison');
        terms.forEach((term,i)=>term.prepend(bodySymbol(icons[i])));
      }
    }
    for(const p of row.querySelectorAll('p'))splitBodySentences(p);
  }
  for(const section of paper.querySelectorAll('.document-section')){
    const seen=new Set();
    // For documents without subheadings, treat only explicit topics as cues.
    // Keep existing illustrations; never add an icon to a warning or a claim.
    const title=section.querySelector('.document-section-heading h3');
    if(title && !section.querySelector('.reading-picture img,.body-symbol,h4,.needs-review')){
      const topic=[
        [/신청 기간|접수 기간|납부 기한|발표일|신청 기한/,'date'],
        [/신청할 수 있는 사람|신청 대상|지원 대상/,'person'],
        [/신청할 때 준비할 것|준비할 서류|내야 할 서류/,'papers'],
        ...labels
      ].find(([pattern])=>pattern.test(title.textContent))?.[1];
      if(topic){title.prepend(bodySymbol(topic));title.classList.add('topic-symbol');seen.add(topic);}
    }
    for(const head of section.querySelectorAll('.topic-part>h4,.explanation-block>h4,.document-clause:not(.needs-review)>strong')){
      if(head.parentElement.querySelector('.needs-review') || head.closest('.parallel-rules'))continue;
      const name=labels.find(([pattern])=>pattern.test(head.textContent))?.[1];
      if(!name||seen.has(name)||head.textContent.length>30)continue;
      if(head.parentElement.querySelector('.illustrated-fact,.reading-picture img') && head.tagName==='H4')continue;
      head.prepend(bodySymbol(name));
      head.classList.add('illustrated-heading');seen.add(name);
    }
  }
}
