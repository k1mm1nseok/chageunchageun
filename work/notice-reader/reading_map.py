"""Document-level reading guide with independent, sub-passage support.

A claim is a sentence a reader can act on. IDs and citations are resolved on
the server; a card is never treated as proof of general paragraph coverage.
"""
from collections import Counter
import json,re,time,unicodedata
import source_matrix,reading_contract
import decision_guard
from fact_checks import normalize,check_facts,dates,thresholds,evidence_text,restore_source_year_notation
from service import ReaderError,obj,array,STRING,save_json
from source_constraints import certainty_conflicts,residence_conflicts
from meaning_contract import action_conflicts

ROLE=['대상','조건','기간','언제','어디서','신청 방법','할 일','준비물','비용','지원 내용','바뀐 점','주의할 점','이용 방법','작성 방법','일정','결과','예외','문의','내용','신청 기간','이용 시간','제출 기한','교육 기간','작성할 칸','제출 방법','예약 방법','신청 후','선정 방법','내는 곳','내는 돈','돈을 낼 때']
PURPOSE=['신청','행사','이용','납부','변경','서식','안전','열람','안내']
import source_context
def clean(s):return ' '.join(str(s).split())
def literal(s):
    return re.sub(r'[\s\u200b\u00ad\uFEFF\x00\x01]', '', unicodedata.normalize('NFC',s)).translate(_PUNCT)
_PUNCT=str.maketrans({'‘':"'",'’':"'",'“':'"','”':'"','：':':','（':'(','）':')','ㆍ':'·','‧':'·','・':'·'})

def _same_physical_cell(origin,needle,keys,units):
    """A printed row and its cell can differ by an interleaved heading.
    Resolve only a unique exact cell substring. Require a matching complete
    layout line group at its physical position with no missing characters.
    Never cross a page, passage, row, or move numeric qualifications.
    """
    if origin.get('kind')!='text' or not origin.get('layout_evidence') or origin.get('source_quality') or len(needle)<12:return
    rows=origin['layout_evidence']
    found=[]
    for k in keys:
        c=units[k]
        if c.get('source')!=origin.get('source') or c.get('page')!=origin.get('page') or c.get('kind')!='layout_cell' or c.get('source_quality') or c.get('unresolved_columns'):continue
        box=c.get('bbox')
        if not box or len(box)!=4 or literal(c['text']).count(needle)!=1:continue
        lines=[literal(row['text']) for row in rows if row.get('bbox') and
            box[1]-2<=(row['bbox'][1]+row['bbox'][3])/2<=box[3]+2 and
            min(box[2],row['bbox'][2])>max(box[0],row['bbox'][0])]
        if len(lines)<2:continue
        # Each line has to be accounted for. At most one inserted
        # non-numeric heading between two adjacent parts is permitted.
        whole=''.join(lines)
        if re.findall(r'\d+',whole)!=re.findall(r'\d+',needle):continue
        equivalent=False
        for i in range(1,len(needle)):
            if whole.startswith(needle[:i]) or whole.endswith(needle[i:]):
                if re.fullmatch(r'[가-힣○※◆□▷▢:]{0,12}'+re.escape(needle[:i])+r'[가-힣]{1,10}'+re.escape(needle[i:])+r'[가-힣○※◆□▷▢:]{0,8}',whole):
                    equivalent=True;break
        if equivalent:found.append(k)
    if len(found)==1:return found[0]

def original_spans(raw,keys,units):
    """Match whitespace-insensitive substrings. Project to source characters.
    Quotes never originate from generated text, including when punctuation differs.
    """
    if not isinstance(raw,list) or not raw:return []
    results=[]
    for x in raw:
        if not isinstance(x,dict) or type(x.get('i'))!=int or not 1<=x['i']<=len(keys):return []
        if not isinstance(x.get('q'),str) or not x['q'].strip():return []
        k=keys[x['i']-1];u=units[k]
        if u.get('unresolved_columns'):return []
        projected=source_matrix.proof_text(u)
        src=unicodedata.normalize('NFC',projected)
        cleanref=literal(x['q'])
        if projected!=u['text'] and cleanref==literal(u['text']):
            # An earlier result citing the entire raw unit may be checked
            # against its proven coordinate reading, never a fragment.
            cleanref=literal(src)
        if cleanref in ('*','@'):
            is_row=bool(u.get('table_cells') and u.get('kind')=='table_row')
            if cleanref=='@' and not is_row:return []
            if u.get('source_quality') or len(clean(src))>(360 if is_row else 120) or not src.strip():return []
            # The entire row, including its owner and headings. Never take
            # the model's spelling of a date as evidence.
            cleanref=literal(src)
        idx=[j for j,c in enumerate(src) if not c.isspace() and c not in '\u200b\u00ad\uFEFF\x00\x01']
        joined=''.join(src[j] for j in idx).translate(_PUNCT)
        pos=joined.find(cleanref)
        if pos<0 and cleanref:
            cell=_same_physical_cell(u,cleanref,keys,units)
            if not cell:return []
            same=original_spans([dict(i=keys.index(cell)+1,q=x['q'])],keys,units)
            if not same:return []
            # Keep both contexts, including the heading that would otherwise
            # be lost. Both are verbatim extracts, not generated quotes.
            results.append(dict(id=k,ref=u['source'],page=u['page'],quote=src,offset=[0,len(src)]))
            results.extend(same)
            continue
        if pos<0 or not cleanref:return []
        start=idx[pos];end=idx[pos+len(cleanref)-1]+1
        results.append(dict(id=k,ref=u['source'],page=u['page'],quote=src[start:end],offset=[start,end],
                            **({'reading_origin':'coordinate_reading_lines'} if projected!=u['text'] else {})))
    return results

