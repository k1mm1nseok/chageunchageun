// A display-only reconciliation pass. Never edit the stored notice, source blocks,
// verification flags or the set of fact IDs. Accept unique, local matches only.
const readingContext=(()=>{
 const tight=s=>(s||'').replace(/\s/g,'');
 const sentences=s=>s.split(/(?<=[요다죠][.!?])\s+|\n+/).filter(Boolean);
 const clean=s=>s.replace(/^[\s•○◦□❍-]+/,'').trim();
 const fieldNames={접수기간:'when',신청기간:'when',등록기간:'when',모집기간:'when',이용기간:'when',운영기간:'when',납부기간:'when',교육기간:'when',접수방법:'how',신청방법:'how',접수처:'how',신청자격:'who',지원대상:'who',신청대상:'who',교육장소:'place',접수장소:'place',교육비:'what',참가비:'what',준비물:'bring'};
 function aligned(lines){
   const pairs=new Map(),seen=new Set();
   for(const h of lines){
     const name=tight(clean(h.text));
     if(!fieldNames[name]||!h.box)continue;
     if(seen.has(name)){pairs.delete(name);continue}
     seen.add(name);
     const [x,y,w,height]=h.box;
     const near=lines.filter(l=>l!==h&&l.box);
     const right=near.filter(({box:[a,b]})=>a>=x+w-.012&&a-x<.25&&Math.abs(b-y)<Math.max(.011,height*.65));
     const below=near.filter(({box:[a,b]})=>Math.abs(a-x)<.045&&b>y+.007&&b-y<.052).sort((u,v)=>u.box[1]-v.box[1]);
     if(right.length>1||(!right.length&&below[1]&&below[1].box[1]-below[0].box[1]<.008))continue;
     const val=right[0]||below[0];if(!val||fieldNames[tight(clean(val.text))])continue;
     let text=clean(val.text);
     if(val===below[0] && /^\(.*https?:\/\/[^ ]+\)$/.test(below[1]?.text||''))text+=' '+below[1].text;
     pairs.set(name,text);
   }
   return pairs;
 }
 function period(t){
   const m=tight(t).match(/^(\d{4})[./](\d{1,2})[./](\d{1,2})\.?[~–-](?:(\d{4})[./])?(\d{1,2})[./](\d{1,2})\.?$/);
   if(!m)return;
   const [,y,a,b,z=y,c,d]=m.map(Number);
   const year=z||y;
   const date=(y,m,d)=>m>0&&m<13&&d>0&&d<=new Date(y,m,0).getDate()?Date.UTC(y,m-1,d):NaN;
   if(date(y,a,b)<=date(year,c,d))return y+'년 '+a+'월 '+b+'일부터 '+(year===y?'':year+'년 ')+c+'월 '+d+'일까지';
 }
 function rewrite(c,text){
   if(!text||c.text===text)return;
   c.text=text;delete c.originalExplanation;
   if(c.reading_structure)c.reading_structure={...c.reading_structure,lead:text};
 }
 function attach(c,refs){c.relatedSources=[...new Set([...(c.relatedSources||c.sources),...refs])]}
 function tag(c,role,label,text=c.text){(c.contextFields??=[]).push({role,label,text,refs:c.relatedSources||c.sources})}
 function restorePeriods(c,lines){
   const dates=[...aligned(lines)].filter(([k,v])=>fieldNames[k]==='when'&&period(v)).map(([k,v])=>[k.slice(0,-2),period(v)]);
   if(dates.length<2||new Set(dates.map(d=>d[1])).size!==dates.length)return;
   const parts=sentences(c.text),matched=[];
   for(const [name,date] of dates){
     const pattern=new RegExp('^([가-힣 ]*'+name+' 기간은 )(.+?까지)(예요|에요|입니다)\\.$');
     const candidates=parts.map((t,i)=>({i,m:t.match(pattern)})).filter(v=>v.m);
     if(candidates.length!==1)return;
     const [{i,m}]=candidates;
     matched.push({i,old:m[2],date,text:m[1]+date+m[3]+'.'});
   }
   // Only reassign an existing set of ranges, not unseen values.
   if(matched.map(x=>x.old).sort().join('|')!==dates.map(x=>x[1]).sort().join('|'))return;
   for(const {i,text} of matched)parts[i]=text;
   rewrite(c,parts.join(' '));
   tag(c,'when',dates.map(x=>x[0]).join(' 및 ')+' 기간',matched.map(x=>x.text).join('\n'));
   const who=parts.filter(t=>/대상(은|이|이에요)/.test(t));
   if(who.length)tag(c,'who','대상과 조건',who.join('\n'));
 }
 function separateColumns(c,lines){
   const parts=sentences(c.text);
   for(let i=0;i<parts.length;i++){
     const m=parts[i].match(/^([가-힣]{2,}?)(.*?(?:제품|물품|품목)은 )(.+?)\((www\.[\w.-]+)\)[을를] 이용해요\.$/);
     if(!m)continue;
     const find=word=>lines.filter(l=>l.box&&clean(l.text).startsWith(word));
     const [a]=find(m[1]),[b]=find(m[4]);
     if(!a||!b||find(m[1]).length!==1||find(m[4]).length!==1||Math.abs(a.box[0]-b.box[0])<.32||Math.abs(a.box[1]-b.box[1])>.08)continue;
     const label=lines.find(l=>l.box&&Math.abs(l.box[0]-b.box[0])<.045&&b.box[1]>l.box[1]&&b.box[1]-l.box[1]<.035&&tight(m[3]).includes(tight(l.text)));
     const following=lines.filter(l=>l.box&&Math.abs(l.box[0]-a.box[0])<.055&&l.box[1]>a.box[1]&&l.box[1]-a.box[1]<.08);
     const j=parts.findIndex((p,j)=>j>i&&/^반드시 /.test(p)&&following.some(l=>l.text.split(/\s+/).some(w=>w.length>=4&&p.includes(w))));
     if(!label||j<0)continue;
     const action=m[1]+m[2]+parts[j].replace(/^반드시 제품 그대로/,'제품 그대로');
     parts[i]=action;parts[j]=label.text+' 주소는 '+m[4]+'입니다.';
     rewrite(c,parts.join(' '));tag(c,'caution','배출 방법',action);
   }
 }
 function sourceTables(passages){
   const tables=new Map(),grades=new Map(),exceptions=[],entries=Object.entries(passages);
   for(const [idx,[key,p]] of entries.entries()){
     const t=p.text||'',page=p.page;
     for(const m of t.matchAll(/\[\s*적용\s*대상\s*[:：]\s*([^\]\n]{2,90})\]/g)){
       if(!tables.has(page))tables.set(page,[]);
       tables.get(page).push({key,name:m[1].replace(/\s+/g,' ').trim()});
     }
     const grade=t.split('\n')[0].match(/(\d+급\s*(?:상당)?)(?=[\s)])/);
     if(grade&&/직무|채용/.test(t.slice(0,80)))grades.set(page,{key,name:grade[1].trim()});
     const next=entries[idx+1];if(!next?.[1]?.text||next[1].page!==page||!/최대\s*(?:지원)?가능\s*금액|최대\s*지원\s*금액/.test(t)||!/월\s*기준/.test(t))continue;
     // A wrapped "단," note must align with its amount in the next line.
     const lines=t.split('\n'),last=lines.at(-1),tail=next[1].text.split('\n')[0];
     const cond=lines.at(-3)?.match(/단,\s*([가-힣]+)\s*$/),group=lines.at(-2)?.trim();
     const row=last.match(/(?:^|\s{3,})(및 [가-힣]+)\s{3,}(\d+만\s*\d*천?원)\s{3,}(\([^()]+\)\s*수급자일 경우)\s*$/);
     const amount=tail.match(/\s{3,}(\d+만\s*\d*천?원)\s*$/);
     if(cond&&row&&amount&&/^[가-힣]+$/.test(group)&&Math.abs(last.indexOf(row[3])-tail.lastIndexOf(amount[1]))<6&&Math.abs(cond.index-last.indexOf(row[3]))<6)
       exceptions.push({refs:[key,next[0]],group,amount:amount[1],text:group+' '+row[1]+'의 월 최대 지원 금액은 '+row[2]+'이에요. 단, '+cond[1]+row[3]+'에는 월 최대 '+amount[1]+'이에요.'});
   }
   return {tables,grades,exceptions};
 }
 function reconcile(result){
   if(!result.passages||!result.items?.length||!result.sections?.length||result.contextReady)return result;
   if(!Object.values(result.passages).every(p=>p&&typeof p.text==='string'))return result;
   const passages=result.passages,items=result.items,sections=[...result.sections],{tables,grades,exceptions}=sourceTables(passages);
   const warning=/소비자\s*경보|사칭.{0,20}(?:경보|피해\s*예방)|스미싱\s*(?:주의|경보)/.test(Object.values(passages).slice(0,5).map(p=>p.text).join(' '));
   const added=[],exists=items.some(i=>i.clauses.some(c=>c.state==='generated'));
   function add(ref,label,text,role,raw,refs=[ref]){
     if(added.some(i=>i.heading===label&&i.clauses[0].text===text))return;
     const group='extracted-'+added.length,heading=label+' (원문 발췌)';
     const c={state:'source_only',text,kind:'원문',unit_evidence:raw,sources:refs,direct_sources:refs,reading_notes:[]};
     tag(c,role,label+' (원문)');added.push({group,heading,scope:'',topic:'document',clauses:[c]});sections.push({id:group,title:heading});
   }
   const gradeGroups=new Set([...grades.values()].map(x=>x.name)).size>1;
   const gradeData=new Map();
   for(const item of items)for(const c of item.clauses){
     if(c.state!=='generated'||!c.text||!c.sources?.length)continue;
     const ref=c.sources[0],p=passages[ref];if(!p)continue;
     const lines=p.ocr_lines||[],h=item.heading||'',t=p.text||'';
     if(warning)c.warningDocument=true;
     if(c.coverage_warning||c.meaning_uncertainty||c.checks?.length||c.review_failure)continue;
     // Keep the two statutory names available and explain who they refer to.
     if(/피(?:성년|한정)후견인/.test(c.text)){
       for(const [term,explanation,link] of [
         ['피성년후견인','가정법원이 본인의 일을 스스로 처리할 능력이 계속 없다고 보아 성년후견을 시작하기로 결정한 사람','1032403097'],
         ['피한정후견인','가정법원이 본인의 일을 스스로 처리하는 데 일부 도움이 필요하다고 보아 한정후견을 시작하기로 결정한 사람','1020826143']
       ]){
         if(c.text.includes(term)&&!c.reading_notes?.some(n=>n.term===term))
           (c.reading_notes??=[]).push({term,explanation,source_url:'https://www.law.go.kr/lsLinkCommonInfo.do?lsJoLnkSeq='+link});
       }
       const names=c.text.match(/피성년후견인이나 피한정후견인은 (.+)/);
       if(names&&c.text.startsWith(names[0]))tag(c,'caution',h,'가정법원에서 성년후견이나 한정후견을 받기로 결정된 사람은 '+names[1]);
     }
     const scopes=tables.get(p.page);
     const id=c.fact_ids?.[0]?.match(/:t(\d+)r\d+$/);
     if(id&&scopes?.length&&scopes[+id[1]]&&c.table_rows?.length){
       const s=scopes[+id[1]];
       const start=Object.keys(passages).indexOf(s.key),end=Object.keys(passages).indexOf(scopes[+id[1]+1]?.key);
       const block=Object.entries(passages).slice(start,end<0?undefined:end).filter(([,v])=>v.page===p.page);
       const amounts=[...new Set(c.text.match(/\d{1,3}(?:,\d{3})+원/g)||[])];
       const evidence=block.filter(([,v])=>amounts.some(a=>tight(v.text).includes(a)));
       if(amounts.length&&amounts.every(a=>evidence.some(([,v])=>tight(v.text).includes(a)))&&
           !c.text.startsWith('적용 대상은 ')){
         rewrite(c,'적용 대상은 '+s.name+'입니다. '+c.text);
         c.relatedSources=[s.key,...evidence.map(([k])=>k)];c.contextScope=s.name;
       }
     }
     if(c.contextScope&&scopes.length>1&&+id[1]===0&&/:t0r0$/.test(c.fact_ids[0])){
       const names=scopes.map(s=>s.name);
       const title=passages[scopes[0].key].text.split('\n')[0].trim();
       if(!title.startsWith('[')&&title.length<45&&new Set(names).size===names.length){
         c.contextFields=[{role:'what',label:title,text:'표마다 적용 대상이 달라요.\n'+names.map((s,j)=>(j+1)+'. '+s).join('\n'),refs:scopes.map(s=>s.key)}];
         attach(c,scopes.map(s=>s.key));
       }
     }
     const grade=grades.get(p.page);
     if(gradeGroups&&grade&&/학위|실무경력|경력 요건/.test(c.text)&&/다음 어느 하나|다음 중 하나/.test(t)){
       const group=gradeData.get(grade.name)||[];group.push(c);gradeData.set(grade.name,group);
       const choices=sentences(c.text).filter(s=>/학위|실무경력|근무하고/.test(s));
       if(choices.length)rewrite(c,grade.name+' 자격 요건 중 '+(/하나 이상/.test(c.text)?'하나를 충족해야 해요. '+sentences(c.text).slice(1).join(' '):'선택할 수 있는 조건이에요. '+c.text));
       c.contextScope=grade.name;attach(c,[grade.key]);
     }
     if(c.details?.length||c.semantic_blocks?.length||c.linked_rule||c.reading_structure?.details?.length)continue;
     if(lines.length){
       restorePeriods(c,lines);separateColumns(c,lines);
       rewrite(c,c.text.replace(/\((?:https?:\/\/)?[\w.-]+\.(?:go|gov|ac|or|co)\.[a-z]kr\)/gi,''));
     }
     const trigger=h.match(/^(.{2,16}) (?:시|때) /);
     if(trigger&&!/하면|경우|때는/.test(c.text)){
       const terms=trigger[1].split(' ');
       const before=t.split(/\n|[.!?○]/).map(s=>s.trim().match(/^([가-힣 ]{2,28}(?:하면|되면|인 경우))\s*([가-힣]{2,})$/)).filter(m=>m&&terms.every(w=>m[1].includes(w))&&tight(c.text).startsWith(m[2]));
       if(before.length===1){rewrite(c,before[0][1]+' '+c.text);tag(c,'caution',h)}
     }
     const ban=t.match(/(\d+\s*cm)\s*(미만|이하)\s*(성인|어린이|유아)\s+(풀|수영장|시설|코스)\s*입장\s*금지/);
     if(ban&&tight(c.text).includes(tight(ban[1]+ban[2]+'인'+ban[3]+'은'+ban[3]+ban[4]))){
       rewrite(c,c.text.replace('키가 '+ban[1]+' '+ban[2]+'인 '+ban[3]+'은 ', '키가 '+ban[1]+(ban[2]==='미만'?'보다 작으면 ':' 이하면 ')));
       tag(c,'caution','입장 제한',sentences(c.text)[0]);
     }
     for(const e of exceptions){
       const first=sentences(c.text).find(s=>s.startsWith(e.group)&&s.includes(e.amount));
       if(!e.refs.includes(ref)||!first)continue;
       const comma=first.indexOf(',',first.indexOf(e.amount)+e.amount.length);
       const rest=comma<0?'':first.slice(comma+1).trim();
       if(comma<0&&first.match(/\d+만/g)?.length>1)continue;
       // The example in the adjacent column has its own basis and rounding.
       if(/예시|절감률/.test(passages[e.refs[0]].text)&&/기준으로 지원 금액/.test(c.text)){
         const example=sentences(c.text).slice(0,2).join(' ').replace('기준으로 지원 금액을 제시해요','기준으로 계산한 예시예요');
         rewrite(c,e.text+' '+rest+'\n'+example);
       }else rewrite(c,c.text.replace(first,e.text+' '+rest));
       attach(c,e.refs);tag(c,'what','월 최대 지원 금액',e.text);
     }
     const cols=Object.values(passages).find(v=>v.page===p.page&&/^\s*[가-힣]*반\s+시간\s+/.test(v.text));
     const labels=cols?.text.trim().split('\n').at(-1).trim().split(/\s+/);
     const count=c.text.match(/^(\d\d?:\d\d~\d\d?:\d\d)의 (.+? 인원)은 (\d+(?:, \d+){1,8})예요\.$/);
     if(count&&labels?.length===count[3].split(', ').length&&new Set(labels).size===labels.length&&tight(t)===count[1]+count[3].replaceAll(', ','')){
       const nums=count[3].split(', ');
       rewrite(c,count[1]+' '+count[2]+'은 '+labels.map((s,i)=>s+' '+nums[i]+'명').join(', ')+'이에요.');
       attach(c,[Object.keys(passages).find(k=>passages[k]===cols)]);
       if(!items.some(i=>i.clauses.some(q=>q.contextFields?.some(f=>f.label==='시간대별 인원 예시'))))tag(c,'what','시간대별 인원 예시');
     }
   }
   for(const [name,group] of gradeData){
     const options=c=>sentences(c.text).filter(s=>/학위|실무경력|근무하고/.test(s)).map(s=>s.replace(/^또는 /,''));
     const combined=group.find(c=>/하나 이상/.test(c.text)&&options(c).length>1);
     const choices=[...new Set((combined?[combined]:group).flatMap(options))];
     if(choices.length>=2&&choices.join('').length<380){
       const first=group[0];attach(first,group.flatMap(c=>c.sources));
       tag(first,'eligibility',name+' 자격 요건','다음 중 하나를 갖춰야 해요.\n'+choices.map((s,i)=>(i+1)+'. '+s.replace(/^또는 /,'')).join('\n'));
     }
   }
   for(const [key,p] of Object.entries(passages)){
     if(p.ocr_lines?.length&&!warning){
       const ranges=p.ocr_lines.map(l=>l.text.match(/^(\d{4}\.\s*\d{1,2}\.\s*\d{1,2})\.?\s*\([가-힣]\)\s*[~～]\s*(\d{1,2}\.\s*\d{1,2})\.?\s*\([가-힣]\)\s*((?:오전|오후)\s*\d{1,2}시(?:\s*\d{1,2}분)?까지)$/)).filter(Boolean);
       if(ranges.length===1&&/모집|접수|신청/.test(p.text)&&!items.some(i=>i.clauses.some(c=>c.sources?.includes(key)&&c.text.includes(ranges[0][3])))){
         const [raw,start,end,time]=ranges[0];
         if(period(start+'~'+end))add(key,'안내된 기간',start+' ~ '+end+' '+time,'when',raw);
       }
     }
     if(!exists&&p.ocr_lines?.length){
       for(const [label,value] of aligned(p.ocr_lines)){
         if(!value||value.length>120||!/[가-힣]/.test(value)||/[�]|(?:\+ -)/.test(value))continue;
         if(fieldNames[label]==='when'&&!/\d+일/.test(value))continue;
         add(key,label,value,fieldNames[label],value);
       }
     }
     if(!p.text||p.ocr_lines?.length||warning)continue;
     const subject=p.text.trim().match(/^(?:[가-힣\d][.)]\s*)?((?:참가\s*)?(?:신청|접수|모집|지원)\s*대상)\s*\n\s*([•○❍])\s*([\s\S]{12,115}?)\n\s*\2/);
     if(subject&&!items.some(i=>i.clauses.some(c=>c.sources?.includes(key)&&c.state==='generated'))&&/개인|단체|사람|기업/.test(subject[3]))
       add(key,subject[1]+' 일부',subject[3].replace(/\s+/g,' '),'who',subject[3]);
     for(const raw of (p.text||'').split('\n')){
       const line=clean(raw).split(/\s{10,}[○□]/)[0].trim();
       const form=line.match(/^(신청|접수)\s*방법[ :：]+([^()]{0,32})\((https?:\/\/[a-zA-Z0-9_.?=&%/-]+)\)$/);
       if(form&&!items.some(i=>i.clauses.some(c=>c.text.includes(form[3]))))add(key,form[1]+' 방법',form[2].replace(/\s*:\s*/,' ').trim()+' ('+form[3]+')','how',raw);
       const deadline=line.match(/^((?:접수|신청|응모|제출)\s*(?:기간|기한))\s*[:：]?\s*(\d{4}[년.].{5,90})$/);
       if(deadline&&/\d+\s*(?:일|\.?\s*\([월화수목금토일]\)).*[~～]/.test(line)&&!items.some(i=>i.clauses.some(c=>c.sources?.includes(key)&&/까지|마감/.test(c.text)))){
         add(key,deadline[1],deadline[2],'when',raw);
       }
     }
   }
   const seen=new Map(),kept=[],forms=[];
   for(const item of items){
     for(const c of item.clauses){
       if(c.state!=='generated'||!c.sources?.length||c.checks?.length||c.coverage_warning)continue;
       const form=c.text.match(/^(?:(.{2,32}서) 서식이에요|이 서식은 (.{2,32}서)예요)\.$/);
       if(form&&!forms.some(f=>f.title===(form[1]||form[2])))forms.push({c,title:form[1]||form[2]});
     }
     const c=item.clauses.length===1&&item.clauses[0];
     if(c&&c.state==='generated'&&!item.scope&&!c.contextScope&&!c.contextFields&&c.sources?.length===1&&c.unit_evidence&&!c.linked_rule&&!c.details?.length&&!c.reading_structure?.details?.length&&!c.semantic_blocks?.length&&!c.coverage_warning&&!c.checks?.length){
       const key=c.sources[0]+'/'+c.kind,prior=seen.get(key)||[];
       const duplicate=prior.find(v=>v.text===c.text&&tight(c.unit_evidence).split('*').every(part=>part.length>=4&&tight(v.unit_evidence).includes(part))&&c.text.length>20);
       if(duplicate&&c.fact_ids?.length&&duplicate.fact_ids?.length){
         duplicate.fact_ids=[...new Set([...duplicate.fact_ids,...c.fact_ids])];continue;
       }
       for(const v of prior){
         if(!c.table_rows?.length||v.table_rows?.length||v.text.length<55||!c.text.startsWith(v.text+' '))continue;
         const rest=c.text.slice(v.text.length).trim();
         if(rest.length<16||/^(?:이 |그 |해당|다만|단,|또는|그리고|하지만|따라서)/.test(rest))continue;
         const evidence=tight(c.unit_evidence);
         const parent=tight(v.unit_evidence);
         let same=false;
         for(let k=0;k+31<=evidence.length;k+=3)if(parent.includes(evidence.slice(k,k+31))){same=true;break}
         if(!same)continue;
         rewrite(c,rest);break;
       }
       prior.push(c);seen.set(key,prior);
     }
     kept.push(item);
   }
   if(forms.length>=2&&forms.length<=8){
     const first=forms[0].c;
     first.contextFields=[{role:'what',label:'들어 있는 서식',text:forms.map(f=>f.title).join('\n'),refs:forms.flatMap(f=>f.c.sources)}];
     attach(first,forms.flatMap(f=>f.c.sources));
   }
   recoverSchedules(passages,kept,add);
   const all=[...kept,...added],active=new Set(all.map(i=>i.group));
   return {...result,contextReady:true,sections:sections.filter(s=>active.has(s.id)),items:all};
 }
 // Recover only closed grids: exactly one status per date, identical across
 // adjacent rows. Never turn different schedules into one common rule.
 function recoverSchedules(passages,items,add){
   const entries=Object.entries(passages);
   for(let i=0;i<entries.length;i++){
     const [key,p]=entries[i];if(!p.text||p.ocr_lines?.length)continue;
     const head=entries[i-1],next=entries[i+1];if(!next?.[1]?.text||next[1].page!==p.page)continue;
     const dates=[...p.text.matchAll(/\d{1,2}\.\d{1,2}\.\([월화수목금토일]\)/g)].map(m=>m[0]);
     if(dates.length>=2&&dates.length<=8&&new Set(dates).size===dates.length&&head?.[1].page===p.page&&/계획|일정/.test(head[1].text)){
       const matrix=[];
       for(const [id,b] of entries.slice(i+1)){
         if(b.page!==p.page||!b.text?.trim())break;
         const values=b.text.trim().split('\n')[0].match(/[가-힣]+(?:금지|가능|불가)/g);
         if(!values)break;
         matrix.push({id,values});
       }
       const first=matrix[0]?.values;
       if(matrix.length>=2&&first.length===dates.length&&matrix.every(m=>m.values.join('/')===first.join('/'))){
         const name=head[1].text.match(/\(([^()\n]{2,30})\)/)?.[1];
         if(name&&new Set(first.map(v=>v.slice(0,-2))).size===1){
           const text=dates.map((d,j)=>d+' '+first[j]).join('\n');
           add(key,name+' 일정',text,'when',p.text,[head[0],key,...matrix.map(m=>m.id)]);
         }
       }
     }
     // A day range over parallel columns and a second, explicitly titled
     // schedule below it. Use the time directly under the first slot label.
     const days=p.text.match(/<([월화수목금토일]요일\s*~\s*[월화수목금토일]요일)>/);
     const second=entries[i+2],after=entries[i+3];
     if(!days||!after?.[1]?.text||!second?.[1]?.text||after[1].page!==p.page||second?.[1].page!==p.page)continue;
     const other=second[1].text.match(/^\s*([월화수목금토일]·공휴일)\s+([가-힣 ]+?)\s*운영 안내/);
     const first=next[1].text.match(/^([^\n]*(?:  |^))(?:1부|1회)\s+([가-힣]+)\s*\n( +)(\d\d:\d\d~\d\d:\d\d)/m);
     const later=after[1].text.trim().match(/^(\d\d:\d\d~\d\d:\d\d)\s+([가-힣 ]+)/);
     if(!first||!other||!later||Math.abs(first[1].length-first[3].length)>6||!tight(other[2]).startsWith(first[2])||tight(other[2])!==tight(later[2])||!tight(p.text).includes(tight(other[2])))continue;
     const label=tight(other[2]),text=days[1]+' '+first[4]+'\n'+other[1]+' '+later[1];
     add(key,label+' 첫 시간',text,'when',p.text,[key,next[0],second[0],after[0]]);
     for(const it of items)for(const c of it.clauses){
       if(c.state!=='generated'||!c.text.startsWith(later[1])||!c.text.includes(label)||!c.sources?.some(k=>k===key||k===after[0]))continue;
       rewrite(c,other[1]+' '+c.text);attach(c,[second[0],after[0]]);
     }
   }
 }
 // BRIEF
 function brief(rows,picked){
   const records=rows.filter(({clause:c,row})=>c&&row.closest('.reading-row')?.querySelector('.row-source')&&
     (c.state==='generated'||c.contextFields||c.sourceGroup)&&!c.checks?.length&&!c.coverage_warning&&!c.meaning_uncertainty&&!c.review_failure&&!c.missing_explanation);
   const byRow=new Map(records.map(r=>[r.row,r]));
   const penalty=/과태료|벌금|과징금|가산세/;
   const bad=/이 (?:글자|문장|내용|부분)만으로|(?:표시|제시)되어 있지|확인할 수 없|(?:다음|아래) (?:번호|항목|자격|조건).{0,20}(?:해요|돼요)\.$/;
   const isWarning=records.some(r=>r.clause.warningDocument);
   const choices=new Map(),explicit=[];
   function offer(r,role,label,text,rank=1){
     if(!text||text.length>310||bad.test(text)||choices.get(role)?.rank>=rank)return;
     choices.set(role,{row:r.row,role,label,text,rank,refs:r.clause.relatedSources||r.clause.sources});
   }
   for(const [k,e] of picked){
     const rec=byRow.get(e.row),t=e.text,h=rec?.heading||'',full=rec?.clause.text||'';
     if(rec?.clause.sourceGroup)continue;
     if(!rec||bad.test(t)||/알려주는 항목|안내하는 항목|항목이 있어요|적혀 있지 않|목차에는|아래 경우|최근 .{3,50}늘고 있어요|자세히 보기$/.test(t)||rec.clause.contextScope||isWarning||/^문서 제목은|^다음 대상은|해당하는 경우 내요|다음 번호|이 문장에|내용을 안내해요/.test(t)){picked.delete(k);continue}
     if(/이 방법|이 경우|그 경우|이 기준|해당 기간/.test(t)&&t!==full&&full.length<245){e.text=full;e.label=h}
     if(penalty.test(t)&&/대상|지원|혜택/.test(e.label)){e.role='caution';e.label='위반하면 받는 처분'}
     if(/이의신청|심판청구/.test(t)&&k==='when'){e.label='이의를 제기할 수 있는 기간';e.text=sentences(full).slice(0,2).join(' ')}
     if(['who','eligibility'].includes(k)&&/가점|선발|심사|증빙|체크|✓|표시해|표시하|대괄호|영상.{0,18}분|초과 시|작성|분과위원|지원사업 지침|정원|기타 항목|계획서|선택해|득점|점수|허가 예외|일일 배출량|수상작|제작|예시|기타 비용/.test(h+' '+t))picked.delete(k);
     if(['how','route'].includes(k)&&/문의|심사위원|심사 방법|결과를 받을|통지 방법|제한될|수상작|이용 목적|의견을 듣|목적으로|설치 전|변경 신고 대상|행정정보|목적에|양식을 사용/.test(h+' '+t)&&!/(보내|제출|신청|접수)(해야 |할 수 있|해)요/.test(t))picked.delete(k);
   }
   const permitExamples=[];
   for(const r of records){
     const {clause:c,heading:h=''}=r,t=c.text.trim(),lines=sentences(t),key=tight(h);
     for(const field of c.contextFields||[])explicit.push({...field,row:r.row});
     if(c.state!=='generated'||c.contextScope)continue;
     if(isWarning){
       if(/문자.{0,24}주소.{0,20}(?:없|않)/.test(t))offer(r,'what','공식 안내 문자',t);
       if(/누르지 마세요|클릭하지 마세요/.test(t))offer(r,'caution','주의할 점',t,/주소|문자/.test(t)?3:1);
       continue;
     }
     if(/항목이 있어요|안내하는 항목|목차에는|안내돼 있지만|신청 대상이에요\.$/.test(t)&&!(/신청 대상이에요/.test(t)&&/사람|가구|세|기관|거주|어린이집|받는/.test(t)))continue;
     if(/공모대상|모집대상/.test(key)&&/지원할 수/.test(lines[0]))offer(r,'who',h,lines[0]+(t.includes('아래 자격')?' 아래에 나온 자격 조건도 확인하세요.':''),3);
     if(/등록|신청|접수/.test(key)&&/따로 신청하지 않아도|자동으로 지급/.test(t))offer(r,'how',h,t,10);
     if(/작성할때주의|작성주의/.test(key)&&/색|펜/.test(t))offer(r,'bring',h,t,4);
     if(/^(?:사진은|사진을)/.test(t)&&/개월/.test(t)&&picked.get('who')?.row===r.row)picked.get('who').label='사진 조건';
     if(/필수.*(?:미제출|누락)|(?:미제출|누락).*결과/.test(key)&&/없어요|않아요|못해요|제한/.test(t))
       offer(r,'caution',h,t,6);
     if(/.+(?:지원|신청|참가|이용)대상$/.test(key)&&/신청할 수|이용할 수/.test(t)&&
        records.some(x=>/대상은.+나뉘어요/.test(x.clause.text)&&x.clause.text.includes(h.split(' ')[0])))
       offer(r,'who',h,t,7);
     if(/우선신청$/.test(key)&&/우선 신청/.test(t))offer(r,'route',h,t,3);
     if(/우편접수주소|우편도착기한/.test(key))offer(r,/기한/.test(key)?'duration':'place',h,t,5);
     if(/^(?:사업|모집|신청|지원|참가|응모|공모|참여|교육|이용)(?:대상자?|자격|할수있는사람)$/.test(key)&&!/(?:제외|가점|문의|안내해요|확인해 주세요|다음 대상|지침|선정심사)/.test(t)&&t.length>14)
       offer(r,'who',h,t,4);
     if(/^(?:지원|자격)기준$/.test(key)&&/세|거주|가구/.test(t)&&/충족|해야/.test(t))offer(r,'who',h,t,5);
     if(/소득.*재산.*조건/.test(h)&&/이하|미만/.test(t))offer(r,'income',h,t);
     if(/^(접수|신청|모집|제출|등록|응모|공고|집중접수|서류접수|참가신청|지원)(기간|기한|일시|마감)$/.test(key)&&/\d+월|\d{4}\.|\d+일/.test(t))
       offer(r,'when',h,t,/까지|부터/.test(t)?4:2);
     if(/신고기한|제출기한|수령기간|통제기간|통제날짜|개시후신규신고|입법예고|연중접수|배출시간|교육일정|촬영과보관/.test(key)&&/\d+|연중|평소/.test(t)){
       const role=/연중|제출기한/.test(key)?'window':'when';
       offer(r,role,h+(key==='교육일정'?' 일부':''),/촬영과보관/.test(key)?lines.slice(0,2).join(' '):t,6);
     }
     if(/^(?:신청|접수|지원|제출|응모|참가|온라인신청)(?:방법|절차|하기)?$/.test(key)&&/신청해요|신청할 수|접수해요|접수할 수|보내|제출해|방문/.test(t)&&!/문의|결과|위원|활용/.test(t))
       offer(r,'how',h,t,3);
     const email=lines.find(s=>/@[\w.-]+\.[a-z]+/i.test(s)&&/보내|제출|접수/.test(s)&&!/문의/.test(s));
     if(email&&!['decision','warning'].includes(r.purpose))offer(r,'how','보낼 곳',email,6);
     if(/신청 방법|제출 서류/.test(h)&&email){
       const date=lines.filter(s=>/접수 기간|마감/.test(s)&&/\d+월/.test(s));
       if(date.length)offer(r,'when','접수 기간',date.join(' '),5);
     }
     if(/전형/.test(h)&&/합격/.test(t)&&/\d+점 이상/.test(t)){
       const method=h.match(/필기|면접/)?.[0];
       const pass=lines.filter(s=>/합격하려면|다만.*배수|평균 점수는|이내여야 합격/.test(s));
       if(method&&pass.length&&/점 이상/.test(pass.join('')))offer(r,method==='필기'?'who':'eligibility',h,pass.join(' '),8);
     }
     if(/통제구역위치|지정.*기관검색|확인방법과장소/.test(key))offer(r,'place',h,t,5);
     if(/허가받고|허가신청|열람절차|자금별.*작성|신고방법/.test(key))offer(r,'how',h,t,4);
     if(/담당자연락처/.test(key)&&/꼭|필수/.test(t))offer(r,'contact',h,t);
     if(/조례의목적|사용계획.*필수|해상도|집행기준|적용범위|파일형식/.test(key))offer(r,/파일형식/.test(key)?'bring':'what',h,t,3);
     if(/계획.*필수/.test(key)&&/반드시/.test(t)){
       const condition=records.find(x=>x.clause.sources?.[0]===c.sources[0]&&/^단, .{0,55}모두 포함해야 해요[.]$/.test(x.clause.text));
       const suffix=condition&&tight(condition.clause.unit_evidence).startsWith('(단,')?' '+condition.clause.text:'';
       offer(r,'what',h,t+suffix,4);
     }
     if(/이 방법에서 제외/.test(t))offer(r,'caution',h,t,5);
     if(/예외/.test(h)&&/허가/.test(t)&&/받지 않고.{0,22}들어갈 수/.test(t)&&lines.length>1){
       const examples=lines.slice(1).filter(s=>/해당돼요|경우예요/.test(s));
       if(examples.length)permitExamples.push({r,examples});
     }
   }
   if(permitExamples.length){
     const best=permitExamples.flatMap(p=>p.examples.map(text=>({r:p.r,text}))).sort((a,b)=>Number(/주민|거주|본인/.test(b.text))-Number(/주민|거주|본인/.test(a.text)))[0];
     offer(best.r,'caution','허가 없이 들어갈 수 있는 경우의 예',best.text,5);
   }
   for(const [role,entry] of choices){
     if(role==='who'&&picked.get('eligibility')&&/심사|선발|모집 정원|가점|신청지침|지침|지원할 수 없|점수|영상|해당하는 경우/.test(picked.get('eligibility').text))picked.delete('eligibility');
     picked.set(role,entry);
   }
   if(explicit.some(e=>/자격 요건/.test(e.label)))for(const k of ['who','eligibility'])picked.delete(k);
   if(explicit.some(e=>/첫 시간/.test(e.label)))picked.delete('caution');
   const assigned=new Set();
   for(const e of explicit){
     if(!assigned.has(e.role))picked.delete(e.role);
     if(e.role==='what'&&picked.get('intro'))picked.delete('intro');
     assigned.add(e.role);picked.set('context:'+e.label,e);
   }
   for(const [k,e] of picked){
     const rec=byRow.get(e.row);
     if(!rec||rec.clause.sourceGroup)continue;
     if(e.label==='대상과 조건'&&/^사진은/.test(e.text))e.label='사진 조건';
     if(/다음 항목 중 하나/.test(e.text)&&/변경신고/.test(e.text)){
       const ev=rec.clause.unit_evidence||'';
       if(/소유자.{0,10}변경/.test(ev)&&/주소 또는 전화번호/.test(ev))e.text=e.text.replace('그 밖에 다음 항목 중 하나에 해당하면','소유자나 주소, 전화번호가 바뀌는 등 원문에 적힌 변경 사유가 있으면');
       else e.text=e.text.replace('그 밖에 다음 항목 중 하나에 해당하면','원문에 따로 적힌 다른 변경 사유에 해당하면');
     }
     if(/항목이 있어요|목차에는|안내하는 항목|적혀 있지 않|^[가-힣 ]{2,16} (?:경감|지원) 신청 대상이에요/.test(e.text))picked.delete(k);
     if(e.role==='caution'&&picked.get('who')?.text.includes(e.text)&&picked.get('who').row===e.row)picked.delete(k);
     if(!k.startsWith('context:')&&explicit.some(v=>v.row===e.row))picked.delete(k);
     if(choices.get('how')?.text.includes('허가')&&/과태료|생업/.test(e.text)&&k!=='how'&&k!=='caution')picked.delete(k);
     if(choices.get('who')?.label.includes('필기')&&/점 이상/.test(e.text)&&!e.label.includes('전형'))picked.delete(k);
   }
 }
 return {reconcile,brief,aligned,period};
})();
