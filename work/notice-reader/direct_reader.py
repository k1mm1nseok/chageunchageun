"""Local source ledger -> parallel easy writing -> one bounded gap repair."""
import copy,json,re,time,os
from concurrent.futures import ThreadPoolExecutor,as_completed
from service import obj,array,STRING,MODEL,ReaderError,provider_call,save_json,complete_link_records
from source_writer import source_units,batches,TOPICS
from reading_editor import edit_group,compile_edit,INSTRUCTIONS
from fact_checks import check_facts,omitted_cautions,evidence_text,normalize,dates

def substantive(text):
    return bool(re.search(r'불가|금지|제외|마감|이상|미만|까지|[0-9]+\s*(?:만원|세|명)',text))

def ledger(passages):
    units=source_units(passages)
    for source,p in passages.items():
        for ti,table in enumerate(p.get('table_context',[])):
            headers=[re.sub(r'\s+','',h) for h in table['columns']]
            if headers!=['대상','유형','조치사항']:continue
            for ri,row in enumerate(table['rows']):
                scope=re.sub(r'\s+','',row[0])
                for ci,condition in enumerate(filter(str.strip,re.split(r'[▪■●]',row[1]))):
                    key=f'{source}t{ti}r{ri}c{ci}'
                    units[key]={'source':source,'text':f'대상: {scope}\n유형: {condition.strip()}\n조치사항: {row[2]}','table_scope':scope}
    return units

def resolve_table_aliases(facts,edit):
    """A repeated table rule can link only to a row with the same subject."""
    result=copy.deepcopy(edit);edges={d['id']:d['kept'] for d in result['duplicates']};resolved=set()
    for key,f in facts.items():
        if not f.get('table_scope') or key not in edges:continue
        role=f['table_scope'].replace('이용권','')
        if '제3자' in role:role='제3자'
        target=key;seen=set()
        while target in edges and target not in seen:
            seen.add(target);target=edges[target]
        candidates=[]
        for r in result['rows']:
            if target not in r['ids']:continue
            label=re.sub(r'\s+','',r['s'])
            if role in label:candidates.append(r)
            elif role=='이용자' and label in {'신청인','신청자','모든신청자','신청자모두'}:
                # A generic applicant label cannot override the table's explicit
                # beneficiary row. Institutional and third-party rows stay apart.
                r['s']=f['table_scope'];candidates.append(r)
        for row in candidates:
            if key not in row['ids']:row['ids'].append(key)
        if candidates:resolved.add(key)
    result['duplicates']=[d for d in result['duplicates'] if d['id'] not in resolved]
    return result

def normalize_shared_scope(facts,edit):
    result=copy.deepcopy(edit)
    for row in result['rows']:
        raw=' '.join(facts[k]['text'] for k in row['ids']);compact=re.sub(r'\s+','',raw)
        if re.search(r'지원자격.*중복',compact) and re.search(r'1개|한가지|한유형|하나',compact):
            if any(re.search(r'한 유형|한 가지|하나',v) for v in row['v']) and not any(re.search(r'\d+\s*세',v) for v in row['v']):
                row['t']='common';row['s']='모든 신청자'
    return result

def table_predicate_present(raw,written):
    source=re.sub(r'\s+','',raw);out=re.sub(r'\s+','',written)
    if '자격' in source and '상실' in source and not ('자격' in out and re.search(r'잃|상실|못|미충족',out)):return False
    if '명의도용' in source and not re.search(r'명의|동의',out):return False
    if re.search(r'허위.*과다',source) and not re.search(r'허위|거짓|과다|많이|높은',out):return False
    if '현금화' in source and '현금' not in out:return False
    if '목적외' in source and not re.search(r'목적|용도|교재|책값|수강료|수업료',out):return False
    if '양도' in source and not re.search(r'양도|넘기|빌려|대여',out):return False
    return True

