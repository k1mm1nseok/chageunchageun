"""Build an address book over printable spans in one immutable extraction.

Every source address resolves to exactly one passage and quote. Title text
is still copied verbatim (short). A generated number can never become its own
evidence. Source order, table membership and flags survive serialization.
"""
import re,unicodedata
from collections import defaultdict
from source_matrix import proof_text
def compact(s):return re.sub(r'[\s\x00\x01\u200b\ufeff\u00ad]','',unicodedata.normalize('NFC',s))
def clean(s):return ' '.join(s.split())
_BOUND=re.compile(r'(?m)(?<=[.!?。])\s+(?=[가-힣■★◯○❍□※*•●▸➊])|\n\s*(?=[\uf000-\uf8ff◦※■◯○❍□●•*➊]|(?:\d+|[가-힣])[.)]\s+|(?:[가-힣] *){2,13}[：:])')
def spans(t,table=False):
    if table or not t.strip():return [t]
    from clause_links import span_series
    numbered=span_series(t)
    if numbered:return numbered
    from notice_relations import isolated_when
    prefix=isolated_when(t)
    if prefix:
        rest=t.strip()[len(prefix):].strip()
        vs=[prefix]+spans(rest)
        if len(vs)<=15 and all(compact(t).count(compact(z))==1 for z in vs):return vs
    bracket=re.compile(r'(?m)(?=^[ \t]*[\[【〈《〔][가-힣 \-·]{2,20}[\]】〉》〕][ \t]*(?:\n|$))')
    parts=[v.strip()for v in bracket.split(t) if v.strip()]
    if 1<len(parts)<=8 and all(len(compact(v))>10 for v in parts):
        if all(compact(t).count(compact(z))==1 for z in parts):return parts
    chunks=[v.strip()for v in _BOUND.split(t) if v.strip()]
    if not chunks or ''.join(map(compact,chunks))!=compact(t):return [t]
    # Keeping unit boundaries is mandatory. Do not turn a subordinate
    # provision into a detached fact; its neighbours remain addressable.
    out=[]
    for v in chunks:
        if out and len(out[-1])+len(v)<104 and (len(out[-1])<23 or len(v)<15 or re.match('다만|또는|단,|단 |이 경우|한편|단서',v)):
            out[-1]+='\n'+v
        else:out.append(v)
    if len(out)>15 or any(compact(t).count(compact(z))!=1 for z in out):return [t]
    # A fresh section heading sometimes shares a PDF box with the
    # preceding paragraph. Its exclusion heading does not apply backwards.
    result=[]
    for fragment in out:
        match=re.search(r'\n\s*([□◆❍▪◦○m•]\s*[가-힣 ]{0,12}(?:제외\s*대상|참여\s*제한|신청\s*불가\s*대상|신청\s*기간|제출\s*서류|지원\s*내용|신청\s*방법|유의\s*사항))\s*$',fragment)
        if (match and len(compact(fragment[:match.start()]))>=10
            and compact(t).count(compact(match[1]))==1):
            result.extend([fragment[:match.start()].strip(),match[1].strip()])
        else:result.append(fragment)
    if len(result)>15 or any(compact(t).count(compact(z))!=1 for z in result):return out
    return result

