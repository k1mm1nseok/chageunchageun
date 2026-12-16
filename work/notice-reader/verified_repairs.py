"""A repair may carry several independent claims.

Use exactly one verdict per assigned number. An address cannot be shared
by two independently released decisions. A new claim can only use an
originally assigned address plus evidence needed to qualify that claim.
Never treat an 'unclear' result, a crossed decision or a failed check as proof.
"""
from collections import Counter
import re

def schema(base,jobs):
    from service import obj,array,STRING
    common=base['properties'];item=common['fix']['items']['properties']['line']
    ref={'$ref':'#/$defs/line'}
    changes={};defs={}
    for job in jobs:
        if 'style'in job:
            changes[str(job['n'])]={'$ref':'#/$defs/style'}
            defs['style']={'anyOf':[obj({'wording':STRING}),{'type':'string','enum':['keep']}]}
        else:
            changes[str(job['n'])]={'$ref':'#/$defs/recheck'}
            defs['recheck']={'anyOf':[obj({'lines':dict(array(ref),minItems=1,maxItems=4)}),
                                      {'type':'string','enum':['unclear']}]}
            defs['line']=item
    fields={}
    if jobs:fields['answers']=obj(changes)
    if 'complete'in common:fields['complete']=common['complete']
    result=obj(fields)
    if defs:result['$defs']=defs
    return result

def instruction(repair):
    """Keep the format directions consistent with the response contract."""
    repair=repair.replace("edits에 쉬운 문장 t와 n만 담는다.","해당 번호에 {wording:쉬운 문장}을 적고, 고칠 필요가 없으면 keep.")
    repair=repair.replace("그 외에는 fix에 바로잡은 line과 직접 근거 ids를 넣는다. 단정이 어렵거나 근거가 맞지 않으면 unclear에 n을 넣는다.","사실 수정은 해당 번호에 {lines:[근거 ids가 있는 line]}으로 답하고, 출처나 뜻이 모호하면 unclear.")
    repair=repair.replace('fix에','lines에').replace('fix에서','lines에서')
    return repair+"""
targets 번호마다 answers에 한 번씩 답한다. style은 wording 또는 keep이다. read_again과 나머지 오류는 lines 또는 unclear다. 각 번호는 서로 독립적이다. 한 가지 조건이나 예외를 나눠 다른 말로 바꾸면 안 된다. 같은 조건을 함께 읽어야 하는 경우에는 같은 line 안에 짧은 문장으로 모두 적는다. 한 항목에 서로 다른 일이 모여 있었다면, 필요한 경우에만 서로 근거가 겹치지 않는 최대 4개 line으로 나눈다. 나눈 뒤에도 대상과 행동이 스스로 분명해야 한다. 각각 원래 번호에 배정된 근거를 최소 한 곳 포함하고, 그 설명과 관계있는 다른 근거도 함께 넣을 수 있다. 앞의 말 없이는 알 수 없는 '이 경우', '그때', '또한' 같은 표현으로 시작하지 마라. 한 문장에서 근거 둘이 충돌하면 무엇이 어디에 다르게 적혀 있는지 직접 밝히고 어느 쪽인지 단정하지 마라.
"""

def unpack(response,jobs,book):
    """Only the model's explicit tagged answer for a listed slot may pass."""
    if not isinstance(response,dict):return
    out=dict(edits=[],fix=[],unclear=[],complete=response.get('complete',[]))
    choices=response.get('answers',{})
    if not isinstance(choices,dict):return
    for task in jobs:
        n=task['n'];x=choices.get(str(n))
        if not isinstance(x,dict) or len(x)!=1:out['unclear'].append(n);continue
        if 'style'in task and isinstance(x.get('wording'),str):
            import sentence_window
            t=sentence_window.apply(task,x['wording'])
            if t:out['edits'].append(dict(n=n,t=t))
            else:out['unclear'].append(n)
            continue
        if ('style' not in task and isinstance(x.get('lines'),list)
            and 1<=len(x['lines'])<=4 and all(isinstance(a,dict) for a in x['lines'])):
            out['fix'].extend(dict(n=n,line=book.convert(a))for a in x['lines'])
        else:out['unclear'].append(n)
    return out