def gaps(facts,edit,passages):
    needed=set();covered={r for row in edit['rows'] for r in row['ids']};edges={}
    for d in edit['duplicates']:
        if d['id'] not in covered:edges[d['id']]=d['kept']
    for key in edges:
        node=key;seen=set()
        while node in edges and node not in seen:
            seen.add(node);node=edges[node]
        if node not in covered:needed.update(seen)
    skipped=set(edit['non_guidance'])-covered-set(edges)
    needed.update(k for k in skipped if substantive(facts[k]['text']))
    needed.update(set(facts)-covered-set(edges)-skipped)
    for key,f in facts.items():
        scope=f.get('table_scope')
        if not scope:continue
        role=scope.replace('이용권','')
        if '제3자' in role:role='제3자'
        claims=[row for row in edit['rows'] if key in row['ids']]
        if not claims or any(role not in re.sub(r'\s+','',row['s']) for row in claims):needed.add(key)
        if claims and not table_predicate_present(f['text'].split('조치사항:')[0],' '.join(v for row in claims for v in row['v'])):needed.add(key)
    document='\n'.join(p['text'] for p in passages.values())
    written=' '.join(v for row in edit['rows'] for v in row['v'])
    written_dates={(m,day) for _,m,day in dates(normalize(written,document))}
    for key,f in facts.items():
        raw=f['text'];compact=re.sub(r'\s+','',raw)
        for phone in re.findall(r'(?<!\d)\d{2,4}-\d{3,4}-\d{4}(?!\d)|(?<!\d)\d{4}-\d{4}(?!\d)',raw):
            if phone not in written:needed.add(key)
        if re.search(r'지원자격.*중복',compact) and re.search(r'1개|한가지|한유형|하나',compact):
            if not re.search(r'(한유형|한가지|하나).{0,12}(신청|선택|골라)',re.sub(r'\s+','',written)):needed.add(key)
        if '가족' in raw and re.search(r'양도|매매',raw):
            if not any('가족' in v and re.search(r'넘기|팔|양도|매매',v) for row in edit['rows'] for v in row['v']):needed.add(key)
        if re.search(r'신청|발급|기한|기간|발표|선정|검토|충전',raw):
            if {(m,day) for _,m,day in dates(normalize(raw,document))}-written_dates:needed.add(key)
        if '소득기준' in compact and '학습계획' in compact:
            if not any('학습계획' in v and re.search(r'선정|선발|뽑|우선',v) for row in edit['rows'] for v in row['v']):needed.add(key)
    for row in edit['rows']:
        evidence='\n'.join(evidence_text(passages[s]) for k in row['ids'] for s in facts[k]['sources'])
        if not row['v'] or check_facts('\n'.join(row['v']),evidence,document):needed.update(row['ids'])
    # Explicit named-card exclusion is a separate fact, not covered by citing a
    # paragraph containing many card rules. This guard never supplies an answer.
    for key,f in facts.items():
        compact=re.sub(r'\s+','',f['text'])
        if '미발급' in compact and re.search(r'미부여|미지급|0원',compact):
            sentences=[v for row in edit['rows'] for v in row['v']]
            if not any(re.search(r'발급.{0,14}(?:않|못|미)|미발급',s) and re.search(r'(?:지원금|포인트).{0,22}(?:없|않|못|미부여|미지급)|0원',s) for s in sentences):needed.add(key)
        m=re.fullmatch(r'\s*※?\s*(?:기존\s*)?([^\n,;:]{2,45}카드)\s*사용\s*불가\s*',f['text'])
        if m:
            name=re.sub(r'\s+','',m[1])
            sentences=[v for row in edit['rows'] for v in row['v']]
            if not any(name in re.sub(r'\s+','',s) and re.search(r'사용.{0,8}(?:없|불가)|쓸.{0,5}없',s) for s in sentences):needed.add(key)
    clauses=[{'text':' '.join(row['v']),'scope':row['s'],
              'sources':list({s for k in row['ids'] for s in facts[k]['sources']})} for row in edit['rows']]
    for alarm in omitted_cautions(passages,clauses):
        excerpt=re.sub(r'\s+','',alarm['source_excerpt'])
        candidates=[k for k,f in facts.items() if set(f['sources']).intersection(alarm['sources'])]
        matched=[k for k in candidates if excerpt in re.sub(r'\s+','',facts[k]['text'])]
        needed.update(matched or candidates)
    return needed

def repair(facts,missing,passages,folder):
    target=folder/'repair';target.mkdir(parents=True,exist_ok=True)
    row=obj({'t':{'type':'string','enum':list(TOPICS)},'s':STRING,'v':array(STRING),'q':{'type':'boolean'}})
    schema=obj({key:{'$ref':'#/$defs/row'} for key in sorted(missing)});schema['$defs']={'row':row}
    payload={'model':MODEL,'instructions':INSTRUCTIONS+'\n다음은 앞 단계에서 연결이 빠졌거나 수치 검사에 걸린 원문이다. facts의 각 키에 대해 t,s,v,q로 쉬운 설명을 반환한다. 생략하거나 중복으로 넘기지 않는다. 원문의 의미를 유지하고, 끊긴 줄은 주변 원문을 읽어 문장으로 완성한다. q는 서로 모순되거나 읽을 수 없는 원문일 때만 true다. 예정, 변경 가능, 제재 가능성은 정상적인 원문 정보이므로 해당 표현을 유지하고 q=false다. source_document의 table_context는 PDF 실제 행과 열 구조이므로 대상과 조치를 이 표에 맞게 읽는다.',
        'input':json.dumps({'facts':{k:facts[k] for k in sorted(missing)},'source_document':passages},ensure_ascii=False,separators=(',',':')),
        'store':False,'reasoning':{'effort':'low'},'max_output_tokens':9000,
        'text':{'format':{'type':'json_schema','name':'missing_facts','strict':True,'schema':schema}}}
    start=time.perf_counter();result=provider_call(payload,target)
    save_json(target/'edit.json',result);save_json(target/'timing.json',{'seconds':round(time.perf_counter()-start,3)})
    if set(result)!=missing:raise ReaderError('누락된 안내를 끝까지 보완하지 못했습니다.',502)
    return [{'ids':[key],**row} for key,row in result.items()]

