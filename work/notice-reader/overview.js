// Prefer a printed heading. Keep page boundaries, including on press releases
// where the headline follows the distribution and staff table.
function noticeTitle(result, filename=''){
  const clean=s=>String(s||'').replace(/[\u0000-\u001f\u007f\u200b\u202a-\u202e\ufeff]/g,' ')
    .replace(/\s+/g,' ').trim().replace(/^\[?(?:붙\s*임|별\s*첨|첨\s*부)\s*\d+\s*\]?\s*[.:]?\s*/,'')
    .replace(/^(?:[-◇■]+\s*|\[\s*\]\s*)|\s*[-◇]+$/g,'').replace(/^\[([^\]]+)\]$/,'$1')
    .replace(/([」’])(?=[가-힣])/g,'$1 ').replace(/^([가-힣](?: [가-힣]){2,})$/,v=>v.replaceAll(' ',''));
  const usable=s=>s.length>=4&&s.length<=86&&/[가-힣a-z]{2}/i.test(s)&&
    !/^(?:(?:공문서|문서|공공문서|안내문|공고문)?\s*(?:쉬운 )?(?:안내문?|설명|요약|공고문?|서식)?|보도\s*(?:참고)?\s*자\s*료|제\d+장 .+|(?:사업|대회|신청) 개요|(?:신청|모집|접수) (?:자격|기간|대상|방법))$/.test(s)&&
    !/제\s*[\d–-]*\s*호(?:서식)?$|공고\s*\[?제?\s*\d+[–\s-]+\d+호|별지\s*제|접수번호|쪽 중|보도\s*일시|배포\s*번호|담당\s*부서|https?:|@|\d{2,3}-\d{3,4}-\d{4}|\d{6}[- ]?\d{7}|[\uFFFD\uE000-\uF8FF]|^[※□○]|(?:입니다|합니다|하세요|습니다)[.!]?$/.test(s);
  const join=lines=>lines.reduce((a,b)=>a.endsWith(b)?a:((a&&b.startsWith(a.split(' ').at(-1)+' ')?a.slice(0,a.lastIndexOf(' ')+1):a+' ')+b).trim(),'');
  const supplied=join(String(result.title||'').split('\n').map(clean).filter(Boolean));
  const pages=Object.values(result.passages||{}).filter(p=>p.text?.trim()&&p.layout_role!=='page_folio');
  const parts=pages.filter(p=>p.page===pages[0].page&&!p.unreadable_page&&!p.incomplete_extraction)
    .slice(0,18).map(p=>p.text.slice(0,1600));
  const top=parts.join('\n'),press=/보\s*도\s*(?:참\s*고\s*)?자\s*료/.test(top.slice(0,220));
  const choices=top.slice(0,300).match(/\[\s*\]\s*([^\n]+)\n\s*공고\s*\n\s*\[\s*\]\s*([^\n]+)/);
  if(choices&&/별지.*서식/.test(top)&&usable(choices[1])&&usable(choices[2]))return clean(choices[1])+' 또는 '+clean(choices[2])+' 공고 서식';
  const lines=parts.flatMap(p=>p.split('\n').map(clean).filter(Boolean)).slice(0,press?36:16);
  const tail=/(?:안내문?|공고문?|모집(?: 계획)?|신청(?:\(변경\))?서?|통지서?|지원|공시송달|계획서?|방법|제도|알림|신고|고지서|결과|접수|개요|경진대회|공모전?|현황|내역|기관(?:\(.{1,23}기준\))?|개편안|프로젝트|국민행동|회의자료|목록|가이드|구간|프로그램|특화랩|예방접종|공모사업.{0,35}>|주의|운영|개최|세부내용)[」!！]*$/;
  let found='';
  for(const [i,s] of lines.entries()){
    const headline=press&&i>0&&!/^[‘「“<].*(?:개최|안내|운영|공고|모집)$/.test(lines[i+1]||'')&&/\d{2,4}-\d{3,4}-\d{4}/.test(lines[i-1])&&s.includes(' ')&&!/[:：]|\d{2,4}-\d{3,4}|주요과제|과장|담당|책임자|사무관|주무관|수석|경정|붙임|보도|배포|총.*쪽/.test(s)&&!/(?:위원회|기관|과|실|부|단|원|관)$/.test(s)&&!/[다요]$/.test(s);
    if(/(?:^|[ \t])\S{2,}(?:에서는|에서도|에게는|은|는)\s+.{2,}(?:신청서|동의서|계획서|확인서|증명서)$/u.test(s)&&/(?:합의된|첨부한|제출한|해당하는|정한|수립한|작성한|교부한|별도의|제시한|정해진|발급한)\s/u.test(s))continue;
    if((!tail.test(s)&&!headline)||/^(?:[①-⑳➊-➓·◦]|\d{1,3}\s+|[가-힣]\.|ㅇ )|[:：]\s*\d|신청자격|신청분야|접수기간|※|[인한] 경우|해야|\d+명 이상/.test(s))continue;
    const block=[s];
    for(let j=i-1;j>=0&&block.length<3;j--){
      const prev=lines[j];
      if(!prev||prev.length>44||/^\(.*\)$/.test(prev)||!/[가-힣]/.test(prev)||/[.!?]$|[|:※□○]|(?:[다요]|공고|기관|부서|도우미|제 호|시행규칙|호서식|자료|안내|행사|기간|지원|개요|진흥원|목적|대상|번호)$|\d{2,}-\d|^제\d|^\d+\./.test(prev))break;
      if(!usable(prev)&&!/^\d+년$/.test(prev))break;
      if(!(/^(?:[「(]|\d{4})|(?:[한의및과와을를]|따른|전|관|협의회|대학교|센터|활동|안전|수영|움|프로젝트|시리즈|사업|마을|대회|학교|지원단|지원청|제도|예술단|공사|제|시|군|구|년|학기|」|>)$/.test(prev)||s.length<=5&&j===0))break;
      block.unshift(prev);
    }
    const label=join(block);
    if(usable(label)){
      const form=lines[i+1];
      const extension=/^(?:참가|참여|지원|응모|등록|가입|입주)?신청서$/.test(form)&&!/신청서$/.test(label)||
        /(?:프로젝트|사업|경진대회|공모전|지원|모집|공모)[」]?$/u.test(label)&&usable(form||'')&&
        !/[※:：]|^\d+[.)]|기간|조건|대상|접수|방법|분야|자격|문의/.test(form)&&/(?:모집|공모|공고문?)$/.test(form);
      found=label+(extension?' '+form:'');
      break;
    }
  }
  if(/^(?:교육|강의|수업)계획서$/.test((found||supplied).replace(/\s/g,''))){
    const names=new Set(pages.flatMap(p=>[...p.text.matchAll(/(?:강의명|강좌명|과목명|교육명)\s*[:：][ \t]*([^\n]{2,55})/g)].map(m=>clean(m[1]))).filter(t=>usable(t)&&!/(강사|일시|장소|[：:])/.test(t)));
    if(names.size)return [...names][0]+(names.size>1?' 외 '+(names.size-1)+'개 강좌':'')+' '+(found||supplied);
  }
  if(usable(supplied)&&!(found.length>supplied.length&&found.includes(supplied)))return supplied;
  if(found)return found;
  const policy=top.slice(0,300).match(/([A-Za-z가-힣0-9]+(?: 시스템)?)은?\s*개인정보보호법[^.]{0,110}개인정보처\s*리방침/);
  if(policy)return policy[1]+' 개인정보 처리방침';
  const secondary=top.match(/(?:^|\n)\s*([가-힣 ]{3,28}(?:위한|활용한|대상))\s*\n\s*([가-힣 ]{2,26}(?:경진대회|모집공고|공모전))\s*(?:\n|$)/);
  if(secondary)return clean(secondary[1]+' '+secondary[2]);
  const name=clean(String(filename).split(/[\\/]/).pop().replace(/\.[^.]+$/,'').replace(/_/g,' ').normalize('NFC'));
  return usable(name)&&!/^(?:scan|img|image|document|download|카메라|스캔|파일|문서|사진|무제|제목 없|untitled|pdf)[\d ._()-]*$/i.test(name)&&!/\d{7}/.test(name)?name:'공문서 쉬운 안내';
}

