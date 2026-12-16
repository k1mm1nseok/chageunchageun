"""Resolve, rather than silently discard, an adverse scope opinion.

The editor's '수정' does not prove that the existing sentence is wrong.
An independent comparison first finds the exact contrary printed clause.
Only if the original really survived and the suggested replacement passes
the unchanged source checks may a final judge compare the two readings.
There is at most one such comparison, no loop and no generative fallback.
"""
from action_finish import signature,packed
from service import obj,array,STRING
import re,time
INT=dict(type='integer')
STATUS=['일치','일부보완','적용오류','원문불분명']
SCHEMA=obj(dict(status=dict(type='string',enum=STATUS),source=INT,quote=STRING,reading=STRING,ids=array(INT)))
COMPARE="""
범위대조의 r 번호마다 기존안내 원래 문장과 sources 원문을 따로 검토한다. 변경안 판정과 독립이다. 비슷한 말이어도 누가 어떤 조건에서 무엇을 언제까지 해야 하는지 달라지는지 본다. 기관 업무 기한과 신청자 기한, 공통과 유형별 요건, 선택과 동시 충족, 예외와 조건별 불이익을 구분한다. 신청자가 바로 옆 안내까지 읽으면 이미 충분한가?
기존 설명이 정확하면 일치, 맞지만 행동에 필요한 사실이 빠지면 일부보완, 대상이나 필수 조건, 기간, 가능 여부가 달라지면 적용오류, 문서만으로 결정할 수 없으면 원문불분명이다. 일부보완이나 적용오류이고 원문에 완전한 해답이 있을 때만 그 차이를 결정하는 source 번호와 quote를 원문에 적힌 대로 한 줄 5~60자로 옮긴다. reading은 그 항목을 대신할 쉬운 문장 전체다. 기존의 맞는 사실과 숫자, 예외와 주체, 어떤 조건에서 무슨 일이 생기는지 다 보존한다. 잘못 묶은 조건은 짧은 문장으로 나누고 누가 해당되는지 매번 명확히 쓴다. ids에는 기존의 맞는 근거와 바로잡는 근거의 번호를 넣는다. 외부 지식이나 이 문서 속 다른 사례로 메우지 않는다. 정정할 근거가 부족하거나 일치이면 source 0, quote와 reading 빈 문자열, ids 빈 배열이다."""
FINAL="""
이번 검사는 잘못 고쳐 쓰는 일을 막기 위한 최종 원문 대조다. 애초에 기존안내의 해당 문장과 주변 안내로 필요한 행동을 정확하게 판단할 수 있으면 이미 있음이다. 변경안의 모든 내용이 해당 대상과 상황에 맞고 기존 안내의 잘못된 적용이나 필수적인 빈틈을 실제로 해결해야만 근거 충분이다. 원래 문장에서 정확했던 부분은 하나도 잃어서는 안 된다. 공통 조건과 한 유형에만 붙는 조건을 명확히 분리한다. proof와 phrase는 변경할 판단을 결정하는 원문 구절이어야 한다."""
def todo(initial,plan,checked):
    risk=initial.get('관계확인',{})
    votes=plan.get('scope') if isinstance(plan,dict)else None
    if not risk or not isinstance(votes,dict) or set(votes)!={str(k) for k in risk}:return {}
    if not all(v in ('맞음','수정','보류')for v in votes.values()):return {}
    rows=initial.get('기존안내',[])
    proposed={x['target']for _,x,_ in checked}
    tasks=[]
    for n,remarks in risk.items():
        if type(n)!=int or not 0<n<=len(rows):continue
        reason=votes[str(n)]
        if reason=='맞음':continue
        row=rows[n-1]
        if row['n']!=n or row.get('표유지') or not row.get('ids') or row.get('상황') or len(row['ids'])>20:continue
        priority=(n not in proposed,reason=='수정',len(remarks))
        tasks.append((priority,n,remarks))
    return {'r'+str(n):dict(n=n,구분=what)for _,n,what in sorted(tasks,key=lambda x:x[0],reverse=True)[:4]}
def extend(data,task,form,queue):
    if not queue:return data,task,form
    return dict(data,범위대조=queue),task+COMPARE,obj(dict(form['properties'],**{k:SCHEMA for k in queue}))
def choose(queue,vote,valid,out,book,log,strict_quote):
    options=[]
    for name,spec in queue.items():
        n=spec['n'];old=valid[n-1]
        row=vote.get(name);entry=dict(slot=name,target=n,state='invalid_read');log.append(entry)
        if not any(y is old for y in out):
            entry['state']='already_revised';continue
        if not isinstance(row,dict) or set(row)!=set(SCHEMA['properties']) or row.get('status')not in STATUS:continue
        entry['finding']=row['status']
        if row['status']in ('일치','원문불분명'):
            entry['state']='no_supported_change';continue
        ref=row['source'];q=row['quote'];t=row['reading'];ids=row['ids']
        if (type(ref)!=int or ref not in book.labels or not isinstance(ids,list) or not all(type(i)==int and i in book.labels for i in ids)
           or ref not in ids or not strict_quote(q,book.labels[ref])or len(q)>60 or not isinstance(t,str) or not t.strip()):
            entry['state']='no_contrary_proof';continue
        if any(y is not old and t in y['text']for y in out):
            entry['state']='already_displayed';continue
        entry.update(state='pending',position=len(options)+1,source=ref,quote=q)
        options.append(dict(target=n,role=old['role'],problem='잘못된 범위'if row['status']=='적용오류'else '조건과 예외',ids=ids,t=t,anchor=q))
    return options
