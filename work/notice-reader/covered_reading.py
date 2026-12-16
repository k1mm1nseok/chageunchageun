"""Fewer repeated directions without rewriting or discarding verified evidence.

Pair formation isn't a duplication verdict. The reader and a separate
fact checker both have to show where EACH sentence is still conveyed,
including every condition. The only allowed operation is choosing one of
the two existing, immutable entries. Conflicts and ambiguous pairs are
left in place. Edits, table rows and qualifications always take priority.
"""
from itertools import combinations
import re
import added_value,reader_language
from verified_lists import identity
from service import obj,STRING

_SPLIT=re.compile(r'(?<=[.!?。])\s+')
_DEPENDS=re.compile(r'^(?:다만|따라서|이때|그때|그렇지|위의|위와|위 |그 밖|같은 경우|이 경우|이렇게|여기서|이때도|예를|그 경우|그러므로|이 사람|그중|이 중|단,|먼저는|그 후|그 뒤|이어[서 ]|그다음|이후에는|또는|하지만|반면|이 기간|그 기간|[①-⑳]|둘째|다음으로|마지막으로)')
_CUE=re.compile(r'(?<![무])(?:에서만|인경우에만|안에서만|할때만|일때만|하는경우만|이때만|에한해|뿐이|경우에한정|사람만|신청자만|본인만|이전|이후|지급전|등록전|선정전|등록후|계약전|계약후|신청전|필수|먼저|예외|제외|예정|아니|대신|실패|금지|원칙|까지|최대|최소|이상|미만|초과|중복|각각|모두|한도|우선|무조건|가능한|원칙적으로|기간에만|무효|자동으로|직접|비대면|온라인|홈페이지|우편|전화|문자|보호자|대리인|혼자|반드시|[0-9]+%(?:미만|이상|초과|이내|이하)|이하|고령|장애)')
_PROHIBIT=re.compile(r'없|못|금지|않|안돼|아니|불가|불인정|무효|안되|지말|지마세|지마요')
_SEPARATE=re.compile(r'(?:^|[.,]\s*)(?:다른|또한|부득이|다만|반면|특히|이때|그 밖|대신|단[ ,]|하지만|그러나)')
def clear(t):
    return re.sub(r'\s+','',t)
def split(x):
    return [p.strip()for p in _SPLIT.split(x.strip()) if p.strip()]
def signature(s):
    # Only spelling variants of the same value. Never strip comparison
    # direction, week numbers, route codes, an organisation or an amount.
    s=re.sub(r'(\d)\s*([조억만천])\s*원',r'\1\2원',s)
    return re.sub(r'(?<![가-힣])한 번(?=[, .]|$|만|에|씩|까지)',r'1회',s)
def quotes_in(v,r):
    return all(any(x['id']==a['id']and x['ref']==a['ref']and x['page']==a['page']and
                   clear(x['quote']) in clear(a['quote']) for a in r['spans'])for x in v['spans'])
def supported(other,kept):
    a=other['text'];b=kept['text']
    if len(a)<14 or len(a)>len(b)*1.22 or len(split(a))>4:return False
    if other.get('role') in ('주의할 점','주의','위험','불이익','결격','신청 기간')and other.get('role')!=kept.get('role'):return False
    if other.get('role')=='예외'and kept.get('role')!='예외'and not (_PROHIBIT.search(clear(a))and _PROHIBIT.search(clear(b))):return False
    if _DEPENDS.search(a)or _DEPENDS.search(b)or _SEPARATE.search(a):return False
    if not quotes_in(other,kept):return False
    if identity(other)!=identity(kept):return False
    if other.get('when_needed')!=kept.get('when_needed'):return False
    if not reader_language.keeps_names(a,b):return False
    t,u=map(signature,(a,b))
    if (added_value.numbers(t)-added_value.numbers(u)or added_value.signals(t)-added_value.signals(u)):return False
    x=clear(a);y=clear(b)
    if set(_CUE.findall(x))-set(_CUE.findall(y)):return False
    if bool(_PROHIBIT.search(x))!=bool(_PROHIBIT.search(y)):return False
    if any(term not in y for term in re.findall(r'(?:[A-Za-z]{2,}[A-Za-z0-9.-]*|[‘「“][^’」”]+[’」”])',x)):return False
    if added_value.overlap(t,[u])<.54:return False
    if len(added_value.roots(a)-added_value.roots(b))>max(4,len(added_value.roots(a))*.46):return False
    return all(added_value.overlap(p,[u])>=.42 and len(clear(p))>=6 for p in split(a))
