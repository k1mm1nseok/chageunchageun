"""Prove equivalent readings of compact numeric phrases, one pair at a time.

Only the verifier sees the expanded unit. Text, raw evidence, address and
page links stay byte-identical. One number elsewhere cannot license a new
claim. Physical columns and ambiguous, damaged or contradictory units stay
out of this path.
"""
import re
from collections import Counter
# Both the opening age marker and the closing comparator are printed.
# An unlabeled '2-5세' is not eligible.
_AGE=re.compile(r'(?<![가-힣\d./~∼～])만[ \t]*([1-9]\d{0,2})[ \t]*(?:[~∼～–\-])[ \t]*(?:만[ \t]*)?([1-9]\d{0,2})[ \t]*세[ \t]*(미만|이하)(?![ \t]*(?:인|은|는|이|에)?[ \t]*(?:아니|아닌|아닙|아닐|아님))')
_OUT=re.compile(r'(?<![가-힣\d.])만[ \t]*([1-9]\d{0,2})[ \t]*세[ \t]*(이상|초과)[ \t]*(?:[,~∼～]|이면서|이고|이며)?[ \t]*(?:만[ \t]*)?([1-9]\d{0,2})[ \t]*세[ \t]*(미만|이하)')
_NONAGE=re.compile(r'(?:연봉|비용|금액|기간|기한|근속|가입|복무|근무|경력|체류|지번|등록번호|수령액|근로|금융|할인|감면율|금리|계좌|생년|번호|최소|최대)[ \t:：]*$')
_PERSON='법정대리인|대표자|보호자|인솔자|동반자|동행자|대리인|신청인|신청자|참여자|동거인|담당자|대표|세대원|가구원|참가자|단원|팀원|조원|회원|구성원|지원자|인원|발표자|보조자|관람객|인솔교사'
_COUNT=re.compile(r'(?<![가-힣])('+_PERSON+r')\s*([1-9]\d{0,2})[ \t]*(인|명)(?![ \t]*(?:당|가구|분|실|용|조|팀|승|세대|칭|단지|원|번호|증|정|이상|이하|초과|미만|내외|마다))')
_IDENTITY=re.compile(r'^(?:의)?(?:이름|명의)(?:(?:으)?로|를|에|만|가|의|$)')
def participant(m):
    after=''.join(m.string[m.end():m.end()+22].split())
    if _IDENTITY.match(after):
        return 'named-only' if re.match(r'^(?:의)?(?:이름|명의)(?:(?:으)?로)?만',after) else 'named'
    if re.match('^(?:이|가|은|는)(?!상|하|하나|내|라|고|면|어|어야)',after):return 'actor'
    if after.startswith('만') and not re.match('^만(?:원|에|큼)',after):return 'only'
    return ''
def people(s):
    rows=[]
    for m in _COUNT.finditer(s):
        typ=participant(m)
        if not typ:continue
        name='대표자' if m[1]=='대표'else m[1]
        rows.append((m,(name,m[2],typ)))
    return rows

_ACTOR=re.compile('보호자|학부모|부모|학생|영아|성인|어린이|청소년|신청인|대리인|인솔자|참여자|환자|가족|자녀|배우자|아동|장애인|회원')
def age_owner(s,start):
    # No role may migrate from a beneficiary to a guardian. Use only the
    # immediate noun phrase and do not infer an actor from a later line.
    prefix=re.split('[|:：\\n.\\u2029]',s[max(0,start-34):start])[-1]
    a=list(_ACTOR.finditer(prefix))
    return a[-1][0]if a and len(prefix)-a[-1].end()<=9 else None

