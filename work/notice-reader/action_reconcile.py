"""Reconcile two independent readings of the source without trusting either.

An unavailable sentence supplies an address, NEVER a copy of its wording.
Only completed and independently checked, standalone explanations from
that very address can fill a gap. Another evidence check is performed at
render time. The guide's declined list is retained in the audit.
"""
import re
from collections import defaultdict
from fact_checks import normalize
from notice_relations import compact_contacts,flat
import source_matrix

def deferred(result,raw,vote,keys,book):
    if not result or not isinstance(vote,dict):return
    pending=[]
    for rejected in result.get('rejected') or []:
        n=rejected['n']
        if 'editorial' in rejected['reasons']:continue
        if n<0:
            if -n>len(vote['missing']):continue
            lines=[vote['missing'][-n-1]]
        elif not 1<=n<=len(raw['lines']):continue
        else:
            lines=[raw['lines'][n-1]]+[x['line']for x in vote.get('fix',[]) if x.get('n')==n]
        for x in lines:
            ids=[keys[p['i']-1]for p in x.get('support',[]) if type(p.get('i'))==int and 0<p['i']<=len(keys)]
            if ids:pending.append(dict(role=x.get('role'),source_keys=list(dict.fromkeys(ids)),n=n))
    extra=result.get('extra_checks')or{}
    for a,d in (extra.get('decisions')or{}).items():
        if d not in ['corrected','add','already'] or not str(a).isdigit():continue
        r=book.raw.get(int(a))
        if r:pending.append(dict(role='',source_keys=[keys[r['i']-1]],n=0))
    if pending:result['recheck_sources']=pending

def body_candidates(result,units,index):
    for a in result.get('items',[]):
        for c in a.get('clauses',[]):
            if c.get('state')!='generated' or any(c.get(k) for k in (
                'missing_explanation','coverage_warning','confirmation','checks','meaning_uncertainty',
                'source_facts','details','context_ids','table_rows','typed','reading_notes')):continue
            ids=c.get('fact_ids')or[]
            if not ids or not all(j in units for j in ids):continue
            real=list(dict.fromkeys(units[i].get('parent_id')or i for i in ids))
            if len(real)!=1 or real[0] not in ids:continue
            k=real[0];u=units[k];r=u['source']
            if k not in index or set(c.get('sources',[]))!={r} or r not in result.get('passages',{}):continue
            if any(u.get(f)for f in ['diagram_context','unresolved_columns','column','source_quality','table_cells','parent_id']):continue
            if any(result['passages'][r].get(f)for f in ['unreadable_page','incomplete_extraction','extraction_warnings']):continue
            s=source_matrix.proof_text(u).strip();t=c.get('text','').strip()
            # Some qualifiers are stored once in the parent and repeated
            # in the evidence list. They cannot introduce a new phrase.
            child=[units[v]['text']for v in ids if v!=k]
            if any(flat(q) not in flat(s) for q in child):continue
            if not 7<=len(t)<=225 or not 4<=len(s)<=470:continue
            # Keep the printed question with its answer in the detailed
            # reader. The question alone is never an independent action.
            import question_caption
            if question_caption.prompt_only(u,s,t):continue
            if flat(c.get('unit_evidence','')) not in {flat(s),flat(s+''.join(child))}:continue
            if re.search(r'^(?:위 |이 경우|단[,] |다만 |또한 |그 밖|이때|이 중|이 중에서|같은 |이 서류|해당자|이에 |이후 |전자는|이 금액|두 번째|이 조건|②|제[0-9]+호에)',t):continue
            if re.search('위의|다음과 같|별도 안내|문서에는|명시되어 있지|확인되지 않|확인할 수 없',t):continue
            if re.search('[①-⑳][ ]*[∼~][ ]*[①-⑳]',s):continue
            yield k,s,t

_EMAIL=r'[a-zA-Z0-9_.+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}'
_TEL=r'(?<!\d)(?:0\d{1,2}-)?\d{3,4}-\d{4}(?!\d)'
def labels(t):
    return set(re.findall(_EMAIL+'|'+_TEL,rml(t)))
def rml(t):
    return compact_contacts(t)
def _terms(a,n):
    return set(a[j:j+n] for j in range(len(a)-n+1))
def enough(t,other):
    a=flat(normalize(t));b=flat(normalize(other))
    if not a:return True
    if a.strip('.!?')in b:return True
    if labels(t)-labels(other) or set(re.findall(r'\d+(?:\.\d+)?',a))-set(re.findall(r'\d+(?:\.\d+)?',b)):return False
    if re.search('없|금지|않|못|아니|불가',t) and not re.search('없|금지|않|못|아니|불가',other):return False
    at=_terms(a,2);bt=_terms(b,2)
    return len(at)>=7 and len(at&bt)>=.72*len(at)

