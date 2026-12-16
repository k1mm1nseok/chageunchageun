// Work on the display copy only. Keep the original response, PDF and fact IDs intact.
function isPlainClause(c){
  return c.state==='generated' && !c.scope && !c.linked_rule && !c.checks?.length &&
    !c.coverage_warning && !c.meaning_uncertainty && !c.review_failure &&
    !c.missing_explanation && c.sources?.length && !c.table_rows?.length &&
    !c.details?.length && !c.reading_structure?.details?.length && !c.semantic_blocks?.length &&
    (!c.relation||c.relation==='plain');
}

// Printed web pages can start with several rows of tabs with icon-font glyphs.
// Ignore only a contiguous list of short labels, never amounts, dates or instructions.
function printedNavigation(result){
  const skip=new Set(), menu=[];
  if(!result.source_filter?.some(f=>f.role==='print_header'))return {skip,menu};
  const top=Object.entries(result.passages||{}).slice(0,12);
  const icon=/[\ue000-\uf8ff]/u;
  const labels=t=>t.split(/[\ue000-\uf8ff]|\s{2,}/u).map(s=>s.trim()).filter(Boolean);
  const tab=([id,p])=>p.page===1 && !p.ocr && !p.incomplete_extraction && icon.test(p.text) &&
    labels(p.text).length>=2 && labels(p.text).every(s=>/^[가-힣A-Za-z ]{1,18}$/.test(s)
       && !/불가|금지|필수|제외|해야|까지|부터|대상자|예외|의무|제한|해요|니다/.test(s));
  let start=top.findIndex(tab);
  if(start<0||start>1)return {skip,menu};
  let end=start;
  while(end<top.length&&tab(top[end]))end++;
  if(end-start<2 || !top[end])return {skip,menu};
  for(const [id,p] of top.slice(start,end)){skip.add(id);menu.push(...labels(p.text));}
  if(start && /^.{0,12}(가이드|메뉴|사이트맵|바로가기)$/.test(top[0][1].text.trim()))skip.add(top[0][0]);
  const [id,p]=top[end];
  if(menu.includes(p.text.trim()) && /^(소개|개요|안내|사업 소개|본문|상세보기)$/.test(p.text.trim()))skip.add(id);
  return {skip,menu};
}

// A statutory limit and its exceptions sometimes straddle two printed pages.
// Match the full continuation and the qualifier immediately before it, not a
// page number, file name, product, or amount. Unknown endings stay in review.
function vehicleContinuation(passages,clause){
  const refs=clause.direct_sources?.length?clause.direct_sources:clause.sources;
  if(refs.length!==1)return;
  const ids=Object.keys(passages), id=refs[0],p=passages[id],i=ids.indexOf(id);
  if(!p||p.ocr||p.incomplete_extraction||p.ambiguous_panel||p.unreadable_page)return;
  const join=s=>s.replace(/\s/g,'');
  const amountInClause=clause.text.match(/자동차는 한 대당 평가한 금액이 ([\d,]+)만 원 이하여야 해요/);
  if(!amountInClause||!join(p.text).includes('개별자동차가액'+amountInClause[1]+'만원이하'))return;
  const start=join(p.text).match(/비영업용승용자동차에한하며장애인사용자동차,국가유공자\(상이(\d+)[~∼](\d+)등급\)(.*)$/);
  if(!start)return;
  let tail=start[3],keys=[id];
  if(!tail){
    const next=passages[ids[i+1]];
    if(!next||next.ocr||next.unreadable_page||next.incomplete_extraction||next.ambiguous_panel||next.page!==p.page+1)return;
    tail=join(next.text);keys.push(ids[i+1]);
  }
  const subsidy=tail.match(/^보철용차량은제외\)\(「대기환경보전법」제(\d+)조제(\d+)항에따른국가나지방자치단체의보조를받고구입한저공해자동차의경우자동차가액에서정부와지방자치단체의보조금을제외한금액\)$/);
  if(!subsidy)return;
  const terms='영업용이 아닌 승용차에만 이 기준을 적용해요. 장애인이 사용하는 차와 국가유공자(상이 '+start[1]+'~'+start[2]+'등급)가 몸의 불편을 보완하기 위해 쓰는 차는 제외해요.';
  const amount='정부나 지방자치단체의 지원을 받아 저공해차를 샀다면, 차 가격에서 그 지원금을 빼고 계산해요.';
  return {keys,terms,amount,law:'대기환경보전법 제'+subsidy[1]+'조 제'+subsidy[2]+'항'};
}