function keyExcerpts(rows){
  const picks=new Map();
  const mainRows=new Set(rows.filter(r=>r.priority==='primary').map(r=>r.row));
  const offer=(role,label,text,score,row)=>{
    if(!text||text.length>(role==='when'?185:role==='how'?165:149)||text.length<5)return;
    if(!picks.has(role))picks.set(role,[]);
    picks.get(role).push({role,label,text,score:score+(mainRows.has(row)?2:0),row});
  };
  const hasDate=/(?:\d+\s*월\s*\d+\s*일|\d{1,2}[./-]\s*\d{1,2}[./-]\s*\d{1,2}|\d+일\s*이내)/;
  // A date alone cannot tell us whether it is a cutoff or an action window.
  const baseline=/(?:일|일\s*\([^)]+\))\s*(?:현재|당시|기준)|기준일|공고일|고시일|발급일|산정일|소유일|자격 판단/;
  const dateWindow=/부터|까지|이내|[~∼～]|기한|기간|마감|기일|납기/;
  const payment=/납부|납기|내면|내야|(?:세|세금|요금|금액|돈|비용|회비|대금)(?:을|를)?\s*(?:내요|내세요|내야|내는|낼 수|내면|내기)/;
  const restriction=/다만|하지만|그러나|예외|제외|할 수 없|중복|안 돼|불가능|못해요|한정|불가|않으면|한해[서요]|에만 |않아요|포기해도/;
  const dependent=/^(이때|이 경우|이 중|그중|이와|위 |아래|해당 |이는 |또한|단[, ]|다만|하지만|그러나|대신|그 밖|그런|이에 |이후 |그러면|또는|이를 |따라서|이 기간|이 조건)/;
  const continuation=/^(다만|단[, ]|예외|하지만|그렇지만|그러나|이 경우|이때|대신|또는|여기서|이 기간|집중(?:신청|접수)기간 (?:이후|뒤)|해당 기간|.{0,12}기간이? (?:지난|지나|끝난)|이에 해당|그러면|위 조건)/;
  for(const {clause:c,heading:h,row,purpose} of rows){
    if(c.state!=='generated'||c.checks?.length||c.missing_explanation||c.meaning_uncertainty||
       c.coverage_warning||c.review_failure||c.table_rows?.length||c.scope||c.relation&&c.relation!=='plain'||
       !c.sources?.length||!c.text||!row.closest('.reading-row')?.querySelector('.row-source'))continue;
    const full=c.text.trim().replace(/\s+/g,' ').replace(/^아래 내용을 모두 확인하세요\. /,'');
    if(!full||/원문 확인|공고 정보|감사합니다|담당자 발언/.test(h))continue;
    if(!c.linked_rule && full.length<=145 && !dependent.test(full) && /[.!?]$/.test(full)){
      if(purpose==='reply' && /회신|답변을 보내|보내 주/.test(full))offer('how','회신 방법',full,15,row);
      if(purpose==='form' && /작성|기입|적지 않|서명/.test(full))offer('how','작성 방법',full,14,row);
      if(purpose==='accounting' && /변경|승인|집행/.test(full) && restriction.test(full))offer('caution','지출 조건',full,14,row);
      if(purpose==='rules' && /이용 시간|운영 시간|문을 여는/.test(full))offer('when','이용 시간',full,14,row);
      if(purpose==='decision' && /반송|송달하지 못/.test(full) && /공시송달/.test(full))offer('what','공고한 이유',full,14,row);
    }
    if(c.linked_rule){
      if(full.length<=149)offer('caution','조건과 예외',full,15,row);
      else if(h && h.length<=35 && !/주요 안내|문서 안내/.test(h))
        offer('caution','조건과 예외',h+' 자세히 보기',15,row);
      continue;
    }
    // Never take only the outcome, one branch, or a single step of a structured rule.
    if(/^(다음 조건|아래 (?:내용|조건)|다음 (?:중|순서)|기본 내용)/.test(full)||full.includes(' 그러면 ')){
      if(/순서|기본 내용/.test(full))continue;
      const conditions=full.replace(/^다음 조건이 모두 맞아야 해요\. /,'');
      if(/그러면/.test(full)){
        const both=full.match(/^아래 내용이 모두 맞으면 (\d{4}년 \d{1,2}월 \d{1,2}일)까지 신청해요\. \1까지 돈을 내요\. 그러면 (.+)$/);
        if(both)offer('when',/할인/.test(both[2])?'할인 조건':'적용 조건',
          both[1]+'까지 신청하고 돈도 내야 해요. 두 가지를 모두 하면 '+both[2],11,row);
        else if(hasDate.test(full))offer('when','할 일과 조건',full,6,row);
        else if(/^아래 내용이 모두 맞으면 /.test(full)){
          const actions=full.match(/^아래 내용이 모두 맞으면 (.{1,32})을 신청해요\. 신청한 (.{1,24})을 내지 않아요\. 그러면 (.+)$/);
          if(actions)offer('caution','주의할 점',actions[1]+'을 신청하고 '+actions[2]+'을 내지 않으면 '+actions[3],5,row);
          else offer('caution','주의할 점',full,2,row);
        }
      }
      else if(/대상|자격|신청할 수 있는|조건/.test(h))offer('who','필요한 조건',conditions,11,row);
      continue;
    }
    if(/(?:소득|자격|대상|신청|접수)/.test(full)&&/선택할 수/.test(full)&&/해야 해요/.test(full)&&!/취소|제출|증명|방문|운영|서류/.test(full))
      offer('who','대상별 조건',full,12,row);
    const sentences=full.split(/(?<=[가-힣][.!?])\s+/u);
    const groups=[];
    for(const sentence of sentences){
      if(groups.length && (continuation.test(sentence)||/^(접수|신청|납부)(는|할 때).*(제외|시까지|까지예요|휴일)/.test(sentence)))
        groups[groups.length-1]+=' '+sentence;
      else groups.push(sentence);
    }
    for(let i=0;i<groups.length;i++){
      const s=groups[i],next=groups[i+1]||'';
      if(dependent.test(s)||!/[.!?]$/.test(s)||/표에 |참고해|알려 드|예정이라고|밝혔|서명해요|문의해|전화번호(?!\s*인증)/.test(s))continue;
      const together=next&&restriction.test(next)&&!restriction.test(s)?s+' '+next:s;
      const period=hasDate.test(s);
      const pay=payment.test(s)||(/납부|납기/.test(h)&&!/(신청|신고|이의|제출)/.test(s));
      const reference=baseline.test(s)||(/기준일|공고일|고시일|자격 판단/.test(h)&&!dateWindow.test(s));
      const deadline=!reference&&(pay||/신청|접수|제출|반납|등록|신고|방문|마감/.test(s))&&
        (dateWindow.test(s)||/기간|기한|일시|마감/.test(h)||/신청해요|신청하세요|접수해요|제출하세요|내세요/.test(s));
      // A single date from a schedule with multiple application types is
      // unsafe without its qualifying sentence. Keep complete schedules.
      const schedule=/(?:정기|수시|기한 후|반기|추가|분기|연장)\s*(?:신청|접수)/.test(full)&&
        groups.filter(g=>hasDate.test(g)).length>1;
      if(schedule&&i===0&&/신청|접수/.test(full)){
        if(full.length<=185)offer('when','신청 시기',full,14,row);
        else offer('when','신청 시기','신청 유형에 따라 날짜가 달라요. 유형별 일정 보기',13,row);
      }
      const channel=/신청 방법|접수 방법|신청하는|접수처|신고 방법|신청 기간과|준비할 것/.test(h);
      if(i===0&&/방법|신청하는/.test(h)&&!/선택할 수.*해야 해요/.test(full)&&/또는|하거나|전화|온라인/.test(full)&&!/취소|포기|마감|운영시간/.test(full))
        offer('how','방법',full,9,row);
      if(i===0&&/신청할 수 있는 유형|신청 대상|신청 구분/.test(h)&&/또는|해야 해요/.test(full))
        offer('who','신청 조건',full,10,row);
      if(/^(?:신청|접수)/.test(s)&&/시기|기간/.test(s)&&period&&i>0&&
          /정기|반기|추가|수시|기한 후/.test(groups[i-1])&&!schedule)continue;
      if(period&&!reference&&!schedule&&/신청 기간|신청 시기|신청해요/.test(s)&&/소득을 기준|기준으로/.test(s))
        offer('when','신청 시기',full,6,row);
      if(/^(?:온라인|인터넷)/.test(s)&&/\. 또는 .+(?:해도 돼요|할 수 있어요)/.test(s)&&s.length>165&&/신청|신고|접수/.test(s)&&!/못|않|불가|수 없|안 돼/.test(s)){
        offer('how','방법','온라인과 다른 방법 중에서 선택할 수 있어요. 자세한 방법 보기',8,row);
      }
      if(/(?:우편|등기|통지서)/.test(s)&&/반송(?:됐|되었|되어|돼)/.test(s)&&
         /공시송달(?:\(공고\))?(?:해요|합니다|을 해요|을 합니다)/.test(next)&&!/예정|검토|경우|가능|반송되지|공시송달하지|못해/.test(s+next))
        offer('intro','공고한 이유','보낸 우편물이 되돌아와서, 공고로 내용을 알려요.',12,row);
      if(/반송|송달하지 못/.test(s)&&/공시송달|공고해요/.test(next))
        offer('intro','공고한 이유',s+' '+next,8,row);
      if(period && deadline && !schedule && !/포기|취소|발표|심사|선정 결과|소득을 기준|기한 후|재신청|추가 신청|연장 신청|변경 신청/.test(s)){
        const context=/^(?:신청|접수|제출|납부|신고)\s*기간/.test(s);
        if(!/^\d+월 /.test(h)||s.includes(h)){
          const explicitPay=pay&&(!/신청|접수/.test(s)||/납부 기간|납부 기한/.test(s));
          const label=explicitPay?'납부 기간':/접수|신청/.test(s)?'신청 기간':/제출/.test(s)?'제출 기한':'기한';
          offer('when',label,together,context||/납부 기간|신청 기간|접수 기간/.test(h)?10:/부터/.test(s)?8:6,row);
        }
      }
      if(/대상|해당|이어야|사람|가구|세대|신청할 수 있|신청해야|이용할 수 있|내야 해요/.test(s)&&
         !/제외|불가|없어요|발표|선정된|신청해야|문의|신청서|홈페이지|방문|신청 기간|내지 않|기관에서|이미 |신청 방법/.test(s)&&
         (!period||/기준|현재/.test(s))&&!/연령별|우선순위|우선 지원|유형별/.test(h)){
        const explicit=/대상이에요|대상이[고며]|사용하|가진 사람|거주|사는 |가입자|요건|이어야|일 현재|해당하/.test(s);
        const eligibility=/신청 자격|지원 대상|신청 대상|공통 조건|내야 하는 사람|신청할 수 있는/.test(h);
        if((explicit||eligibility)&& !/지원하며|지원하고|지원해요/.test(s)&&!/신청할 수 없는/.test(h)){
          const linked=/^.{0,32}(?:기준|자격|요건).*(?:충족|해야)/.test(next);
          const primary=/^(?:지원|신청|참여|이용|접수|모집)\s*대상(?:은|이|자)|^공통\s*조건/.test(s)||/사용하.*(?:대상|자격)/.test(s);
          const oneType=/중 |도 해당|도 포함|중에서|예를 들어|기준으로 만|가운데 |의 하나/.test(s);
          offer('who',reference?'기준일과 대상':'대상과 조건',linked?s+' '+next:together,primary?13:oneType?2:eligibility?9:explicit?6:3,row);
        }
      }
      if(/지원해요|받을 수 있어요|쓸 수 있어요|지원하고|지원하며|지원받아요|지급해요|면제해요/.test(s)&&
         !/제외|못해요|받은|대상자 중|선정되지/.test(s)&&(/지원 금액|지원 내용|혜택/.test(h)||/\d+\s*(?:만\s*원|천\s*원|원)|전액/.test(s)))
        offer('what','지원 내용',together,/지원 금액|지원 내용/.test(h)?8:5,row);
      if(/^(?:온라인|인터넷).*(?:신청|접수|등록|신고)/.test(s)&&!/기한|제외|수 없/.test(s)){
        offer('how','방법',s,9,row);
        if(/^(?:온라인|인터넷).*(?:신청|접수|등록|신고).*(?:또는|하거나)/.test(s))offer('how','방법',s,10,row);
      }
      // Prefer where to apply over a later substep such as phone authentication.
      if(channel && !period && /홈페이지|누리집|사이트|온라인으로|방문해서/.test(s) &&
         /(?:신청|접수)(?:해야 해요|해요|하세요)/.test(s) && !/취소|포기|신청한 뒤|다만|변경/.test(s))
        offer('how','신청 방법',s,13,row);
      if(/신분증|준비서류/.test(s)&&/가지고|챙겨|지참/.test(s)&&/방문|신청|접수/.test(s)&&!/예외|제외|없어|않아|못해/.test(s))
        offer('how','준비할 것',together,10,row);
      if(/온라인|방문|직접 |우편|인터넷|따로 신청|별도 신청|자동으로|신고해|신청서를|제출해|서류를|배출해|이용해|신분증|신청을 해야/.test(s)&&
          /신청|처리|수거|제출|등록|반납|배출|납부|발급|신고|준비|접수|낼 수/.test(s)&&(!period||/신분증|준비서류/.test(s))&&!/수거 차량|반송|통지서|보냈|운행해요|운영해요|선정된|발표|소득이 있는/.test(s)&&
          !/신청 기간에|선정 포기|포기 신청|신청을 취소|신청 여부|신청했|이후|로그인한 뒤|신청하지 않으면/.test(s)){
        const auto=/따로 신청|별도 신청/.test(s);
        const single=/해야|방문|직접/.test(s);
        offer('how',auto?'신청 여부':/신분증|준비/.test(s)?'준비할 것':'방법',together,auto?(s.length<40?12:10):channel?8:single?6:4,row);
      }
      if(restriction.test(s)||/기간을 셀 때|기간에서 .*빼요/.test(s)||/이하이면|한꺼번에|별도로 신청하지|반드시|꼭 |매년 |주의|유의|한 번만|하나만|한 가지|모두 갖|제한해요|해야만|신청되지/.test(s)){
        const pair=/제외|없어요/.test(s)&&/만 신청|만 이용|만 해당|반대로/.test(next);
        offer('caution','주의할 점',pair?s+' '+next:/제외 대상/.test(h)&&i===0?full:s,
          /기간을 셀 때/.test(s)?12:pair?11:/제외|중복|신청할 수 없|예외/.test(h)?10:/할 수 없|제외|중복/.test(s)?8:4,row);
      }
      if(i===0&&!/예산|공고일|공고 [0-9]|담당자|문의|서류|기관장|감사|전화|센터|참고|발표/.test(s))
        offer('intro','주요 내용',together,/사업|안내|모집|이란|신청할 수 있는 유형|공시송달/.test(h)?4:1,row);
    }
  }
  const used=[];
  if(!picks.size){
    const item=rows.find(({clause:c,heading:h})=>c.state==='generated'&&c.sources?.length&&!c.checks?.length&&!c.coverage_warning&&!c.meaning_uncertainty&&h&&h!=='주요 안내');
    if(item&&item.row.closest('.reading-row')?.querySelector('.row-source'))offer('intro','주요 항목',item.heading+' 내용 보기',1,item.row);
  }
  for(const key of ['when','who','caution','how','what','intro']){
    if(used.length>=4||(key==='intro'&&used.length))break;
    const length=used.reduce((n,v)=>n+v.text.length,0);
    const pick=picks.get(key)?.sort((a,b)=>b.score-a.score).find(entry=>
      length+entry.text.length<=310&&!used.some(v=>v.text.includes(entry.text)||entry.text.includes(v.text)));
    if(pick)used.push(pick);
    else if(key==='how'){
      // If the method includes a restriction already picked, keep both in one line.
      const caution=used.findIndex(v=>v.role==='caution');
      if(caution<0)continue;
      const previous=used[caution];
      const complete=picks.get(key)?.find(v=>v.row===previous.row&&v.text.includes(previous.text)&&
        v.text.length>previous.text.length&&length-previous.text.length+v.text.length<=310&&
        !used.some(other=>other!==previous&&v.text.includes(other.text)));
      if(complete)used[caution]={...complete,label:'방법과 제한'};
    }
  }
  const order=['intro','what','who','when','how','caution'];
  return used.sort((a,b)=>order.indexOf(a.role)-order.indexOf(b.role));
}