def propose(s,t,roles,visible):
    src=flat(s);msg=flat(t);focus=set(roles)-{''}
    use=flat(visible)
    if labels(t)-labels(s):return
    if re.search('위원장|결재|담당자명|문의처리|내부검토|보도자료|취재|보도시점|배포일시|우리기관',src):return
    emails=set(re.findall(_EMAIL,rml(t)))
    if emails:
        if not re.search('보내|접수|제출|전송|신청',t) or not re.search('접수|제출|송부|전송|신청',s):return
        if not emails-labels(visible):return
        return (0,'제출 방법')
    if labels(t):
        if re.search('접수|도착|수신|제출|예약|신청',src) and re.search('확인|접수|신청|예약',msg) and re.search('전화|통화|유선',msg):
            return (0,'제출 방법') if '확인' in msg else (0,'신청 방법')
        if '문의' in focus and '문의' in src and not labels(visible):return (3,'문의')
        return
    if not focus:return
    if re.search('메일제목|제목란|파일명',src) and re.search('작성|적어|쓰세요|써야|이름',msg):return (0,'제출 방법')
    if re.search('이메일|전자메일|우편|방문|누리집|홈페이지|팩스|전화|온라인',msg) and re.search('접수|제출|예약|신청',msg) and re.search('접수|제출|예약|신청',src):
        if '접수기간' not in msg and re.search('하세요|해야|보내|불가|직접|없어|만가능|만받|안돼|신청할수',msg):return (0,'신청 방법')
    if re.search(r'신청서|원서|증명서|확인서|동의서|신분증|진단서|진료비|사본|원본|증빙서류|증빙자료|준비물|제출서류',src):
        if re.search('내세요|내야|제출|준비|지참|챙겨|가져|첨부',msg) and re.search('신청서|원서|증명서|동의서|제출|지참|챙겨|사본|필수',src):
            if (not re.match('[①-⑳]',src)or src[0]=='①') and not re.search(r'만제출|경우에만|에한함|제출시제외|해당자',src):return (1,'준비물')
    if re.search('처리기한|발급일부터|기한|기간|신청일시|일시[:：]|시간|제출일|기준일',src) and re.search(r'\d{1,2}[월일시:]|\d{4}년',msg) and re.search('신청|접수|제출|방문|열려|등록|행사|운영|납부|처리|참가|이용|출발|제한|예약',msg):
        if re.search('기간|기한|요일|까지|이후|부터',msg):return (1,'기간')
    if re.search('신청서작성|날인|서명|기입|체크|작성하지|공란|빈칸',src) and re.search('서명|도장|쓰지|비워|비우|적지|쓰세요',msg):return (1,'작성 방법')
    if re.search('할인|요금|세액|감면|면제|환불|지원금|부담금',src) and re.search('할인|받을|면제|내지|돌려|환불|세금',msg) and re.search(r'\d+\s*(?:만\s*)?원|\d+%',msg):return (2,'비용')
    if focus&{'할 일','이용 방법','작성 방법','주의할 점','내는 곳','돈을 낼 때'} and re.search('필수|불가|금지|제외|의무|해야|부착|지참|방문전|반드시|사전에',src) and re.search('세요|해야|하지않|면안|미리|하여야|없어요',msg):return (1,'할 일')

def combine(a,b):
    return dict(role=a['role'],text=a['text'].strip()+' '+b['text'].strip(),spans=a['spans']+b['spans'])