function simplerExpression(s){
  // Phrase-level paraphrases only. Do not substitute single characters inside
  // eligibility labels, names of institutions, websites or documents.
  return s.replace(/성년자인 무주택세대구성원이어야 해요/g,'성인이어야 해요. 신청자 본인에게 집이 없어야 해요. 공고에서 같은 세대로 정한 사람도 모두 집이 없어야 해요')
    .replace(/(^|모집공고일 현재 )무주택세대구성원이어야 해요/g,'$1신청자 본인에게 집이 없어야 해요. 공고에서 같은 세대로 정한 사람도 모두 집이 없어야 해요')
    .replace(/소득 및 자산 보유 기준도 충족해야 하며/g,'소득과 재산 기준에도 맞아야 하며')
    .replace(/거주지 동 주민센터/g,'사는 동네를 담당하는 주민센터')
    .replace(/세대의 모든 구성원/g,'세대 구성원 모두')
    .replace(/직접 방문하여/g,'직접 찾아가서')
    .replace(/수취인 불명이나 폐문부재/g,'받는 사람이 누구인지 알 수 없거나 문이 닫혀 있고 사람이 없는 경우')
    .replace(/등의 이유로 반송됐어요/g,'등의 이유로 보낸 곳에 되돌아왔어요')
    .replace(/신청서를 지참하고/g,'신청서를 가지고')
    .replace(/신청일로부터/g,'신청한 날부터')
    .replace(/해당 유형의 신청 기준도 충족해야 해요/g,'자신이 신청할 종류의 기준에도 맞아야 해요')
    .replace(/선정 포기나 카드 미발급 여부와 관계없이/g,'지원을 포기했거나 카드를 받지 않았더라도')
    .replace(/주민등록상 주소지에서/g,'주민등록에 적힌 주소지에서')
    .replace(/행정복지센터에 방문해/g,'행정복지센터에 가서')
    .replace(/신청일 기준 주민등록 주소가 ([가-힣 ]+)로 되어 있는 도민이어야 해요/g,'도민이어야 해요. 신청하는 날 주민등록에 적힌 주소가 $1에 있어야 해요')
    .replace(/구비서류를/g,'준비해야 할 서류를')
    .replace(/신분증을 지참해야 해요/g,'신분증을 가지고 가야 해요')
    .replace(/입주자 모집공고일 현재 /g,'모집공고가 나온 날에 ')
    .replace(/무주택 요건과 소득[·ㆍ과 ]+자산 기준을 만족하는 (.+?) 등이 대상이에요\.$/,'$1 등이 대상이에요. 집이 없어야 하고 소득과 재산 기준도 모두 맞아야 해요.')
    .replace(/아래에 제시된 소득 및 자산 보유 기준도 충족해야 해요/g,'소득과 재산도 아래 기준에 맞아야 해요')
    .replace(/거주지 관할 /g,'사는 곳을 담당하는 ')
    .replace(/주소지 관할 /g,'주소를 둔 곳을 담당하는 ')
    .replace(/주거급여\s*수급자(?=와|는|,| 등|$)/g,'주거급여를 받는 사람')
    .replace(/산업단지\s*근로자(?=는|,| 등|$)/g,'산업단지에서 일하는 사람')
    .replace(/고령자(?=와|는|,| 등|$)/g,'어르신')
    .replace(/일자리연계형 지원주택 입주자(?=는|,| 등|$)/g,'일자리와 연결된 지원주택에 사는 사람')
    .replace(/(어르신|사람)와(?=\s)/g,'$1과').replace(/(어르신|사람)는/g,'$1은')
    .replace(/최대 (\d+년) 거주할 수 있/g,'최대 $1까지 살 수 있')
    .replace(/거주할 수 있/g,'살 수 있')
    .replace(/임대조건은 시중 시세의/g,'집을 빌릴 때 내는 돈은 주변의 비슷한 집에서 내는 금액의')
    .replace(/(\d+)%p(?=[,를 .])/g,'$1%포인트')
    .replace(/본인과 부모의 소득을 합산하고/g,'자신과 부모가 버는 돈을 합치고')
    .replace(/세대원인 청년은 본인 소득을 봐요/g,'세대원인 청년은 자신이 버는 돈만 봐요')
    .replace(/시중 시세보다 저렴하게 공급해요/g,'주변의 비슷한 집보다 싸게 빌려줘요')
    .replace(/젊은 계층의 주거 안정을 위해 공급하는 공공임대주택이에요/g,'젊은 사람들이 안정적으로 살 수 있도록 공공기관이 빌려주는 집이에요')
    .replace(/대중교통이 편리하거나 직장과 가까운 곳에 공급해요/g,'버스나 지하철을 타기 편하거나 직장에서 가까운 곳에 있어요')
    .replace(/국가 재정과 국민주택기금을 지원받아/g,'나라에서 주택 마련을 위해 지원하는 돈(국민주택기금 등)으로')
    .replace(/소득 기준은 (\d{4}년) 기준 해당 세대의 전년도 도시근로자 가구원수별 월평균 소득의 (\d+%)예요/g,'$1에는 가구원 수가 같은 도시 근로자 가구가 지난해 한 달에 평균 얼마를 벌었는지 봐요. 그 금액의 $2가 소득 기준이에요')
    .replace(/자산 기준은 (\d{4}년) 기준 해당 세대의 부동산[·ㆍ]자동차[·ㆍ]금융자산[·ㆍ]기타자산 가액을 합한 뒤 부채를 뺀 금액이 ([\d,]+)\s*만원 이하여야 해요/g,'$1에는 세대의 부동산, 자동차, 예금 등 금융 자산과 그 밖의 재산을 모두 더해요. 여기서 빚을 뺀 금액이 $2만 원 이하여야 해요')
    .replace(/자동차는 개별 자동차 가액이 ([\d,]+)\s*만원 이하여야 해요/g,'자동차는 한 대당 평가한 금액이 $1만 원 이하여야 해요')
    .replace(/(\d+)년도 기준으로 (\d+인 가구)의 월평균 소득 (\d+%)는/g,'예를 들어 $1년 $2 기준으로 월평균 소득의 $3는')
    .replace(/(?<![\d,])([1-9]\d{0,2},\d{3})만 원(?= 이하)/g,(_,v)=>{
      const n=Number(v.replace(',',''));return n<10000?v+'만 원':Math.floor(n/10000)+'억 '+(n%10000?(n%10000).toLocaleString('ko-KR')+'만 ':'')+'원';
    });
}