def equivalent(source,answer):
    """Only full, unambiguous same-role witnesses may supply a missing unit."""
    changes=[]
    bounds=list(_AGE.finditer(source))
    if len(bounds)==1 and not re.search(r'(?:별도|제외|아님|아니|아닌|아닙|아닐|미만일 때는 안|미만인 경우에는 안)',source+answer):
        m=bounds[0];a,b,cmp=m.groups()
        out=list(_OUT.finditer(answer))
        if (len(out)==1 and age_owner(answer,out[0].start())==age_owner(source,m.start()) and out[0].groups()==(a,'이상',b,cmp) and 0<int(a)<int(b)<=125 and
            not _NONAGE.search(source[max(0,m.start()-15):m.start()]) and
            not re.search(r'(?<!\d)\d{1,3}[ \t]*세(?!대|금|부|액|목)',source[:m.start()]+source[m.end():]) and
            len(re.findall(r'(?<!\d)\d{1,3}[ \t]*세(?!대|금|부|액|목)',answer))==2):
            changes.append((m.end(1),m.start(2),'세 이상 '+'만 '*(bool(re.search('만',source[m.end(1):m.start(2)]))),'explicit_age_range'))
    if '인'in source and '명'in answer:
        src=people(source);dst=people(answer)
        for m,frame in src:
            if m[3]!='인' or re.search(r'\d+\s*명\s*(?:당|마다)\d+',answer):continue
            if sum(key[0]==frame[0] for _,key in src)!=1 or sum(key[0]==frame[0] for _,key in dst)!=1:continue
            if not any(n[3]=='명'and key==frame for n,key in dst):continue
            # An applicant, companion and representative are different people.
            # Reject a second use of that count in any other position.
            if len(re.findall(r'(?<!\d)'+m[2]+r'\s*명(?!당|칭|단)',answer))!=1:continue
            changes.append((m.start(3),m.end(3),'명','same_actor_and_count'))
    out=source
    for i,j,repl,_ in reversed(sorted(changes)):out=out[:i]+repl+out[j:]
    return out,[kind for *_,kind in changes]

def capture(guide,targets,book,v):
    """Retain the exact reviewed version. An old rejected draft is never a vote."""
    import retained_actions as history
    from collections import defaultdict
    byid=defaultdict(list)
    for p in (v.get('corrections')or[]):
        if isinstance(p,dict) and type(p.get('n'))==int:byid[p['n']].append(p.get('line'))
    records=[]
    for x in targets:
        n=x.get('n');start=x.get('line')or{}
        state=(v.get('decisions')or{}).get(str(n))
        if state=='correct' and len(byid[n])==1:
            approved=byid[n][0]
        elif state=='keep'and n not in byid:
            approved=start
        else:continue
        if not isinstance(approved,dict)or not isinstance(start,dict):continue
        ids=approved.get('ids')
        if (not ids or not isinstance(ids,list)or len(ids)>8 or not isinstance(start.get('ids'),list)
           or not all(type(i)==int and i in book.labels for i in ids+start['ids'])
           or len(set(ids))!=len(ids)or set(ids)!=set(start['ids'])):continue
        if not all(isinstance(d.get('t'),str) and 7<len(d['t'])<=300 for d in [approved,start]):continue
        evidence='\u2029'.join(book.labels[i] for i in sorted(ids))
        if len(evidence)>2800:continue
        a,points=equivalent(evidence,approved['t'])
        if not points or (a,points)!=equivalent(evidence,start['t']):continue
        item=dict(n=n,role=approved['role'],t=approved['t'],ids=list(ids),first=state,issues=points)
        item['hash']=history.seal(item,book.labels)
        records.append(item)
    if records:guide['reviewed_notation']=records

