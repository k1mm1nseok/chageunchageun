// Glosses belong to the reading view. Do not change the original explanation,
// eligibility checks, RAG records, audio scope warnings or PDF anchors.
const readingWords=(()=>{
  const key=s=>String(s||'').normalize('NFC').replace(/\s+/g,'');
  const basic=new Set(('신청 신청인 신청자 신청일 신청기간 신청자격 제출 접수 접수처 접수기간 접수일 기한 기간 기준 대상 날짜 공고 공고일 모집 공모 필수 필수서류 선택 유의사항 첨부 첨부서류 서류 자료 서명 사본 원본 통장사본 수령 지급 납부 통보 발급 발급기관 유효기간 신청서 신청서류 접수방법 신청방법 선착순 일정 누리집 취지').split(' '));
  const bound=/^(?:(?:만)?[\d,.]+(?:억|만|천)?(?:원|세|명|인|회|건|년|개월|달|일|주|시간|분|점|장|%|㎡)?)?(?:이상|이하|이내|미만|초과)$/;
  const special=n=>['age_scope','numeric_unit_rule'].includes(n.origin);
  const useful=n=>n?.term&&n.explanation&&(special(n)||(
    n.origin!=='numeric_boundary_rule'&&!basic.has(key(n.term))&&!bound.test(key(n.term))));
  // Short editorial definitions, not new facts about a particular program.
  // Require the term in the rendered clause AND its own cited source, plus a
  // contextual signal. A hit elsewhere in the same document is insufficient.
  const cards=[
    ['날인',/서명|도장|인감|서류|신청서|동의서/,'서류에 도장을 찍는 일이에요.'],
    ['직인',/날인|대표|기관|확인|학교|서류/,'기관이나 단체에서 공식 문서에 찍는 도장이에요.'],
    ['소인',/우편|우체국|등기|우송/,'우체국에서 우편물을 받은 날짜 등을 표시해 찍는 도장이에요.',/어린이|대인|입장료/],
    ['액셀러레이팅',/창업|스타트업|사업화/,'창업한 팀이 더 성장할 수 있게 교육이나 조언 등으로 돕는 일이에요.'],
    ['MVP',/시제품|사업화|창업|멘토링|제품개발/,'사람들이 써 보고 의견을 줄 수 있도록 꼭 필요한 기능만 넣어 만든 첫 제품이에요.',/선수|경기|스포츠/],
    ['PMF',/시장반응|제품시장|사업화|스타트업/,'제품이나 서비스가 고객이 원하는 것과 얼마나 잘 맞는지를 뜻해요.'],
    ['증빙자료',/제출|증명|첨부|확인|지원|서류/,'설명한 내용이 사실임을 보여 주는 자료예요.'],
    ['증빙서류',/제출|첨부|확인|지원|신청/,'적은 내용이 사실임을 보여 주는 서류예요.'],
    ['관할',/주소지|거주지|기관|관청|세무서|시군구|경찰서|사무소|센터|법원/,'그 지역이나 일을 맡아서 처리한다는 뜻이에요.'],
    ['자부담금',/지원|사업|비용|금액/,'비용 중에서 지원받는 사람이 직접 내는 돈이에요.'],
    ['결격사유',/응시|채용|지원|선정|선발|자격|취소|임용|합격|제외|해당/,'규정에 따라 자격을 얻거나 유지할 수 없게 되는 이유예요.'],
    ['납부유예',/세금|요금|납부기한|보험료|공과금|납기/,'돈을 내는 기한을 뒤로 미루는 거예요. 내야 할 돈이 없어지는 건 아니에요.'],
    ['납기일',/세금|요금|보험료|청구|납부/,'돈을 내야 하는 마지막 날이에요.',/납품|공사|발주/],
    ['분할납부',/세금|요금|보험료|금액|개월|분납/,'내야 할 돈을 여러 번에 나눠 내는 거예요.'],
    ['본인부담금',/이용|지원|요금|서비스|급여|비용|결제|신청/,'비용 중에서 이용자가 직접 내는 돈이에요.'],
    ['법정대리인',/동의|보호자|부모|미성년|서명|신청|후견|아동/,'법에 따라 본인을 대신해 결정하거나 동의할 수 있는 사람이에요.'],
    ['위임장',/대리|대신|위임자|제출|서류/,'다른 사람에게 내 일을 대신하도록 맡겼다는 서류예요.'],
    ['부정수급',/급여|지원|보조금|환수|지급|이용권/,'거짓이나 부당한 방법으로 지원을 받는 일이에요.'],
    ['소명자료',/증빙|제출|사유|사실|확인|이의/,'어떤 일이 왜 생겼는지 또는 내 설명이 사실인지 보여 주는 자료예요.'],
    ['소급 적용',/지급|지원|신청|시행|기준|변경/,'바뀐 기준을 그보다 앞서 일어난 일에도 적용한다는 뜻이에요.'],
    ['기준 중위소득',/가구|소득기준|선정|지원|%/,'정부가 복지 지원 대상을 정할 때 쓰는 소득 기준이에요. 가구원 수에 따라 금액이 달라요.'],
    ['소득인정액',/선정|조사|재산|소득기준|가구/,'지원을 결정할 때 소득과 재산을 기준에 따라 돈으로 계산한 금액이에요.'],
    ['경력증명서',/근무|경력|재직|서류|제출/,'어디에서 얼마 동안 어떤 일을 했는지 보여 주는 서류예요.'],
    ['재직증명서',/직장|근무|재직|서류|제출/,'현재 어느 직장에서 일하는지 증명하는 서류예요.'],
    ['구비서류',/신청|제출|접수|방문|발급/,'미리 준비해야 하는 서류예요.'],
    ['원천징수',/소득세|세금|급여|수당|지급/,'돈을 주는 쪽이 세금을 미리 떼어 대신 내는 거예요.'],
    ['가산점',/점수|평가|우대|만점|채점|대상|증명/,'정해진 조건에 맞으면 원래 점수에 더해 주는 점수예요.'],
    ['이의신청',/결정|결과|처분|통지|불복|심사|제기/,'결정에 동의하지 않아 다시 살펴봐 달라고 요청하는 일이에요.'],
    ['임차인',/주택|상가|건물|임대|보증금/,'집이나 물건 등을 빌려 쓰는 사람이나 단체예요.'],
    ['임대인',/주택|상가|건물|임차|보증금/,'집이나 물건 등을 빌려주는 사람이나 단체예요.'],
    ['공시송달',/통지서|반송|공고|우편/,'문서를 직접 전하기 어려워 그 내용을 공개해 알리는 절차예요.'],
  ].map(([term,context,explanation,exclude])=>{
    const word=[...key(term)].join('\\s*');
    const prefix=term==='날인'?'(?:^|서명|[^가-힣a-zA-Z0-9])':'(?:^|[^가-힣a-zA-Z0-9])';
    const match=new RegExp(prefix+word+'(?:한|하고|해야|또는|으로부터|으로|부터|까지|만|도|이나|와|과|은|는|이|가|을|를|의|에|에는|인|란|하고|하는|하면|해요|합니다|입니다|이에요|시|여부|자)?(?![가-힣a-zA-Z0-9])');
    return {term,context,explanation,exclude,match};
  });
  const family=name=>({가점:'가산점',납기일:'납부기한',자부담:'자부담금',증빙자료:'증빙서류'})[name]||name;
  function select(c,visible,passages,refs,seen){
    if(c.state==='needs_review'&&c.confirmation?.type==='generation_error')return [];
    const ids=c.direct_sources?.length?c.direct_sources:(c.sources||[]);
    const notes=(c.reading_notes||refs.filter(r=>r.eligible_source_ids?.some(id=>ids.includes(id)))).filter(useful);
    const text=key(visible);
    const chosen=new Map();
    for(const n of notes){
      const name=key(n.term);
      if(special(n)||text.includes(name)||n.aliases?.some(a=>text.includes(key(a))))chosen.set(name,n);
    }
    if(c.state==='generated'&&!c.review_failure&&!c.missing_explanation&&!c.meaning_uncertainty&&!c.checks?.length){
      const evidence=ids.map(id=>passages?.[id]).filter(p=>p?.text&&!p.unreadable_page&&!p.incomplete_extraction);
      for(const card of cards){
        if(!text.includes(key(card.term))||!card.match.test(visible))continue;
        if(!evidence.some(p=>card.match.test(p.text)&&card.context.test(key(p.text))&&!card.exclude?.test(key(p.text))))continue;
        const name=key(card.term),prior=chosen.get(name);
        if(!prior||['기준중위소득','관할','증빙자료','증빙서류','자부담금'].includes(name))chosen.set(name,{...prior,term:card.term,explanation:card.explanation});
      }
    }
    // Keep contextual guidance (e.g. which person's age counts) and do not
    // explain a shorter substring of a longer term as a separate concept.
    const all=[...new Map([...chosen.values()].map(n=>[family(key(n.term)),n])).values()];
    const help=all.filter(special);
    const display=all.filter(n=>!special(n)&&!seen.has(family(key(n.term)))&&
      !all.some(other=>other!==n&&key(other.term).includes(key(n.term)))&&
      !text.includes(key(n.explanation))&&!text.includes(key(n.term)+',즉')&&
      !['‘'+n.term+'’','“'+n.term+'”'].some(q=>['은 ','는 ','이란 ','란 '].some(s=>visible.includes(q+s))&&/뜻해요|말해요|뜻이에요/.test(visible)));
    const rank=n=>/결격|위임|본인부담|인정액|중위소득|무주택|대리인|차상위|환수|이의신청|유예|후견인|부정수급/.test(key(n.term))?0:1;
    return help.concat(display.sort((a,b)=>rank(a)-rank(b)).slice(0,2));
  }
  return {select,key:s=>family(key(s)),useful,special};
})();