function readingPlan(result){
  result=insertSourceGroups(mergeReadingEvidence(result));
  if(typeof readingContext!=="undefined")result=readingContext.reconcile(result);
  const {skip,menu}=printedNavigation(result),items=[],passages=result.passages||{};
  const removable=c=>isPlainClause(c)&&c.sources.every(id=>skip.has(id));
  for(const item of result.items){
    if(!item.scope && item.clauses.length && item.clauses.every(removable))continue;
    if(!item.scope && item.clauses.length>1){
      const kept=item.clauses.filter(c=>!(isPlainClause(c)&& /^(감사합니다|고맙습니다|감사드려요)[.!]?$/.test(c.text.trim()) &&
        c.sources.every(id=>/^(감사합니다|고맙습니다|감사드려요)[.!]?$/.test(passages[id]?.text?.trim()||''))));
      if(kept.length)item.clauses=kept;
    }
    items.push(item);
    for(const c of item.clauses){
      if(!isPlainClause(c)||!c.text || c.reading_structure?.lead && c.reading_structure.lead!==c.text)continue;
      const text=simplerExpression(c.text);
      if(text!==c.text){
        c.originalExplanation=c.text;c.text=text;
        if(c.reading_structure)c.reading_structure.lead=text;
      }
      if(/자동차/.test(text)&&/이하/.test(text)){
        const car=vehicleContinuation(passages,c);
        if(car){
          c.relatedSources=car.keys;
          c.vehicleTerms=car;
        }
      }
      if(c.reading_notes)c.reading_notes=c.reading_notes.filter(n=>
        n.origin!=='numeric_boundary_rule' && text.includes(n.term) && !text.includes(n.explanation));
    }
  }
  if(!items.length)return result;
  const ids=new Set(items.map(i=>i.group));
  const sections=(result.sections||[]).filter(s=>ids.has(s.id));
  const intro=items.find(i=>/소개$|이란$|개요$/.test(i.heading)&&i.clauses.some(isPlainClause));
  const name=menu.filter(s=>s.length>1&&intro?.heading.startsWith(s)&&intro.clauses.some(c=>c.text.startsWith(s))).sort((a,b)=>b.length-a.length)[0];
  const title=name && /^(공문서 쉬운 안내|쉬운 안내|공문서)$/.test(result.title)?intro.heading:result.title;
  const hasAction=/신청\s*(기간|방법|일시|기한|장소)|모집\s*기간|접수(처|기간|일시|방법)|신청하|신청할|신청서|문의처|청약일정/;
  const guideOnly=name && !Object.values(passages).some(p=>hasAction.test(p.text.replace(/\s/g,'')))
    && items.some(i=>/자격|대상/.test(i.heading)) && !result.delivery?.incomplete_extraction_pages?.length;
  return {...result,items,sections,title,guideOnly};
}

function plainHeading(title){
  const names=new Map([
    ['공급 대상','신청할 수 있는 사람'],['최대 거주기간','살 수 있는 가장 긴 기간'],
    ['입주 자격','입주하려면 갖춰야 할 조건'],['소득·자산 기준','소득과 재산을 따지는 방법'],
    ['신청 자격','신청하려면 갖춰야 할 조건'],['구비서류','준비할 서류'],['제출서류','내야 할 서류'],
    ['납부 기한','돈을 내는 기한'],['납부 방법','돈을 내는 방법'],['접수처','신청할 곳'],
    ['지원 제외 대상','지원을 받을 수 없는 사람'],['유의사항','주의할 점'],['문의처','물어볼 곳']
  ]);
  return names.get(title)||title;
}