def keep(guide,lines,units,keys,core):
    """Append only an unreached, positively reviewed action.
    This is downstream of the frozen edit and proof. Action candidates
    sharing evidence with a conflicting live rule do not override it.
    """
    import retained_actions as history,added_value,printed_subject
    from reading_sources import AddressBook
    if not lines or not guide.get('reviewed_notation'):return lines,[]
    ks,data=core.sources(units)
    if ks!=keys:return lines,[]
    book=AddressBook(units,keys,data,[])
    seen={a['n']:a for a in guide.get('action_history')or[]}
    refs=lambda v:[p['id']for p in v['spans']]
    positions={k:i for i,k in enumerate(keys)}
    out=list(lines);log=[]
    for opt in guide['reviewed_notation']:
        n=opt['n']
        record=dict(n=n,state='unconfirmed');log.append(record)
        start=seen.get(n)
        if (not start or opt.get('first') not in ('keep','correct')or start.get('first')not in ('adopt','add','keep','correct')
            or guide.get('votes',{}).get(str(n))!=opt['first']
            or not all(i in book.labels for i in opt['ids']+start['ids'])
            or set(start['ids'])!=set(opt['ids'])
            or not all(a.get('hash')==history.seal(a,book.labels) for a in [opt,start])):continue
        ev='\u2029'.join(book.labels[i]for i in sorted(opt['ids']))
        normalized,reason=equivalent(ev,opt['t'])
        if not reason or reason!=opt['issues']or (normalized,reason)!=equivalent(ev,start['t']):continue
        line=book.convert(opt)
        raw,bad=core.inspect(line,keys,units)
        if raw or 'quantity_mismatch' not in bad or set(bad)-{'quantity_mismatch','boundary'}:
            record['state']='not_just_a_unit';continue
        record['before']=bad
        row,bad=core.inspect(line,keys,units,paired_notation=True)
        if not row or bad:
            record['state']='failed_validation';continue
        evidence=set(refs(row))
        if (not evidence or not {keys[s['i']-1]for s in line['support']}<=evidence
            or any(units[k].get('ocr') or units[k].get('table_cells') or units[k].get('source_quality')
            or units[k].get('unresolved_columns') or units[k].get('diagram_context') for k in evidence)
            or len(printed_subject.roots(evidence,units))>1):
            record['state']='uncertain_layout';continue
        # Require an originally unmatched piece of evidence. A fully
        # referenced case may already carry different, active conditions.
        covered=set(k for z in out for k in refs(z))
        gap=evidence-covered
        if not gap or not any(equivalent(p['quote'],row['text'])[1]for p in row['spans']if p['id']in gap):
            record['state']='already_linked';continue
        if any(added_value.tight(row['text'])in added_value.tight(t['text'])for t in out):
            record['state']='already_stated';continue
        if any(equivalent(ev,t['text'])[1]for t in out):
            record['state']='related_rule';continue
        # If a complete sentence outside the missing rule already exists,
        # keep the previous wording and evidence. Only separate sentences
        # bound to their own printed passage may remain.
        row=trim(row,core,keys,units,covered,out)
        if not row:
            record['state']='cannot_separate';continue
        # Adjacent to its topic. Never split an anaphoric pair.
        first=min(positions[k]for k in refs(row))
        at=len(out)
        for i,prev in enumerate(out):
            if prev.get('when_needed') or prev['role']=='문의':
                at=i;break
            if (i or prev['role'] not in ('대상','내용','개요','지원 내용')) and min(positions[k]for k in refs(prev))>first and not history._NO_BEGIN.search(prev['text']):
                at=i;break
        out.insert(at,dict(row,notation_proof=reason))
        record.update(state='applied',proof=reason,ids=refs(row))
    return out,log

def trim(row,core,keys,units,covered,visible):
    """No partial deletion. Checked sentence boundaries with disjoint support only."""
    import added_value
    refs=row['spans'];used=[v for v in refs if v['id']in covered]
    if not used:return row
    remain=[v for v in refs if v['id']not in covered]
    a='\n'.join(z['quote']for z in remain);b='\n'.join(z['quote'] for z in used)
    if not a or not b:return
    parts=re.split(r'(?<=[요다][.])\s+',row['text'])
    if len(parts)<2:
        # One whole audited claim may connect a new range with a known
        # place or method. Keep every reference, not only the unmatched one.
        # Do not turn an overlapping numerical restriction into a new one.
        if added_value.numbers(b) or added_value.signals(b):return
        return row
    groups=[[],[]]
    def terms(t):
        return added_value.grams(added_value.tight(t))
    old,new=terms(b),terms(a)
    for t in parts:
        if len(t)<7 or re.match('다만|또는|이에|이때|하지만|그러나|그리고|또한|그 경우',t):return
        w=terms(t)
        left=len(w&(old-new));right=len(w&(new-old))
        if max(left,right)<5 or min(left,right)*5>max(left,right):return
        groups[int(left>right)].append(t)
    if not all(groups):return
    def check(parts,spans,typed):
        text=' '.join(parts)
        if typed!=bool(equivalent('\n'.join(z['quote']for z in spans),text)[1]):return
        line=dict(t=text,role=row['role'],support=[dict(i=keys.index(s['id'])+1,q=s['quote'])for s in spans])
        r,why=core.inspect(line,keys,units,paired_notation=typed)
        if not r or why or r['text']!=text or set(s['id']for s in r['spans'])!=set(s['id']for s in spans):return
        return r
    if not check(groups[1],used,False):return
    # A shared source does not by itself prove that a clause survived.
    # Require the full set of references on ONE previous entry, along with
    # body of the clause, its quantities, limitations and obligations.
    existing=[v['text']for v in visible if {s['id']for s in used}<={s['id']for s in v['spans']}]
    other=' '.join(groups[1])
    if not any(added_value.numbers(other)<=added_value.numbers(t)
        and added_value.signals(other)<=added_value.signals(t)
        and (added_value.repeated(other,b,[t]) or added_value.overlap(other,[t])>=.6)
        and not re.search('경우가 아니|해도 돼|하지 않아도|받지 않아|할 필요가 없|없어도|안 받아도|달라도',t)
        for t in existing):return
    return check(groups[0],remain,True)
