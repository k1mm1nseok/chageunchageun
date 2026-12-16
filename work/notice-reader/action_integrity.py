"""Compare the words a reader actually sees with the cited records.

Only re-use complete, validated body sentences. Source IDs locate possible
omissions, but sharing an ID alone never proves that the guide says something.
A failed check is not permission to combine sentences or erase a passage.
"""
import re
from unicodedata import normalize
import action_finish, printed_subject

def compact(t):
    return re.sub(r'\s+','',normalize('NFKC',t or ''))

# Match a fact in both printed and simplified wording; preserve threshold,
# negation and the responsible party by carrying the whole checked sentence.
SIGNALS={
 '접수 제외':r'점심시간|중식시간|공휴일|토요일|일요일|주말',
 '대리 신청':r'위임장|대리신청|대리인|위임받|대신신청',
 '수령 서류':r'신분증|인감증명서|본인서명사실확인서|재학증명서|통장사본|가족관계증명서|주민등록초본|주민등록등본|진단서|영수증|동의서|납입증명서|수료증',
 '변경 및 비용':r'가상계좌|소득확인|연장심사|연장요건|재심사|개인부담|본인부담|보증료|동의거부|가산금|가산세|과태료|회수|반납|분실|환수|소멸|지급중지|수급중지|발급기한|사용기한|유효기간|압류|입금일|납부기한|연체료',
 '취소 및 환불':r'환불|반환|환급|자동취소|취소처리|신청취소',
 '제출 제한':r'등기우편|방문접수|우편접수|현장접수|직접방문|도착분|도착한|소인분|소인이',
 '필수 절차':r'본인확인|본인인증|인증서|선납|완납|일시납|선착순|재신청|사전신청|별도신청|연기신청|사전예약|변경신청|온라인신청',
 '자격 제한':r'중복지원|중복신청|중복수혜|중복참여|재참여|재지원|중복수급|체납|미납|입학자격|연체|계약해지|자격상실',
}
RX={k:re.compile(v) for k,v in SIGNALS.items()}
REQUIRED=re.compile(r'해야|셔야|하세요|마세요|내세요|주세요|받으세요|필요해요|없어요|안돼요|금지|제외돼요|못해요|취소돼요|할수있어요|해야만|받아요|확인해요|선택해요|내야|인정돼요')
PROOF=re.compile(r'필수|반드시|해야|셔야|하여야|하셔|한함|필요|지참|제출|불가|제외|금지|취소|제한|못하|아님|없습|없음|안됨|본인부담|완납|한정|미인정|신청가능|부탁|바랍니다|하시기|의무|까지만|접수하지|해야만')
UNSAFE=re.compile(r'해당기관|안내문|문의처|이제도|참고하시|제\d+조|별지|관련규정|처리기간|공고일자|서식에는|적혀있|예시|예정이에요|^이(?:경우|서류|것|때)|담당자용|내부용|\?|□|☐|\[\]')
NEG=re.compile('금지|제외|불가|안됨|없음|아니|아님|않|못|금합니다|무효|미인정|할수없|되지않')
NEG_EASY=re.compile('못|안돼|아니|없|않|말아|마세요|제외|무효|금지|안해|빼고|뺀')
BLANK=re.compile(r'\[\s*\]|☐|□|\(\s*\)')
MARKED=re.compile(r'\[[^\]\n]+\]|☑|☒|[✓✔■▣√●]')
SELECTED=re.compile(r'(?:(?:선택|체크|표시|동의|판정)(?:이|가)?(?:했|됐|되었|되어있|돼있)(?:어요|습니다|다[.!]|다$)|선택한상태(?:예요|입니다))')
def unmarked(source):
    return len(BLANK.findall(source))>=2 and not MARKED.search(source)
def equivalents(t):
    return (compact(t).replace('잃어버렸','분실').replace('잃어버린','분실').replace('동의를거부','동의거부').replace('본인이부담','본인부담').replace('본인이내요','본인부담').replace('본인이내야해요','본인부담').replace('복사본','사본').replace('돈을돌려','환불').replace('대신신청','대리신청')
            .replace('직접가서','직접방문').replace('주민등록표등본','주민등록등본').replace('모두내','완납')
            .replace('토요일·일요일','주말').replace('토요일과일요일','주말'))
def anchors(t):
    t=equivalents(t)
    return {k:set(rx.findall(t)) for k,rx in RX.items() if rx.search(t)}