// Complete practical facts missing from the short excerpt ranking, especially
// when method, eligibility, required documents and deadlines share a clause.
function practicalFacts(rows,ranked){
  const picked=new Map(ranked.map(e=>[e.role,e]));
  const additions=new Map();
  for(const {clause:c,row,heading:h} of rows){
    if(!isPlainClause(c)||!row.closest('.reading-row')?.querySelector('.row-source'))continue;
    const full=c.text.trim(),source=row.closest('.reading-row').querySelector('.evidence-sheet')?.locator;
    if(!full||!source||/^(단,|다만|이 경우|해당 기간|그중|하지만|그러면|또는|이때)/.test(full))continue;
    const key=(h||'').replace(/\s/g,'');
    const offer=(role,label,text,rank=1,refs)=>{
      if(!text||text.length>235||!/[.!?]$/.test(text))return;
      if((additions.get(role)?.rank||0)>=rank)return;
      additions.set(role,{role,label,text,row,rank,refs});
    };
    if(key==='주요안내'&&/신청을 받아요\. |신청할 수 있어요\. /.test(full)&&/방문|가서 신청|온라인|접수/.test(full))
      offer('how','신청 방법',full,3);
    if(/^(신청|참여|지원|공급|모집|이용|교육|납부)대상$/.test(key)&&/대상|신청할 수|해당|사람/.test(full))
      offer('who','대상',full,3);
    if(/^(신청자격|입주자격|공통조건|자격요건|신청요건)$/.test(key)&&/해야|기준|조건|신청할 수|해당/.test(full))
      offer('eligibility','필요한 조건',full);
    if(/^(지원금액|지원내용|혜택|지급금액|이용료|임대료|사용료|수강료|참가비|비용|납부금액)$/.test(key)&&/원|무료|전액|%/.test(full))
      offer('what',/임대료|비용|료$|비$|납부/.test(key)?h:'받는 지원',full,2);
    if(/^(최대)?(거주|이용|사용|지원|대여|교육|활동)기간$/.test(key)&&/\d+/.test(full))
      offer('duration',h,full);
    if(/^(신청|접수|등록|신고|제출|납부|이용|참여)(하는)?방법$/.test(key)&&/방문|전화|신청|접수|제출|신고|이용|납부|온라인/.test(full))
      offer('how',h,full,2);
    if(/^(신청시)?(제출서류|신청서류|준비서류|구비서류|준비물|준비할것|방문시준비물)$/.test(key))
      offer('bring','준비할 것',full);
    if(/^(신청|접수|제출|등록|방문)(처|장소)$/.test(key))
      offer('place',h,full);
    if(/신청.*(?:준비할 것|준비물|구비서류|준비서류)/.test(h))offer('bring','준비할 것',full);
    if(/^(문의처|문의|주요안내|연락처)$/.test(key)&&/0\d{1,2}-\d{3,4}-\d{4}/.test(full)&&/문의|연락/.test(full))
      offer('contact','문의할 곳',full);
    if(/^(?:신청|접수|제출)기간과(?:접수처|장소|방법)$/.test(key)&&/\d/.test(full))
      offer('when','기간과 장소',full,4);
    if(/^(?:지원대상확인|신청방법|신청여부)$/.test(key)&&/신청하지 않아도|자동으로/.test(full))
      offer('how','신청 여부',full,3);
    if(/^(?:공시송달|처분|의견제출)/.test(key)&&/공시송달/.test(full))
      offer('intro','공고한 이유',full.split(/(?<=해요\.)\s+[^.]*?공고\s*\d{4}[-–]\d+호/)[0],3);
    if(/^(신청|접수|제출|납부|신고)(기한|기간|일시|일정)$/.test(key)&&/\d/.test(full)&&!/예정이라고/.test(full))
      offer('when',h,full,3);
    if(/^(제외대상|신청제한|신청제외대상|지원제외대상|중복지원|주의할점|주의사항|신청시주의사항)$/.test(key))
      offer('caution',h,full,2);
    if(/소득|자산|재산|자동차/.test(key)&&/기준|요건|조건|한도/.test(key)){
      const lines=full.split(/(?<=[가-힣][.!?])\s+/);
      const parts=new Map();let topic;
      for(const line of lines){
        if(/^(?:\d{4}년에는 )?세대의 부동산|^(?:총)?(?:자산|재산) (?:기준|한도)/.test(line))topic='assets';
        else if(/^(?:자동차|차량)(?:는|은| 가격| 가액| 기준)/.test(line))topic='vehicle';
        else if(/^(?:\d{4}년에는 )?가구원 수가 같은|^(?:월평균 )?소득 (?:기준|한도)/.test(line))topic='income';
        if(!topic)break;
        parts.set(topic,[...(parts.get(topic)||[]),line]);
      }
      if([...parts.values()].flat().length!==lines.length)continue;
      for(const [kind,lines] of parts){
        const label={income:'소득 기준',assets:'재산 기준',vehicle:'자동차 기준'}[kind];
        let text=lines.join(' ');
        if(kind==='vehicle' && c.vehicleTerms)text+=' '+c.vehicleTerms.terms+' '+c.vehicleTerms.amount;
        offer(kind,label,text,2,kind==='vehicle'?c.relatedSources:c.sources);
      }
    }
  }
  for(const [role,entry] of additions){
    const prev=picked.get(role);
    if(!prev||entry.rank>=3||entry.row===prev.row&&entry.text.includes(prev.text)||/보기$/.test(prev.text))
      picked.set(role,entry);
  }
  briefEvidence(rows,picked);
  if(typeof readingContext!=="undefined")readingContext.brief(rows,picked);
  for(const [role,e] of picked){
    if(/보기$/.test(e.text)&&[...picked.values()].some(v=>v!==e&&v.row===e.row&&!/보기$/.test(v.text)))picked.delete(role);
  }
  // Contact details should not crowd out a complete application procedure.
  if(picked.size>3 && picked.get('contact')?.text.length>95)picked.delete('contact');
  const all=[...picked.values()];
  if(picked.get('who') && !picked.has('eligibility') && /신청 자격|입주 자격/.test(rows.find(x=>x.row===picked.get('who').row)?.heading||'')){
    const clause=rows.find(x=>x.row===picked.get('who').row)?.clause;
    if(clause && isPlainClause(clause)){
      const main=clause.text.split(/\n/)[0];
      if(main.length<220 && main.includes(picked.get('who').text))picked.get('who').text=main;
    }
  }
  const order=['what','who','eligibility','income','assets','vehicle','when','route','how','window','place','bring','bringRule','attachment','duration','caution','contact','intro'];
  const sorted=all.sort((a,b)=>order.indexOf(a.role)-order.indexOf(b.role));
  const distinct=sorted.filter((p,i)=>!(p.role==='intro'&&all.length>1&&p.label!=='공고한 이유') &&
    !all.some((q,j)=>i!==j && ((j<i && q.text.replace(/\s/g,'')===p.text.replace(/\s/g,'')) ||
        (q.row===p.row && q.text.length>p.text.length && q.text.includes(p.text)))));
  // Never clip the last condition to meet a character limit.
  return distinct.map(e=>compactKey(e,distinct));
}

// Drop repeated introductory wording in the brief, not the qualifiers. The
// body can explain how an amount is calculated or illustrate it with an example.
function compactKey(entry,entries){
  const {role}=entry;
  let text=entry.text,label=entry.label;
  if(role==='what')text=text.replace(/^집을 빌릴 때 내는 돈은 주변의 비슷한 집에서 내는 금액의/,'주변의 비슷한 집을 빌릴 때 내는 돈의');
  if(role==='who' && entries.some(e=>e.role==='eligibility'&&/집이 없어야/.test(e.text)&&/소득과 재산/.test(e.text)))
    text=text.replace(/ 집이 없어야 하고 소득과 재산 기준도 모두 맞아야 해요\.$/,'');
  if(role==='eligibility'&&entries.some(e=>e.role==='income')&&entries.some(e=>e.role==='assets')){
    text=text.replace(/ 소득과 재산도 아래 기준에 맞아야 해요\.$/,'');
    if(/집이 없어야/.test(text))label='집 소유 조건';
  }
  // Keep the reference year and add percentage points to the base, not to
  // another household category. No combined threshold is implied.
  if(role==='income'){
    text=text.replace(/^(\d{4})년에는 가구원 수가 같은 도시 근로자 가구가 지난해 한 달에 평균 얼마를 벌었는지 봐요\. 그 금액의 (\d+)%가 소득 기준이에요\. 1인 가구는 (\d+)%포인트, 2인 가구는 (\d+)%포인트를 더해요\./,
      (_,year,base,one,two)=>year+'년에는 우리 집과 식구 수가 같은 도시 근로자 가구와 비교해요. 이 가구들이 '+(Number(year)-1)+'년에 한 달 평균 번 돈을 100%로 봐요. 기본 기준은 '+base+'%예요. 1인 가구는 '+(Number(base)+Number(one))+'%, 2인 가구는 '+(Number(base)+Number(two))+'%예요.')
      .replace('100%로 봐요. 기본 기준은 100%예요.','100%로 봐요.')
      .replace(/대학생은 자신과 부모가 버는 돈을 합치고, 세대원인 청년은 자신이 버는 돈만 봐요\./,'대학생은 본인과 부모님의 소득을 더해요. 세대원인 청년은 본인 소득만 봐요.');
  }
  if(role==='assets')text=text.replace(/^(\d+년)에는 세대의 부동산, 자동차, 예금 등 금융 자산과 그 밖의 재산을 모두 더해요\. 여기서 빚을 뺀 금액이 ([\d,억만 ]+원) 이하여야 해요\.$/,'$1에는 같은 세대의 재산을 모두 더하고 빚을 빼요. 남은 금액이 $2을 넘으면 안 돼요.');
  if(role==='vehicle')text=text.replace(/자동차는 한 대당 평가한 금액이 ([\d,]+만 원) 이하여야 해요\. 영업용이 아닌 승용차에만 이 기준을 적용해요\./,'영업용이 아닌 승용차는 한 대당 가격이 $1을 넘으면 안 돼요.')
    .replace(/장애인이 사용하는 차와 국가유공자\(상이 ([\d~]+등급)\)가 몸의 불편을 보완하기 위해 쓰는 차는 제외해요\./,'장애인이 쓰는 차와 국가유공자(상이 $1)가 몸의 불편을 보완하려고 쓰는 차는 제외해요.')
    .replace(/정부나 지방자치단체의 지원을 받아 저공해차를 샀다면, 차 가격에서 그 지원금을 빼고 계산해요\./,'저공해차를 살 때 받은 정부나 지방자치단체의 지원금은 빼고 계산해요.');
  if(role==='duration' && /^최대 거주/.test(label))label='거주 기간';
  if(role==='duration')text=text.replace(/최대 (\d+년)까지 살 수 있어요\./g,'최대 $1이에요.')
    .replace(/최대 (\d+년)까지 살 수 있고, 자녀가 있으면 최대 (\d+년)이에요\./,'최대 $1, 자녀가 있으면 최대 $2이에요.');
  return {...entry,text,label};
}