def numeric_crosscheck(text,source):
    failures=[]
    import notice_relations as relations
    a,b=relations.compact_contacts(normalize(source)),relations.compact_contacts(normalize(text))
    from value_evidence import matching_won,range_licenses
    a,b=matching_won(a,b)
    # Preserve a date's assigned time. Reassigning a real deadline to
    # another date is still wrong even when every digit occurs somewhere.
    ta,tb=decision_guard.time_pairs(a),decision_guard.time_pairs(b)
    if ta and tb-ta:
        from reading_equivalence import same_hours
        if tb-ta-same_hours(a,b):failures.append('date_clock')
    if source_context.weekday_mismatch(source,text):failures.append('weekday')
    allowed=thresholds(a)|range_licenses(a,b)
    for num,unit,op in thresholds(b):
        if (num,unit,op) not in allowed:failures.append('boundary')
    for regex,key in [(r'(?<!\d)\d{2,4}-\d{3,4}-\d{4}(?!\d)|(?<!\d)\d{4}-\d{4}(?!\d)','contact'),
            (r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', 'mail'),
            (r'(?<![\d.])\d+(?:\.\d+)?\s*(?:조|억|천만|백만|만|천)?\s*원(?!문|본|칙|서)','amount')]:
        if {literal(v) for v in re.findall(regex,b)}-{literal(v) for v in re.findall(regex,a)}:failures.append(key)
    for url in re.findall(r'(?:https?://|www\.)[A-Za-z0-9._~%:/?&+=#-]+',text):
        if url.rstrip('.,') not in source:failures.append('url')
    return failures

def add_identifiers(spans,text,keys,units):
    # A route, district, form or program number in the page heading is a
    # citation in its own right. Match the entire identifier on the same
    # page. Do not add bare scores or a number found elsewhere in the PDF.
    found=set(x['page'] for x in spans)
    origin=' '.join(s['quote'] for s in spans)
    out=list(spans)
    from source_recovery import capacity_line,route_heading
    route=route_heading(keys,units,spans,text)
    if route:out.extend(original_spans(route,keys,units))
    data=capacity_line(keys,units,spans,text)
    if data:out.extend(original_spans(data,keys,units))
    from reading_equivalence import explicit_title_pieces
    extra=explicit_title_pieces(text,spans,keys,units)
    if extra:out.extend(original_spans(extra,keys,units))
    import heading_anchors
    year=heading_anchors.printed_programme_year(text,spans,keys,units)
    if year:out.extend(original_spans(year,keys,units))
    headers={}
    for k in keys:
        u=units[k]
        if u['page'] not in found:continue
        hdr=headers.setdefault(u['page'],[])
        if len(hdr)<1:hdr.append(k)
    ids=set(re.findall(r'(?<![\w-])(?:[가-힣A-Za-z]{1,9}[\d]{1,5}(?:-\d+)?(?:번|호|구역|단지|동|호선)|제\d+(?:-\d+)?호\s*서식)(?![\d-])',text))
    for name in sorted(ids):
        if name in origin:continue
        matched=[k for page in headers for k in headers[page] if len(units[k]['text'].partition('\n')[0])<=105 and
                 name in units[k]['text'].partition('\n')[0] and re.search('안내|공고|계획|알림|요령|시간표|신청|통제|사업|공지|서식|운행',units[k]['text'].partition('\n')[0])]
        if len(matched)!=1:continue
        k=matched[0];u=units[k]
        q=u['text'].splitlines()[0].strip()
        candidate=original_spans([dict(i=keys.index(k)+1,q=q)],keys,units)
        if candidate:out.extend(candidate)
    # A numbered heading such as a service or route code belongs only to
    # its own page. Require a unique matching line, never a bare digit.
    candidates=[]
    if found=={1} and re.search('우회|운행|운영|정류|이용|시간|정차|노선|통제|환승',text):
        import heading_scope
        hit=heading_scope.unique_transport(keys,units)
        if (hit and literal(hit[1]) not in literal(origin)
            and any(literal(m[1])==literal(hit[1])for m in heading_scope.ROUTE_ID.finditer(text))
            and any(abs(keys.index(s['id'])+1-hit[0])<=3 for s in spans)):
            candidates.append((keys[hit[0]-1],hit[1]))
    for page,h in headers.items():
        k=h[0];first=units[k]['text'].partition('\n')[0].strip()
        if not units[k].get('source_quality') and len(first)<=92 and source_context.extra_ids(first,text):
            candidates.append((k,first))
    matched={x['id']for x in out}
    for k,q in candidates:
        if k in matched and literal(q) in literal(origin):continue
        ok=original_spans([dict(i=keys.index(k)+1,q=q)],keys,units)
        if ok:out.extend(ok)
    return out

def inspect(line,keys,units,*,paired_notation=False):
    if not isinstance(line,dict) or not isinstance(line.get('t'),str) or line.get('role') not in ROLE:return None,['format']
    t=clean(line['t'])
    if not t or len(t)>550 or re.search(r'[\x00-\x08\u202a-\u202e]|【\d+†|(?:^|\s)sources?\[',t):return None,['text']
    spans=original_spans(line.get('support'),keys,units)
    if not spans:return None,['quote']
    import named_scope,sys
    t,spans=named_scope.support(t,spans,keys,units,sys.modules[__name__])
    spans=add_identifiers(spans,t,keys,units)
    import binding_facts,sys
    import event_periods
    spans,t=event_periods.supply(t,spans,keys,units,sys.modules[__name__])
    import companion_rules
    spans,t=companion_rules.guide(spans,t,keys,units,sys.modules[__name__])
    spans,t=binding_facts.source_qualifier(units,spans,keys,sys.modules[__name__],t)
    import guide_coverage,sys
    spans=guide_coverage.table_subjects(spans,units,keys,sys.modules[__name__])
    import matrix_sections
    spans=matrix_sections.attach(spans,keys,units,sys.modules[__name__])
    import step_frames
    spans=step_frames.complete(spans,keys,units,sys.modules[__name__])
    import referenced_lists
    spans=referenced_lists.complete(spans,keys,units,sys.modules[__name__],t)
    from clause_links import qualify,attach_to_guide,caption_errors
    refs={s['id']for s in spans}
    owner_refs={units[k].get('list_ref')for k in refs}
    children=[units[k]for k in refs-owner_refs]
    t=qualify(t,children)
    spans=attach_to_guide(spans,keys,units,sys.modules[__name__])
    if any(k not in {s['id']for s in spans} for k in owner_refs if k is not None):
        return None,['목록의 적용 범위를 확인할 제목이 필요해요.']
    import paired_criteria
    pairs=[z['id']for z in spans if any(paired_criteria.compact(h['a'])in paired_criteria.compact(z['quote'])and
        paired_criteria.compact(h['b'])in paired_criteria.compact(z['quote'])for h in units[z['id']].get('explicit_pair',[]))]
    if pairs:
        revised,proof,_=paired_criteria.resolve(t,pairs,units)
        if revised!=t and proof and all(k in keys for k in proof):
            extra=original_spans([dict(i=keys.index(k)+1,q=units[k]['text'])for k in proof],keys,units)
            if extra:
                t=revised
                spans.extend(s for s in extra if s not in spans)
    source=source_context.grouped_text(spans,units)
    if len(literal(source))<4:return None,['short']
    import notice_relations as relations
    t=relations.printed_calendar(source,reading_contract.restore_boundaries(source,t))
    # Undo unsupported expansions of the century, never invent one.
    t,_=restore_source_year_notation(t,source)
    related=[units[k] for k in dict.fromkeys(s['id'] for s in spans)]
    from source_recovery import source_notation
    t=source_notation(t,source,related)
    import decision_guard
    if not any(u.get('source_quality')or u.get('ocr')for u in related):t=decision_guard.explicit_ban(source,t)
    import journey_roles
    clean_route=not any(u.get('source_quality')or u.get('ocr')for u in related)
    if clean_route:
        import outcome_force,measure_proof
        import closing_event,process_time
        t=process_time.bind([r["quote"]for r in spans],t)
        t=closing_event.restore(source,measure_proof.direct(source,t))
        t=outcome_force.restore(source,journey_roles.specific_turns(source,t))
    import form_fields
    t=form_fields.conditional_field(units,related,t)
    import printed_zones
    t=printed_zones.rewrite(related,t)
    import address_pair
    if clean_route:t=address_pair.restore(related,t,source)
    t=binding_facts.adjust(t,source,related,False)
    import signing_language
    if not any(z.get('source_quality') or z.get('ocr') for z in related):t=signing_language.revise(source,t)
    from source_recovery import paired_amounts,decision_context
    t,relation_errors=paired_amounts(related,t)
    import scheduled_days
    t,flags=scheduled_days.apply(related,t,source)
    import reporting_window
    t=reporting_window.edits(source,t,related)
    import qualifying_events
    t=qualifying_events.edits(source,t,related)
    import compared_group
    t=compared_group.attach(source,t,related)
    # A separate proof after an ordinary review can rebind only the
    # compact quantity. All other checks still use the untouched source.
    numeric_source=source
    if paired_notation and clean_route and not any(
        u.get('unresolved_columns') or u.get('diagram_context') or u.get('table_cells') for u in related):
        import notation_proof
        numeric_source,_=notation_proof.equivalent(source,t)
    errors=flags+scheduled_days.association(related,t)+[e['code'] for e in check_facts(t,source)]
    if numeric_source!=source:
        # Keep every non-quantity veto; one notation cannot remove another
        # constraint. Additional errors detected in the expansion also apply.
        extra=[e['code'] for e in check_facts(t,numeric_source)]
        errors=[e for e in errors if e!='quantity_mismatch']+extra
    import source_bands
    errors+=source_bands.verify(related,t)
    import form_responsibility
    errors+=form_responsibility.verify(related,t)
    errors+=printed_zones.issues(related,t)
    errors+=address_pair.check(related,t,source)
    errors+=journey_roles.check(source,t)
    errors+=matrix_sections.check(related,t)
    import exact_examples,printed_choices
    errors+=exact_examples.warn(related,t)
    errors+=printed_choices.warning(related,t)
    import evidence_partitions
    errors+=evidence_partitions.entry_checks(related,t,source)
    errors+=relation_errors+decision_context(source,t)
    import printed_subject
    errors+=printed_subject.ownership_errors([s['id']for s in spans],units)
    import embedded_graphics
    errors+=embedded_graphics.errors(related,t)
    if any(u.get('diagram_context') for u in related):errors.append('map_caption')
    if re.search(r'(?:해당|이|제공된|첨부한|첨부된|현재)?[ ]*(?:문서|안내|공고|원문|자료)(?:에는|에서는|에|만으로는|에서)(?:(?:[^.\n]{0,52}?(?:적혀|나오지|쓰여|표시|찾기|보기|확인|기재|알기|언급|설명|명시|판단|제시|포함|안내|밝히|제공|근거|기록|별도|구체적|상세|정보|내용|적지|알[ ]*수|나와|비어|찾을[ ]*수))[^.\n]{0,20}?(?:없|않|모르|어려워)|[^.\n]{0,46}(?:은|는|이|가)\s*(?:따로\s*)?없(?:어|습|다))',t) and not re.search(r'참조|붙임|별첨|첨부|별도|미정|없음',source):
        errors.append('unproven_absence')
    errors+=caption_errors(children,t)
    from condition_links import wider_checks
    errors+=wider_checks(units,[s['id'] for s in spans],t)
    if re.search(r'선택|필수가?\s*아니|생략|않아도|비워',t) and any('*' in u['text'] or '＊' in u['text'] for u in related):
        import form_columns
        for u in related:
            if u.get('source_quality') or u.get('table_cells'):continue
            group=[v for v in units.values() if not v.get('source_quality')and not v.get('table_cells')
                and all(v.get(z)==u.get(z)for z in ('page','section_owner','column'))
                and form_columns._REQUIRED_LEGEND.search(v['text'])]
            if len(group)==1:errors+=form_columns.reversed_requirement(group[0]['text']+'\n'+u['text'],t)
    errors+=reading_contract.boundaries(source,t,False)
    errors+=reading_contract.negative_columns(related,t)
    from decision_reconcile import row_errors
    errors+=row_errors(related,t)
    unaccepted=bool(re.search('미인정|불인정|인정하지않|인정안|인정하지아니|인정불가',literal(source)))
    # 인정하지 않다 contains 정하지 않다 as a substring. Only allow
    # this separate verb when the source also explicitly denies recognition.
    check_absence=re.sub('인정하지','인정해당안됨',t) if unaccepted else t
    if re.search(r'(?:정하|금지하|명시하|규정하|제한하)지는?\s*않(?:으|아|습|는)',check_absence) and not re.search(r'제한\s*없|정하지\s*않|두지\s*않|명시하지\s*않|아니하|금지하지\s*않|제한하지\s*않',source):
        errors.append('unproven_absence')
    for u in related:
        errors+=reading_contract.boundaries(u['text'],t,False) if reading_contract.relative(u['text']) else []
    if '번호' in t:
        import form_columns
        if form_columns.unsafe_choice(t) and form_columns.conflicting_numbers(units,keys):
            errors.append('inconsistent_form_numbers')
    limits=numeric_crosscheck(t,source)
    if numeric_source!=source:
        limits=[e for e in limits if e!='boundary']+numeric_crosscheck(t,numeric_source)
    errors+=limits
    errors+=relations.relative_issues(source,t)
    errors+=[e['code'] for e in action_conflicts(t,source)+certainty_conflicts(t,source)+residence_conflicts(t,source)]
    # An abridged guide can omit unrelated material in a cited paragraph.
    # Within a cited exception, never lose the controlling condition.
    errors+=source_matrix.table_claim_errors(spans,t,units)
    errors+=step_frames.error(related,t)
    if link:=referenced_lists.owner(spans,units):errors+=referenced_lists.warning(link,t)
    errors+=decision_guard.exception_error(source,t)
    errors+=decision_guard.polarity_errors(source,t)
    errors+=source_matrix.writer_errors(source,t)
    import decision_scope
    errors+=decision_scope.errors(source,t)
    errors+=binding_facts.subject_issues([s['id']for s in spans],units,t,True)
    policy=decision_scope.restriction_source(source)
    charged=appeal=None
    if re.search(r'(?<![가-힣])(?:다만|단[,，])|한하[여며]|경우에만|에\s*한함|제외(?:한다|함|됩니다)|불가(?!피)',policy) and not decision_scope.proves_scope(policy,t):
        if not re.search(r'다만|단[,，]|예외|하지만|만[은이을 ]|때|면|경우|해당|않|없|못|빼|안\s*돼|안\s*되|제외|대신|한해|달라|다르',t):
            errors.append('scope')
    if re.search(r'제외|금지|불가(?!피)',policy) and not (decision_scope.negative(t) or decision_scope.enforced_barrier(source,t) or decision_scope.restricted_heading(source,t)):
        # A fully priced field has its own, strictly proved row and column.
        charged=form_fields.price_witness(related,source,t)
        if not charged:
            # A request and an unrelated prohibition may occupy a single
            # printed list. Require a self-standing anchored request.
            import direct_request
            if len(spans)==1 and not any(u.get('table_cells') or u.get('source_quality') for u in related):
                appeal=direct_request.proof(source,t)
            if not appeal:errors.append('polarity')
    if re.search(r'지원(?:을)?\s*받(?:아요|습니다)|지급(?:해요|합니다)|드립니다',t) and re.search(r'예정|검토|추첨|심사|선정\s*후',source) and not re.search('예정|검토|추첨|심사|선정|뽑|통과',t):
        errors.append('outcome')
    if not errors:
        # A holding period, exhibition date or announcement period
        # cannot become a deadline for the reader to submit something.
        label=line['role']
        if label in ('제출 기한','신청 기간') and not re.search(r'신청|접수|제출|내야|내세요|보내|도착|등록|기한|마감|신고|지원서',t+source):
            label='기간' if re.search(r'기간|부터|까지|개월',t) else '내용'
        if charged:return dict(role=label,text=t,spans=spans,field_witness=charged),[]
        if appeal:return dict(role=label,text=t,spans=spans,printed_request=appeal),[]
        return dict(role=label,text=t,spans=spans),[]
    return None,list(dict.fromkeys(errors))

def title_from(spans,keys,units):
    if not isinstance(spans,list) or len(spans)>6 or any(not isinstance(x,dict) or x.get("q") in ("*","@") for x in spans):return
    evidence=original_spans(spans,keys,units)
    if not evidence or evidence[0]['page']>2:return
    # The same heading, repeated on several pages, is still one title.
    if len(evidence)>1 and len({literal(row['quote'])for row in evidence})==1:
        return title_from(spans[:1],keys,units)
    # Distinct complete document titles on consecutive pages must never
    # be concatenated into one fake headline.
    if len({e['page'] for e in evidence})>1:
        fees=all(units[e['id']].get('verified_fee_title')for e in evidence)
        if not fees and not all(re.search('안내|공고|계획|운행|서식|공지|사업|신청|모집|시간표',literal(e['quote'])) for e in evidence):return
        if len({e['ref'] for e in evidence})==len(evidence) and len(evidence)>1:
            first=clean(spans[0]['q'])
            tokens=[re.split(r'\s+',clean(v['q']),maxsplit=1) for v in spans]
            if all(len(s)==2 and literal(s[1])==literal(tokens[0][1]) for s in tokens) and len(literal(tokens[0][1]))>=4:
                suffix=tokens[0][1]
                if re.fullmatch(r'(?:[가-힣]\s+){2,}[가-힣]',suffix):
                    suffix=re.sub(r'(?<=.)(안내문?|공고|변경|모집|시간표|신청서|운행)(?=안내|$)',r' \1',literal(suffix))
                combined=', '.join(t[0] for t in tokens)+' '+suffix
                if len(combined)<=110:return dict(text=combined,spans=evidence,multiple=True)
        topics=[clean(x['quote']) for x in evidence]
        if (len(topics)<=3 and len(set(topics))==len(topics)
            and all(re.search(r'(?:사업|공고|안내문?|모집|계획|신청서|일정|시간표|요금표?|사용료|이용료|대여료|대관료)(?:\s*(?:계속|신규))?$',t)
            and 6<=len(t)<=52 and not re.search('[:：]|다[.]|요[.]',t) for t in topics)):
            label=' / '.join(re.sub(r'\s+계속$','',t) for t in topics)
            if len(label)<=114:return dict(text=label,spans=evidence,multiple=True)
        return
    title=' '.join(clean(x['q']) for x in spans)
    title=re.sub(r'^[■□○●◆▣❍\s\-–]+|[\s\-–]+$','',title)
    if len(spans)>1 and re.search(r'와\s*관련하여|과\s*관련하여|에\s*따라|드립니다|합니다|입니다|하고자\s*합',spans[-1]['q']):
        return title_from(spans[:-1],keys,units)
    title=source_context.clean_title(title)
    if len(literal(title))==3:
        from heading_scope import official_short_form
        label=official_short_form(evidence,units,keys)
        if label:return dict(text=label,spans=evidence)
    if not 4<=len(title)<=128 or not re.search(r'[가-힣a-zA-Z]{2}',title):return
    if re.search(r'^(?:문서|쉬운설명|안내문?|보도자료|보도참고자료|붙임\d*|공고문?|사업개요|모집개요|본\s*문|공문서|신청서|개요|제출서류)$|https?://|제\d+-\d+호$',literal(title)):return
    if re.search(r'[\x00-\x08\u202a-\u202e]',title):return
    return dict(text=title,spans=evidence)

def sources(units):
    keys=[k for k,u in units.items() if not u.get('parent_id')]
    numbers={k:i for i,k in enumerate(keys,1)}
    # Never mix the source text with supplementary definitions or examples.
    data=dict(sources=source_matrix.scoped_sources(keys,units))
    row_ids=[i for k,i in numbers.items() if units[k].get('kind')=='table_row' and units[k].get('table_cells') and not units[k].get('source_quality') and len(clean(units[k]['text']))<=360]
    if row_ids:data['table_row_ids_for_@']=row_ids
    changes={i:units[k]['page'] for k,i in numbers.items() if i==1 or units[k]['page']!=units[keys[i-2]]['page']}
    data['page_starts']=changes
    notes=source_matrix.column_notes(units)
    owners=[dict(i=i,field=v[0],person=v[1]) for k,i in numbers.items()
        if (v:=source_matrix.field_owner(units[k]['text'])) and not units[k].get('source_quality')]
    if owners: data['field_writers']=owners
    if notes:data['same_column_notes']=[dict(n,ids=[numbers[k] for k in n['ids']]) for n in notes]
    groups={i:units[k].get('article') for k,i in numbers.items() if units[k].get('article')}
    if groups:data['headings']=groups
    return keys,data

def resolve(raw,vote,units,keys):
    if not isinstance(raw,dict) or not isinstance(vote,dict):return None
    if not isinstance(raw.get('lines'),list) or any(not isinstance(vote.get(k),list) for k in ('ok','fix','doubt','missing')):return None
    title=title_from(raw.get('title'),keys,units) if vote.get('title_ok') is True else None
    if not title and vote.get('title_fix'):
        title=title_from(vote['title_fix'],keys,units)
    import heading_scope,sys
    chosen=raw.get('title') if vote.get('title_ok') is True else vote.get('title_fix')
    title=heading_scope.improve(title,chosen,keys,units,sys.modules[__name__])
    import headline_shape
    title=headline_shape.restore(title,keys,units,sys.modules[__name__])or title
    accepted=[];rejected=[];seen=set()
    fixes={x['n']:x.get('line') for x in vote['fix'] if isinstance(x,dict) and type(x.get('n'))==int}
    ids=[i for i in vote['ok']+vote['doubt'] if type(i)==int]+[x['n'] for x in vote['fix'] if isinstance(x,dict) and type(x.get('n'))==int]
    counts=Counter(ids)
    def add(n,line,origin):
        checked,bad=inspect(line,keys,units)
        if bad:
            rejected.append(dict(n=n,origin=origin,reasons=bad))
            return
        text=literal(checked['text'])
        if text not in seen:
            accepted.append(dict(checked,review=origin,proposal=n))
            seen.add(text)
    for i,line in enumerate(raw['lines'],1):
        if counts[i]!=1 or i in vote['doubt']:
            rejected.append(dict(n=i,reasons=['review']))
        elif i in fixes:
            # Treat the first text as a separate decision. Require explicit
            # verification, unchanged references and all local checks.
            before=len(rejected)
            add(i,fixes[i],'fix')
            faithful=vote.get('faithful')
            if len(rejected)>before and isinstance(faithful,list) and all(type(x)==int for x in faithful) and faithful.count(i)==1:
                valid,_=inspect(line,keys,units)
                if valid:
                    reason=rejected.pop()
                    add(i,line,'affirmed')
                    if accepted and accepted[-1]['review']=='affirmed':accepted[-1]['edit_error']=reason['reasons']
        elif i in vote['ok']:add(i,line,'ok')
    for i,line in enumerate(vote['missing'],1):add(-i,line,'added')
    return dict(version=1,title=title,lines=accepted,purpose=raw.get('purpose',''),rejected=rejected,
                counts=dict(proposed=len(raw['lines']),accepted=len(accepted),rejected=len(rejected),
                            added=sum(x['review']=='added' for x in accepted)))

def generate(units,folder,rag):
    import progressive
    start=time.perf_counter()
    try:
        keys,body=sources(units)
        import matrix_navigator,sys
        nav=matrix_navigator.to_guide(units,keys,sys.modules[__name__])
        if nav:
            nav['seconds']=round(time.perf_counter()-start,3)
            save_json(folder/'guide-audit.json',nav)
            return nav
        if not keys or sum(len(x) for x in body['sources'].values())>125000:return
        # A window of reliable RAG hints for the same unit, not source facts.
        tips=progressive.hints(rag,units,keys)
        usable={k:i for i,k in enumerate(keys,1)}
        advice=[dict(ids=[usable[k] for k in where if k in usable],term=term,tone=tip)
                for where,term,tip in tips if len(tip)<130 and not re.search(r'\d',tip)]
        import guide_protocol,sys
        result=guide_protocol.generate(units,folder,rag,sys.modules[__name__],progressive.send,tips,body,keys,advice)
        if result:
            import form_columns
            form_columns.append_conflict(result,units,keys,sys.modules[__name__])
            import condition_links
            condition_links.show_both(result,units,keys,sys.modules[__name__])
            projected_notes(result,keys,units)
            field_lines(result,keys,units)
            import guide_coverage
            guide_coverage.mark_blank(result,units,keys,sys.modules[__name__])
            refine_verified(result,keys,units)
            result['seconds']=round(time.perf_counter()-start,3)
            save_json(folder/'guide-audit.json',result)
        return result
    except Exception as e:
        # Never interrupt existing paragraph checks when a separate guide
        # cannot be verified. No logging of credentials, request or raw text.
        save_json(folder/'guide-failure.json',dict(error=type(e).__name__,elapsed=round(time.perf_counter()-start,3)))
        return None

def attach(result,units,guide,finish_folder=None):
    if not isinstance(guide,dict) or guide.get('version')!=1:
        if result.get('title')=='공문서 쉬운 안내' and units:
            import cover_proof,sys
            cover_proof.enhance(result,[k for k in units if not units[k].get('parent_id')],units,sys.modules[__name__])
        return
    # Validate again for re-opened local results. Old source ids or changed
    # passages cannot silently inherit a guide from another extraction.
    keys=[k for k in units if not units[k].get('parent_id')]
    index={k:i for i,k in enumerate(keys,1)}
    def original(item):
        spans=item.get('spans',[])
        if not spans or any(s.get('ref') not in result['passages'] or s.get('id') not in index
               or units[s['id']]['source']!=s['ref'] or units[s['id']]['page']!=s['page']
               or result['passages'][s['ref']]['page']!=s['page'] for s in spans):return []
        return [dict(i=index[s['id']],q=s['quote']) for s in spans]
    title=guide.get('title')
    clean_title=title_from(original(title),keys,units) if title else None
    if clean_title and literal(clean_title['text']).strip('■□○●◆▣❍-–')==literal(title['text']).strip('■□○●◆▣❍-–'):
        clean_title['text']=title['text']
        result['title']=title['text']
        result['printed_title']=clean_title
    import cover_proof,sys
    cover_proof.enhance(result,keys,units,sys.modules[__name__])
    import guide_coverage
    guide_coverage.mark_owners(result,units)
    valid=[];presentation_slots=[]
    for item in guide.get('lines',[]):
        checked,errors=inspect(dict(t=item['text'],role=item['role'],support=original(item)),keys,units)
        if checked:
            note=source_context.date_note('\n'.join(s['quote'] for s in checked['spans']),checked['text'])
            if note:checked['source_note']=note
            valid.append(checked)
            # Keep the route even if checked wording changes. Capture the
            # verified source itself, never a fuzzy match on rendered words.
            presentation_slots.append((checked,item.get('proposal')))
    import printed_choices,sys
    printed_choices.complete(valid,keys,units,sys.modules[__name__])
    import exact_examples
    exact_examples.complete(valid,keys,units,sys.modules[__name__])
    if valid:
        import action_reconcile,sys
        valid=action_reconcile.fill(result,units,guide,valid,sys.modules[__name__])
        import clause_links
        clause_links.label_groups(result,valid,units,keys,sys.modules[__name__])
        import reading_order,line_labels
        for item in valid:
            role=line_labels.consistent(item)
            if role in ROLE and role!=item['role']:
                item['reviewed_role']=item['role']
                item['role']=role
        valid=reading_order.link_order(guide,valid,{id(row):n for row,n in presentation_slots})
        import event_periods
        event_periods.complete(valid,units,keys,sys.modules[__name__])
        import painted_scope
        painted_scope.attach(units,keys,valid,sys.modules[__name__])
        import printed_subject
        valid=printed_subject.arrange(result,units,keys,valid,sys.modules[__name__])
        import schedule_evidence
        schedule_evidence.attach(keys,units,valid,sys.modules[__name__])
        import verified_lists
        valid,merged=verified_lists.consolidate(valid)
        import common_leads
        valid,joined=common_leads.join(valid,keys,units,sys.modules[__name__])
        if merged or joined:guide['presentation_repeats']=merged+joined
        verified_lists.add_dates(valid,units)
        import time_bands
        time_bands.attach(units,keys,valid,sys.modules[__name__])
        import in_sentence
        import value_evidence
        amounts=value_evidence.display_units(valid,keys,units,sys.modules[__name__])
        if amounts:guide['unit_readings']=amounts
        local=in_sentence.displayed(valid,keys,units,sys.modules[__name__])
        if local:guide['sentence_context']=local
        import task_links
        bindings=task_links.bind(result,valid,units,keys,sys.modules[__name__])
        if bindings:guide['required_operands']=bindings
        if finish_folder or guide.get('completed_read'):
            import action_finish,progressive
            finished=action_finish.join(result,units,guide,keys,valid,sys.modules[__name__],finish_folder,progressive.send)
            new_rows=[x for x in finished if x not in valid and 'editor_verified' in x]
            if new_rows:
                schedule_evidence.attach(keys,units,new_rows,sys.modules[__name__])
                value_evidence.display_units(new_rows,keys,units,sys.modules[__name__])
                in_sentence.displayed(new_rows,keys,units,sys.modules[__name__])
                valid=printed_subject.arrange(result,units,keys,finished,sys.modules[__name__])
            else:valid=finished
        if finish_folder or guide.get('decision_edit'):
            import decision_edit,progressive
            revised=decision_edit.run(result,units,guide,keys,valid,sys.modules[__name__],finish_folder,progressive.send)
            accepted=[v for v in revised if v.get('decision_verified')]
            if accepted or len(revised)<len(valid) or any(l.get("scope_disputed") for l in revised):
                schedule_evidence.attach(keys,units,accepted,sys.modules[__name__])
                value_evidence.display_units(accepted,keys,units,sys.modules[__name__])
                in_sentence.displayed(accepted,keys,units,sys.modules[__name__])
                valid=printed_subject.arrange(result,units,keys,revised,sys.modules[__name__])
        if finish_folder or guide.get('bundle_review'):
            import bundle_review,progressive
            combined=bundle_review.join(result,units,guide,keys,valid,sys.modules[__name__],finish_folder,progressive.send)
            additions=[z for z in combined if z.get('reviewed_bundle')and z not in valid]
            if additions:
                schedule_evidence.attach(keys,units,additions,sys.modules[__name__])
                value_evidence.display_units(additions,keys,units,sys.modules[__name__])
                in_sentence.displayed(additions,keys,units,sys.modules[__name__])
                valid=combined
        if guide.get('reviewed_notation'):
            try:
                import notation_proof
                valid,notes=notation_proof.keep(guide,valid,units,keys,sys.modules[__name__])
                if notes:guide['notation_audit']=notes
            except Exception as e:
                guide['notation_unavailable']=type(e).__name__
        try:
            import event_edges
            temporal=event_edges.apply(result,valid,units,keys,sys.modules[__name__])
            if temporal:guide['time_binding']=temporal
        except Exception as e:
            guide['time_binding_unavailable']=type(e).__name__
        if any(s.get('verified_paths') for s in result.get('passages',{}).values()):
            try:
                import arrow_paths
                paths=arrow_paths.repair(result,valid,units,keys,sys.modules[__name__])
                if paths:guide['printed_path_order']=paths
            except Exception as e:
                guide['printed_path_unavailable']=type(e).__name__
        try:
            import role_boundary
            role_patches=role_boundary.apply(valid,units,keys,sys.modules[__name__])
            if role_patches:guide['witnessed_roles']=role_patches
        except (KeyError,TypeError,ValueError,IndexError,AttributeError) as e:
            guide['witnessed_roles_unavailable']=type(e).__name__
        import applicant_panel
        extra_documents=applicant_panel.complete(valid,units,keys,sys.modules[__name__])
        if extra_documents:guide['submission_cells']=extra_documents
        import document_waivers
        document_waivers.reconcile(valid,units,keys,sys.modules[__name__])
        import route_options
        added=route_options.attach(result,valid,keys,units,sys.modules[__name__])
        if added:guide['linked_methods']=added
        import plain_steps
        wording=plain_steps.finish(valid,keys,units,sys.modules[__name__])
        if wording:guide["final_ordinary_language"]=wording
        try:
            import result_strength
            judgements=result_strength.apply(result,valid,units,keys,sys.modules[__name__])
            if judgements:guide['outcome_binding']=judgements
        except (KeyError,TypeError,IndexError,ValueError,AttributeError) as exc:
            guide['outcome_binding_unavailable']=type(exc).__name__
        import relation_guard
        relation_notes=relation_guard.apply(result,valid,units,keys,sys.modules[__name__])
        if relation_notes:guide['final_relations']=relation_notes
        import action_integrity
        recovered=action_integrity.recover(result,valid,units,keys,sys.modules[__name__])
        if recovered:guide['recovered_actions']=recovered
        import reading_flow
        reading_flow.points(result,units,keys,valid,sys.modules[__name__])
        import reader_tables
        reader_tables.attach(valid,units)
        source_context.attach_reading(valid,keys,units,sys.modules[__name__])
        import threshold_groups
        threshold_groups.attach(result,valid,units,keys,sys.modules[__name__])
        import question_owner
        question_owner.attach(valid,units,keys,sys.modules[__name__])
        import question_caption
        question_caption.scope(valid,units)
        if finish_folder and guide.get('action_history'):
            import decision_edit
            decision_edit.audit_tail(result,units,guide,keys,valid,sys.modules[__name__])
        disputed=action_integrity.crosscheck(result,valid,units)
        if disputed:guide['integrity_alerts']=disputed
        result['reading_guide']=dict(integrity_version=1,lines=valid,purpose=guide.get('purpose'),partial=any(l.get('scope_disputed') for l in valid) or any(r.get('reasons')!=['editorial'] for r in guide.get('rejected',[])))
        import matrix_navigator
        if ref:=matrix_navigator.reference(result,units,valid):
            result['reading_guide']['reference_matrix']=ref
        if any(p.get('price_boxes')for p in result['passages'].values()):
            import fee_panels
            if boxes:=fee_panels.cards(result['passages'],valid):
                result['reading_guide']['price_views']=boxes
        if any(p.get('cross_readings') for p in result['passages'].values()):
            try:
                import cross_cells
                if tables:=cross_cells.cards(result,valid,units):
                    result['reading_guide']['cross_views']=tables
            except (KeyError,TypeError,ValueError,IndexError,AttributeError)as e:
                guide['cross_reading_unavailable']=type(e).__name__
    return valid

# Corrections are limited to a named failure. A new answer never acquires
# a source merely from matching a word anywhere in the document.
def repairable(result,raw,vote,keys,units):
    if not result:return []
    jobs=[]
    for r in result['rejected']:
        i=r['n']
        if r['reasons']==['editorial']:continue
        if r['reasons']==['review']:
            # Contradictory votes cannot release either wording. Ask for a
            # new grounded correction only for concrete, action-bearing
            # conflicts. Keep abstentions and unsupported claims withheld.
            orphaned=i in result.get('recheck_transfer',[])
            if i<1 or (i in vote['doubt'] and not orphaned):continue
            if not orphaned and not re.search(r'신청|기간|필요|접수|납부|제출|지원|제외|가능|대상|내야|낼 수|혜택|제한|시간|변경|기간|신고|기준|등록|문의|확인|교육|요일|\d',raw['lines'][i-1]['t']):continue
        item=(vote['missing'][-i-1] if i<0 else
              next((x['line'] for x in vote['fix'] if x['n']==i),raw['lines'][i-1]))
        if not isinstance(item,dict):continue
        why=r['reasons']
        if i in result.get('recheck_transfer',[]):
            why=['다른 안내로 넘긴 뒤 남은 설명이 없어요. 근거에서 직접 확인한 행동과 조건만 다시 설명하세요.']
        jobs.append(dict(n=len(jobs)+1,original=i,line=item,errors=why))
    # Style edits are allowed to fail without revoking a verified sentence.
    from action_phrases import harder
    idx={key:i for i,key in enumerate(keys,1)}
    for j,r in enumerate(result['lines']):
        t=r['text']
        from plain_verb import complexity
        hard,long=complexity(t,harder(t))
        if not hard and not long:continue
        if len(t)<32 and not hard:continue
        jobs.append(dict(n=len(jobs)+1,style=j,hard=hard,line=dict(role=r['role'],t=t,
            support=[dict(i=idx[x['id']],q=x['quote']) for x in r['spans']])))
    return jobs[:9]

def accept_patches(result,repair,jobs,keys,units):
    import plain_review as reading
    if not isinstance(repair,dict) or not isinstance(repair.get('fix'),list) or not isinstance(repair.get('unclear'),list):return
    fixes={x['n']:x['line'] for x in repair['fix'] if isinstance(x,dict) and type(x.get('n'))==int and 'line' in x}
    count=Counter([x.get('n') for x in repair['fix'] if isinstance(x,dict) and type(x.get('n'))==int]+[i for i in repair['unclear'] if type(i)==int])
    # Change only text, and preserve the entire server-selected proof.
    if isinstance(repair.get('edits'),list):
        style={j['n']:j['line'] for j in jobs if 'style' in j}
        for x in repair['edits']:
            if not isinstance(x,dict) or type(x.get('n'))!=int or x['n'] not in style:continue
            count[x['n']]+=1
            if isinstance(x.get('t'),str):fixes[x['n']]=dict(style[x['n']],t=x['t'])
    audit=[];restored=[]
    for j in jobs:
        n=j['n'];act='style' if 'style' in j else 'recover'
        a=dict(n=n,act=act,state='unresolved');audit.append(a)
        if count[n]!=1 or n not in fixes:continue
        x=fixes[n];line,bad=inspect(x,keys,units)
        if not line:a['issues']=bad;continue
        t=line['text']
        if 'style' in j:
            old=result['lines'][j['style']]
            if 'window'in j:
                a['edited_sentence']=list(j['window'])
                lo,hi=j['window']
                original=old['text']
                if original!=j['line']['t'] or not t.startswith(original[:lo]) or not t.endswith(original[hi:]):continue
            from reader_language import keeps_names
            if not keeps_names(old['text'],t):continue
            import outcome_pairs
            proof='\n'.join(z['quote']for z in old['spans'])
            if outcome_pairs.association(proof,t) and not outcome_pairs.association(proof,old['text']):
                a['issues']=['outcomes_merged'];continue
            if (line['role']!=old['role'] or not reading.preserves(old['text'],t) or
                {s['id'] for s in line['spans']}!={s['id'] for s in old['spans']}):continue
            from action_phrases import harder
            if len(harder(t))>=len(harder(old['text'])) and max(map(len,t.split('. ')))>=max(map(len,old['text'].split('. '))):continue
            if len(t)>len(old['text'])*1.75:continue
            # The old complete proof remains attached. Do not let a shortened
            # edit remove the footnote or condition that made it true.
            replacement=dict(j['line'],t=t)
            valid,errors=inspect(replacement,keys,units)
            if not valid:continue
            result['lines'][j['style']]=dict(valid,review='style',proposal=old.get('proposal'))
            a['state']='rewritten'
        else:
            # Only a correction of the original subject is eligible.
            before={s.get('i') for s in j['line'].get('support',[]) if isinstance(s,dict)}
            if not before.intersection(s['i'] for s in x['support']):continue
            if not any(literal(r['text'])==literal(t) for r in [*result['lines'],*restored]):
                restored.append(dict(line,review='restored',position=j['original']))
            result['rejected']=[r for r in result['rejected'] if r['n']!=j['original']]
            a['state']='restored'
    for row in restored:
        i=row.pop('position')
        result['lines'].insert(i-1 if i>0 else len(result['lines']),row)
    result['corrections']=audit
    result['counts'].update(accepted=len(result['lines']),rejected=len(result['rejected']),restored=len(restored),
        improved=sum(x['state']=='rewritten' for x in audit))

def projected_notes(result,keys,units):
    """One common note split vertically across a fully identified column.
    No interpolation of individual times or applicability to other tables.
    """
    if not result:return
    notes=source_matrix.column_notes(units)
    if len(notes)!=1:return
    note=notes[0]
    if len(note['ids'])!=2:return
    if any(k not in keys or units[k].get('source_quality') or units[k].get('unresolved_columns') for k in note['ids']):return
    # A schedule cannot be projected onto another program's table.
    if len({k.rsplit('r',1)[0] for k in keys if units[k].get('kind')=='table_row'})!=1:return
    scope,rule=map(clean,note['fragments'])
    a=re.fullmatch(r'(모든|전체|전)\s*(회차|차량|노선|시간대|버스|운행|열차|편)',scope)
    b=re.fullmatch(r'([가-힣a-zA-Z][가-힣 a-zA-Z0-9()]{1,21})\s*경유',rule)
    if not a or not b or re.search('제외|제한|미운행|무정차|주의|일부|아닌|없음|제외|변경 전',rule):return
    place=b[1].strip()
    if not re.fullmatch('[가-힣][가-힣 ]+[가-힣]',place) or re.search('미$|무$|불$|안$',place):return
    if any(literal(place) in literal(x['text']) for x in result['lines']):return
    columns=units[note['ids'][0]]['table_cells']['columns']
    label=note['column'].split(' / ')
    if len(label)>2:return
    if len(label)==2:
        col=literal(label[0])
        if col not in ('변경후','개편후','조정후','변경전','개편전','조정전'):return
        when=col[:-1]+' '+col[-1]+'에는 '
    else:
        if any(re.search('변경|개편|조정',v)for v in columns):return
        when=''
    particle='을' if (ord(place[-1])-0xac00)%28 else '를'
    line=dict(role='바뀐 점' if when else '이용 방법',t=when+'모든 '+a[2]+'에 '+place+particle+' 거쳐요.',
            support=[dict(i=keys.index(k)+1,q=q)for k,q in zip(note['ids'],note['fragments'])])
    v,errs=inspect(line,keys,units)
    if v and not errs:
        result['lines'].append(dict(v,review='column_note'))
        result['counts']['accepted']=len(result['lines'])

def field_lines(result,keys,units):
    """Keep a form's explicit owner visible even if the model skipped a field.
    Re-run the exact quote, owner and numeric guards for the deterministic line.
    """
    if not result:return
    present=' '.join(r['text'] for r in result['lines'])
    added=[]
    for n,k in enumerate(keys,1):
        u=units[k]
        if u.get('source_quality') or u.get('unresolved_columns') or u.get('table_cells'):continue
        parts=source_matrix.field_owner(u['text'])
        if not parts:continue
        label,who,quotes=parts
        if any(literal(label) in literal(r['text']) and literal(who) in literal(r['text']) for r in result['lines']):continue
        if any(literal(label) in literal(r['text']) and re.search(r'쓰세요|작성하세요|적어야|쓰셔|적으세요|작성해야',r['text']) for r in result['lines']):continue
        post='이' if (ord(who[-1])-0xAC00)%28 else '가'
        line=dict(role='작성 방법',t=label+' 칸은 '+who+post+' 작성해요.',support=[dict(i=n,q=q) for q in quotes])
        v,errs=inspect(line,keys,units)
        if v and not errs and v['text'] not in present:
            result['lines'].append(dict(v,review='field_owner'))
            added.append(k);present+=' '+v['text']
    if added:
        result['field_owners']=added
        result['counts']['accepted']=len(result['lines'])

def refine_verified(result,keys,units):
    import everyday
    if not result:return
    index={k:i for i,k in enumerate(keys,1)};edits=[]
    for j,x in enumerate(result['lines']):
        src='\n'.join(s['quote'] for s in x['spans'])
        candidate=everyday.rewrite(x['text'],src)
        if candidate==x['text']:continue
        fixed,err=inspect(dict(role=x['role'],t=candidate,support=[dict(i=index[s['id']],q=s['quote']) for s in x['spans']]),keys,units)
        if err:continue
        if [(z['id'],z['quote']) for z in fixed['spans']]!=[(z['id'],z['quote']) for z in x['spans']]:continue
        x['text']=fixed['text'];edits.append(j)
    if edits:result['local_phrasing']=sorted(set(result.get('local_phrasing',[])+edits))
