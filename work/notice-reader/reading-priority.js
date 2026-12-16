// Priority affects navigation and brief selection only. The original clause
// nodes, fact identifiers, warnings, order of conditions and citations survive.
function readingPurpose(result) {
  const first=Object.values(result.passages||{}).slice(0,4).map(p=>p.text).join(' ').slice(0,600);
  const intro=(result.title+' '+first).replace(/\s/g,'');
  if(/재난안전|대피안내|대피명령|위기경보|소비자경보|긴급재난|행동요령|재난문자|스미싱주의|호우경보|산불경보|안전수칙/.test(intro))return 'warning';
  if(/공시송달|처분사전통지|이의신청기간|명령서|독촉장/.test(intro))return 'decision';
  if(/서식\]|신청서.{0,45}접수번호|신고서.{0,30}성명|작성방법.{0,30}처리기간/.test(intro))return 'form';
  if(/회신|협조요청|회답/.test(intro))return 'reply';
  // A citation of a regulation inside a housing notice does not make the
  // notice itself a regulation. Prefer headings over citations further down.
  if(/이용규정|운영규정|제1조\(목적/.test(intro.slice(0,160)))return 'rules';
  if(/집행방법|정산지침|집행기준/.test(intro))return 'accounting';
  if(/납부안내|납세의무|납부의달|납부기한/.test(intro))return 'payment';
  if(/모집|공모|채용/.test(intro)&&/모집공고|참여자모집|참가자모집|모집안내|채용|공모전|모집요강|선발|지원자격/.test(intro))return 'recruitment';
  if(/제도안내|사업안내|지원제도|제도소개|이용안내|지원안내/.test(intro)&&/혜택|이용|지원|대상|할인|급여/.test(intro))return 'benefit';
  if(/모집|신청|접수|지원사업|지원금|보험료지원/.test(intro))return 'application';
  if(/시행규칙/.test(intro.slice(0,90)))return 'rules';
  return 'general';
}
const priorityTopics={
  warning:/위험|안전|신고|대피|행동|피해|금지|통제/,
  recruitment:/대상|자격|모집|선발|신청|접수|활동|서류|조건/,
  benefit:/대상|자격|혜택|기간|지원|이용|사용|신청|제외/,
  decision:/사유|송달|반송|처분|의견|통지|이의|기한|효력/,
  form:/작성|적는|기입|제출|서명|구비|첨부|수수료/,
  reply:/회신|보낼|답변|제출|기한|작성/,
  rules:/이용|운영|금지|제한|반납|의무|시행/,
  accounting:/증빙|집행|지출|승인|세목|변경|정산/,
  payment:/납세|과세|납부|납기|연체|가산/,
  application:/자격|대상|신청|접수|제외|조건|지원금액|마감|사용처|사용지역/,
  general:/대상|기한|기간|의무|조건|제외|방법|주의/
};
function readingRole(label,items,purpose) {
  const clauses=items.flatMap(item=>item.clauses);
  const title=[label,...items.map(i=>i.heading)].join(' ').replace(/\s/g,'');
  const text=clauses.map(c=>c.text).join(' ').replace(/\s/g,'');
  const safe=items.length===1 && clauses.length>0 && !items[0].scope && clauses.every(c=>
    c.state==='generated' && (!c.relation||c.relation==='plain') && c.sources?.length &&
    !c.linked_rule && !c.scope && !c.meaning_uncertainty && !c.coverage_warning &&
    !c.review_failure && !c.missing_explanation && !c.checks?.length && !c.table_rows?.length &&
    !c.details?.length && !c.reading_structure?.details?.length && !c.exception_context);
  if(safe && /표(?:의)?(?:항목이름|열이름|머리글|항목명|항목구분)/.test(title)
     && clauses.every(c=>/^표(에서는|에는|에서|에|는).{1,50}(표시해요|나뉘어요|나눠요|보여줘요)\.$/.test(c.text.replace(/\s/g,'')))
     && !/\d|예외|제외|제출|신청|필수|금지|[~%]/.test(text))return 'legend';
  // A benefit's allowed uses, a decision's grounds and an exception are
  // instructions, even where a heading alone sounds like background.
  const binding=/\d|제외|다만|하지만|경우|해야|하지않|안돼|없으면|할수|받을수|만가능|신청|접수|납부|자격|조건|제출|증빙|다음과|예외|금지|불가|의무|제한대상|대상자|반드시|환수|문의|연락|전화|부터|까지|이내|권리|거부|이의|송달|회신|유의|마감|기한|가능해요|허용|않아도|면제|세대당|해야해요|하세요/;
  const purposeMatch=priorityTopics[purpose].test(title);
  const policy=/발언|인사말|추진배경|도입배경|향후.{0,12}(정책|계획)|정책방향|기관장메시지|기대효과/.test(title)
    && /밝혔|전했|말했|강조했|기대해|노력하|추진하|발굴하|계획이에요|마련했/.test(text);
  const publicFunds=purpose==='payment' && /사용처|쓰이는곳|사용목적|활용처/.test(title)
    && /재원|지역개발|복지증진|공공사업/.test(text) && /쓰여|쓰여요|사용돼|이용돼|쓰입니다/.test(text);
  if(safe && clauses.length===1 && !['decision','rules','form','reply','accounting'].includes(purpose)
     && !binding.test(text) && (!purposeMatch||publicFunds) && (policy||publicFunds))return 'background';
  if(purposeMatch || (!/^(연락처|문의처|문의전화|상담창구)/.test(title) &&
     /예외|제외|필수|기한|마감|조건|해야|불가|제한|중복|취소|면제|만가능|까지|이내|신청기간|신청은/.test(title+text)))return 'primary';
  return 'support';
}

function placeReadingContext(paper) {
  const sections=[...paper.querySelectorAll(':scope > .document-section')];
  const body=s=>s.querySelector('.document-section-body');
  const heading=s=>s.querySelector('h3').textContent;
  const pages=s=>new Set([...s.querySelectorAll('.evidence-sheet')].flatMap(e=>
    e.locator.refs.map(id=>e.locator.passages[id]?.page).filter(Boolean)));
  sections.forEach((s,i)=>{
    if(s.dataset.priority!=='legend')return;
    const next=sections[i+1],here=pages(s);
    if(!next || next.dataset.priority==='legend' || here.size!==1 || !pages(next).has([...here][0]) ||
       !/표|비용|항목|금액|서류|증빙|세목|기준|구분|대상/.test(heading(next)))return;
    const note=element('div');note.className='table-context';
    note.append(...body(s).children);body(next).prepend(note);s.remove();
  });
  // Keep a single uncollapsed reference section after actionable content.
  const background=sections.filter(s=>s.parentNode===paper && ['background','legend'].includes(s.dataset.priority));
  if(!background.length || !sections.some(s=>s.dataset.priority==='primary'))return;
  const tail=background[0],container=body(tail);
  tail.dataset.priority='background';
  const blocks=background.map(s=>{
    const part=element('div');part.className='topic-part';
    part.append(element('h4',heading(s)),...body(s).children);
    if(s!==tail)s.remove();
    return part;
  });
  tail.querySelector('h3').textContent='참고로 읽을 내용';
  tail.dataset.short='참고로 읽을 내용';
  container.append(...blocks);paper.append(tail);
}