// Extra explanations live below the brief, never in the evidence/transcript.
// Only use complete affirmative phrases. Qualifications and unknown text pass through.
function explainReadingSentence(s,lead=''){
  const increase=s.match(/^1인 가구는 (\d+)%포인트, 2인 가구는 (\d+)%포인트를 더해요\.$/);
  const base=lead.match(/그 금액의 (\d+)%가 소득 기준이에요\./);
  if(increase && base){
    return increase.slice(1).map((points,i)=>(i+1)+'인 가구는 '+base[1]+'%에 '+points+'%포인트를 더해 '+(Number(base[1])+Number(points))+'%를 적용해요.');
  }
  const rent=s.match(/^집을 빌릴 때 내는 돈은 주변의 비슷한 집에서 내는 금액의 (\d+)~(\d+)% 수준이에요\.$/);
  if(rent && Number(rent[1])<Number(rent[2]) && Number(rent[2])<=100){
    return ['집을 빌려 쓰면서 내는 돈이 임대료예요.',s,
      '계산 예시로 주변의 비슷한 집 임대료를 100만 원이라고 가정해 볼게요. 이 비율을 적용하면 약 '+rent[1]+'만 원에서 '+rent[2]+'만 원 사이예요. 실제로 내는 금액은 집마다 달라요.'];
  }
  if(/^공고에서 같은 세대로 정한 사람도/.test(s))
    return [s,'같은 세대로 보는 사람의 범위는 신청할 주택의 모집공고에 나와 있어요.'];
  if(s==='대학생은 자신과 부모가 버는 돈을 합치고, 세대원인 청년은 자신이 버는 돈만 봐요.')
    return ['대학생으로 신청할 때는 본인 소득에 부모님의 소득도 더해요.',
      '세대원은 한 세대에 속한 사람을 말해요. 청년으로 신청하고 세대원에 해당하면 본인 소득만 계산해요.'];
  if(/^예를 들어 \d+년 \d+인 가구 기준으로 월평균 소득의/.test(s))
    return [s,'가구원 수가 다르면 비교할 금액도 달라져요.'];
  if(s==='정부나 지방자치단체의 지원을 받아 저공해차를 샀다면, 차 가격에서 그 지원금을 빼고 계산해요.')
    return ['저공해차는 공기를 덜 오염시키는 차예요.',s];
  const cap=s.match(/^(.*?)([\d,]+억 [\d,]+만 원|[\d,]+만 원|[\d,]+원|\d+세) (이하|미만|이상|초과)(?:이어야|여야|어야) 해요\.$/);
  if(cap && !/아니|제외|않으면|또는|이거나|~|부터|경우/.test(cap[1])){
    const [,subject,value,op]=cap;
    const ending={'이하':'을 넘으면 안 돼요.','미만':'보다 적어야 해요.','이상':'과 같거나 더 많아야 해요.','초과':'보다 많아야 해요.'};
    const isAge=value.endsWith('세');
    const ageEnding={'이하':'를 넘으면 안 돼요.','미만':'가 되기 전이어야 해요.','이상':'이거나 그보다 나이가 많아야 해요.','초과':'보다 나이가 많아야 해요.'};
    const tail=isAge?ageEnding[op]:ending[op];
    return [subject+value+tail];
  }
  return [s];
}

