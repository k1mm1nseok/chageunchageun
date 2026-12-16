"""Mechanical checks only. They cannot certify all conditions or meaning."""
import copy
import re

from fact_checks import numbers, quantities, check_facts, omitted_cautions, evidence_text, VERSION as FACT_VERSION
from source_constraints import scope_located, submission_conflicts, certainty_conflicts, subject_conflicts,residence_conflicts
from easy_language import enrich, VERSION as LANGUAGE_VERSION


def needs_actionable_coverage(text):
    # Only presentation headers/purpose statements go to the internal audit.
    # Unknown or substantive uncited material remains visible as unresolved.
    return bool(re.search(r'제외|예외|다만|단,|미만|이상|이하|초과|마감|까지|자격|요건|불가|금지|해야|필수|변경|취소|회수|반환|\d+\s*(?:월|일|명|원|세|%)',text))

def validate_guidance(draft,passages,rag):
    result=copy.deepcopy(draft)
    general = draft.get('presentation') == 'general_document'
    references={r['id']:r for r in rag['references']}
    local_notes={}
    issues=copy.deepcopy(draft.get('unit_issues',[]));cited=set();used=set();audit=[]
    document='\n'.join(p['text'] for p in passages.values())
    def issue(code,message,sources=None):
        issues.append(dict(code=code,message=message,sources=sources or []))
    for ref, passage in passages.items():
        for warning in passage.get('extraction_warnings', []):
            issue('source_extraction', warning, [ref])
    for item in result['items']:
        claimed_scope = item.get('scope', '')
        if not general and numbers(item['heading']):item['heading']=item['group']
        item['icon']={'신청 기간과 날짜':'calendar','신청 대상과 조건':'people',
            '준비서류와 절차':'document','지원 내용':'support','그 밖의 안내':'info'}.get(item['group'],'info')
        for clause in item['clauses']:
            failures=[]
            if clause.get('review_failure'):failures.append(clause['review_failure'])
            structure=clause.get('reading_structure',{})
            if structure.get('relation')=='all' and any(re.search(r'선택\s*(?:서류|사항|항목)|\(선택\)|필수가\s*아니',d) for d in structure.get('details',[])):
                failures.append('선택 사항을 모두 필요한 조건으로 표시했습니다.')
            refs=clause.get('sources')
            if not isinstance(refs,list):refs=[]
            valid=[r for r in refs if isinstance(r,str) and r in passages]
            if not valid or len(valid)!=len(refs):failures.append('근거 원문 위치를 확인하지 못했습니다.')
            clause['sources']=list(dict.fromkeys(valid));cited.update(valid)
            if any(passages[r].get('unreadable_page') for r in valid):failures.append('이 쪽의 원문 글자를 읽지 못했습니다.')
            if general and clause.get('missing_explanation'):
                # This is a server-owned status, not a model claim about the
                # document. Page numbers here must not enter factual checks.
                pages=sorted({passages[r]['page'] for r in valid})
                clause['text']='원본 '+', '.join(map(str,pages))+'쪽에서 설명하지 못한 내용이 있어요. 해당 쪽의 원문을 확인해 주세요.'
                clause['kind']='확인 필요';clause['state']='needs_review';clause['checks']=[]
                clause['confirmation']={'type':'missing_explanation','title':'설명하지 못한 부분'}
                if clause.get('exception_context'):
                    clause['confirmation']['title']='조건과 예외를 함께 확인해 주세요'
                    clause['text']='이 조건만 보고 신청 여부를 판단하기 어려워요. 원문 '+', '.join(str(p)+'쪽' for p in pages)+'을 함께 읽어 주세요.'
                clause.pop('reading_structure',None)
                continue
            evidence='\n'.join(evidence_text(passages[r]) for r in valid)
            # The new pipeline supplies server-owned, smaller source units.
            # A nearby unrelated value in the same PDF paragraph is no proof.
            if general and clause.get('unit_evidence'):evidence=clause['unit_evidence']
            checked_text=' '.join([claimed_scope,clause['text']]) if general else clause['text']
            failures.extend(f['message'] for f in check_facts(checked_text,evidence,document))
            if general and not scope_located(claimed_scope, evidence):
                failures.append('적용 대상을 연결된 원문에서 확인하지 못했습니다.')
                item['scope']='적용 대상 확인 필요'
            if general:
                structural=submission_conflicts(clause['text'],clause.get('table_rows',[]))+certainty_conflicts(clause['text'],evidence)+subject_conflicts(clause['text'],evidence,passages)+residence_conflicts(clause['text'],evidence)
                failures.extend(f['message'] for f in structural)
                clause['source_facts']=[f['source_fact'] for f in structural if f.get('source_fact')]
            chosen=clause.get('wording_references')
            if not isinstance(chosen,list):
                chosen=[];failures.append('참고 자료 사용 기록이 빠져 있습니다.')
            for rid in chosen:
                r=references.get(rid) if isinstance(rid,str) else None
                # A familiar name can occur next to arrows/brackets in a PDF.
                # Keep-name records add no definition or eligibility facts.
                if r and r.get('role')=='keep_original_name' and r['term'] in evidence and r['term'] in clause['text']:
                    continue
                if not isinstance(rid,str) or rid not in references or not set(valid)&set(references[rid]['eligible_source_ids']):
                    failures.append('문맥에 맞는 참고 자료인지 확인하지 못했습니다.');break
            for familiar,replacement in [('홈페이지','누리집'),('가드레일','방호 울타리')]:
                if familiar in evidence and replacement in clause['text']:
                    failures.append('익숙한 명칭을 불필요하게 바꾼 부분이 있습니다.')
            if failures:
                # Keep unsafe generated wording in private draft.json, not in normal guidance.
                topic=item['heading']
                if any('날짜' in f or '시각' in f for f in failures):action='날짜나 시각을 확인하지 못했어요. 아래 원문에 적힌 내용을 확인해 주세요.'
                elif any('단위' in f for f in failures):action='인원이나 금액의 단위를 확인하지 못했어요. 아래 원문에 적힌 수치와 단위를 확인해 주세요.'
                elif any('숫자' in f for f in failures):action='숫자가 원문과 맞는지 확인하지 못했어요. 아래 원문의 수치를 확인해 주세요.'
                elif any('이상' in f for f in failures):action='조건의 포함 범위가 원문과 달라 이 설명을 보여드릴 수 없어요. 아래 원문의 조건을 확인해 주세요.'
                elif any('선택 사항' in f for f in failures):action='꼭 필요한 것과 선택할 수 있는 것을 구분하지 못했어요. 아래 원문에서 필수 여부를 확인해 주세요.'
                elif any('파일 제출' in f for f in failures):action='파일을 내야 하는지 설명이 원문 표와 맞지 않아요. 아래 표의 제출 방법을 확인해 주세요.'
                elif any('불이익' in f for f in failures):action='불이익이 적용되는 조건을 정확하게 풀어 쓰지 못했어요. 아래 원문의 조건을 확인해 주세요.'
                elif any('적용 대상' in f or '에게 적용' in f for f in failures):action='이 설명이 누구에게 적용되는지 확인하지 못했어요. 아래 원문에서 대상을 확인해 주세요.'
                else:action='이 설명을 뒷받침하는 근거를 확인하지 못했어요. 해당 내용을 기관에 문의해 주세요.'
                clause['text']=action
                for key in ('reading_structure','details','relation','reading_notes','semantic_blocks','illustration'):
                    clause.pop(key,None)
                clause['confirmation']={'title':topic+' 확인','reason':failures[0],
                    'action':action,'type':'generation_error'}
                clause['kind']='확인 필요';clause['state']='needs_review'
                clause['checks']=failures
                clause['wording_references']=[]
                for message in failures:issue('clause_check',message,valid)
            else:
                used.update(chosen)
                clause['state']='needs_review' if clause['kind']=='확인 필요' or clause.get('coverage_warning') else 'generated'
                if clause.get('coverage_warning'):
                    clause['confirmation']={'title':'빠진 내용이 있는지 확인할 부분', 'type':'coverage',
                        'action':'아래 관련 원문도 함께 확인해 주세요.'}
                clause['checks']=[]
                if clause['kind']=='확인 필요':
                    # The model's specific explanation remains the user action.
                    clause['confirmation']={'title':'확인할 내용','type':'source_ambiguity','action':clause['text']}
                    issue('source_ambiguity',clause['text'],valid)
                if clause.get('review_pending'):
                    clause['state']='needs_review'
                    # An extractor's uncertainty is not a failed API review.
                    # Keep the actual limitation, rather than mislabelling it.
                    reason=clause.get('meaning_uncertainty')
                    clause['confirmation']={'type':'source_ambiguity' if reason else 'review_unavailable',
                        'title':'원문에서 관계를 확인하지 못한 부분' if reason else '원문 대조를 완료하지 못한 부분',
                        'reason':reason or '원문 대조 응답을 확인하지 못했습니다.'}
                    issue('unresolved_meaning' if reason else 'review_unavailable',reason or '원문 대조 응답을 확인하지 못했습니다.',valid)
                if clause.get('unclear_sources'):
                    clause['state']='needs_review'
                    clause['confirmation']={'type':'source_ambiguity','title':'원문에서 분명하지 않은 부분이 있어요'}
                    for unknown in clause['unclear_sources']:issue('unclear_original',unknown['reason'],[unknown['id'].split(':')[0]])
                use_notes=all(not any(passages[r].get(flag) for flag in ('ocr','unreadable_page','incomplete_extraction')) for r in valid)
                enrich(clause,list(references.values()),evidence,allow_supplement=use_notes)
                for note in clause['reading_notes']:
                    rid=note.get('reference_id')
                    if not rid:continue
                    if rid.startswith(('notice-v11/','review-term/','review-phrase/')) and rid not in references:
                        record=local_notes.setdefault(rid,dict(id=rid,role='curated_term_help',term=note['term'],
                            explanation=note['explanation'],eligible_source_ids=[],automatic_substitution=False))
                        for sid in note['sources']:
                            if sid in valid and sid not in record['eligible_source_ids']:record['eligible_source_ids'].append(sid)
                    used.add(rid)
    if not general:
        issues.extend(omitted_cautions(passages,[dict(c,scope=i.get('scope','')) for i in result['items'] for c in i['clauses']]))
    reviews=draft.get('source_review',[])
    if not isinstance(reviews,list):reviews=[]
    reviewed={}
    for row in reviews:
        if not isinstance(row,dict):continue
        ref=row.get('source_id')
        if not isinstance(ref,str) or ref not in passages or ref in reviewed:
            issue('invalid_coverage','원문 검토 기록에 잘못되거나 중복된 위치가 있습니다.');continue
        disposition=row.get('disposition')
        if disposition not in ('explained','not_relevant','uncertain') or not isinstance(row.get('reason'),str) or not row['reason'].strip():
            issue('invalid_coverage','원문 검토 기록이 불완전합니다.',[ref]);continue
        reviewed[ref]=row
        # Physical duplicate table fragments are covered only when every
        # canonical row is actually displayed without a failed check.
        canonical=row.get('canonical_unit_ids',[])
        displayed={key for item in result['items'] for c in item['clauses'] if c.get('state')=='generated' for key in c.get('fact_ids',[])}
        aliased=bool(general and canonical and isinstance(canonical,list) and all(isinstance(k,str) and k in displayed for k in canonical))
        if disposition=='uncertain' or (disposition=='explained' and ref not in cited and not aliased):
            if needs_actionable_coverage(passages[ref]['text']):
                issue('unresolved_source',row['reason'] if disposition=='uncertain' else '이 부분의 안내가 충분한지 확인하지 못했어요.',[ref])
            else:audit.append({'code':'uncited_context','source_id':ref,'reason':row['reason']})
        # A model's "not relevant" is not a proof that conditions are irrelevant.
        if disposition=='not_relevant' and re.search(r'제외|예외|다만|단,|미만|이상|이하|초과|마감|까지|자격|요건',passages[ref]['text']):
            issue('skipped_condition','조건이나 기간이 있는 원문을 안내에서 제외했습니다. 확인이 필요합니다.',[ref])
    missing=[ref for ref in passages if ref not in reviewed]
    if missing:issue('missing_coverage','검토 기록이 없는 원문이 있습니다.',missing)
    for warning in rag.get('warnings',[]):audit.append({'code':'retrieval_unavailable','reason':warning})
    if numbers(result['title']) and (not general or check_facts(result['title'],document,document)):
        result['title']='공문서 쉬운 안내'
    clauses=[c for i in result['items'] for c in i['clauses']]
    unavailable=[c for c in clauses if c.get('missing_explanation') or c.get('confirmation',{}).get('type')=='generation_error']
    unavailable_sources={r for c in unavailable for r in c['sources']}
    pending=[c for c in clauses if c.get('review_pending')]
    unavailable_sources.update(r for c in pending for r in c['sources'])
    unavailable_sources.update(r for c in clauses if c.get('unclear_sources') for r in c['sources'])
    incomplete_sources={r for r,p in passages.items() if p.get('incomplete_extraction') or p.get('unreadable_page')}
    unavailable_sources.update(incomplete_sources)
    failed_parts=result.get('generation_plan',{}).get('failed_parts',[])
    semantic_incomplete=result.get('semantic_review',{}).get('status')=='incomplete'
    delivery={'status':'incomplete' if unavailable or failed_parts or semantic_incomplete or incomplete_sources else 'review_required' if issues else 'generated',
              'unavailable_explanation_count':len(unavailable),
              'review_pending_count':len(pending),
              'incomplete_extraction_pages':sorted({passages[r]['page'] for r in incomplete_sources}),
              'missing_unit_count':len({k for c in clauses if c.get('missing_explanation') for k in c.get('fact_ids',[])}),
              'affected_pages':sorted({passages[r]['page'] for r in unavailable_sources}),
              'meaning_verified':False}
    return dict(title=result['title'],items=result['items'],passages=passages,
        **({k:result[k] for k in ('presentation','sections','coverage','generation_plan','semantic_review','meaning_plan','language_review') if k in result} if general else {}),
        state='needs_review' if issues else 'generated',issues=issues,delivery=delivery,
        validation=dict(version=FACT_VERSION,language_version=LANGUAGE_VERSION,mechanical_checks_only=True,all_conditions_verified=False,
            source_count=len(passages),reviewed_source_count=len(reviewed),cited_source_count=len(cited)),
        editorial_audit=audit,
        readability=dict(comprehension_tested=False,
            findings=[{'item':i['heading'],**f} for i in result['items'] for c in i['clauses'] for f in c.get('readability_checks',[])]),
        references_used=[references[r] if r in references else local_notes[r] for r in sorted(used)],
        retrieval=dict(candidate_count=len(references)+len(local_notes),used_count=len(used)),
        message='확인할 내용이 있어요. 표시된 부분의 원문을 확인해 주세요.' if issues else
            '쉬운 설명을 만들었어요. 중요한 조건은 원문과 함께 확인해 주세요.')