def delta(text,source,prior):
    a,b,c=map(anchors,(text,source,prior))
    gaps={}
    for kind,tokens in a.items():
        missing=tokens & b.get(kind,set()) - c.get(kind,set())
        if kind=='접수 제외' and (re.search('12시|12:00|주말|휴일',prior) or not NEG_EASY.search(text)):continue
        if kind=='제출 제한' and (not NEG_EASY.search(text) or '방문' in prior and '우편' in prior):continue
        if kind=='대리 신청' and not re.search('지참|내야|가져|제출|준비|서명|작성|없어요|불가|안돼|한해|만가능',text):continue
        if kind=='수령 서류' and not re.search('준비|지참|발급|가져|제출|필요|첨부|내세요|내야|보내|대신|사용할수없|본인확인',text):continue
        if kind=='취소 및 환불' and not re.search('취소|환급|돌려|환불|반환',text):continue
        if kind=='변경 및 비용':
            if '가상계좌'in missing and '계좌'in prior:missing.remove('가상계좌')
            if '소득확인'in missing and '소득'in prior:missing.remove('소득확인')
            if '분실'in missing and '잃어'in prior:missing.remove('분실')
            if '동의거부'in missing and ('거부'in prior or '동의하지'in prior):missing.remove('동의거부')
        if missing:gaps[kind]=sorted(missing)
    if '사용기한' in gaps.get('변경 및 비용',[]) and dates(text) and dates(text)<=dates(prior) and re.search('사용|결제',prior):
        gaps['변경 및 비용'].remove('사용기한')
        if not gaps['변경 및 비용']:del gaps['변경 및 비용']
    if all('연장'in x and '심사'in x for x in (text,source)) and not re.search(r'연장[^.!?]{0,45}심사|심사[^.!?]{0,45}연장',prior):
        gaps['연장 조건']=['연장','심사']
    return gaps

def dates(t):
    found=set()
    for m in re.finditer(r'(?<![\d,])(\d{1,2})\s*(?:월|[./-])\s*(\d{1,2})(?:일|(?=\D|$))(?!\s*(?:%|만|천|원|억|배))',t):
        month,day=map(int,m.groups())
        if not (1<=month<=12 and 1<=day<=31):continue
        found.add((month,day))
        end=re.match(r'\s*(?:부터|[~∼–-])\s*(\d{1,2})일',t[m.end():])
        if end and day<=int(end[1])<=31:found.add((month,int(end[1])))
    return found
def amounts(t):
    return {int(v.replace(',',''))*({'만':10000,'천':1000}.get(u,1))
            for v,u in re.findall(r'(?<![\d,.])([\d][\d,]*)\s*(만|천)?\s*원(?!본|문|칙|서)',t)}
def issues(text,records):
    """Only report an ownership mismatch when the source has distinct labelled rows."""
    if not records:return []
    if SELECTED.search(compact(text)) and all(unmarked(t)for _,t in records):
        return ['선택 표시를 확인할 수 없어요. 선택지와 실제 선택 결과를 구분하세요.']
    rows=[];tables=set()
    for unit,_ in records:
        if not unit.get('source') or unit.get('ocr') or unit.get('unresolved_columns'):return []
        cols=(unit.get('table_cells')or{}).get('columns',[])
        if not cols or not all(isinstance(z,str)for z in cols):return []
        tables.add((unit['source'],tuple(cols)))
        if len(tables)>1:return []
        cells=(unit.get('table_cells')or{}).get('cells',[])
        if len(cells)<2 or not all(isinstance(z,str)for z in cells):return []
        name=compact(cells[0])
        if not re.fullmatch('[가-힣A-Za-z0-9]{2,24}',name):return []
        rows.append((name,' '.join(cells[1:])))
    if len({name for name,_ in rows})<2:return []
    for sentence in re.split(r'(?<=[요다죠][.!?])\s+|\n+',text):
        names={k for k,_ in rows if k in compact(sentence)}
        if len(names)!=1:continue
        for extract in (dates,amounts):
            same=set().union(*(extract(t)for k,t in rows if k in names))
            other=set().union(*(extract(t)for k,t in rows if k not in names))
            if same and (extract(sentence)&other)-same:
                return ['다른 항목의 날짜나 금액이 섞였어요. 표의 항목과 값을 같은 행에서 다시 확인하세요.']
    return []

