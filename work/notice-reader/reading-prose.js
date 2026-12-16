// Replay old responses with the same prose conventions as new drafts. Only
// generated text is eligible. Never edit evidence, fields, quotes or raw tables.
const readingProse=(()=>{
  const protectedPart=/(https?:\/\/[^\s]+|www\.[^\s]+|[\w.+-]+@[\w.-]+|「[^」]*」|『[^』]*』|“[^”]*”|‘[^’]*’|\[[^\]]*\]|<[^>]*>|"[^"]*"|'[^']*')/g;
  const compact=s=>String(s||'').replace(/\s/g,'');
  const numbers=s=>s.match(/\d[\d,.]*\d|\d/g)?.join('|')||'';
  const guard=s=>s.replace(/준비해야 할 서류/g,'구비서류').replace(/(?:내|적어|찍어|받아)야 해요/g,'해야 해요').match(/이상|이하|미만|초과|이내|까지|부터|제외|예외|또는|다만|않|금지|없|불가|반드시|경우|에만|수 있|수 없|해야/g)?.join('|')||'';
  function usable(c){
    return c?.state==='generated'&&!c.rawAction&&!c.sourceGroup&&!c.review_failure&&
      !c.missing_explanation&&!c.meaning_uncertainty&&!c.coverage_warning&&!c.checks?.length;
  }
  function phrase(s,context){
    // Scope common homonyms to the affected subject. Preserve names and
    // instructions in menus and official titles outside the paraphrased text.
    if(/세금|재산세|지방세|소득세|취득세|납세|과세/.test(context)){
      s=s.replace(/(?<![가-힣])납세자(?=의|가|는|를|에게|와|도|\s)/g,'세금을 내는 사람')
        .replace(/세금을 내는 사람(가|는|를|와)(?=\s|[.,]|$)/g,(_,j)=>'세금을 내는 사람'+({가:'이',는:'은',를:'을',와:'과'})[j])
        .replace(/(?<![가-힣])체납자 실태조사/g,'세금을 기한 안에 내지 않은 사람에 대한 조사')
        .replace(/(재산세|취득세|소득세|등록면허세) 감면율(은|이|을)/g,'$1를 깎아 주는 비율$2')
        .replace(/감면액을 추징하는/g,'앞서 깎아 준 세금을 다시 걷는');
    }
    s=s.replace(/관내 소재 학교 대학생/g,'해당 지역에 있는 대학교에 다니는 학생')
      .replace(/관할 (소방기관|지방자치단체|주민센터|세무서|구청|시청)(?=[이가은는을를에의와과도\s])/g,'해당 지역을 담당하는 $1')
      .replace(/국고보조금 외에 드는 경비는 자부담으로 처리해요/g,'정부가 지원하는 돈을 뺀 나머지 비용은 직접 부담해요')
      .replace(/국고보조금 외 경비의 부담 내용/g,'정부 지원금 외에 필요한 비용을 누가 어떻게 낼지')
      .replace(/(?<![가-힣])임금체불(?=\s|,|·)/g,'임금을 제때 주지 않은 일')
      .replace(/(\d+%)(?:를|을) 가산점으로/g,'$1를 추가 점수로')

    const money=/요금|세금|보험료|납부|공과금|청구서|이용료/.test(context);
    if(money&&!/납품|공사기간|자재배송/.test(context)){
      s=s.replace(/(요금) 납부\s*유예를 (?:추가로 |다시 )시행해요/g,'$1을 내는 기한을 한 번 더 미뤄 줘요')
        .replace(/(\d+차) 납부\s*유예에 이어 시행하는 조치예요/g,'$1 때도 돈을 낼 기한을 미뤄 줬어요')
        .replace(/(\d+차) 납부\s*유예와 마찬가지로/g,'$1 때와 마찬가지로')
        .replace(/보험료에 납부\s*유예를 적용받으려면/g,'보험료를 나중에 내려면')
        .replace(/(요금|세금)에 납부\s*유예를 적용받으려면/g,'$1을 나중에 내려면')
        .replace(/납부\s*유예를 원하는/g,'돈을 내는 기한을 미루고 싶은')
        .replace(/납부\s*유예를 신청할/g,'돈을 내는 기한을 미뤄 달라고 신청할')
        .replace(/요금에 대한 납부\s*유예가/g,'요금을 나중에 내도록 하는 것이')
        .replace(/분할 납부를 원하면 납기 완료 전에/g,'돈을 나눠 내고 싶다면 납부 기한이 지나기 전에')
        .replace(/(\d+~\d+월분)의 납부기한을/g,'$1을 내는 기한을')
        .replace(/미납 연체료를 부과하지 않았어요/g,'돈을 늦게 내도 연체료를 받지 않았어요')
        .replace(/납부\s*유예(?=\s|$)/g,'납부 기한 연장')
        .replace(/보험료의? 납부\s*기한을/g,'보험료를 내는 기한을')
        .replace(/(요금|세금)의? 납부\s*기한을/g,'$1을 내는 기한을')
        .replace(/(\d+~\d+월) (.+?요금) 청구분의 납기일을/g,'$1에 청구한 $2을 내는 기한을')
        .replace(/납부\s*기한이 연장된 기간에는 미납에 따른 연체료/g,'기한을 미뤄 준 동안에는 돈을 늦게 내도 연체료')
        .replace(/납부\s*기한이 연장된 요금은 연장된 납부\s*기한이 돌아온 때부터/g,'내는 기한을 미뤄 준 요금은 새로 정한 기한부터')
        .replace(/납부\s*기한 연장을 적용받는 사람은 별도 신청 없이 연장돼요/g,'돈을 낼 기한이 연장된 사람은 별도 신청 없이 기한이 다시 연장돼요')
        .replace(/납기일(?=까지|은|이|을|에|\s|$)/g,'돈을 내야 하는 마지막 날')
        .replace(/주택용 요금\s*경감 가구/g,'주택용 요금을 할인받는 가구')
        .replace(/관할 (도시가스사|지사|영업소|사업소)/g,'해당 지역을 맡은 $1')
        .replace(/분할\s*납부할 수 있/g,'나누어 낼 수 있')
        .replace(/납부해야 해요/g,'내야 해요')
        .replace(/연체료 ([0-9.]+%)를 부과하지 않아요/g,'연체료 $1를 받지 않아요')
        .replace(/청구서에 적힌 돈을 내야 하는 마지막 날까지/g,'청구서에 적힌 기한까지');
    }
    // Administrative nouns often encode an action. Convert the object
    // together with its ending so Korean particles agree with the new noun.
    s=s.replace(/(?<![가-힣])거주하는 /g,'사는 ')
      .replace(/(?<![가-힣])방문하여 /g,'찾아가서 ')
      .replace(/(?<![가-힣])구비\s*서류를/g,'준비해야 할 서류를')
      .replace(/(?<![가-힣])구비\s*서류는/g,'준비해야 할 서류는')
      .replace(/(?<![가-힣])기준 중위소득 (\d+(?:\.\d+)?%)/g,'정부가 가구원 수에 따라 정한 기준 중위소득의 $1')
      .replace(/(?<![가-힣])가산점(은|을|이|에|으로|도|과|만|$)/g,(_,j)=>'추가 점수'+({은:'는',을:'를',이:'가',으로:'로',과:'와'}[j]||j))
      .replace(/(?<![가-힣])동점자가 나오면/g,'점수가 같은 사람이 있으면')
      .replace(/가점이 있는 지원자를 먼저 선정해요/g,'추가 점수를 받은 지원자를 먼저 뽑아요')
      .replace(/사업을 개시한 날부터/g,'사업을 시작한 날부터')
      .replace(/(?<![가-힣])수령해야 해요/g,'받아야 해요')
      .replace(/(?<![가-힣])신청일로부터/g,'신청한 날부터')
      .replace(/(?<![가-힣])발급일로부터/g,'발급한 날부터')
      .replace(/(?<![가-힣])교부받은 날부터/g,'받은 날부터')
      .replace(/(?<![가-힣])유선으로 (문의|연락|신청)/g,'전화로 $1')
      .replace(/(?<![가-힣])지참하여 /g,'가지고 ')
      .replace(/(?<![가-힣])재발급을 신청할 수 있어요/g,'다시 발급해 달라고 신청할 수 있어요')
      .replace(/(?<![가-힣])미납한 (요금|세금|보험료)/g,'아직 내지 않은 $1')
      .replace(/(?<![가-힣])서면으로 제출/g,'글로 써서 제출')
      .replace(/(?<![가-힣])선착순으로 (\d+명)을? 모집/g,'신청한 순서대로 $1을 모집')
      .replace(/(?<![가-힣])예산 소진 시까지/g,'예산을 다 쓸 때까지')
      .replace(/(?<![가-힣])법정대리인인 보호자/g,'법에 따라 본인을 대신하는 보호자(법정대리인)')
      .replace(/서명하거나 날인한 뒤/g,'서명하거나 도장을 찍은 뒤')
      .replace(/서명하거나 날인해요/g,'서명하거나 도장을 찍어요')
      .replace(/서명·직인이 빠졌거나/g,'서명이나 기관 도장이 빠졌거나')
      .replace(/날인해야 해요/g,'도장을 찍어야 해요')
      .replace(/신분증을 지참하고/g,'신분증을 가지고')
      .replace(/기재해야 해요/g,'적어야 해요')
      .replace(/기재해요/g,'적어요')
      .replace(/주민등록번호 뒷자리를 비공개 처리한 뒤/g,'주민등록번호 뒷자리를 가린 뒤')
      .replace(/추가 증빙\s*서류를 반드시 내야 해요/g,'적은 내용이 사실임을 보여 주는 서류를 반드시 더 내야 해요')
      .replace(/증빙\s*서류 내용이/g,'사실을 확인할 서류의 내용이')
      .replace(/활동 증빙\s*서류/g,'어떤 활동을 했는지 보여 주는 서류')
      .replace(/(\S+) 증빙\s*서류/g,(m,n)=>/^(?:주소|거주|경력|자격|소득|재직|재학|거주지|혼인신고)$/.test(n)?n+' 사실을 보여 주는 서류':m)
      .replace(/(?<![가-힣])증빙\s*서류(?=를|는|의|가|에|도|만|와|\s|[.,·]|$)/g,'내용이 사실임을 보여 주는 서류')
      .replace(/(?<![가-힣])증빙\s*자료(?=를|는|의|가|에|도|만|와|\s|[.,·]|$)/g,'내용이 사실임을 보여 주는 자료')
      .replace(/증빙할 수 있는 경우/g,'사실임을 보여 줄 수 있는 경우')
      .replace(/별도의 소명\s*자료를 요청할/g,'사실인지 확인할 자료를 따로 요청할')
      .replace(/서류에 결격\s*사유나 허위 사실이 발견되면/g,'서류에서 자격 기준에 맞지 않는 점이나 거짓으로 적은 내용이 발견되면')
      .replace(/결격\s*사유가 (확인되면|발견되면|있으면)/g,'자격 기준에 어긋나는 점이 $1')
      .replace(/심의 대상에서 제외/g,'심사 대상에서 제외')
      .replace(/서류심의/g,'서류 심사')
      .replace(/심의 결과에 따라/g,'심사 결과에 따라')
      .replace(/지원 자격을 충족하는/g,'지원 조건에 맞는')
      .replace(/요건을 충족해야/g,'조건에 맞아야')
      .replace(/가점 (\d+점)을 줘요/g,'$1을 더 줘요')
      .replace(/(?<![가-힣])가점이 있는/g,'추가 점수를 받은')
      .replace(/(?<![가-힣])가점 유무가 같으면/g,'추가 점수를 받았는지 여부가 같으면')
      .replace(/거주지 관할 /g,'사는 곳을 담당하는 ')
      .replace(/주소지 관할 /g,'주소를 둔 지역을 담당하는 ')
      .replace(/이의\s*신청을 할 수 있어요/g,'결정에 동의하지 않으면 다시 검토해 달라고 요청할 수 있어요')
      .replace(/부정\s*수급을 막기 위해/g,'거짓이나 부당한 방법으로 지원을 받는 일을 막기 위해')
      .replace(/중복\s*수혜와 부정\s*수급을 확인/g,'지원을 중복해서 받거나 부당한 방법으로 받았는지 확인')
      .replace(/본인\s*부담금 환급 계좌의 예금주·은행명·계좌번호를/g,'직접 낸 돈을 돌려받을 계좌의 주인 이름과 은행 이름, 계좌번호를')
      .replace(/본인\s*부담금 납부와 환급/g,'본인이 부담하는 돈을 내는 일과 돌려받는 일')
      .replace(/대리 신청을 하면 위임장과 대리 신청인 및 신청인의 신분 확인 서류도 내야 해요/g,'다른 사람이 대신 신청하면 신청자가 그 사람에게 일을 맡겼다는 위임장을 내야 해요. 두 사람 모두의 신분을 확인할 서류도 필요해요')
      .replace(/대리 신청을 하면 위임장과/g,'다른 사람이 대신 신청하면, 신청자가 그 사람에게 일을 맡겼다는 위임장과')
      .replace(/대리 신청인 및 신청인의 신분 확인 서류/g,'대신 신청하는 사람과 신청자 본인의 신분을 확인할 서류')
      .replace(/(아동은 |아동은 반드시 )법정대리인의 동의가 필요해요/g,'$1법에 따라 아동을 대신하는 법정대리인의 동의가 필요해요')
      .replace(/(소득세|세금)(?:을|를)? 원천징수하고/g,(_,t)=>t+(t==='세금'?'을':'를')+' 미리 떼고')
      .replace(/(?<![가-힣])대리 신청을 하는 경우/g,'다른 사람이 대신 신청하는 경우')
      .replace(/(?<![가-힣])위임장(?=을|과|이|도|만|은|\s|$)/g,(word,i,all)=>/맡겼다는 $/.test(all.slice(0,i))?word:'다른 사람에게 일을 맡겼다는 위임장')
      .replace(/(?<![가-힣])재직증명서(?=를|와|가|도|만|는|\s|$)/g,(word,i,all)=>/증명하는 |보여 주는 $/.test(all.slice(0,i))?word:'지금 다니는 직장을 확인할 재직증명서')
      .replace(/(?<![가-힣])경력증명서(?=를|와|가|도|만|는|\s|$)/g,(word,i,all)=>/증명하는 |보여 주는 $/.test(all.slice(0,i))?word:'어디서 어떤 일을 했는지 보여 주는 경력증명서')
      .replace(/로 이메일 제출해요/g,'로 보내요')
      .replace(/이메일(?:로)? 제출해요/g,'이메일로 보내요')
      .replace(/(?<![가-힣])직접 제출해야 해요/g,'직접 내야 해요');
    if(/창업|스타트업|사업화|시장반응|시제품/.test(context)&&!/선수|스포츠/.test(context)){
      s=s.replace(/맞춤형 창업 액셀러레이팅 연계 지원을 해요/g,'창업한 팀에 맞는 성장 지원을 연결해 줘요')
        .replace(/맞춤형 창업 액셀러레이팅 연계 지원/g,'창업한 팀에 맞는 성장 지원')
        .replace(/PMF 시장반응조사를 지원받아요/g,'제품이 고객이 원하는 것과 잘 맞는지 조사하는 데 도움을 받아요')
        .replace(/PMF 시장반응조사/g,'제품이 고객의 요구에 맞는지 알아보는 조사')
        .replace(/MVP 제작비/g,'핵심 기능만 넣은 첫 제품의 제작비')
        .replace(/MVP 제작/g,'핵심 기능만 갖춘 첫 제품 제작');
    }
    return s;
  }
  function text(value,context=''){
    if(!value||value.length>4500||/^(?:원문|서식명|파일명|메뉴명|공식 명칭)[:：]/.test(value))return value;
    const ctx=compact(context+' '+value);
    if(/(메뉴|버튼|탭)(?:를|을|에서| 이름)|파일 이름|파일명|공식 명칭|서식 이름/.test(value))return value;
    const result=value.split(protectedPart).map((s,i)=>i%2?s:phrase(s,ctx)).join('');
    if(numbers(result)!==numbers(value)||guard(result)!==guard(value))return value;
    return result;
  }
  function heading(value){
    if(!value||/[「『‘“\[<]/.test(value))return value
    return value.replace(/(요금) 납부\s*유예 대상과 신청$/,'$1을 나중에 낼 수 있는 사람과 신청 방법')
      .replace(/(요금) 납부\s*유예 대상$/,'$1을 나중에 낼 수 있는 사람')
      .replace(/(요금) 납부\s*유예 신청 기간·방법$/,'$1을 나중에 내고 싶을 때 신청 기간과 방법')
      .replace(/(요금) 납부\s*유예 취지$/,'$1을 내는 기한을 미뤄 주는 이유')
      .replace(/(요금) 납부\s*유예 신청$/,'$1을 나중에 내는 방법')
      .replace(/^구비\s*서류$/,'준비할 서류').replace(/^신청 자격 요건$/,'신청할 수 있는 사람')
      .replace(/^제출 기한$/,'서류를 내야 하는 날').replace(/^납부 기한$/,'돈을 내야 하는 날');
  }
  function write(row,c){
    if(!usable(c))return;
    for(const el of row.querySelectorAll(':scope > p, .meaning-group p, .easy-details > li')){
      if(el.children.length||el.matches('.review-reason,.meaning-label,.period-line,.calculation'))continue;
      const after=text(el.textContent,c.unit_evidence||c.text);
      if(after!==el.textContent)el.textContent=after;
    }
  }
  return {text,heading,write,usable};
})();