# Pointers for the reviewer to inspect, never an inferred duty, score or
# decision. One sentence may include multiple kinds of action.
TOPICS=[
 ('기간',r'(신청|접수|모집|제출|신고|입금|등록|납부|예약|통제|신고|지원)(?:가능|받는|할)?(?:기간|일시|기한|마감|시간)|까지.{0,9}(?:도착|소인|제출|신청|납입)|시부터.{0,40}(?:까지|마감)|마감일'),
 ('시점',r'(?:당일|전날|일전|시간전).{0,25}(?:신청|취소|접수|예약|까지|도착)|기한내|미납|미결제|연장신청|선착순|당일만|(?:휴관일|쉬는날|휴무일|운영시간|집결시간|수거가능)'),
 ('대상',r'신청요건|참가자격|지원자격|입주자격|신청자격|신청대상|지원대상|이용대상|자격요건|모집대상|참여대상|지원기준|입주대상|나이제한|신청제한|연령제한|신청조건|이용조건|지원조건'),
 ('행동',r'신청방법|접수방법|제출방법|신청경로|신청절차|제출처|신청장소|이용방법|접수처|신청처|접수장소|납부방법|예약방법|이용절차|전화예약|대피|방문신청|신청서작성'),
 ('할인과금액',r'지원금액|지원한도|지원내용|지원규모|한도액|지급금액|참가비|이용료|지원단가|요금|지원율|입사비|수강료|감면대상|비용부담|지원액|임대조건|보험료'),
 ('필요서류',r'신청서류|공통서류|제출서류|구비서류|필수서류|준비서류|지참|구비사항|별도제출|함께제출|신분증|준비물|필수제출|제출자료'),
 ('예외와위험',r'단[,，]|단서|다만|이경우에만|제외대상|제외한다|제외됨|중복|신청불가|접수불가|신청할수없|받을수없|미제출|않을경우|자동취소|취소될|취소되며|무효|불이익|생략가능|경우에한|감면|면제|달라질|조기종료|변경될|금지|즉시|무정차|유효하지|작성하지|적지않|담당자작성|도착분|소인분'),
 ('변경',r'시행일|적용일|변경내용|변경사항|개정내용|기존.{1,36}변경|인상|적용시기|시행시기|종전|정정|우회운행')]
TOPICS=[(k,re.compile(v))for k,v in TOPICS]
def priorities(labels):
    out=defaultdict(list)
    seen=set()
    for i,t in labels.items():
        s=compact(t)
        if (s in seen or not 3<=len(s) or re.fullmatch(r'[^가-힣]*',s)):continue
        seen.add(s)
        for topic,rx in TOPICS:
            if rx.search(s) and len(out[topic])<9:out[topic].append(i)
    return dict(out)
def remap(data,names,mapping):
    return [{**x,'ids':[addr for i in x['ids'] for addr in mapping.get(i,[])]}for x in data.get(names,[])]