// Break up comparisons, examples and exceptions without losing the link to
// the full clause. Only group complete matches and preserve unmatched sentences.
function readingBlocks(text,role){
  const lines=text.split(/(?<=[가-힣][.!?])\s+/u);
  const blocks=[];
  const line=(value,kind='sentence')=>blocks.push({kind,value});
  const pair=(name,value)=>blocks.push({kind:'pair',name,value});
  for(let i=0;i<lines.length;i++){
    const s=lines[i];
    const ranges=s.match(/^(\d+인 가구)는 (\d+%), (\d+인 가구)는 (\d+%)예요\.$/);
    if(ranges){
      const values=[[ranges[1],ranges[2]],[ranges[3],ranges[4]]];
      const spouse=lines[i+1]?.match(/^(맞벌이 부부)는 (\d+%)를 적용해요\.$/);
      if(spouse){values.push([spouse[1],spouse[2]]);i++;}
      blocks.push({kind:'rates',values});
      continue;
    }
    if(role==='income'){
      if(s==='대학생은 본인과 부모님의 소득을 더해요.'){
        line('누구의 소득을 더하는지','sub');pair('대학생','본인과 부모님의 소득을 더해요.');continue;
      }
      if(s==='세대원인 청년은 본인 소득만 봐요.'){
        pair('세대원인 청년','본인 소득만 계산해요.');continue;
      }
      const example=s.match(/^예를 들어 (\d+년) (\d+인 가구) 기준으로 월평균 소득의 (\d+%)는 ([\d,]+원)이에요\.$/);
      if(example){
        blocks.push({kind:'example',name:example[2]+' 예시',value:example[1]+' 기준으로 월 '+example[4]+'이 '+example[3]+'에 해당해요.'});
        continue;
      }
    }
    if(role==='duration'){
      const length=s.match(/^(.+?)(?:은|는) 최대 (\d+년)(?:이에요|, 자녀가 있으면 최대 (\d+년)이에요)\.$/);
      if(length){
        blocks.push({kind:'period',name:length[1],value:'최대 '+length[2],extension:length[3]});
        continue;
      }
    }
    if(role==='vehicle' && /차는 제외해요\.$/.test(s)){
      const exclusions=s.match(/^장애인이 쓰는 차와 국가유공자\(상이 ([\d~]+등급)\)가 몸의 불편을 보완하려고 쓰는 차는 제외해요\.$/);
      if(exclusions){
        line('가격을 따지지 않는 차','sub');
        line('장애인이 사용하는 차','point');
        line('국가유공자(상이 '+exclusions[1]+')가 몸의 불편을 보완하기 위해 쓰는 차','point');
        continue;
      }
    }
    // Keep the label attached to every figure, including multiple
    // application periods in the same notice. A clause must be complete.
    const period=s.match(/^((?:정기|반기|기한 후|추가|수시)\s*신청(?: 기간)?)(?:은|는) (.+[.!?])$/);
    if(role==='when' && lines.length>1 && period && /\d/.test(period[2])){
      pair(period[1],period[2]);continue;
    }
    if(/^예를 들어 |^예시로 /.test(s)){line(s,'example');continue;}
    if(/^(다만[, ]|하지만 |예외로 |단, |이 경우에는 )/.test(s))line(s,'exception');
    else line(s);
  }
  return blocks;
}