def options(valid,units,eligible):
    candidates=[]
    for j,r in enumerate(valid,1):
        if not eligible(r)or not r.get('spans')or not r.get('text'):continue
        if set(r)-{'text','role','spans','reviewed_role','subject','subject_key','subject_title','editor_verified','when_needed','programmes'}:continue
        if any(s['id'] not in units or any(units[s['id']].get(k) for k in
          ('source_quality','diagram_context','unresolved_columns','parent_id','table_cells','ambiguous_panel'))for s in r['spans']):continue
        if j<len(valid) and _DEPENDS.search(valid[j]['text']):continue
        candidates.append((j,r))
    pairs=[]
    for (i,v),(j,w) in combinations(candidates,2):
        if not {x['id']for x in v['spans']}&{x['id']for x in w['spans']}:continue
        for use,cover,a,b in ((i,j,v,w),(j,i,w,v)):
            if supported(b,a):
                pairs.append(dict(유지=use,대조=cover,문장=split(b['text'])))
                break
    return {f'c{i}':v for i,v in enumerate(pairs[:12],1)}

def setup(first,form,body):
    pairs=body.get('같은근거대조')
    if not pairs:return first,form
    compare=obj({q:dict(type='string',enum=['각각필요','전부포함','불명확'])for q in pairs})
    instr="""
같은근거대조는 같은 원문을 참조하는 두 안내의 번호다. c마다 대조 쪽 모든 문장의 뜻이 수정 전 유지 쪽에 실제로 다 들어 있는지 검토한다. 같아 보여도 연락처, 행동, 순서, 가능성과 의무, 대상, 적용 기한, 예외, 하나만 또는 전부, 부정 등 의미가 조금이라도 다르거나 별개의 안내 맥락이 필요하면 각각필요를 고른다. 문장마다 대응하는 내용이 이미 있어 행동과 조건 모두 완전히 같을 때만 전부포함이다. 중복이라도 적용이 틀리거나 정보가 빠지면 changes로 보완한다."""
    return first+instr,obj(dict(**form['properties'],overlap=compare))

def requested(initial,plan):
    options=initial.get('같은근거대조',{})
    votes=plan.get('overlap')if isinstance(plan,dict)else None
    if not options or not isinstance(votes,dict)or set(options)!=set(votes):return {}
    touched={v.get('target')for v in plan.get('changes',[])if isinstance(v,dict)}
    risk=(plan.get('scope')or{})
    return {k:v for k,v in options.items() if votes[k]=='전부포함'and
             all(n not in touched and risk.get(str(n),'맞음')=='맞음'for n in (v['유지'],v['대조']))}
def proof_pack(pairs,data,task,form):
    if not pairs:return data,task,form
    data=dict(data,각문장검증=pairs)
    fields=dict(form['properties'])
    for q,r in pairs.items():
        parts={f's{i}':STRING for i in range(1,len(r['문장'])+1)}
        fields[q]=obj(dict(judgement=dict(type='string',enum=['일부다름','같음','보류']),**parts))
    task+="""
각문장검증은 변경안과 별개다. 각 c 번호의 대조 쪽 문장마다 유지 쪽 원래 안내에 같은 뜻의 문장이 이미 있는지 검증한다. s1에는 대조의 첫 문장 전체를 뒷받침하는 유지 쪽의 연속 구절을 그대로 옮긴다. s2부터도 그 순서다. 구절은 최소 6자이며 한 문장 안에 있는 모든 사실에 대응해야 한다. 대응할 구절이 없거나 조금이라도 차이가 있으면 빈 문자열, 판정은 일부다름. 근거 원문에는 있어도 유지 쪽 문장에 없는 정보는 일부다름이다. 순서, 의무와 선택, 대상, 날짜, 예외, 금액, 기한과 숫자, 한 가지라도 빠지거나 뜻이 달라지면 일부다름이다. 원문과 두 안내를 함께 대조하고 맞는 안내일 때만 같음 판정을 한다."""
    return data,task,obj(fields)
def combine(valid,out,pairs,report,log):
    if not pairs or not isinstance(report,dict):return out
    tied=set();combined=set()
    for q,p in pairs.items():
        i,j=p['유지'],p['대조']
        if {i,j}&tied:continue
        a,b=valid[i-1],valid[j-1];v=report.get(q)
        if not isinstance(v,dict)or v.get('judgement')!='같음' or not supported(b,a):continue
        if not all(any(x is y for x in out)for y in (a,b)):continue
        ok=True
        for idx,part in enumerate(p['문장'],1):
            piece=v.get(f's{idx}')
            if not isinstance(piece,str) or len(clear(piece))<6 or clear(piece)not in clear(a['text']):ok=False;break
            if (added_value.numbers(signature(part))-added_value.numbers(signature(piece))
               or set(_CUE.findall(clear(part)))-set(_CUE.findall(clear(piece)))
               or added_value.overlap(signature(part),[signature(piece)])<.42):ok=False;break
        if not ok:continue
        log.append(dict(id=0,state='already_covered',pair=q,kept=i,covered=j,original=b))
        combined.add(id(b));tied.update([i,j])
    return [v for v in out if id(v)not in combined]if combined else out