def fill(result,units,guide,valid,core):
    needs=defaultdict(set)
    for x in guide.get('recheck_sources',[]):
        for k in x['source_keys']:needs[k].add(x.get('role',''))
    if not needs or not valid:return valid
    ids={k:i+1 for i,k in enumerate(k for k in units if not units[k].get('parent_id'))}
    keys=list(ids)
    covered=defaultdict(list)
    for line in valid:
        for v in line['spans']:covered[v['id']].append(line['text'])
    visible='\n'.join(z['text']for z in valid)
    ranked=[];counts=defaultdict(int);extra={}
    exact=defaultdict(list)
    for pos,v in enumerate(valid):
        for sentence in re.split(r'(?<=[.!?])\s+',v['text']):
            if len(sentence)>=10:exact[sentence].append(pos)
    for k,s,t in body_candidates(result,units,ids):
        if k not in needs:continue
        offer=propose(s,t,needs[k],visible)
        if not offer or enough(t,visible):continue
        rank,role=offer
        import reader_intent
        if reader_intent.headline(guide,k,s,role,visible):
            guide.setdefault('represented_by_title',[]).append(k)
            continue
        if covered.get(k):
            # Keep the new material separate from any earlier statement.
            # Shared sources do not by themselves prove a missing action.
            # If a separately approved explanation already contains
            # a whole printed warning, replace that exact warning with
            # the warning and its missing action. Keep adjacent sentences.
            parts=re.split(r'(?<=[.!?])\s+',t)
            existing=[x for x in parts if len(exact.get(x,[]))==1]
            if role=='문의' and labels(t)-labels(visible):
                # Do not repeat an entire route or process when the
                # paragraph ends with an independent contact field.
                contact=re.search(r'(?m)^[ \t■○□※*]*(?:문[ ]*의(?:처)?|연락처|상담)[ ]*[:：].{2,95}(?:\n[ \t]*(?:☎|☏|TEL|Tel|전화|\d).{4,42})?[ \t]*\Z',s)
                if not contact:continue
                quoted=contact[0].strip()
                subparts=[x for x in parts if re.search('문의|연락|전화번호|[☎☏]',x)]
                if not subparts or any(flat(v) not in flat(quoted) for v in re.findall(r'[\w]{2,15}(?:소|과|실|팀|관|센터|처|부서|과장)', ' '.join(subparts))):continue
                s,t=quoted,' '.join(subparts)
                if not labels(t) or labels(t)-labels(s) or len(t)>90:continue
            elif len(parts)==2 and len(existing)==1:
                pos=exact[existing[0]][0];old=valid[pos]
                if not any(p['id']==k and flat(p['quote'])==flat(s) for p in old['spans']):continue
                other=parts[1] if parts[0]==existing[0] else parts[0]
                if enough(other,visible) or len(old['text'])+len(other)>295 or re.match('또는|다만|그때|그 경우|이때|이 경우|단,|반대로|이것을',other):continue
                if not re.search('세요|해야|필수|서명|불가|금지|않아|못해|가져|준비',other):continue
                newtext=old['text'].replace(existing[0],t,1)
                support=[dict(i=ids[z['id']],q=z['quote'])for z in old['spans']]
                candidate,err=core.inspect(dict(role=old['role'],t=newtext,support=support),keys,units)
                if not err and candidate and pos not in extra and candidate['text']==newtext:extra[pos]=dict(old,text=newtext)
                continue
            else:continue
        if not any(needs[k]) and (rank>0 or role!='제출 방법'):continue
        line,errors=core.inspect(dict(role=role,t=t,support=[dict(i=ids[k],q=s)]),keys,units)
        if errors or not line:continue
        if any(p['id']!=k for p in line['spans']):continue
        if any('diagram_context' in units[p['id']] for p in line['spans']):continue
        ranked.append((rank,ids[k],role,k,line))
        counts[k]+=1
    chosen=[]
    for rank,i,role,k,line in sorted(ranked,key=lambda v:v[:2]):
        if counts[k]!=1 or enough(line['text'],visible):continue
        # Never concatenate actions across steps. Only neighbouring,
        # verified claims from a single physical paragraph may share a row.
        chosen.append((i,k,line));visible+='\n'+line['text']
        if len(chosen)==7:break
    merge=[]
    for i,k,line in sorted(chosen):
        if merge and i==merge[-1][0]+1 and units[merge[-1][1]]['source']==units[k]['source']:
            prior=merge[-1][2]
            if prior['role'] in ['신청 방법','제출 방법'] and line['role'] in ['신청 방법','제출 방법'] and len(prior['text'])+len(line['text'])<=168:
                new=combine(prior,line)
                ok,err=core.inspect(dict(role=new['role'],t=new['text'],support=[dict(i=ids[z['id']],q=z['quote']) for z in new['spans']]),keys,units)
                if ok and not err:merge[-1]=(i,k,ok);continue
        merge.append((i,k,line))
    if not merge and not extra:return valid
    audit=[]
    for pos,line in extra.items():
        valid[pos]=line
        audit.append(dict(role=line['role'],src=[v['id']for v in line['spans']],op='inline'))
    for i,k,line in merge:
        # Keep the existing order of the reviewer. Insert before the next
        # action of the same procedure or at the end before contact info.
        pos=len(valid)
        if line['role']!='문의':
            loc=[j for j,z in enumerate(valid)if z['role']=='문의' or
                z['role']in ('신청 후','결과','선정 방법','일정','주의할 점') and 
                min(ids[v['id']]for v in z['spans'])>i]
            if loc:pos=loc[0]
        note=core.source_context.date_note('\n'.join(s['quote']for s in line['spans']),line['text'])
        if note:line['source_note']=note
        valid.insert(pos,line)
        audit.append(dict(role=line['role'],src=[v['id'] for v in line['spans']]))
    guide['reconciled']=audit
    return valid