function drawReadingBlocks(host,text,role){
  const span=(cls,value)=>{const el=element('span',value);el.className=cls;return el};
  const blocks=readingBlocks(text,role);
  host.replaceChildren();
  for(const {kind,values,name,value,extension} of blocks){
    const block=span('reading-'+kind);
    if(kind==='rates'){
      for(const [group,rate] of values){
        const column=span('rate-group');
        column.append(span('rate-name',group+' '),element('strong',rate));
        block.append(column);
      }
    }else{
      if(name)block.append(span('reading-label',name+' '));
      const content=span('reading-value',value);
      if(extension){
        const note=span('reading-extension','자녀가 있으면 ');
        note.append(element('strong','최대 '+extension));content.append(note);
      }
      block.append(content);
    }
    host.append(block);
  }
  emphasiseFacts(host);
}

function addOverview(mast,rows,sections,jump,guideOnly=false){
  const initial=practicalFacts(rows,keyExcerpts(rows));
  let entries=typeof readingTopics==='undefined'?initial:readingTopics.summary(rows,initial);
  if(!guideOnly&&typeof readingFocus!=='undefined')entries=readingFocus.finish(rows,initial,entries);
  if(!guideOnly && typeof actionBrief!=='undefined')entries=actionBrief.select(rows,entries);
  if(!entries.length)return;
  const overview=element('section');overview.className='notice-brief';
  const owners=rows.find(r=>r.action)?.action.ctx.groups;
  const represented=new Set(entries.map(e=>rows.find(r=>r.row===e.row)?.action?.block).filter(Boolean));
  const partial=owners?.size>1&&represented.size>0&&represented.size<owners.size;
  const head=element('h2',partial?'핵심 정리 ('+owners.size+'개 주제 중 '+represented.size+'개)':'핵심 정리');head.id='brief-title';
  overview.setAttribute('aria-labelledby',head.id);
  const list=element('dl');list.className='guide-fields';
  for(const {text:sourceText,label,row,role,refs,units} of entries){
    const clause=rows.find(r=>r.row===row)?.clause;
    const text=typeof readingProse!=='undefined'&&readingProse.usable(clause)?readingProse.text(sourceText,clause.unit_evidence||clause.text):sourceText;
    const index=sections.indexOf(row.closest('.document-section'));
    const target=row.closest('.reading-row');
    if(index<0 || !target)continue;
    const icons={who:'person',eligibility:label==='집 소유 조건'?'home':'person',route:'person',bringRule:'papers',window:'date',contact:'phone',when:'date',duration:'date',income:'money',assets:'wallet',vehicle:'car',place:'place',how:'papers',caution:'important',intro:'papers'};
    const icon=role==='what' && /임대료|이용료|수강료/.test(label)?'money':role==='what' && /[0-9]\s*만?\s*원/.test(text)?'money':icons[role]||'papers';
    const dd=addField(list,{text,label,role,icon});
    const words=dd.querySelector('.guide-words');
    const dates=text.match(/^신청 기간은 (.+?부터) (.+?까지)(?:예요|에요|입니다)\.$/);
    const literal=rows.find(r=>r.row===row)?.clause.rawAction;
    if(literal){
      words.replaceChildren();
      if(literal.role==='grid')actionBrief.renderSource(words,literal);
      else {words.textContent=actionBrief.displayLiteral(literal);words.classList.add('action-quote')}
    }else if(dates && role==='when'){
      words.classList.add('range');
      words.replaceChildren(element('strong',dates[1]),' ',element('strong',dates[2]));
    }
    else if(role==='route'&&text.includes('\n')){
      words.replaceChildren();
      for(const line of text.split('\n')){
        const part=element('span',line);part.className='reading-sentence';part.style.display='block';words.append(part);
      }
    }else drawReadingBlocks(words,text,role);
    if(!target.id)target.id='explanation-'+list.children.length;
    target.tabIndex=-1;
    const link=element('a');link.href='#'+target.id;link.className='read-detail';
    link.append(words);dd.append(link);
    link.setAttribute('aria-description',label+' 쉬운 풀이로 이동');
    link.onclick=e=>{e.preventDefault();jump(index,target)};
    const actions=element('div');actions.className='field-actions';
    const src=target.querySelector('.row-source'),quote=target.querySelector('.evidence-sheet');
    if(src && quote){
      const brief=quote.cloneNode(true);
      brief.locator={...quote.locator,label,role};
      let caption=src.textContent;
      if(refs?.length&&units?.length){
        const source=quote.locator.passages;
        const pages=[...new Set(refs.map(id=>source[id]?.page).filter(Boolean))];
        const anchors=pages.map(page=>brief.querySelector('a[href$="#page='+page+'"]'));
        if(pages.length&&anchors.every(Boolean)){
          brief.locator={...brief.locator,refs,units};
          brief.replaceChildren();
          pages.forEach((page,i)=>{
            brief.append(anchors[i]);
            for(const id of refs)if(source[id]?.page===page)appendOriginal(brief,source[id]);
          });
          caption=pages.length>3?'원문 보기':'원문 '+pages.join(', ')+'쪽 보기';
        }
      }else if(refs?.length){
        const pages=new Set(refs.map(id=>quote.locator.passages[id]?.page).filter(Boolean));
        if(pages.size===1){
          const [page]=pages;
          brief.locator.refs=refs;
          brief.locator.units=refs.map(id=>quote.locator.passages[id]?.text).filter(Boolean);
          const anchor=brief.querySelector('a[href$="#page='+page+'"]');
          if(anchor){
            brief.replaceChildren(anchor);
            for(const id of refs)appendOriginal(brief,quote.locator.passages[id]);
          }
          caption='원문 '+page+'쪽 보기';
        }else if(pages.size>=2){
          brief.locator.refs=refs.filter(r=>quote.locator.passages[r]);
          brief.locator.units=brief.locator.refs.map(r=>quote.locator.passages[r].text).filter(Boolean);
          brief.replaceChildren();
          for(const num of pages){
            const pageLink=element('a',num+'쪽 원본 PDF 열기');
            pageLink.href=originalUrl+'#page='+num;pageLink.target='_blank';pageLink.rel='noopener';
            brief.append(pageLink);
            for(const r of brief.locator.refs)if(quote.locator.passages[r].page===num)appendOriginal(brief,quote.locator.passages[r]);
          }
          caption=pages.size>3?'원문 보기':'원문 '+[...pages].join(', ')+'쪽 보기';
        }
      }
      const b=sourceControl(actions,caption,brief,'brief-'+quote.id+'-'+list.children.length);
      b.setAttribute('aria-label',label+' '+caption);
    }
    dd.append(actions);
  }
  if(!list.childElementCount)return;
  overview.append(head,list);
  if(guideOnly){
    const step=element('p');step.className='guide-next-step';
    step.append(element('strong','신청하기 전에 '),'이 자료는 제도를 소개해요. 신청할 곳의 모집공고에서 신청 기간과 방법을 확인하세요.');
    overview.append(step);
  }
  mast.querySelector('.document-heading').after(overview);
}