def generate(passages,folder,rag):
    units=ledger(passages)
    facts={k:{'text':v['text'],'sources':[v['source']],**({'table_scope':v['table_scope']} if v.get('table_scope') else {})} for k,v in units.items()}
    save_json(folder/'fact-ledger.json',facts)
    # Partition output responsibilities, not source context: every writer sees
    # the complete notice, while each topic has exactly one owner.
    topic_jobs=[['common','eligibility','selection','dates'],['apply','documents','contact'],
                ['support','where','purchase','card','use','waiver'],['penalty']]
    if sum(len(p['text']) for p in passages.values())<3000:topic_jobs=[list(TOPICS)]
    jobs=[list(passages) for _ in topic_jobs]
    results={};failures=[]
    def run(i,parents):
        target=folder/'direct_parts'/str(i);target.mkdir(parents=True,exist_ok=True)
        selected={k:f for k,f in facts.items() if units[k]['source'] in parents}
        try:return edit_group(selected,passages,target,all_facts=facts,compile_result=False,rag=rag,topics=topic_jobs[i])
        except Exception as exc:
            save_json(target/'failure.json',{'type':type(exc).__name__});raise
    with ThreadPoolExecutor(max_workers=4) as pool:
        pending={pool.submit(run,i,parents):i for i,parents in enumerate(jobs)}
        for future in as_completed(pending):
            i=pending[future]
            try:results[i]=future.result()
            except Exception:failures.append(i)
    for name in ('request.json','provider.json','usage.json'):
        save_json(folder/name,{'mode':'direct_source_ledger','parts':{str(i):json.loads((folder/'direct_parts'/str(i)/name).read_text()) for i in range(len(jobs)) if (folder/'direct_parts'/str(i)/name).exists()},'automatic_retries':0})
    if failures:raise ReaderError('일부 원문 항목의 설명을 작성하지 못했습니다.',502)
    combined={'rows':[],'duplicates':[],'non_guidance':[]}
    for i in sorted(results):
        own={k for k,v in units.items() if v['source'] in jobs[i]};r=results[i]
        combined['rows'].extend(row for row in r['rows'] if own.intersection(row['ids']))
        combined['duplicates'].extend(row for row in r['duplicates'] if row['id'] in own)
        combined['non_guidance'].extend(k for k in r['non_guidance'] if k in own)
    # Keep content when a different writer also calls it a duplicate/heading.
    covered={k for row in combined['rows'] for k in row['ids']}
    unique={}
    for d in combined['duplicates']:
        if d['id'] not in covered:unique.setdefault(d['id'],d)
    combined['duplicates']=list(unique.values())
    combined['non_guidance']=list(set(combined['non_guidance'])-covered-set(unique))
    if len(jobs)>1 and os.getenv('NOTICE_EDITORIAL_PASS')=='1':
        from finish_reader import finish
        save_json(folder/'before-finish.json',combined)
        combined=finish(combined,facts,passages,folder)
    combined=resolve_table_aliases(facts,combined)
    combined=normalize_shared_scope(facts,combined)
    missing=gaps(facts,combined,passages)
    save_json(folder/'preflight.json',{'missing_or_unverified':sorted(missing)})
    if missing:
        # Replacing a joined row must retain every fact it was responsible for.
        while True:
            previous=set(missing)
            for row in combined['rows']:
                if missing.intersection(row['ids']):missing.update(row['ids'])
            if previous==missing:break
        combined['rows']=[r for r in combined['rows'] if not missing.intersection(r['ids'])]
        combined['duplicates']=[d for d in combined['duplicates'] if d['id'] not in missing]
        combined['non_guidance']=[k for k in combined['non_guidance'] if k not in missing]
        combined['rows'].extend(repair(facts,missing,passages,folder))
    combined=normalize_shared_scope(facts,combined)
    save_json(folder/'compiled-edit.json',combined)
    remaining=gaps(facts,combined,passages)
    save_json(folder/'postflight.json',{'missing_or_unverified':sorted(remaining)})
    if remaining:raise ReaderError('중요한 원문 내용을 보완하지 못해 안내를 제공하지 못했습니다.',502)
    items=compile_edit(facts,combined);items.sort(key=lambda i:list(TOPICS).index(i['topic']))
    cited={s for i in items for c in i['clauses'] for s in c['sources']}
    reviews=[{'source_id':s,'disposition':'explained' if s in cited else 'not_relevant',
              'reason':'원문 항목과 설명의 연결 기록. 의미 완전성 보증 아님.' if s in cited else '문서 표제 또는 법 조문 출처'} for s in passages]
    return complete_link_records({'title':'공문서 쉬운 안내','items':items,'source_review':reviews,'presentation':'source_facts'},passages)