// Both line extraction and table extraction can describe the same physical
// text. Use the source cell, never topic similarity, to establish identity.
function mergeReadingEvidence(result){
  const narrow=s=>String(s||'').normalize('NFC').replace(/\s+/g,'');
  const single=item=>{
    if(item.scope || item.clauses.length!==1)return null;
    const c=item.clauses[0];
    if(!isPlainClause(c)||c.sources.length!==1||!c.unit_evidence||!c.fact_ids?.length||
      c.exception_context||c.context_ids?.length||c.original_rows?.length||c.source_facts?.length||
      c.direct_sources?.some(id=>id!==c.sources[0]))return null;
    return c;
  };
  const byRef=new Map(),removed=new Set();
  for(const item of result.items){
    const c=single(item);
    if(!c)continue;
    const ref=c.sources[0],passage=result.passages?.[ref];
    if(!passage?.layout_cells?.length||passage.ocr||passage.ambiguous_panel)continue;
    if(!byRef.has(ref))byRef.set(ref,[]);
    byRef.get(ref).push({item,c});
  }
  for(const [ref,candidates] of byRef){
    const cells=result.passages[ref].layout_cells;
    for(const cell of candidates){
      const id=cell.c.fact_ids[0].match(/:cell(\d+)$/);
      if(!id)continue;
      const idx=Number(id[1]),box=cells[idx],whole=narrow(cell.c.unit_evidence);
      if(!box||whole!==narrow(box.text)||!box.bbox)continue;
      const rowLabels=cells.filter(b=>b.bbox&&b.bbox[2]<=box.bbox[0]+1&&
        Math.abs(b.bbox[1]-box.bbox[1])<2&&Math.abs(b.bbox[3]-box.bbox[3])<2).map(b=>narrow(b.text));
      for(const {item,c} of candidates){
        if(removed.has(item)||c.kind!==cell.c.kind)continue;
        let line=narrow(c.unit_evidence);
        // A label-only cell contributes a heading, not a second checklist.
        if(rowLabels.includes(line)&&narrow(cell.item.heading).startsWith(line)&&
           c.fact_ids.length===1&&/:cell\d+$/.test(c.fact_ids[0])&&
           /서류$/.test(line)&&/서류 항목이 있어요\.$/.test(c.text)&&!/[0-9]|제외|필요|만 |경우|않|없/.test(c.text)){
          cell.c.fact_ids.push(...c.fact_ids);
          removed.add(item);
          continue;
        }
        if(!c.fact_ids.every(f=>/:u\d+$/.test(f)))continue;
        for(const label of rowLabels){
          if(label && narrow(cell.item.heading).includes(label) && narrow(item.heading).includes(label)
            && narrow(c.unit_evidence.split('\n').at(-1))===label)line=line.slice(0,-label.length);
        }
        // A merged row label may have been interleaved in the middle of
        // a multi-line list by the text extractor.
        for(const label of rowLabels){
          if(!label||!narrow(item.heading).includes(label)||!narrow(cell.item.heading).includes(label))continue;
          const parts=c.unit_evidence.split('\n').map(narrow);
          const prefixes=parts.map(s=>s.match(/^[가-힣]+(?=[➀-➉①-⑳❶-❿]|$)/)?.[0]||'');
          if(prefixes.join('')===label)line=parts.map((s,i)=>s.slice(prefixes[i].length)).join('');
        }
        if(line.length<6||!whole.includes(line)||cells.filter(b=>narrow(b.text).includes(line)).length!==1)continue;
        // Mismatched scopes, changed cutoffs, negation or omitted terms:
        // keep both renderings so a more detailed row is never silently lost.
        if(/우대|가산|우선/.test(item.heading)!==/우대|가산|우선/.test(cell.item.heading))continue;
        const anchors=s=>s.match(/\d+(?:[,.]\d+)*\s*(?:%|원|세|명|일|시|월|년|부)?|이상|이하|미만|초과|제외|한정|금지|필수|아니|않|없|불가|못|단,|다만|또는|그리고|[가-힣]{2,}만(?=\s)/g)?.map(narrow)||[];
        const retained=anchors(cell.c.text);
        if(anchors(c.text).some(t=>!retained.includes(t)))continue;
        const words=c.text.match(/[가-힣a-zA-Z]{2,}/g)||[];
        if(words.length<2||words.filter(w=>cell.c.text.includes(w)).length/words.length<.72)continue;
        cell.c.fact_ids=[...new Set([...cell.c.fact_ids,...c.fact_ids])];
        cell.c.reading_notes=[...(cell.c.reading_notes||[]),...(c.reading_notes||[])];
        removed.add(item);
      }
    }
  }
  if(!removed.size)return result;
  const items=result.items.filter(item=>!removed.has(item));
  const ids=new Set(items.map(i=>i.group));
  return {...result,items,sections:result.sections.filter(s=>ids.has(s.id))};
}