REVIEW="""
행별대조는 현재 문장의 근거 안에서 다시 대조할 부분이다. 기한금액재확인은 문장에 보이지 않는 기한이나 금액이 있는 원문 번호다. 같은 행동에 필수인 값만 확인한다. 표는 대상, 할 일, 값과 해당 열의 제목을 한 묶음으로 읽어라. 날짜나 금액이 다른 행에만 있으면 그 값과 연결하지 말고 근거별로 분리한다. 빈 칸은 선택 결과가 아니다. 선택지와 작성 방법만 알려라. 본인과 대리인, 신청과 변경, 접수와 납부처럼 다른 행동은 각각 기한과 제외 조건을 확인한다. 원문단서는 빠뜨렸을 가능성이 있는 단어다. 같은 뜻이 이미 설명됐으면 반복하지 않는다. 독자의 행동을 바꾸는 누락만 같은 대상과 예외를 유지해 targets의 rewrite 또는 missing으로 보충한다. checks의 번호는 reconciliation에서만 다룬다. 근거 번호를 다시 확인하고 불명확하면 추측하지 않는다. 행정 용어는 문장 안에서 익숙한 말로 바꾼다.
"""
def review_points(targets,book,keys,units):
    out=[]
    for z in targets:
        line=z['line'];ids=line.get('ids') or []
        if not isinstance(ids,list) or len(ids)>45 or not isinstance(line.get('t'),str):continue
        prior=anchors(line['t'])
        if not ids or not all(type(i)==int and i in book.raw for i in ids):continue
        records=[(units[keys[book.raw[i]['i']-1]],book.labels[i])for i in ids]
        src=' '.join(t for _,t in records)
        problems=issues(line['t'],records)
        tokens=[]
        if PROOF.search(compact(src)):
            for group,values in anchors(src).items():
                tokens.extend(sorted(values-prior.get(group,set())))
        # Refer the model back to the actual address. Do not inject a number
        # as an answer or use it as proof. Dates and amounts can be omitted
        # for legitimate reasons, including coverage on a different line.
        missing_numbers=[]
        for n,(_,raw) in zip(ids,records):
            if (re.search('기한|마감|까지|납부|접수|감면|부담|제출|신청|이내|지급',raw)
                and (dates(raw)-dates(line['t']) or amounts(raw)-amounts(line['t']))):
                missing_numbers.append(n)
        if problems or tokens or missing_numbers:
            out.append(dict(n=z['n'],점검=problems,원문단서=sorted(set(tokens))[:5],기한금액재확인=missing_numbers[:5]))
    return sorted(out,key=lambda t:not t['점검'])[:16]

def repeated_tail(tail,related):
    """Literal containment within a single sentence citing the same source."""
    if len(tail)<14 or re.search(r'\d|예외|제외|면제|다만|경우|않|없|아니|대신|일부|이때|그때|만약|추가로',tail):
        return False
    for line in related:
        for sentence in re.split(r'(?<=요\.)\s+',line['text']):
            if compact(sentence)==compact(tail):return True
            # Korean can move an object to the front of a sentence.
            # Compare exactly after restoring only that *same* printed noun.
            m=re.fullmatch(r'([가-힣]{2,7})[을를] ([가-힣]{2,7})하더라도 (.+)',sentence.strip())
            if m and not NEG_EASY.search(m[0]) and m[2] in tail and tail.split().count(m[1])==1:
                words=tail.split()
                words.remove(m[1])
                if compact(' '.join(words))==compact(m[3]):return True
    return False