_RELATIVE=re.compile(r'^(?:그\s|위와\s|위\s|이때|그리고\s|그때|단[, ]|다만|또한|이\s*경우|이후에|그\s*밖|해당자|나머지|또는\s|이\s*금액|앞서|이에\s|이들|여기|해당\s*서류|후자|전자(?:는|와)|앞의|아래)')
_EXAMPLE=re.compile(r'(?:^|\n)\s*(?:※\s*)?[\[<\(【〈]*\s*(?:사례|예시|작성\s*예|예|계산\s*예|적용\s*예)\s*(?:[)）\]〉】.:：>]|[0-9])')
def example_prefix(line,units,keys):
    """Protect a worked example from becoming a general instruction.
    Look only for a literal example header or a distinctive actor/date
    jointly printed in a nearby example within the same scope."""
    if re.search('예를|예시|가령|사례',line['t']):return line
    for p in line.get('support',[]):
        n=p.get('i')
        if type(n)!=int or not 1<=n<=len(keys):continue
        u=units[keys[n-1]];q=p.get('q','')
        if _EXAMPLE.search(q):
            return dict(line,t='예를 들어, '+line['t'])
        if not re.search(r'\d{4}[.년]',q):continue
        for j in range(n-2,max(n-12,-1),-1):
            v=units[keys[j]]
            if any(v.get(k)!=u.get(k)for k in ('page','section_owner','column')):break
            if not _EXAMPLE.search(v.get('text','')):continue
            dates=re.findall(r'\d{4}[.년]\s*\d{1,2}[.월]\s*\d{1,2}',v['text'])
            tokens=set(x.rstrip('이가을를은는의로')for x in re.findall('[가-힣]{3,}',v['text']))
            if (any(z in q and z in line['t'] for z in dates)
                    and any(len(z)>=3 and z in q and z in line['t'] for z in tokens)):
                support=[dict(i=j+1,q=v['text'])]+line['support']
                return dict(line,t='예를 들어, '+line['t'],support=support)
            break
    return line

def independent(result,repair,jobs,keys,units,core):
    """Return singletons to the original verifier and verify multipart
    answers here. Never allow a failed part or duplicate identifier to
    promote a neighbouring unverified statement."""
    if not isinstance(repair,dict) or not isinstance(repair.get('fix'),list) or not isinstance(repair.get('unclear'),list):return
    rows=repair['fix']
    ns=Counter(x['n'] for x in rows if isinstance(x,dict)and type(x.get('n'))==int)
    denied=set(n for n in repair.get('unclear',[]) if type(n)==int)
    denied.update(x.get('n')for x in repair.get('edits',[])if isinstance(x,dict) and type(x.get('n'))==int)
    audit=[]
    for j in jobs:
        if 'original' not in j:continue
        n=j['n']
        if ns[n]<2 or ns[n]>4 or n in denied:continue
        pos=j['original'];orig={x.get('i')for x in j['line']['support']if isinstance(x,dict)}
        if not orig:continue
        parts=[x.get('line',{})for x in rows if isinstance(x,dict)and x.get('n')==n]
        if len(parts)!=ns[n]or not all(isinstance(x,dict) and isinstance(x.get('support'),list)for x in parts):continue
        roots=[{x.get('i')for x in line['support'] if isinstance(x,dict)}for line in parts]
        codes=Counter(k for labels in roots for k in labels)
        # Split only when each statement has its own domain. A shared
        # row could be one rule split into the default and an exception.
        # No choice between different answers to the same source.
        notes=[];added=[]
        for line,ids in zip(parts,roots):
            note={'sources':sorted(k for k in ids if type(k)==int),'state':'held'};notes.append(note)
            if not ids&orig:note['reason']='outside';continue
            if any(codes[k]>1 for k in ids):note['reason']='shared';continue
            if not isinstance(line.get('t'),str) or _RELATIVE.search(line['t'].strip()):note['reason']='dependent';continue
            line=example_prefix(line,units,keys)
            ok,bad=core.inspect(line,keys,units)
            if not ok:note['issues']=bad;continue
            # The verifier may add a title or geographic scope. The
            # submitted part must independently cite its assigned IDs.
            if not any(s['id'] in {keys[t-1]for t in ids&orig if type(t)==int and 1<=t<=len(keys)}for s in ok['spans']):continue
            if any(core.literal(old['text'])==core.literal(ok['text']) for old in result['lines']+added):
                note['state']='duplicate';continue
            added.append(dict(ok,review='restored',proposal=pos))
            note['state']='verified'
        ok=all(q['state']!='held' for q in notes)
        if ok:result['rejected']=[x for x in result['rejected']if x['n']!=pos]
        i=max(0,min(len(result['lines']),pos-1)) if pos>0 else len(result['lines'])
        result['lines'][i:i]=added
        audit.append(dict(n=n,slot=pos,details=notes,restored=len(added),complete=ok))
    if audit:
        result['multipart']=audit
        for a in audit:
            for r in result['corrections']:
                if r['n']==a['n']:
                    r['state']='restored'if a['complete']else 'partial' if a['restored']else 'unresolved'
        result['counts'].update(accepted=len(result['lines']),rejected=len(result['rejected']),
            restored=result['counts'].get('restored',0)+sum(a['restored'] for a in audit))