class AddressBook:
    def __init__(self,units,keys,body,hints):
        self.labels={};self.raw={};self.index=defaultdict(list)
        starts={};unclear=[];rows=[];printed=[];headers={}
        import evidence_partitions as separate
        last=None;self.form_head={};fields={};matrix={};entries=[]
        for i,t in body['sources'].items():
            u=units[keys[i-1]]
            if u.get('diagram_context') or u.get('unresolved_columns'):continue
            # The old payload may have excluded an exact duplicate table
            # transcript. If the remainder is non-contiguous cite its
            # separate physical pieces instead of joining over the gap.
            table=bool(u.get('table_cells') or u.get('role_box') in ('party','step'))
            src=proof_text(u)
            # Inspect physical spacing where present. The compact model
            # transport intentionally suppresses the wider gaps in columns.
            vs=spans(src if compact(src)==compact(t) and not table else t,table)
            if not table and not u.get('column') and not u.get('source_quality') and not u.get('ocr'):vs=separate.bullets(vs,src)
            if not all(compact(v) in compact(src)for v in vs):
                vs=[v.strip()for v in t.splitlines()if v.strip()]
            parts=u.get('printed_form_fields') if table and not u.get('source_quality') else None
            if parts and not u.get('unresolved_columns') and compact(''.join(parts))==compact(t)==compact(src):
                vs=parts
                head=len(self.labels)+1
                fields[head]=list(range(head+1,head+len(vs)))
                for address in fields[head]:self.form_head[address]=head
            elif table and (parts:=separate.partitions(u,src)) and compact(t)==compact(src):
                vs=parts
                head=len(self.labels)+1
                matrix[head]=list(range(head+1,head+len(vs)))
                for address in matrix[head]:self.form_head[address]=head
                if separate.entry_kind(u):entries.append(head)
            for v in vs:
                if not compact(v)or compact(v)not in compact(src):continue
                n=len(self.labels)+1
                self.labels[n]=v;self.raw[n]=dict(i=i,q=v);self.index[i].append(n)
                if u['page']!=last:last=u['page'];starts[n]=last
                if u.get('source_quality')or u.get('unresolved_columns'):unclear.append(n)
                if table:rows.append(n)
                if 'article' in u:headers[n]=u['article']
                if not table and not u.get('source_quality') and (n==1 or n in starts or n<6):printed.append(n)
        value=dict(sources=self.labels,page_starts=starts,scan_for_actions=priorities(self.labels))
        if fields:value['form_field_groups']=fields
        if matrix:value['표의관련근거']=dict(행별대상과내용=matrix,읽는법='왼쪽 번호가 같은 행의 대상이다. 옆 목록은 이 대상의 작성 방법, 준비물과 참고 사항 등이다. 서로 다른 대상의 기준과 첨부물을 섞지 말고 한 문장에서 쓴 칸과 그 대상의 번호를 모두 연결한다. 별도 유의사항 중 결정을 바꾸는 내용은 반드시 함께 안내한다.')
        if entries:value['규격과접수']=dict(행=entries,읽는법='각 행에서 대상, 규격, 제출 방법과 수량을 구별한다. 크기와 글자 수 계산법은 규격에만 연결한다. 응모 자격과 팀 허용 여부, 인원과 작품 수는 부문마다 확인하고 적용되는 이름을 밝힌다. 제출 방법이 달라지는 경우, 온라인 접수 뒤 원본을 따로 내야 하는 경우를 포함한다.')
        if headers:value['headings']=headers
        panels={j:units[keys[row['i']-1]].get('column') for j,row in self.raw.items() if units[keys[row['i']-1]].get('column')}
        if panels:value['independent_columns']=panels
        covers=[n for n,r in self.raw.items()if units[keys[r['i']-1]].get('panel_heading')]
        if covers:value['printed_cover_title_ids']=covers
        if rows:value['table_row_ids']=rows
        if unclear:value['lower_confidence']=unclear
        if 'same_column_notes'in body:value['same_column_notes']=remap(body,'same_column_notes',self.index)
        if 'field_writers'in body:
            value['field_writers']=[dict(x,i=n)for x in body['field_writers'] for n in self.index[x['i']]
                                if compact(x['person']) in compact(self.labels[n])]
        import action_phrases
        value['RAG']=action_phrases.addressed(remap(dict(tips=hints),'tips',self.index),self.labels,set(unclear))
        import form_columns
        import signing_language
        signing_language.address(self.labels,value,set(unclear))
        conflicts=form_columns.conflicting_numbers(units,keys)
        if conflicts:value['inconsistent_form_numbers']=remap(dict(entries=conflicts),'entries',self.index)
        import reader_language
        names=reader_language.definitions(self.labels,unclear+rows)
        if names:value['same_document_definitions']=names
        self.payload=value
        form_columns.field_keys(self,units,keys)
        from clause_links import roles
        roles(self,units,keys)
        import condition_links
        condition_links.attach_cross_read(self,units,keys)
        pairs=condition_links.two_bases(units,keys)
        if pairs:value['age_bases_to_check']=[self.index[z['primary']]+self.index[z['other']]for z in pairs]
        import guide_coverage
        guide_coverage.flag_labels(units,keys,self)
        import schedule_evidence
        schedule_evidence.pointers(self,keys,units)
        from clock_grid import encode
        encode(self,units,keys)
        import binding_facts
        linkmap={k:self.index.get(i,[]) for i,k in enumerate(keys,1)}
        import question_owner
        question_owner.advice(self.payload,units,linkmap,set(keys),guide=True)
        import source_bands
        import embedded_graphics
        embedded_graphics.prompts(value,units,linkmap)
        source_bands.guidance(self.payload,units,linkmap,set(keys))
        cues=binding_facts.guidance(units,linkmap,set(keys))
        if cues:self.payload['함께읽을근거']=cues
        forms=[dict(sign=linkmap[k],under=linkmap[u['form_owner']],title=u['form_title'])
               for k in keys if (u:=units[k]).get('form_owner') in linkmap and linkmap[k] and linkmap[u['form_owner']]]
        if forms:self.payload['별도서식의같은서명칸']=forms
        import paired_criteria
        if pairs:=paired_criteria.notes(units,linkmap,set(keys)):
            self.payload['같은조건의명시적관계']=pairs
        import field_runs
        field_runs.advise(self.payload,units,linkmap,set(keys))
        import painted_scope
        measures=painted_scope.guidance(units,linkmap,set(keys))
        if measures:self.payload['금액범위']=dict(groups=measures,rule='왼쪽 금액(rate) 하나가 같은 높이 안의 모든 제목(titles)에 걸쳐 있다. 공통 한도에 해당하는 항목 전부와 특정 품목 한도(within)를 따로 알리고 세부 품목의 금액을 전체에 적용하지 마세요. 각 근거 번호를 빠뜨리지 마세요.')
        verified=[dict(ids=self.index[i],label=units[k]['window_evidence']['label'],periods=units[k]['window_evidence']['parts'])
                  for i,k in enumerate(keys,1)if units[k].get('window_evidence') and self.index.get(i)]
        if verified:self.payload['한칸의여러기간']=dict(rows=verified,rule='한 행에 여러 기간이 적혀 있다. 기간마다 왼쪽의 동일한 제목을 붙인다. 대상은 다른 근거까지 읽어 확인한다. 합계 일수는 해당 날짜를 합한 값이다. 한 행씩 다른 주제와 섞지 말고 따로 근거를 붙인다.')
        import matrix_sections
        matrix_sections.guidance(value,units,linkmap,set(keys))
        import horizontal_span
        horizontal_span.guidance(value,units,linkmap,set(keys))
        import form_responsibility
        form_responsibility.hint(value,units,linkmap,set(keys))
        import form_fields
        form_fields.prompt(value,units,linkmap,set(keys))
        import printed_zones
        printed_zones.guide(value,units,linkmap,set(keys))
        import printed_packets
        printed_packets.prompt(value,units,linkmap,set(keys))
        import route_options
        route_options.guidance(value,units,linkmap,set(keys))
        import document_waivers
        document_waivers.prompt(value,units,linkmap,set(keys))
        import time_bands
        bands=time_bands.clock_rules(units,linkmap)
        if bands:self.payload['날짜와시간이연결된행']=dict(groups=bands,rule='같은 장소의 날짜별 시간은 원문 행별로 구분해요. 행별 시간표는 화면에 직접 표시해요. 이용 방법과 날짜, 중요 변경과 예외를 앞에 보이되 긴 시각 목록은 늘어놓지 마세요. 이 표의 위치를 근거로 붙이세요.')
    def convert(self,line):
        ids=line.get('ids',[])
        if (not isinstance(ids,list) or not ids or len(ids)>45 or any(type(n)!=int or n not in self.raw for n in ids)):
            return dict(role=line.get('role'),t=line.get('t'),support=[])
        bound=[]
        for n in ids:
            if n in getattr(self,'form_head',{}):bound.append(self.form_head[n])
            bound.append(n)
        return dict(role=line.get('role'),t=line.get('t'),support=[self.raw[n] for n in dict.fromkeys(bound)])
    def title(self,spans):
        out=[]
        for s in spans:
            n=s.get('i');q=s.get('q','')
            if type(n)!=int or n not in self.labels or not isinstance(q,str)or not compact(q) or compact(q)not in compact(self.labels[n]):return []
            out.append(dict(i=self.raw[n]['i'],q=q))
        return out
    def addresses(self,line):
        loc=[]
        for span in line.get('support',[]):
            hits=self.index.get(span['i'],[])
            exact=[n for n in hits if compact(span['q'])==compact(self.labels[n])]
            loc.extend(exact or hits)
        return dict(role=line.get('role'),t=line.get('t'),ids=list(dict.fromkeys(loc)))
    def missing(self,lines):
        used={n for line in lines for n in line.get('ids',[])}
        todo={k:[i for i in ids if i not in used]for k,ids in self.payload['scan_for_actions'].items()}
        return {k:v for k,v in todo.items() if v}