// Determine the job of a whole, source-backed clause before comparing its
// relevance with other clauses. A submission requirement is not a channel.
function briefEvidence(rows,picked){
  const key=s=>(s||'').replace(/\s+/g,'');
  const pointer=s=>/(?:다음|아래|뒤의|다른)\s*(?:항목|내용|목록|표|부분|장|쪽|과 같)|(?:항목|목록)에 (?:안내|적혀|나와)|다음과 같/.test(s)
    && !/\d|@|https?:|[가-힣]{2,}(?:증명서|확인서|신청서|지원서|동의서|등본)/.test(s);
  const documents=/신청서|지원서|증명서|동의서|계획서|확인서|추천서|증빙|등본|초본|사본|신분증|영수증|진단서|신고서|통장|증서|수료증|이력서|자격증|구비서류/;
  const conditional=/면제|불필요|생략|제외|않아도|내지 않아|대신|있는 경우|없는 경우|해당자|해당하는|사람만|경우에만|때만|대상만|인 경우|한해|필요한 경우|없으면|있으면|추가로/;
  const channel=/[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|https?:\/\/|우편|직접 찾아|방문|온라인|인터넷|우체국|팩스|전자우편|이메일|누리집|홈페이지|사이트|전화로|모바일|행정복지센터|주민센터/;
  const prohibited=/신청할 수 없|신청하지 않|신청은 불가|접수할 수 없|접수하지 않|접수 불가|신청 불가|취소|선정 포기|철회|회수|결과 발표|선정 결과/;
  const methodHead=/^(?:(?:신청|접수|등록|신고|지원|제출|참여|추천)(?:및|과|와|[·ㆍ/])?){1,3}(?:하는)?(?:방법|방식|경로|절차|처)$/;
  const listHead=/^(?:신청시|접수시|방문시|제출할|공통)?(?:제출|신청|준비|구비|필수|필요|첨부|증빙)?(?:서류|준비물|준비할것)(?:목록|종류|안내|내역|일람)?$/;
  const methods=[],lists=[],qualifications=[],exceptions=[],restrictions=[],logistics=[],instructions=[];
  const proofOnly=s=>/서류|증빙|증명서|확인서|영수증|추천서|사본|초본|등본/.test(s)&&
    /제출|첨부|내면|내야|발급|갖춰|적어/.test(s)&& !/신청할 수|신청 자격|지원 대상|지원받을 수|자격이 있/.test(s);
  const safeRows=rows.filter(r=>!r.purpose||['application','general'].includes(r.purpose));
  if(!safeRows.length)return;
  const entries=new Map(rows.map(r=>[r.row,r]));
  for(const [role,e] of picked){
    if(!safeRows.includes(entries.get(e.row)))continue;
    if(role==='who' && proofOnly(e.text)){picked.delete(role);continue}
    if(pointer(e.text)||role==='how' && documents.test(e.text)&&!channel.test(e.text)&&
      (conditional.test(e.text)||/제출해요|제출해야|첨부해요/.test(e.text)))picked.delete(role);
  }
  for(const [pos,{clause:c,heading,row,purpose}] of rows.entries()){
    if(purpose && !['application','general'].includes(purpose))continue;
    if(!c.text||!row.closest('.reading-row')?.querySelector('.row-source'))continue;
    if(c.state==='source_only' && c.sourceGroup){
      picked.set('source-'+pos,{row,role:'route',label:c.sourceGroup.label,text:c.sourceGroup.summary});
      continue;
    }
    // Linked exceptions must travel with the rule. Do not extract a sentence
    // from it or drop it solely because an exception is present.
    if(!isPlainClause(c)&&!(c.linked_rule&&isPlainClause({...c,linked_rule:false})))continue;
    if(c.exception_context && !c.linked_rule)continue;
    const h=key(heading),text=c.text.trim(),t=key(text);
    if(pointer(text)||!/[.!?]$/.test(text)||text.length>420)continue;
    const candidate={row,text,pos,heading,source:c.sources[0]};
    if(/(?:작성|첨부|링크제출|파일형식|제출형식|파일제목|파일명)$/.test(h)&&
      /첨부|파일로|본문에|파일 (?:이름|제목)/.test(text)&&!prohibited.test(text)&&!conditional.test(text))
      instructions.push({...candidate,role:'attachment',label:heading});
    const rule=conditional.test(text)&&documents.test(text)&&/제출|발급|첨부|내야|내지|생략|필요|준비/.test(text);
    if(rule && !listHead.test(h) && !/공통|목록|항목|서류안내/.test(h) &&
       !/통보|수령|발표|결과|대상자선정/.test(h))exceptions.push(candidate);
    if(/^(?:신청|접수|제출)(?:장소|처)(?:(?:와|및|과)문의처)?$/.test(h)
       && /주소|센터|사무|본관|담당|층|[가-힣]로 \d|[가-힣]길 \d/.test(text))
      logistics.push({...candidate,role:'place',label:'접수처'});
    if(/^(?:등기)?(?:방문|우편|온라인|현장|인터넷|팩스|이메일)(?:접수|제출|신청|발송)?(?:시간|기한|마감|마감기준|유의사항)$/.test(h)&&/까지|시|제외|인정|일|도착|소인/.test(text))
      logistics.push({...candidate,role:'window',label:heading});
    const named=h.match(/^(온라인|인터넷|모바일|방문|현장|등기우편|우편|이메일|전자우편|팩스|전화)(?:신청|접수|제출)(?:방법|절차|(?:과|및|시)(?:제출|필요|준비)?서류)?$/)?.[1];
    if(channel.test(text)&&!prohibited.test(text)&&(!rule||named&&/신청할 수|접수할 수/.test(text))&&
      !/문의|상담|설문|확인방법|결과|변경|취소|발표|우대|제외|작성요령/.test(h)&&
      /신청|접수|제출|신고|등록|지원서/.test(text)&&
      (named||methodHead.test(h)||/접수방법|신청방법|제출방법/.test(h)||/@|https?:/.test(text))){
      const score=(methodHead.test(h)?5:0)+(/@|https?:/.test(text)?4:0)+(/접수|신청/.test(text)?2:0);
      methods.push({...candidate,score,named});
    }
    if(listHead.test(h)&&documents.test(t)&&(!rule||/[,、·]/.test(t))&&!/우대|선택|추가|해당자/.test(h)){
      lists.push({...candidate,score:(t.match(new RegExp(documents.source,'g'))||[]).length});
    }
    if(/^(?:필수|기본|공통|신청|지원|참여|입주|모집|이용|응모|선발|접수)*(?:자격|요건|조건|자격요건|대상자격)$/.test(h) &&
       !/우대|우선|가산|제외|불가|예시/.test(heading)&&/해야|가능|이상|이하|할 수|대상|해당|갖춰/.test(text)){
      qualifications.push(candidate);
    }
    if(/개별신청|직접신청|추천신청|대리신청/.test(h)&&/신청|접수/.test(text)&&
      !/우대|가산|서류|결과|통보|확인서|추천서/.test(h)&&!proofOnly(text))restrictions.push(candidate);
  }
  const top=items=>items.slice().sort((a,b)=>b.score-a.score||a.pos-b.pos)[0];
  const method=top(methods),list=top(lists);
  if(method && !/자동으로|신청하지 않아도|따로 신청/.test(picked.get('how')?.text||'')){
    const routes=methods.filter(m=>m.named&&(m.source===method.source||Math.abs(m.pos-method.pos)<=3));
    const simpleList=routes.length>1&&routes.every(m=>method.text.includes(m.named))&&
      !/@|https?:|\d|제외|한해|필수|대신|만 가능/.test(method.text);
    const chosen=method.named||simpleList?routes:[method];
    chosen.forEach((m,i)=>picked.set(i?'how'+i:'how',{...m,label:m.named?m.heading:m.heading.includes('신고')?'신고 방법':'접수 방법',role:'how'}));
    for(const info of logistics){
      if(!chosen.some(m=>(info.source===m.source||Math.abs(info.pos-m.pos)<=4)&&
        (info.role==='place'||['방문','우편','현장','온라인','이메일','팩스','인터넷'].some(w=>info.heading.includes(w)&&m.text.includes(w)))))continue;
      picked.set(info.role==='place'?'place':'window'+info.pos,info);
    }
    if(chosen.length===1&&/@|이메일|전자우편|온라인|누리집|홈페이지/.test(method.text)){
      for(const entry of instructions){
        if(entry.pos>method.pos&&entry.pos-method.pos<=8&&!methods.some(m=>m.pos>method.pos&&m.pos<entry.pos))
          picked.set('attachment'+entry.pos,entry);
      }
    }
    const phone=s=>s?.match(/0\d{1,2}-\d{3,4}-\d{4}/)?.[0];
    const tel=phone(picked.get('place')?.text);
    if(tel&&phone(picked.get('contact')?.text)===tel&&
      picked.get('contact').text.split(tel).length===2&&!/다른|또는|시간|시부터|@|팩스/.test(picked.get('contact').text))picked.delete('contact');
  }
  const common=qualifications.filter(e=>/^공통/.test(e.heading));
  if(qualifications.length===1||common.length===1){
    const q=common[0]||qualifications[0],who=picked.get('who');
    const same=who && rows.find(x=>x.row===who.row)?.clause.sources.includes(q.source);
    if(!who||same||who.row===q.row||/^공통/.test(q.heading))
      picked.set('who',{...q,role:'who',label:/^공통/.test(q.heading)?q.heading:'대상과 조건'});
    else if(!picked.has('eligibility'))picked.set('eligibility',{...q,role:'eligibility',label:'필요한 조건'});
  }
  if(list){
    const terms=list.text.match(new RegExp('[가-힣]*?(?:'+documents.source+')','g'))||[];
    const connected=exceptions.filter(e=>e.row!==list.row && terms.some(n=>key(e.text).includes(n))
      && Math.abs(e.pos-list.pos)<=5 && !lists.some(l=>l!==list&&Math.abs(l.pos-e.pos)<Math.abs(list.pos-e.pos)));
    picked.set('bring',{...list,label:/공통/.test(list.heading)?'공통 서류':'제출 서류',role:'bring'});
    // An exception for a named document belongs next to the list. Do not
    // mistake unrelated supporting evidence in another category for it.
    if(connected.length && !/공통/.test(list.heading)){
      const field=picked.get('bring');
      field.label='서류 목록';
      if(/^[^.!?]+(?:을|를) 제출해요\.$/.test(field.text))field.text=field.text.replace(/(?:을|를) 제출해요\.$/,'');
    }
    connected.forEach((e,i)=>picked.set('bringRule'+i,{...e,label:'서류별 조건',role:'bringRule'}));
  }
  if(method && restrictions.length && restrictions.length<=4 && ![...picked.values()].some(e=>e.role==='route')){
    restrictions.filter(e=>e.row!==method.row).forEach((e,i)=>picked.set('route'+i,{...e,role:'route',label:e.heading}));
  }
}

// When a whole set of alternatives has no explanation, preserve the exact
// source and every branch. Do not turn the first branch into a general rule.
function insertSourceGroups(result){
  if(!result.issues?.length||!result.sections?.length||!result.passages)return result;
  const items=result.items.slice(),sections=result.sections.slice();
  const normalize=t=>t.replace(/\s/g,'');
  for(const [index,issue] of (result.issues||[]).entries()){
    if(issue.code!=='unit_coverage'||issue.sources?.length!==1||!issue.source_excerpt||/:q\d+$/.test(issue.unit_id||''))continue;
    const ref=issue.sources[0],p=result.passages[ref],text=issue.source_excerpt.trim();
    if(!p?.text||p.ocr||p.ambiguous_panel||p.incomplete_extraction||!normalize(p.text).includes(normalize(text)))continue;
    const lines=text.split('\n').map(l=>l.trim()).filter(Boolean);
    const label=lines[0].replace(/^[□○■※\s]+/,'');
    if(!/^(?:신청|접수|참여|제출|등록|지원|추천)(?:\s*(?:방법|경로|방식|자격|조건|대상|구분|서류))$/.test(label))continue;
    const marked=lines.slice(1).filter(l=>/^[❶-❿①-⑳]|^\d+[.)]\s/.test(l));
    if(marked.length<2||marked.length>8||marked.some(l=>l.length>65)||!/(불가|제외|예외|한정|필수|대신|직접|개별|대리|추천|경우|대상|자격)/.test(text))continue;
    const before=items.findIndex(i=>i.clauses.some(c=>c.sources?.includes(ref)&&c.unit_evidence&&
      normalize(p.text).indexOf(normalize(c.unit_evidence))>normalize(p.text).indexOf(normalize(text))));
    if(items.some(i=>i.clauses.some(c=>c.sources?.includes(ref)&&['generated','source_only'].includes(c.state)&&c.unit_evidence&&normalize(c.unit_evidence).includes(normalize(text)))))continue;
    const group='untranslated-'+index,heading=label+' (원문)';
    const summary=marked.join('\n')+(lines.length>marked.length+1?'\n아래에서 유형별 원문을 볼 수 있어요.':'');
    const clause={text,kind:'원문',state:'source_only',sourceGroup:{label:heading,summary},unit_evidence:text,
      sources:[ref],direct_sources:[ref],reading_notes:[]};
    const anchor=before>=0?before:items.findLastIndex(i=>i.clauses.some(c=>c.sources?.includes(ref)));
    if(anchor<0)continue;
    const at=sections.findIndex(s=>s.id===items[anchor].group);
    if(at<0)continue;
    const offset=before<0?1:0;
    sections.splice(at+offset,0,{id:group,title:heading});
    items.splice(anchor+offset,0,{group,heading,scope:'',topic:'document',clauses:[clause]});
  }
  return {...result,items,sections};
}
