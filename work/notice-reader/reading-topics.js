// Organise verified clauses for reading, after source reconciliation. The API
// response stays atomic so errors can still be traced to individual source IDs.
const readingTopics=(()=>{
  const compact=s=>String(s||'').replace(/\s/g,'');
  const uniq=a=>[...new Set(a)];
  const refs=c=>c.relatedSources||c.direct_sources?.length&&c.direct_sources||c.sources||[];
  const split=t=>t.split(/(?<=[요다죠][.!?])\s+|\n+/).filter(Boolean);
  const safe=c=>c.state==='generated'&&c.sources?.length&&!c.scope&&!c.contextScope&&!c.coverage_warning&&!c.checks?.length&&!c.missing_explanation&&!c.review_failure&&!c.meaning_uncertainty;
  const plain=c=>safe(c)&&!c.linked_rule&&!c.exception_context&&!c.contextFields&&!c.details?.length&&!c.reading_structure?.details?.length&&!c.semantic_blocks?.length&&!c.table_rows?.length&&(!c.relation||c.relation==='plain');
  const simpleText=(c,text)=>{
    if(c.text===text)return;
    c.text=text;delete c.originalExplanation;
    if(c.reading_structure)c.reading_structure={...c.reading_structure,lead:text};
  };
  const sections={
    overview:'모집 내용과 일정',who:'지원 자격과 우대 조건',apply:'신청 방법',papers:'준비서류와 작성 방법',review:'선발 방법',
    work:'활동 내용과 혜택',caution:'주의사항과 문의처',support:'받을 수 있는 지원',use:'이용 방법과 기간',
    due:'금액과 납부 기한',pay:'납부 방법',late:'기한을 넘겼을 때',grounds:'처분 내용과 이유',response:'대응 방법과 기한',
    danger:'위험한 상황과 영향 범위',safety:'안전을 위해 해야 할 일',time:'일정과 장소',info:'안내 내용',other:'함께 확인할 내용'
  };
  const orders={
    recruitment:['overview','who','apply','papers','review','work','support','use','other','caution'],
    application:['support','who','time','apply','papers','review','use','other','caution'],
    benefit:['support','who','use','time','apply','papers','other','caution'],
    warning:['danger','time','safety','response','other','caution'],
    payment:['due','pay','late','response','other','caution'],
    decision:['grounds','response','time','papers','other','caution'],
    form:['info','papers','apply','time','other','caution'],
    general:['info','time','who','apply','papers','use','other','caution']
  };
  function category(h,t,purpose,previous){
    const k=compact(h),s=compact(t),all=k+' '+s;
    if(/^(문의|연락처|상담|전화번호)|문의(시간|처|방법|전화|창구)?$/.test(k)&&!/(신청|접수)방법/.test(k))return ['caution','문의할 곳'];
    if(previous&&/^(?:이때|다만|단,|이 경우|또는 |그중|위의 |이러한 |이 기간|이 기준|앞서 )/.test(t))return previous;
    if(purpose==='warning'){
      if(/위험(지역|구역|범위|구간)|피해(지역|범위)/.test(k))return ['danger',''];
      if(/신고|대피소|도움요청|피해시|피해를입/.test(k))return ['response',''];
      if(/기간|일정|시간|지역|구역|구간|위치/.test(k))return ['time',''];
      if(/예시|사칭문자|사례/.test(k))return ['danger','피해 사례'];
      if(/금지|수칙|대피|주의사항|예방|행동요령|마세요|하세요|해야해요/.test(all))return ['safety',''];
      return ['danger',''];
    }
    if(purpose==='payment'||purpose==='decision'){
      if(/이의|불복|심판|의견제출|소명|구제|청구기한/.test(all))return ['response',''];
      if(purpose==='decision'){
        if(/제출|요청|신청|열람|방문/.test(k))return ['response',''];
        if(/처분|송달|이유|사유|대상|효력|통지|명령|결정/.test(k))return ['grounds',''];
      }else{
        if(/연체|체납|기한후|지연|가산|미납|독촉/.test(k))return ['late',''];
        if(/방법|납부장소|이체|은행|카드|계좌|납부처|창구/.test(k))return ['pay',''];
        if(/세액|요금|금액|기한|납기|과세|납부|할인|감면/.test(k))return ['due',''];
      }
    }
    if(/선정제외|해촉|취소사유|자격상실|활동중단|지급중지/.test(all))return ['caution',purpose==='recruitment'?'선정 제외와 활동 중단':'자격 상실과 취소 조건'];
    if(/수료기준|수료인정|활동혜택|활동비|활동증서|활동물품|행사참석|식참석자|회참석자|역량강화교육/.test(k))return ['work','활동 혜택과 수료 조건'];
    if(/활동내용|홍보활동|행사참여|행사안내참여|캠페인|모니터링|주요업무|담당업무|수행업무/.test(k))return ['work','하는 일'];
    if(/발표|합격자공개|결과안내|선발인원|모집인원|모집규모|모집목적|모집개요|활동기간|일정변경/.test(k))return [purpose==='recruitment'?'overview':'time',''];
    if(/작성시유의|파일제목|파일명|첨부파일|작성요령|작성방법|지원서작성|신청서작성|기재방법/.test(k))return ['papers','작성할 때'];
    if(/제출서류|구비서류|준비서류|준비물|첨부서류|증빙서류|확인서제출|서류목록|(?:서|증|본|서류)제출대상/.test(k))return ['papers','준비할 서류'];
    if(/서식다운로드|양식다운로드|서식안내/.test(k)||(/누리집|홈페이지|채널/.test(k)||previous?.[1]==='서식 받는 곳')&&/들어가|내려받|선택해요|다운로드/.test(t))return ['papers','서식 받는 곳'];
    if(/심사|동점자|평가주체|평가내용|선발기준|점수에따른|이력확인|기본항목확인|선정방법|전형/.test(k)||/^주요안내$/.test(k)&&/심사해요|평가해요/.test(s))return ['review',''];
    if(/우대|가점|우선순위/.test(k))return ['who','우대 조건'];
    if(/지원자격|신청자격|필수자격|참가자격|모집대상|공개.{0,8}계정|지원대상|신청대상|이용대상|참여대상|연령기준|대상자격/.test(k))return ['who','필수 조건'];
    if(/소득기준|재산기준|가구기준|거주조건|무주택|나이기준|나이제한/.test(k))return ['who',h];
    if(/신청제외|지원제외|제외대상|신청제한/.test(k))return ['who','제외되는 경우'];
    if(/접수기간|신청기간|모집기간|신청기한|접수기한|접수마감|신청일시|모집일정/.test(k))return [purpose==='recruitment'?'overview':'time',''];
    if(/접수방법|신청방법|신청절차|신청이메일|신청주소|링크제출|접수처|신청장소|접수장소|신청경로|제출방법|지원방법|신청사이트/.test(k)||/@/.test(t)&&/접수|신청|보내/.test(t))return ['apply',''];
    if(/혜택|지원금|지원내용|지원규모|급여액|지원한도|지원액|지원항목|지급금액/.test(k))return ['support',''];
    if(/이용방법|이용기간|사용기간|사용처|사용방법|이용시간|이용료/.test(k))return ['use',''];
    if(/주의|유의|위반|금지|처벌|과태료/.test(k))return ['caution','주의할 점'];
    if(/일정|일시|시작일|시간|마감|기한|행사장소|교육기간/.test(k))return ['time',''];
    if(/취지|목적|주요내용|제도소개|개요/.test(k))return [purpose==='recruitment'?'overview':'info',''];
    if(purpose==='recruitment'&&/공고예요[.]$/.test(t))return ['overview',''];
    return ['other',h];
  }
  function noise(h,t,title){
    const k=compact(h),v=compact(t);
    if(/^(?:공고번호|문서번호|고시번호|공고자|발행자|발신기관|작성기관)$/.test(k)&&/^(?:.{1,35}(?:호예요|호입니다|공고했어요|발행했어요|발표했어요|시장이에요|장관이에요)\.)$/.test(v)&&!/(기한|까지|목적|접수|신청|경우|의무|제출|제외)/.test(v))return 'metadata';
    if(compact(title).length>=7&&[compact(title)+'예요.',compact(title)+'이에요.',compact(title)+'입니다.'].includes(v))return 'title';
    if(/\d|@|경우|예외|없|제외|까지|이내|%|의무|금지|해야|않|불가|필수|마감|변경|신청할수|동의|모두해당|하나이상|중하나/.test(v))return '';
    if(/^(?:시민)?여러분의(?:많은)?참여를(?:부탁드려요|바라요|기대해요)[.]$|^(?:감사합니다|고맙습니다)[.!]?$/.test(v))return 'greeting';
    if(v===k&&/안내|목록|기준|방법|내용|종류|서류|혜택/.test(k))return 'heading';
    if(/^(?:지원|신청|접수)은다음안내에따라해요\.$|(?:다음항목에(?:나와|안내돼|적혀)있어요|다음과같아요|다음채널에서내려받을수있어요)\.$/.test(v))return 'pointer';
    return '';
  }
  function mergeInto(a,b){
    a.fact_ids=uniq([...(a.fact_ids||[]),...(b.fact_ids||[])]);
    a.relatedSources=uniq([...refs(a),...refs(b)]);
    a.reading_notes=[...(a.reading_notes||[]),...(b.reading_notes||[])].filter((n,i,list)=>list.findIndex(x=>x.term===n.term&&x.explanation===n.explanation)===i);
  }
  function covered(part,whole){
    const a=part.c,b=whole.c;
    if(!plain(a)||!plain(b)||a.sources.length!==1||b.sources.length!==1||a.sources[0]!==b.sources[0]||part.scope!==whole.scope||part.key!==whole.key||part.sub!==whole.sub||a.kind!==b.kind)return false;
    if(a.text===b.text&&a.unit_evidence&&compact(a.unit_evidence)===compact(b.unit_evidence))return true;
    // A table cell may already contain a complete enumerated list, including
    // the line extracted independently. Do not match by fuzzy topic similarity.
    if(!b.fact_ids?.some(id=>/:cell\d+$/.test(id))||!a.unit_evidence||!b.unit_evidence||a.context_ids?.length)return false;
    const needle=compact(a.unit_evidence).replace(/우대$/,'');
    if(needle.length<9||!compact(b.unit_evidence).includes(needle)||!/[①-⑳※]/.test(needle))return false;
    const nums=s=>s.match(/\d+(?:[,.]\d+)*(?:%|세|원|년|월|일|시|명)?/g)||[];
    if(!nums(a.text).every(v=>nums(b.text).includes(v)))return false;
    if(/제외|않|예외|불가|금지|다만|이하|미만|초과/.test(a.text)&&!compact(b.text).includes(compact(a.text)))return false;
    const words=a.text.match(/[가-힣]{2,}|[A-Za-z]{2,}/g)||[];
    const stems=words.map(w=>w.replace(/(이어야|있으면|있어도|이거나|이나|이나요|거나|하고|이며|을|를|은|는|과|와|이|가)$/,'')).filter(w=>w.length>=2&&!/^(해요|해야|있어|하고|있으면|있어도)$/.test(w));
    return stems.length>=2&&stems.every(w=>compact(b.text).includes(w)||w==='공공기관'&&b.text.includes('공기관'));
  }
  // Rewrite only complete, grounded constructions. Keep legal thresholds and
  // the qualifying scope in the same paragraph. Never simplify an unclear cell.
  function wording(c){
    if(!plain(c))return;
    let text=c.text;
    const resident=text.match(/^(.+?)에 관심 있는 ([가-힣]{2,6})시민이어야 하고, 성인이면서 만 (\d+)세 이상이어야 해요\. (.+?) 등을 통해 ([가-힣]{2,6}) 생활권에 속해도 돼요\./);
    if(resident&&resident[2]===resident[5]&&resident[4].startsWith(resident[2]+'에 있는 ')&&
       compact(c.unit_evidence).includes(resident[2]+'생활권자가능')){
      const [,interest,city,age,activity]=resident;
      text='만 '+age+'세 이상의 성인으로 '+interest+'에 관심이 있어야 해요. '+city+'시민이거나, '+activity+' 등으로 '+city+'에서 생활하는 사람이면 돼요.'+text.slice(resident[0].length);
    }
    text=text.replace(/공개 계정을 보유해야 해요\./g,'다른 사람도 볼 수 있는 공개 계정이 있어야 해요.')
      .replace(/활동 이력이 있으면 우대해요\./g,'활동 경험이 있으면 선발할 때 유리해요.')
      .replace(/활동 이력이 있어도 우대해요\./g,'활동 경험도 선발할 때 유리해요.')
      .replace(/선정에서 제외하거나 (?:활동 중 )?해촉할 수 있어요\./g,'선발하지 않거나 활동 중에 그만두게 할 수 있어요.');
    simpleText(c,text);
  }
  function prepare(result,purpose){
    if(!result.passages||!result.items?.length||result.topical||result.guideOnly)return result;
    const draft=[],omitted=[...(result.omitted||[])],dates=[],byGroup=new Map((result.sections||[]).map(s=>[s.id,s.title]));
    let last;
    for(const item of result.items){
      const h=item.heading||byGroup.get(item.group)||'';
      for(const original of item.clauses){
        const c={...original,topicHeading:h};
        if(!c.text||!safe(c)||item.scope||c.table_rows?.length||c.contextFields){
          draft.push({key:'keep',item,c,h});last=null;continue;
        }
        const issue=plain(c)&&noise(h,c.text,result.title);
        if(issue){omitted.push({ids:c.fact_ids||[],sources:c.sources,reason:issue});continue}
        if(/^(공고|게시) 날짜$|^공고일$/.test(h)&&/^\d{4}년 \d+월 \d+일에 공고했어요\.$/.test(c.text))dates.push(c);
        let [key,sub]=category(h,c.text,purpose,last);
        // Keep qualifying titles when the text itself does not name the
        // applicable population, channel, territory or stage of a process.
        const type=h.match(/^(.{1,24}) (?:지원 대상|이용 대상|신청 자격|신청 기간|접수 기간|제출 서류|지원 금액|납부 기한|지급 조건|자격 요건|신청 방법|접수 방법|이용 기간)$/);
        if(type&&!compact(c.text).includes(compact(type[1])))sub=h;
        if(/^(예외|단서)$/.test(h)&&last)[key,sub]=last;
        draft.push({key,sub,h,c,item,scope:item.scope||''});last=[key,sub];
      }
    }
    if(draft.length<2)return result;
    const rows=[],buckets=new Map();
    for(const r of draft){
      if(r.key==='keep'){rows.push(r);continue}
      const bucket=buckets.get(r.c.sources[0])||[];
      bucket.push(r);buckets.set(r.c.sources[0],bucket);
    }
    const removed=new Set();
    for(const bucket of buckets.values()){
      for(const r of bucket){
        if(removed.has(r))continue;
        const other=bucket.find(v=>v!==r&&!removed.has(v)&&v.c.text.length>=r.c.text.length&&covered(r,v));
        if(other){mergeInto(other.c,r.c);removed.add(r)}
      }
    }
    if(dates.length===1){
      const date=dates[0],start=date.text.split('에 공고')[0];
      const target=draft.find(r=>r.key!=='keep'&&/^공고일(?:로)?부터/.test(r.c.text)&&r.c.sources[0]&&result.passages[r.c.sources[0]]?.page===result.passages[date.sources[0]]?.page);
      if(target&&plain(target.c)){
        simpleText(target.c,target.c.text.replace(/^공고일(?:로)?부터/,start+'부터'));
        mergeInto(target.c,date);removed.add(draft.find(r=>r.c===date));
      }
    }
    const live=draft.filter(r=>!removed.has(r));
    for(const r of live)if(r.key!=='keep')wording(r.c);
    const semantic=live.filter(r=>!['keep','other'].includes(r.key));
    // Don't reorder a table, a scoped guide, or a procedure with unknown steps.
    const canGroup=semantic.length>=3&&semantic.length>=live.filter(r=>r.key!=='keep').length*.45&&
      !live.some(r=>r.key==='keep'&&r.c.state==='generated'&&(r.item.scope||r.c.table_rows?.length||r.c.contextScope))&&
      !['accounting','rules','reply'].includes(purpose);
    if(!canGroup){
      if(!omitted.length&&!removed.size)return result;
      const items=result.items.map(i=>({...i,clauses:live.filter(r=>r.item===i).map(r=>r.c)})).filter(i=>i.clauses.length);
      return items.length?{...result,items,sections:result.sections.filter(s=>items.some(i=>i.group===s.id)),omitted}:result;
    }
    const groupMap=new Map(),order=orders[purpose]||orders.general;
    const byKey=k=>groupMap.get(k)||[];
    for(const r of live){
      if(r.key==='keep')continue;
      const group=byKey(r.key);group.push(r);groupMap.set(r.key,group);
    }
    const output=[],items=[];
    const names={...sections};
    if(purpose!=='recruitment'){names.who='대상과 조건';names.review='심사와 결과';names.work='활동과 혜택'}
    if(purpose==='decision')names.time='날짜와 장소';
    if(purpose==='warning')names.response='신고와 도움 요청';
    for(const k of uniq([...order,...groupMap.keys()])){
      const members=byKey(k);if(!members.length)continue;
      const title=names[k],id='read-'+k;
      const rank={papers:['준비할 서류','작성할 때','서식 받는 곳'],work:['하는 일','활동 혜택과 수료 조건'],who:['필수 조건','제외되는 경우','우대 조건']}[k];
      if(rank&&members.every(r=>rank.includes(r.sub))&&!members.some(r=>/^(다만|단,|이 경우|위의|그 밖에|또는|이때)/.test(r.c.text)))
        members.sort((a,b)=>rank.indexOf(a.sub)-rank.indexOf(b.sub));
      if(k==='papers')qualifyPapers(members);
      if(k==='caution')factorConsequences(members);
      output.push({id,title});
      let current;
      for(const {sub,c,h} of members){
        c.readingTopic=k;c.subtopic=sub;
        const heading=k==='other'?(sub||title):title;
        if(sub&&heading!==sub&&current?.clauses.at(-1)?.subtopic!==sub)c.topicLabel=sub;

        if(!current||current.heading!==heading||current.clauses.length>=12||current.clauses.reduce((n,v)=>n+v.text.length,0)+c.text.length>780){
          current={group:id,heading,scope:'',topic:'document',together:true,clauses:[]};items.push(current);
        }
        current.clauses.push(c);
      }
    }
    // Leave unresolved items and literal excerpts intact, with their own headings.
    for(const item of result.items){
      const clauses=rows.filter(r=>r.item===item).map(r=>r.c);
      if(!clauses.length)continue;
      if(!output.some(s=>s.id===item.group))output.push({id:item.group,title:byGroup.get(item.group)||item.heading});
      items.push({...item,clauses});
    }
    // Every fact must be accounted for, including non-instructional metadata.
    const ids=arr=>arr.flatMap(i=>i.clauses.flatMap(c=>c.fact_ids||[]));
    const accounted=new Set([...ids(items),...omitted.flatMap(v=>v.ids)]);
    if(ids(result.items).some(id=>!accounted.has(id)))return result;
    return {...result,items,sections:output,topical:true,omitted};
  }
  function factorConsequences(members){
    const repeated=new Map();
    for(const r of members){
      if(!plain(r.c)||r.sub!=='선정 제외와 활동 중단'||r.c.text.startsWith('다음 항목에'))continue;
      const m=r.c.text.match(/^([^.!?]{6,110}(?:하면|경우|쓰면|두면|받으면|내면|되면)) (선발하지 않거나 활동 중에 그만두게 할 수 있어요\.)$/);
      if(!m)continue;
      if(!repeated.has(m[2]))repeated.set(m[2],[]);
      repeated.get(m[2]).push([r,m[1]]);
    }
    for(const [outcome,parts] of repeated){
      if(parts.length<3)continue;
      const at=members.indexOf(parts[0][0]);
      if(!parts.every(([r],j)=>members[at+j]===r))continue;
      const lead=members[at-1]?.c;
      if(!lead||!plain(lead)||lead.text!=='다음 항목에 해당하면 '+outcome)continue;
      simpleText(lead,'다음 중 한 가지에 해당하면 '+outcome);
      for(const [r,condition] of parts){
        const phrase=condition.replace(/하면$/,'하는 경우').replace(/내면$/,'내는 경우').replace(/되면$/,'되는 경우').replace(/두면$/,'두는 경우').replace(/쓰면$/,'쓰는 경우').replace(/받으면$/,'받는 경우');
        simpleText(r.c,phrase);r.c.topicBullet=true;
      }
    }
  }
  // Only separate an exactly named attachment under one explicit condition.
  function qualifyPapers(group){
    for(const r of group){
      const c=r.c;
      if(!plain(c)||r.sub!=='준비할 서류')continue;
      const list=c.text.match(/^([^.!?]{2,160}, [^.!?]{2,160})[을를] 제출해요\.$/);
      if(!list)continue;
      const names=list[1].split(', ');
      if(names.length<2||names.some(n=>!/^[가-힣A-Za-z ·ㆍ]+(?:서|증|본|부|장|표|서류)$/.test(n)))continue;
      const matches=group.filter(v=>v!==r&&plain(v.c)&&v.sub===r.sub&&v.c.sources[0].split('.')[0]===c.sources[0].split('.')[0]&&
        /(?:사람|경우|대상자|신청자)만 /.test(v.c.text)&&names.some(n=>v.c.text.includes('만 '+n+'를 제출')||v.c.text.includes('만 '+n+'을 제출')));
      if(matches.length!==1||group.filter(v=>v.c.text.match(/, .+[,가-힣] 제출해요\.$/)).length>1)continue;
      const condition=matches[0].c;
      const common=names.filter(n=>!condition.text.includes('만 '+n));
      if(common.length!==names.length-1)continue;
      const last=common.at(-1).at(-1),particle=(last.charCodeAt(0)-44032)%28?'을':'를';
      simpleText(c,common.join(', ')+particle+' 제출해요.');
      c.relatedSources=uniq([...refs(c),...refs(condition)]);
      c.paperCondition=condition;
    }
  }
  function summary(rows,initial){
    const records=rows.filter(r=>r.clause.readingTopic&&safe(r.clause)&&r.row.closest('.reading-row')?.querySelector('.row-source'));
    if(!records.length)return initial;
    const purpose=records[0].purpose;
    const pick=k=>records.filter(r=>r.clause.readingTopic===k);
    const fields=[];
    function field(role,label,entries,make=r=>r.clause.text){
      if(!entries.length)return;
      const texts=uniq(entries.map(r=>{
        const t=make(r);
        return r.clause.subtopic===r.heading&&!compact(t).includes(compact(r.heading))?r.heading+'\n'+t:t;
      }).filter(Boolean));
      if(!texts.length||texts.join(' ').length>385)return;
      fields.push({role,label,text:texts.join('\n'),row:entries[0].row,refs:uniq(entries.flatMap(r=>refs(r.clause))),
        units:entries.flatMap(r=>[r.clause.unit_evidence,...(r.clause.relatedSources||[]).filter(id=>!r.clause.sources.includes(id)).map(id=>r.row.closest('.reading-row').querySelector('.evidence-sheet').locator.passages[id]?.text)]).filter(Boolean)});
    }
    if(purpose==='recruitment'||purpose==='application'){
      const overview=pick('overview').concat(pick('time'));
      const find=re=>overview.filter(r=>re.test(compact(r.heading)));
      const who=pick('who').filter(r=>r.clause.subtopic!=='우대 조건');
      const dates=find(/(접수|신청|모집)(기간|마감|기한|일시)/);
      const methods=pick('apply').filter(r=>!/문의|심사|선발|사례|예시/.test(r.heading));
      const papers=pick('papers'),list=papers.filter(r=>r.clause.subtopic==='준비할 서류');
      const count=find(/선발인원|모집인원|모집규모/);
      field('what','모집 인원',count);
      field('who',purpose==='recruitment'?'지원 자격':'신청 대상',who);
      field('when','접수 기간',dates);
      field('how','신청 방법',methods,r=>split(r.clause.text).map(s=>{
        // Keep address, sender, proxy restrictions and required mail content.
        // The body still includes the reason and liability notice.
        if(/^이메일 오류 등 문제가 생기면 본인이 책임져요\.$/.test(s))return '';
        return s.replace(/^접수할 때 이메일 주소와 실명이 주소록에 저장되므로 다른 사람이 대신 접수할 수 없어요\.$/,'다른 사람이 대신 접수할 수 없어요.');
      }).filter(Boolean).join(' '));
      if(list.length){
        const format=papers.filter(r=>r.clause.subtopic==='작성할 때'&&/PDF|파일명|파일 제목|첨부/.test(r.clause.text));
        const conditions=new Set(list.map(x=>x.clause.paperCondition).filter(Boolean));
        field('bring','준비할 서류',[...list,...format],r=>{
          const lines=split(r.clause.text);
          if(conditions.has(r.clause)&&lines.length===2&&/검토한 뒤 우대 점수를 줘요/.test(lines[1]))return lines[0];
          if(lines.length>1&&/파일 (제목|이름)/.test(lines[0])&&/^예를 들면 /.test(lines[1]))return lines.filter(s=>!/^예를 들면 /.test(s)).join(' ');
          return r.clause.text;
        });
      }
      field('duration','결과 발표와 일정',find(/발표|합격자공개|결과안내|일정변경|활동기간/));
      if(purpose==='recruitment'&&who.length&&dates.length&&methods.length&&fields.some(f=>f.role==='who')&&fields.some(f=>f.role==='how')&&fields.some(f=>f.role==='when')&&(!list.length||fields.some(f=>f.role==='bring'))){
        const extra=initial.filter(e=>['what','place','bringRule','eligibility','caution','attachment','window'].includes(e.role)&&
          !fields.some(f=>f.row===e.row||compact(f.text).includes(compact(e.text)))&&
          !/다음 항목|자세히 보기/.test(e.text)&&!records.some(r=>r.row===e.row&&['apply','who','papers','review','overview'].includes(r.clause.readingTopic)));
        return [...fields,...extra];
      }
    }else{
      const categories={
        warning:[['danger','what','위험한 상황'],['time','when','시간과 장소'],['safety','caution','행동 요령'],['response','how','신고와 도움 요청']],
        decision:[['grounds','what','처분 내용과 이유'],['response','how','대응 방법과 기한']],
        payment:[['due','what','금액과 납부 기한'],['pay','how','납부 방법'],['late','caution','기한을 넘겼을 때']],
        benefit:[['support','what','지원 내용'],['who','who','대상과 조건'],['use','duration','이용 방법과 기간']]
      }[purpose]||[];
      for(const [key,role,label] of categories){
        const entries=pick(key).filter(r=>!/(예시|사례|시범|모의)/.test(r.heading)&&r.clause.subtopic!=='피해 사례');
        field(role,label,entries);
      }
    }
    const original=initial.filter(e=>!/(다음 항목에|다음과 같아요|다음 안내에 따라)/.test(e.text));
    if(!fields.length)return original.length?original:initial;
    const additions=fields.filter(e=>!original.some(o=>o.role===e.role&&o.text.length>e.text.length&&!compact(o.text).includes(compact(e.text))));
    return [...additions,...original.filter(e=>!additions.some(f=>f.role===e.role||compact(f.text).includes(compact(e.text))))];
  }
  return {prepare,summary,category};
})();