def recover(result,valid,units,keys,core):
    """No requests or free-form generation. Reuse only verified body rows."""
    if not valid or len(valid)>105 or len(keys)>700 or not result.get('items') or not result.get('passages'):return []
    if any(l.get('action_recovered') or not l.get('spans') for l in valid):return []
    if any(l.get('scope_disputed') for l in valid):return []
    owners={x for l in valid for x in printed_subject.roots([s['id']for s in l['spans']],units)}
    if len(owners)>1 or any(l.get('subject_title') for l in valid):return []
    prior=' '.join(l['text']for l in valid)
    previous=compact(prior)
    shortlist=[]
    for item in result['items']:
        for c in item.get('clauses',[]):
            t=c.get('text')or'';s=c.get('unit_evidence')or''
            if not 12<=len(t)<=170 or c.get('state')!='generated':continue
            if not REQUIRED.search(compact(t)) or not PROOF.search(compact(s)):continue
            if not delta(compact(t),compact(s),previous):continue
            if re.match(r'^\s*(?:답변|A)\s*[.:]',s) and not re.search('의무|자격|반드시|미이행|지급중지|청구기간|취소|과태료',s):continue
            if UNSAFE.search(compact(t)) or unmarked(s) or c.get('exception_context'):continue
            if NEG.search(compact(s)) and not NEG_EASY.search(compact(t)):continue
            if not dates(t)<=dates(s)or not amounts(t)<=amounts(s):continue
            shortlist.append(c)
    if not shortlist:return []
    subset={'items':[{'clauses':shortlist}],'passages':result['passages']}
    offers=action_finish.offers(subset,units,keys,valid,core)
    index={k:i+1 for i,k in enumerate(keys)}
    additions=[];used=set()
    for o in offers:
        if len(additions)>=2:break
        if set(o['owner'])!=owners or len(o['main'])!=1:continue
        u=units[o['main'][0]]
        if u.get('kind')!='text'or any(u.get(k)for k in ('parent_id','list_ref','field_writer','ocr','extraction_warnings','form_owner')):continue
        if len(o['spans'])!=1:continue
        src=o['spans'][0]['quote'];t=o['text']
        # A numbered instruction inside a procedure is not necessarily
        # a requirement for every reader of the document.
        if re.match(r'^\s*(?:\d{1,3}[.)]|[①-⑳])',src) and not re.search('할 때|하려면|하는 경우|신청자는|대상자는',t):continue
        gaps=delta(compact(t),compact(src),compact(prior))
        if not gaps or set(gaps)&used:continue
        related=[l for l in valid if set(o['main'])&{s['id']for s in l['spans']}]
        if any(l.get('when_needed') or l.get('context_caption') or l.get('subject') for l in related):continue
        if any(dates(t) and dates(l['text']) and not dates(t)<=dates(l['text']) for l in related):continue
        if any(amounts(t) and amounts(l['text']) and not amounts(t)<=amounts(l['text']) for l in related):continue
        role='조건' if '연장 조건' in gaps else '준비물' if '수령 서류'in gaps and not NEG_EASY.search(compact(t)) else '주의할 점' if NEG_EASY.search(compact(t))else '할 일'
        # Drop a *repeated tail from a new proposal* only. Retain both
        # sentences when a qualifier, subject or number could go missing.
        import everyday,plain_steps
        parts=re.split(r'(?<=요\.)\s+',t)
        if (len(parts)==2 and related and repeated_tail(everyday.rewrite(parts[1],src),related)
            and delta(compact(parts[0]),compact(src),compact(prior))==gaps):
            t=parts[0]
        line,bad=core.inspect(dict(t=t,role=role,support=[dict(i=index[z['id']],q=z['quote'])for z in o['spans']]),keys,units)
        if bad or not line or line['text']!=t or line['spans']!=o['spans']:continue
        plain_steps.finish([line],keys,units,core)
        note=core.source_context.date_note(src,line['text'])
        if note:line['source_note']=note
        line['action_recovered']=True
        additions.append((line,dict(ids=o['main'],tokens=gaps)))
        prior+=' '+t;used.update(gaps)
    if additions:
        pos=next((i for i,l in enumerate(valid)if l.get('when_needed') or l['role']=='문의'),len(valid))
        valid[pos:pos]=[l for l,_ in additions]
    return [a for _,a in additions]

def crosscheck(result,valid,units):
    """Flag a disputed association on either reading surface. Keep the evidence."""
    alerts=[]
    def check(line,records,where):
        if not records or not line.get('text'):return
        why=issues(line['text'],records)
        if not why:return
        note=('어느 칸을 골랐는지 확인할 수 없어요. 원문에서 표시를 확인해 주세요.'
              if '선택' in why[0] else '표의 다른 줄과 값이 섞였을 수 있어요. 원문에서 해당하는 줄의 날짜와 금액을 확인해 주세요.')
        if note not in (line.get('source_note') or ''):
            line['source_note']=' '.join(filter(None,[line.get('source_note'),note]))
        line['scope_disputed']=True
        alerts.append(dict(location=where,reason=why[0]))
    for i,line in enumerate(valid):
        spans=line.get('spans') or []
        if all(s.get('id') in units for s in spans):
            check(line,[(units[s['id']],s['quote'])for s in spans],['guide',i])
    for i,item in enumerate(result.get('items',[])):
        for j,c in enumerate(item.get('clauses',[])):
            ids=c.get('fact_ids')or[]
            if c.get('state')=='generated' and ids and all(k in units for k in ids):
                check(c,[(units[k],units[k].get('text','')) for k in ids],['body',i,j])
    if alerts:
        result['state']='needs_review'
        result['message']='원문과 다시 맞춰 볼 부분에 표시했어요.'
    return alerts