def finish(queue,vote,valid,out,book,initial,units,keys,core,guide,old,folder,send):
    """Optional follow-up failure cannot undo any previous verified work."""
    if not queue:return out
    import decision_edit as de
    marks=[];proofs=[];saved=dict(cases=marks,review=proofs)
    start=time.perf_counter()
    try:
        options=choose(queue,vote,valid,out,book,marks,de.strict_quote)
        if not options:return out
        primary=dict(changes=options)
        checked,refusals=de.proposals(primary,book,units,keys,valid,core)
        proofs.extend(refusals)
        for m in marks:
            if 'position' in m:
                m['state']=next((a['state']for a in refusals if a.get('id')==m['position']and a['state']!='sent_for_review'),'review')
        if not checked:return out
        # Use the original positions for address stability. Newly shown
        # facts are also visible to the last judge as neighbouring context.
        refs=de.proofs(checked,initial)
        other=[dict(t=x['text'],role=x['role'])for x in out if not any(x is y for y in valid)]
        if other:refs['이미반영된안내']=other
        task=de.PROVE+FINAL
        schema=de.judge_schema(checked)
        sig=signature([refs,task,schema])
        saved['digest']=sig
        if len(packed(refs))>61500:
            saved['reason']='too_long';return out
        if old:
            previous=guide.get('relation_review',{})
            if previous.get('digest')!=sig or not previous.get('vote'):return out
            result=previous['vote']
        elif folder:
            result=send('guide_relation_review',0,task,refs,schema,folder,12)
        else:return out
        saved['vote']=result
        candidate=de.accepted(checked,result,units,book,core,valid,proofs)
        if len(candidate)!=len(valid):return out
        replace={}
        for entry in marks:
            if entry['state']!='review':continue
            n=entry['target']
            state=next((x['state']for x in reversed(proofs)if x.get('id')==entry['position']and x.get('state')!='sent_for_review'),'unproven')
            entry['state']=state
            if state!='applied':continue
            before,after=valid[n-1],candidate[n-1]
            if before is after or sum(x is before for x in out)!=1 or not after.get('decision_verified'):
                entry['state']='not_same_line';continue
            if any(after['text']==x['text'] for x in out):
                entry['state']='repeat';continue
            # Every earlier accepted insertion and unrelated edit stays in place.
            replace[id(before)]=after
        return [replace.get(id(x),x)for x in out]
    except Exception as exc:
        saved['error']=type(exc).__name__
        return out
    finally:
        if not old:
            saved['seconds']=round(time.perf_counter()-start,4)
            guide['relation_review']=saved

_GUIDE=[
    ('조건별결과','어떤 경우에 어떤 불이익이 있는지'),
    ('한쪽을먼저지시|선택한쪽에조건추가|선택여부','여러 방법 중 하나만 골라도 되는지'),
    ('시작과끝','기간이 언제 시작되고 끝나는지'),
    ('확정과가능','확정된 일과 달라질 수 있는 일'),
    ('참여방식','참여하는 방법과 대상'),
    ('자격제한','누가 이 자격에 해당하는지'),
    ('행위자수와결과|여러대상에같은제한|상태와주체','어떤 사람에게 이 조건이 적용되는지'),
    ('괄호속제한','이 조건에 붙은 예외와 제한'),
]
def clarify(out,valid,record,initial,plan):
    """Only show a specific warning on an unchanged, doubly disputed fact.
    A suggestion, a timeout, or a general uncertainty is never enough.
    Nothing is removed, and no line is reclassified as verified here.
    """
    if not isinstance(record,dict):return out
    patches={}
    for stop in record.get('cases') or []:
        n=stop['target'];prior=valid[n-1]
        if (stop.get('finding')!='적용오류' or stop.get('state')in ('applied','already_revised')
            or (plan.get('scope')or{}).get(str(n))!='수정' or not stop.get('quote') or prior.get('source_note')):continue
        if not any(x is prior for x in out):continue
        src=stop.get('source');quote=''.join(stop['quote'].split())
        if type(src)!=int or src not in initial['기존안내'][n-1]['ids'] or len(quote)<5:continue
        pages={s.get('page')for s in prior['spans']if quote in ''.join(s['quote'].split())}
        if len(pages)!=1:continue
        page=pages.pop()
        if type(page)!=int or page<1:continue
        keys=' '.join(initial['관계확인'][n])
        cue=next((v for pattern,v in _GUIDE if re.search(pattern,keys)),None)
        if not cue:continue
        patches[id(prior)]=dict(prior,scope_disputed=True,source_note=f'이 부분은 설명이 정확하지 않을 수 있어요. {cue} 원문 {page}쪽에서 확인하세요.')
    return [patches.get(id(x),x)for x in out] if patches else out
