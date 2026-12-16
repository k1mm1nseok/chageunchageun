// Keep display choices separate from extracted facts. Operate only on the copy
// for general documents. Never shorten an exception or edit a source excerpt.
const readingFocus=(()=>{
  const key=t=>String(t||'').replace(/\s+/g,'');
  const pointer=t=>!/[\d@%]|https?:|(?:해야|할수없|에만|인경우|인사람만|반드시|다만|예외로|에한해|않으면|이내|중하나)/.test(t)&&
    /^(?:[^.!?]{0,55})(?:다음과같(?:아요|습니다)|(?:다음|아래|뒤)(?:의)?(?:항목|목록|부분|표)?에(?:나열돼|나와|안내돼|적혀|정리돼)있어요|(?:대상자|기준|절차|종류|신청방법|배출요령|지켜야할요령|대상)을?를?안내해요)[.]?$/.test(t);
  const chrome=t=>/^(?:[·ㆍ•_◆※:|\-–—]+|CI|BI|LOGO|로고|기관로고|쪽번호|페이지번호|년월일부터년월일까지)$/i.test(t);
  const boiler=(heading,text,press)=>{
    const h=key(heading),t=key(text);
    if(chrome(t))return 'decoration';
    if(pointer(t))return 'pointer';
    if(h==='발행기관'&&/^[가-힣·]{2,30}(?:이|가)발행했어요\.$/.test(t))return 'issuer';
    if(t===h&&/^(?:.{0,10}(?:대학교총장|교육감|지사|시장|군수|구청장|관장|이사장|센터장))$/.test(t)&&/^[가-힣](?:\s+[가-힣]){2,}$/.test(text))return 'signature';
    if(press&&/담당부서와연락처$/.test(h)&&/책임자는/.test(t)&&/담당자는/.test(t)&&!/(신청|신고|예약|문의|상담|접수|운영시간|제출)/.test(t))return 'press-office';
    if(/^(?:평가주체|심사주체|심사위원구성)$/.test(h)&&/^(?:전문가로구성된)?(?:선정|심사|평가)위원회가(?:평가하고점수를매겨요|심사해요|평가해요)\.$/.test(t))return 'panel';
    if(/^(?:작성자|발행기관|공고기관|발급기관명|발신처)$/.test(h)&&/^[가-힣·]{2,25}(?:청|부|시|군|구|공단|시장|원장)(?:이에요|예요|입니다)[.]?$/.test(t))return 'byline';
    if(/^(?:인쇄)?(?:서식)?(?:용지|종이)(?:규격|크기|사이즈)$/.test(h)&&/mm|백상지|신문용지/.test(t)&&!/(제출|작성|신청|접수|출력|인쇄해야|제한|지켜|불가|반드시)/.test(t))return 'paper';
    if(/^(?:「[^」]+」)?(?:\[)?별지제?\d+호(?:의\d+)?서식(?:\])?(?:이에요|입니다)?\.?$/.test(t))return 'form-id';
    if(/^(?:보도자료)?(?:배포일과보도시점|보도시점|배포시점|보도일시|보도자료표기|보도가능시간)$/.test(h)&&/보도|배포/.test(t)&&!/(신청|자격|신고|제출)/.test(t))return 'press';
    if(press&&/^(?:담당부서와연락처|(?:실장|과장|팀장|주무관|담당자)(?:과|와)?(?:팀장|담당자|실장|주무관)?연락처)$/.test(h)&&
       !/(문의|상담|신청|신고|제출|예약|방문|서비스|안내전화|운영시간|민원|@)/.test(t)&&/연락처|사진유무/.test(t))return 'press-office';
    if(/^(?:위치도|지도|약도)(?:범례)?$/.test(h.replace(/^[㉠-㉻]/,''))&&
       /^.{0,8}(?:위치도|지도|약도)(?:에서|에는?).*(?:표시해요|지명이표시돼있어요)\.$/.test(t)&&!/[0-9]|예외|주의|이용해|해야|금지|출입/.test(t))return 'map-key';
    if(/(?:(?:취지|목적|배경)|홍보)$/.test(h)&&
       /(?:알리|높이|활성화하|발굴하|확대하|증진하)(?:기위한|려는)공고예요\.$/.test(t)&&!/[0-9]|우대|제외|제한|지원대상|자격/.test(t))return 'purpose';
    return '';
  };
  // Determine the press masthead from its position in the original, not a
  // keyword in the explanation. A public contact later in the PDF is distinct.
  function frontMatter(result){
    const parts=Object.entries(result.passages||{}).filter(([,p])=>p.text?.trim()&&(!p.page||p.page===1)).slice(0,10);
    const start=parts.slice(0,3).findIndex(([,p])=>/^(?:.{0,35})?보도(?:참고)?자료|보도일시.{0,35}배포번호/.test(key(p.text).slice(0,100)));
    const header=new Set(),preface=new Set();
    if(start>=0){
      for(let j=0;j<parts.length;j++){
        const [id,p]=parts[j],v=key(p.text);
        if(j<start){preface.add(id);continue}
        if(!/보도(?:참고)?자료|보도일시|배포번호|담당부서|책임자|담당자|(?:과장|부장|주무관|사무관|팀장|경정|수석).{0,50}\d{2,3}-\d{3,4}-\d{4}/.test(v))break;
        header.add(id);
      }
    }
    // Follow explicit attachment boundaries. A photo gallery or an exhibit
    // transcript is supplementary only when its source page has no user task.
    const appendix=new Set(),pages=new Map();
    const task=/신청|접수|심사|신고|등록|제출|지급|금액|문의|연락처|누리집|예약|참가|수수료|조건|유의|필수|제외|예외|준비물|대상자|입장|관람시간|운영시간|개방|휴관|위치도|약도|오시는길|이용방법|장소|제한|금지|마감|https?:|@|\d{1,2}:\d{2}|\d{2,3}-\d{3,4}-\d{4}/;
    if(header.size)for(const p of Object.values(result.passages)){
      if(p.page>1)pages.set(p.page,(pages.get(p.page)||'')+key(p.text));
    }
    let supplement=false;
    for(const [page,text] of [...pages].sort((a,b)=>a[0]-b[0])){
      if(/^(?:붙임|별첨|첨부|참고|부록)\d+/.test(text))
        supplement=/^(?:붙임|별첨|첨부|참고|부록)\d+[.)]?[^.]{0,28}(?:사진자료|활동사진|행사사진|전시모습|전시장모습|패널원고|주요전시품|작가약력|연혁)/.test(text);
      if(supplement&&!task.test(text))appendix.add(page);
    }
    const title=key(result.title),year=title.match(/^\d{4}/)?.[0];
    return (heading,c)=>{
      if(!isPlainClause({...c,table_rows:[]})||c.contextScope||c.contextFields||c.exception_context||c.kind&&c.kind!=='안내')return '';
      const t=key(c.text),h=key(heading);
      const bare=t.replace(/^\[?(?:붙임|별첨)\d+\]?/,'').replace(/(?:이에요|예요|입니다)\.$/,'');
      if(title.length>=5&&(bare===title||year&&bare===title+year)||h===t&&/^(?:수업|강의|교육)계획서$/.test(t)&&title.endsWith(t))return 'title';
      if(/^\[?(?:붙임|별첨|첨부자료|목차)\d*\]?$/.test(t)||t===h&&/^(?:.{1,12}개요|주요내용|세부일정|안내사항)$/.test(t))return 'heading';
      if(/^(?:공고|고시)(?:발행기관과)?번호$/.test(h)&&/^[가-힣()]{1,30}(?:공고|고시)\[?제?\d+[-–]?제?\d*호\]?(?:를냈어요|예요|입니다)?\.?$/.test(t))return 'notice-id';
      if(/(?:홍보|슬로건|문구)$/.test(h)&&/다는문구예요\.$/.test(t)&&!/[\d]|신청|제출|제한|예외|위험|금지|주의|필수/.test(t))return 'slogan';
      if(!t||/신청하|신청서|접수|제출|대상자|필수|의무|제한|제외|예외|단,|다만|경우|기한|까지|이내|이상|이하|마감|해야|하지않|불가|서명|증명|상담|신고|고객|민원|콜센터|신청문의|참여방법|입장|휴관|예약|운영시간|수수료|누리집에서|https?:|@/.test(t))return '';
      if(/^(?:-\d{1,4}-|\(?\d+쪽중제?\d+쪽\)?(?:이에요|입니다)?\.?)$/.test(t)&&
        c.sources.every(id=>/[-–]\d+[-–]|\d+쪽중제?\d+쪽/.test(key(result.passages[id]?.text))))return 'page';
      if(/^(?:.{1,30}시행규칙)?\[별지제\d+호(?:의\d+)?서식\](?:이에요|입니다)?\.?$/.test(t))return 'form-id';
      if(/^(?:발행부서|발행처|발간부서|발행기관)$/.test(h)&&/^[가-힣·]{3,35}(?:실|부|과|처|팀|국|센터)$/.test(t))return 'byline';
      if(/^(?:학년도·학기|공모전이름|문서제목|행사명|사업명|공고명|문서명|공모전명)$/.test(h)&&t.length>=5&&title.includes(t.replace(/(?:이에요|예요|입니다)\.$/,'')))return 'title';
      if(/^\d+\.(?:.{2,32})주요사항안내$/.test(t)||/^[^.!?]{2,42}(?:을|를)구분과내용으로안내해요\.$/.test(t))return 'pointer';
      if(!/[0-9]|대상|자격|조건|지역|거주|경력|활동|대학|전공|장애|취약|나이|청년|소득|거주|기간|한정|신청|우선|우대|지원금/.test(t)&&
         /(?:많은관심과참여를부탁드려요|많은참여를바라요)\.$/.test(t))return 'greeting';
      if(!header.size)return '';
      if(/^(?:첨부자료|붙임)/.test(h)&&/^(?:첨부자료|붙임).{1,110}사진1부예요\.보도자료의자세한자료와내용은.{1,72}문의할수있어요\.$/.test(t))return 'press-office';
      if(/^(?:붙임\d+(?:은|는))?.{0,22}(?:전시모습|사진자료|패널원고)(?:1부예요\.)?$/.test(t)&&/전시모습|사진자료|패널원고/.test(h))return 'caption';
      if(/^사진에표시된문구$/.test(h)&&/^[.·]+\d{1,5}$/.test(t))return 'caption';
      if(!/\d|신청|기간|대상|방법|시간|장소|입구로|주의|주소|표지판|찾아|경로|위치/.test(t)){
        if(/(?:당부|기대|소감)$/.test(h)&&/(?:바란다고|기대한다고|부탁한다고).{0,8}\.$/.test(t))return 'ceremony';
        if(/(?:모습|조감도|활동사진|전시실사진|자료사진)$/.test(h)&&/(?:모습이에요|조감도예요|사진을붙였어요|장면을보여줘요)\.$/.test(t))return 'caption';
      }
      if(appendix.size&&!task.test(t)&&!c.table_rows?.length&&c.sources.every(id=>appendix.has(result.passages[id]?.page)))return 'press-attachment';
      if(c.sources.every(id=>preface.has(id))&&!/\d/.test(t)&&(/문구|표어|슬로건|가치|지향/.test(h)||h===key(result.passages[c.sources[0]]?.text)))return 'slogan';
      if(c.sources.every(id=>header.has(id))){
        if(/^(?:이)?보도(?:참고)?자료(?:는|의|를)|^보도일시|^배포번호|보도할수있어요/.test(t)&&/보도일시|배포|보도할수/.test(t))return 'release';
        if(/담당자|책임자|담당부서|전화번호|연락처|문의처|문의$/.test(h)&&/과장|부장|직원|팀장|주무관|사무관|학예연구|실장|경정|담당자|책임자/.test(t)&&
          /\d{2,3}-\d{3,4}-\d{4}/.test(t)&&!/(신청|이용|지원사업|프로그램|관람|납부|참여|등록|피해|교육)(?:관련|안내|문의)|문의는/.test(t))return 'press-office';
      }
      if(!/\d/.test(t)&&/(?:라는|다는)제목이에요\.$|담은제목이에요\.$/.test(t))return 'caption';
      if(/^(?:주요안내|.*사진|.*포스터|붙임.*|첨부자료)$/.test(h)&&
        /^(?:[^.!?]{0,48}(?:공연|전시|교육|활동|행사|프로그램|전시품)사진|전시포스터)(?:1부)?(?:이에요|예요)?\.?$/.test(t))return 'caption';
      if(/사진설명$/.test(h)&&/^사진에는[^.!?]+(?:보여요|담겨있어요|나와있어요|있어요|실려있어요)\.$/.test(t)&&!/[월일시분]에|부터|기간|위치|주소|방법|장소|이용/.test(t))return 'caption';
      return '';
    };
  }
  function prepare(result){
    const source=Object.values(result.passages||{}).map(v=>key(v.text)).filter(Boolean);
    if(!source.length||result.guideOnly)return result;
    const press=source.slice(0,8).some(x=>/보도자료|보도시점|보도가능|즉시보도/.test(x));
    const blank=source.some(x=>/별지제?\d+호서식/.test(x))&&source.some(x=>/년월일(?:부터|[~∼])(?:기간)?년월일/.test(x))&&!source.some(x=>/\d{4}년\d{1,2}월\d{1,2}일/.test(x));
    const dated=result.items.some(i=>i.clauses.some(c=>/(공고|게시|고시|공표|발행)(일|한날|당일|날짜)(?:을|로|부터|현재|기준|이후|전|당시|까지|에)|공고일\s*\d/.test(key(c.text))));
    const omitted=[],classify=frontMatter(result);
    if(source.every(chrome)){
      // A stored result from an image-only page with a tiny logo text layer.
      // Keep every page accessible, never call this a successful explanation.
      const refs=Object.keys(result.passages);
      return {...result,noContent:true,sections:[{id:'source',title:'원본 문서'}],
        items:refs.map(ref=>({group:'source',heading:'원본 문서',clauses:[{state:'needs_review',
          sources:[ref],text:result.passages[ref].page+'쪽의 글자를 읽지 못했어요.',kind:'안내'}]}))};
    }
    const items=result.items.map(i=>{
      if(i.scope)return i;
      const clauses=i.clauses.filter(c=>{
        const role=classify(i.heading,c);
        if(role==='press-office'&&/(?:누리집|홈페이지|웹사이트|[a-z0-9-]+\.[a-z]{2,})/i.test(c.text)){
          // A standalone web address can share its evidence with the credits.
          const link=c.text.match(/(?:^|\.\s+)((?:관련 )?(?:누리집|홈페이지|웹사이트)(?:은|는) [a-z0-9.-]+(?:이에요|예요)\.)$/i);
          if(link&&c.sources.some(id=>result.passages[id]?.text?.includes(link[1].split(' ').at(-1).replace(/(?:이에요|예요)\.$/,'')))){
            c.text=link[1].replace(/^(?:관련 )?누리집은 /,'홈페이지는 ');c.reading_structure=null;c.reading_notes=[];delete c.originalExplanation;
          }
          return true;
        }
        if(role){omitted.push({ids:c.fact_ids||[],sources:c.sources,reason:role});return false}
        // A table-shaped *press credit* has the same meaning as a byline.
        // Do not apply this exception to a public help line or a contact directory.
        if(press&&c.state==='generated'&&!c.checks?.length&&!c.scope&&!c.contextScope&&!c.contextFields&&
          /^(?:실장|팀장|과장|주무관)(?:과|와)(?:팀장|담당자|주무관)연락처$/.test(key(i.heading))&&
          /^(?:(?:실장|팀장|담당자|과장)[가-힣]{2,5}의연락처는[\d-]+(?:이고,|이에요\.|예요\.)){1,3}$/.test(key(c.text))){
          omitted.push({ids:c.fact_ids||[],sources:c.sources,reason:'press-office'});return false;
        }
        if(!isPlainClause(c)||c.contextScope||c.contextFields||c.exception_context||c.kind==='예외')return true;
        const h=key(i.heading),t=key(c.text);
        let reason=boiler(h,t,press);
        if(!reason&&!dated&&/^(공고|게시|발행)(일|날짜)(와|과)발행자$/.test(h)&&
          /^\d{4}년\d+월\d+일에[가-힣·()]{1,32}(?:공고|게시|발행)했어요[.]$/.test(t))reason='issuer';
        if(press&&/연락처$/.test(h)&&/^(?:(?:실장|팀장|담당자|과장)[가-힣]{2,5}의연락처는[\d-]+(?:이고,|이에요\.|예요\.)){1,3}$/.test(t))reason='press-office';
        if(press&&!reason&&/\. 담당자는 [가-힣]{2,5}이며 연락처는 [\d-]+(?:이에요|예요)\.$/.test(c.text)&&!/문의|신청|접수|상담/.test(t)){
          c.text=c.text.replace(/ 담당자는 [가-힣]{2,5}이며 연락처는 [\d-]+(?:이에요|예요)\.$/,'');
        }
        if(press&&c.reading_structure?.lead?.startsWith(c.text+' 담당자는 ')){
          c.reading_structure={...c.reading_structure,lead:c.text};delete c.originalExplanation;
        }
        if(blank&&/공고해요\.공고한날짜와공고자도적어요\.$/.test(t)){
          c.text='공고한 날짜와 공고자를 적어요.';c.reading_structure=null;delete c.originalExplanation;
        }
        if(!reason&&blank&&/공고|제한내용/.test(h)&&/공고해요\.$/.test(t)&&!/(적어|작성|부터|까지|제외|경우)/.test(t))reason='blank';
        if(!reason&&c.text&&(!c.reading_structure||c.reading_structure.lead===c.text)){
          let plain=c.text;
          if(/^(?:파일제목|파일이름|파일명)$/.test(h)&&/실명|이름|성명/.test(plain)){
            plain=plain.replace(/(?<=\.) 예를 들면 [‘“][^‘’“”]{2,68}[’”](?:이에요|예요)\.$/,'');
          }
          if(/^(?:심사항목|기본항목확인)$/.test(h))
            plain=plain.replace(/^.{1,14}에서 (?:필수 )?기본 항목을 확인해요\. (?=.{4,})/,'');
          plain=plain.replace(/전전월 말일/g,'두 달 전 마지막 날');
          if(plain!==c.text){
            c.text=plain;delete c.originalExplanation;
            if(c.reading_structure)c.reading_structure={...c.reading_structure,lead:plain};
          }
        }
        if(!reason&&t===h&&/^(?:모집대상|신청대상|참가신청서접수|첨부서류|신청방법|기타|안내제목|신청자격|제출서류|지원내용)$/.test(t))reason='heading';
        if(!reason&&/^(?:주요안내|신청안내)$/.test(h)&&/^(?:온라인신청은|어떤혜택이있나요)[?？]$/.test(t)&&
          !source.some(x=>/자주묻는질문|FAQ|질의응답/.test(x)))reason='heading';
        if(!reason&&press&&/발언|소감|협약식참석자|협업지속계획/.test(h)&&
           !/[0-9]|지원대상|의무|제외|기한|접수|신청|해야|반드시|참여방법/.test(t)&&/참석해|말했|강조했|기대해|추진할계획/.test(t))reason='ceremony';
        // Widely separated columns can make the audience in one table look
        // like the recipient of an unrelated payment. Keep a direct PDF link.
        if(!reason&&/(?:금액|한도|대여|지급액)/.test(h)&&/\S.*\n {65,}[\d,]+\s*만?원/.test(c.unit_evidence||'')&&
          /(?:계층|대상자|수급자|가구|장애인)(?:은|는).{0,12}\d/.test(t)){
          c.state='needs_review';c.text='표에서 대상과 금액이 어느 항목에 해당하는지 구분하기 어려워요. 원문 표를 확인해 주세요.';
          c.reading_structure=null;c.reading_notes=[];delete c.originalExplanation;
        }
        if(!reason&&blank&&t===h&&!/\d|조건|예외|신청|제외|제출/.test(h))reason='heading';
        if(!reason)return true;
        omitted.push({ids:c.fact_ids||[],sources:c.sources,reason});return false;
      });
      if(clauses.length===1&&/^(?:관련 )?(?:누리집|홈페이지|웹사이트)(?:은|는) /.test(clauses[0].text)&&/담당|연락처/.test(i.heading))
        return {...i,heading:'공식 홈페이지',clauses};
      return {...i,clauses};
    }).filter(i=>i.clauses.length);
    if(!items.length)return result;
    // Attach a verbatim application window to a real body row. The review
    // appendix is moved out of the body and cannot be a jump destination.
    const missing=new Set(items.flatMap(i=>i.clauses.flatMap(c=>c.missing_explanation?c.sources||[]:[])));
    const blocks=[...missing].filter(id=>{
      const p=result.passages[id],t=p?.text?.trim();
      return t&&!p.ocr&&!p.incomplete_extraction&&!p.unreadable_page&&!p.ambiguous_panel&&t.length<=190&&
        /(?:신청|접수)\s*기간/.test(t)&&/온라인\s*[가-힣]{1,8}신청/.test(t)&&
        (t.match(/\d{1,2}:\d\d/g)||[]).length===2&&/[~∼]/.test(t)&&
        !items.some(i=>i.clauses.some(c=>c.sources?.includes(id)&&c.state!=='needs_review'&&time.test(c.text)));
    });
    if(blocks.length===1){
      const id=blocks[0],text=result.passages[id].text.trim();
      const i=items.findIndex(v=>v.clauses.some(c=>c.state==='generated'&&c.sources?.some(ref=>result.passages[ref]?.page===result.passages[id].page)));
      if(i>=0)items.splice(i+1,0,{group:items[i].group,heading:'신청 기간과 방법 (원문)',clauses:[{
        state:'source_only',kind:'원문',unit_evidence:text,text,sources:[id],direct_sources:[id],windowExcerpt:true
      }]});
    }
    const ids=new Set(items.map(i=>i.group));
    const sections=result.sections.filter(s=>ids.has(s.id)).map(s=>{
      if(/담당|연락처/.test(s.title)&&items.filter(i=>i.group===s.id).every(i=>i.heading==='공식 홈페이지'))return {...s,title:'공식 홈페이지'};
      return s;
    });
    return {...result,items,sections,omitted,blankForm:blank};
  }
  const getSource=r=>r.row.closest('.reading-row')?.querySelector('.evidence-sheet')?.locator?.passages;
  const whole=r=>isPlainClause(r.clause)&&!r.clause.contextScope&&!r.clause.contextFields&&!r.clause.exception_context&&
      !!r.row.closest('.reading-row')?.querySelector('.row-source');
  const time=/\d{1,2}월\s*\d{1,2}일|\d{1,2}:\d\d|\d{1,2}일\s*이내|\d{1,2}\.\s*\d{1,2}\./;
  const field=(r,role,label,text=r.clause.text)=>({row:r.row,role,label,text,refs:r.clause.direct_sources?.length?r.clause.direct_sources:r.clause.sources,units:[r.clause.unit_evidence||r.clause.text]});
  // A stand-alone heading or a sentence that depends on missing context is
  // not an answer. Questions remain in the original FAQ with their answers.
  function usable(t){
    const s=key(t);
    return !!s&&!chrome(s)&&!pointer(s)&&!/[?？]$|(?:내용|자세히)보기$|사진유무와공개여부|선택표시가확인되지않|(?:표시|기재)여부를확인할수없|원문이불분명|^(?:그날|그기간|이때|이경우|위에서|이금액|위내용|해당기간|그때|이방법)(?:이|은|에|을|부터|까지|에는|만|에도|로|으로)/.test(s);
  }
  // Check every path, including the fallback for documents without topics.
  function finish(rows,initial,entries){
    const byRow=new Map(rows.map(r=>[r.row,r]));
    const safe=rows.filter(whole);
    const find=pattern=>safe.filter(r=>pattern.test(key(r.heading))&&usable(r.clause.text)&&r.clause.text.length<=220);
    let list=[];
    const add=e=>{
      if(!e||!usable(e.text))return;
      const r=byRow.get(e.row),t=key(e.text),h=key(r?.heading);
      if(!r)return;
      if(e.role==='caution'&&/지원확대필요|도입배경|추진목적|사업의필요성|기대효과|정책방향/.test(h)&&!/[0-9]|제출|신청|환수|취소|제외|금지|기한/.test(t))return;
      if(/^(?:앞으로|이후).{1,55}(?:제외될|환수될|취소될)/.test(t)&&whole(r)&&r.clause.text.endsWith(e.text)&&r.clause.text.length<=180)
        e=field(r,e.role,e.label);
      if(e.role==='how'&&/^(?:접수|신청) 방법$/.test(e.label)&&/^.{2,14}(신청|접수)방법$/.test(h)&&!/^신청방법$|^접수방법$/.test(h))
        e={...e,label:r.heading};
      if(e.role==='who'&&/결정해알|통보해|결과를알려|결과를통지/.test(t)&&!/(?:신청|지원)할수/.test(t))return;
      if(e.role==='when'&&/신청기간/.test(key(e.label))&&/^(?:.+?)신청기간은/.test(t)&&!/^신청기간은/.test(t)){
        const name=e.text.match(/^([가-힣A-Za-z]{2,12}) 신청 기간은/);
        if(name)e={...e,label:name[1]+' 신청 기간'};
      }
      if(e.role==='who'&&/유족/.test(t)&&/증명|서류/.test(t))e={...e,label:'유족이 신청할 때'};
      if(/^(?:주의할점|조건과예외)$/.test(key(e.label))&&/\d[·ㆍ]\d/.test(t)&&/금액 단위는/.test(r.clause.text)){
        const unit=r.clause.text.match(/금액 단위는 [^.]+순서예요\./);
        if(unit)e={...e,role:'what',label:'가격표 읽는 방법',text:unit[0]};
      }
      if(/^(?:공고번호|인쇄용지규격|보도자료표기|공고자|보도시점|위치도범례)$/.test(h))return;
      if(e.role==='when'&&/연령|출생연도|나이기준/.test(h)&&/연령|출생연도/.test(t))e={...e,label:'나이 기준',role:'eligibility'};
      if(e.role==='who'&&/우대해요|우대합니다|가점을줘요|우선선발해요/.test(t)&&!/자격|지원할수|신청할수/.test(t))e={...e,role:'eligibility',label:'우대 조건'};
      if(e.role==='who'&&/(?:지급|지원)(?:이|을)?중단|환수될/.test(t))e={...e,role:'caution',label:'지원이 중단되는 경우'};
      if(['recruitment','application'].includes(r.purpose)&&e.role==='how'&&/증명서|확인서|등록증|증빙서류/.test(t)&&/제출해야/.test(t)&&!/@|방문|우편|온라인|인터넷/.test(t))e={...e,label:'해당할 때 내는 서류',role:'bringRule'};
      if(e.role==='how'&&/받은사람은|지원후에|지원받은뒤/.test(t)&&/수령확인서|설문조사/.test(t))e={...e,label:'받은 뒤 할 일',role:'caution'};
      if(e.role==='who'&&/금액을확인한뒤입금/.test(t))e={...e,role:'how',label:'납부 방법'};
      if(/^(?:도서관|기관|주최측|운영기관|주최기관)?사정.{0,18}일정.{0,16}바뀔수있어요\.$/.test(t)&&!list.some(v=>v.role==='when'))return;
      if(list.some(v=>key(v.text)===t&&v.label===e.label))return;
      list.push(e);
    };
    for(const e of entries){
      if(!usable(e.text)&&/^그날/.test(key(e.text))){
        const r=byRow.get(e.row);
        if(r&&whole(r)&&r.clause.text.length<155&&/기한|일까지/.test(r.clause.text))add(field(r,'when',r.heading));
      }else add(e);
    }
    for(const e of initial){
      if(!list.some(v=>v.role===e.role)&&(/^(bring|bringRule|eligibility|attachment|window)$/.test(e.role)||
        /\d+\s*(cm|㎝|세|살|kg|㎏|명|개월)/i.test(e.text)&&/금지|수 없|불가|제외/.test(e.text)))add(e);
    }
    const replaceIntro=e=>{list=list.filter(v=>v.role!=='intro');add(e)};
    const windowRows=find(/^(?:신청|접수|제출|지원서접수|서류접수|입사지원서접수)(?:기간|일시|기한|마감)(?:과개찰|과장소)?$/)
      .filter(r=>time.test(r.clause.text)&&/부터|까지|이내|[~∼]/.test(r.clause.text));
    if(windowRows.length===1&&list.some(e=>/공고기간|게시기간/.test(key(e.label)))){
      list=list.filter(e=>!/공고기간|게시기간/.test(key(e.label)));
      add(field(windowRows[0],'when','접수 기간'));
    }
    const early=find(/조기마감|선착순모집/).filter(r=>/조기|일찍|정원/.test(r.clause.text));
    if(early.length===1&&list.some(e=>e.role==='when')&&!list.some(e=>/조기|일찍/.test(e.text)))add(field(early[0],'caution','일찍 마감되는 경우'));
    // The lead of an announcement and a route-specific closure carry more
    // information than press credits or a single bus number.
    const news=find(/업무협약|공동개최|행사개요|행사일시|전시기간과장소/);
    if(news.length&&(!list.length||list.every(e=>e.role==='intro'||/교류하며|소개해요|소감을|전시를열고/.test(key(e.text))))){
      list=[];
      const lead=news.find(r=>/개최|열려|열릴|체결/.test(r.clause.text));
      if(lead){
        replaceIntro(field(lead,'what',lead.heading));
        const schedule=news.find(r=>r!==lead&&time.test(r.clause.text)&&/장소|일시/.test(r.heading));
        if(schedule)add(field(schedule,'when',schedule.heading));
      }
    }
    const traffic=find(/통행제한기간|교통통제시간|통제일시|통제기간|전면통제|구간통제/).filter(r=>time.test(r.clause.text));
    if(traffic.length&&!list.some(e=>e.role==='when')){
      list=list.filter(e=>e.role!=='intro');const seen=new Set();
      for(const r of traffic){
        if(seen.has(key(r.clause.text)))continue;
        seen.add(key(r.clause.text));if(seen.size>3)break;
        add(field(r,'when',r.heading));
      }
      const changes=find(/기간변동|통제기간변경/);
      if(changes.length)add(field(changes[0],'caution','기간이 달라지는 경우'));
    }
    if(traffic.length&&list.length<=2){
      const roads=find(/^도로종류$|^통제구간과무정차정류소$/);
      if(roads.length&&roads.length<=4){
        for(const r of roads.filter(r=>r.heading==='도로 종류'))add(field(r,'place','통제 도로'));
        if(!roads.some(r=>r.heading==='도로 종류'))add(field(roads[0],'place',roads[0].heading));
      }
    }
    if(list.some(e=>/^주소를누르지/.test(key(e.text)))){
      const action=find(/주소|URL|피해예방/).find(r=>/사칭|문자|내세워/.test(r.clause.text)&&/누르지/.test(r.clause.text));
      if(action){list=list.filter(e=>!/^주소를누르지/.test(key(e.text)));add(field(action,'caution','주의할 점'))}
    }
    const blank=safe.find(r=>/기간을 적어요|시작 날짜와 끝 날짜/.test(r.clause.text)&&
      Object.values(getSource(r)||{}).some(p=>/년월일부터(?:기간)?년월일까지/.test(key(p.text))));
    if(blank)return [field(blank,'how','서식 작성 방법')];
    const limits=find(/입장|출입|이용제한|탑승|출입제한/).filter(r=>/\d+\s*(?:cm|㎝|세|살|kg|㎏)/i.test(r.clause.text)&&/금지|수 없|불가/.test(r.clause.text));
    if(limits.length===1&&!list.some(e=>key(e.text).includes(key(limits[0].clause.text.split('.')[0]))))
      add(field(limits[0],'caution','이용 제한'));
    const qualified=find(/^(?:참여|지원|신청)자격과우선/);
    if(qualified.length===1&&list.some(e=>e.role==='who'&&/층에는|예를들어/.test(key(e.text)))){
      list=list.filter(e=>e.role!=='who');add(field(qualified[0],'who',qualified[0].heading));
    }
    const paths=find(/^(?:.{2,16}신청자격|신청대상[:：].+)$/);
    if(paths.length>=2&&paths.length<=4&&new Set(paths.map(r=>r.heading)).size===paths.length&&
       paths.every(r=>/신청할수|신청대상/.test(key(r.clause.text)))&&
       list.some(e=>e.role==='who'&&paths.some(r=>r.row===e.row))){
      list=list.filter(e=>!(e.role==='who'&&paths.some(r=>r.row===e.row)));
      for(const r of paths)add(field(r,'who',r.heading.split(/[:：]/)[0]));
    }
    const common=find(/^공통(?:제출|구비|준비)서류$/);
    if(common.length===1&&!list.some(e=>key(e.text).includes(key(common[0].clause.text))))add(field(common[0],'bring','공통 서류'));
    // Preserve the exact phase label and the verbatim date together. A single
    // extracted date is ambiguous when several rounds use the same header.
    const excerpts=rows.filter(r=>r.clause.state==='source_only'&&/^(?:모집|접수|신청)기간\(원문발췌\)$/.test(key(r.heading)));
    if(excerpts.length>1&&excerpts.length<=4&&list.some(e=>excerpts.some(r=>e.row===r.row))){
      const phases=excerpts.map(r=>{
        const c=r.clause,id=c.sources[0],src=getSource(r)?.[id]?.text||'',i=src.indexOf(c.unit_evidence);
        const part=i>=0?src.slice(0,i).match(/\[(\d+차\s*(?:모집|신청|접수))\][^\[\]]{0,130}$/):null;
        return part?field(r,'when',part[1]+' 기간 (원문)'):null;
      });
      if(phases.every(Boolean)&&new Set(phases.map(x=>x.label)).size===phases.length){
        list=list.filter(e=>!excerpts.some(r=>e.row===r.row));phases.forEach(add);
      }
    }
    // Do not display a deadline twice. Keep the full sentence and its caveat
    // together when a shorter excerpt repeats the same complete time window.
    const numbers=t=>t.match(/\d+/g)?.join('/')||'';
    const dates=list.filter(e=>e.role==='when'&&time.test(e.text));
    for(const date of dates){
      const longer=list.find(e=>e.role==='caution'&&time.test(e.text)&&numbers(e.text)===numbers(date.text)&&
        /접수|모집/.test(date.label)&&/^(?:모집및심사일정)?(?:접수|모집)(?:기간)?(?:은|는)/.test(key(e.text))&&
        /일정이바뀔|이후접수/.test(key(e.text)));
      if(longer&&dates.length===1){
        list=list.filter(e=>e!==longer);
        list[list.indexOf(date)]={...longer,role:'when',label:date.label.replace(/\s*\(원문\)$/,''),text:longer.text.replace(/^모집 및 심사 일정\s+/,'')};
      }
    }
    const windowExcerpt=rows.find(r=>r.clause.windowExcerpt);
    if(windowExcerpt&&!list.some(e=>e.role==='when'&&/^(?:신청|접수)\s*기간/.test(e.label)))
      list.unshift(field(windowExcerpt,'when',windowExcerpt.heading,windowExcerpt.clause.text.replace(/\s+/g,' ')));
    for(const r of rows){
      for(const limit of r.clause.contextFields||[]){
        if(limit.role!=='caution'||!/제한|금지|제외/.test(limit.label)||!/[0-9]/.test(limit.text))continue;
        if(!list.some(e=>key(e.text).includes(key(limit.text))))add({...limit,row:r.row});
      }
    }
    if(!list.length){
      const r=find(/방법|신청|접수|일정|신고|준비물|작성|신청절차|안전|예약|변경|필수|주의|운영시간|통제/).find(r=>
        /해야|하세요|\d+시|\d+일|방문|신청해요|등록해요|제출해요/.test(r.clause.text)&&!/^다만|^그|^단,|^또는|^예를/.test(r.clause.text));
      if(r)add(field(r,'intro',r.heading));
    }
    if(!list.length){
      const r=safe.find(r=>/원문이 불분명|분명하지 않|확인하기 어려/.test(r.clause.text));
      if(r)list.push(field(r,'caution','원문에서 확인할 항목',r.heading+'에 관한 설명이 불분명해요. 원문을 함께 봐 주세요.'));
    }
    const order=['intro','what','who','eligibility','income','assets','vehicle','when','route','how','window','place','bring','bringRule','attachment','duration','caution','contact'];
    return list.sort((a,b)=>order.indexOf(a.role)-order.indexOf(b.role));
  }
  return {prepare,finish,usable};
})();
