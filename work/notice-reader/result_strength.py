"""Tie a consequence to its own conditional clause, not another warning.

Only correct a modal verb when the original's local predicate and an
independently approved body clause agree. A condition heading, examples,
unqualified nouns, overlapping programme scopes and mixed outcomes cannot
serve as a witness. Source links and the remainder of the line stay fixed.
"""
import re
from companion_rules import plain
from collections import defaultdict

def tight(s):return re.sub(r'\s+','',s)
# Each risk subject remains part of the predicate. Selection and later
# revocation are distinct decisions. A later 'may be fined' is immaterial.
_BOUND=r'(?=$|[)]|[,.!?:※＊•▷○■□▶◆]|및|하고|하거나|하고자|됨|한다|됩니다|되며|됩니다만|됩니다|처리됨|처리합니다|처리됩니다)'
# restrict to complete relative clauses and explicit condition markers
_COND=re.compile(r'(?:경우에는?|경우에도|경우|발견시|확인시|적발시|미제출시|미첨부시|불일치시|위반시|미준수시|미등록시|미납시|없을때|하지않으면|한때에는|확인되면|발견되면|제출하면|어기면|인경우)[,:]?(?:(?:별도(?:의)?(?:안내|통지|통보)없이|즉시|자동(?:으로)?|사전(?:안내|통지|통보)없이|해당|심사에서|서류심사(?:에서)?)){0,3}$')
_CUE=(
 r'위조|위변조|변조',r'허위|거짓|사실과다르|사실이아니|사실과달',r'경력|이력서',r'신체검사|건강검진',
 r'기한|정한날|마감|기간안|제때',r'미첨부|누락|빠뜨|빠지|빼먹|첨부하지|첨부안',
 r'미제출|제출하지|내지않|안내면|제출안',r'미납|납부하지|돈을내지않',r'표절|도용',
 r'중복|여러번|두번|동시',r'미등록|등록하지',r'위반|어길|어기|미준수|지키지',
 r'불분명|부정확|불명확|명확하지|확인불가|확인할수없',r'신분증|자격증|증명서',r'부적합|적합하지|적합하지않',
 r'제출기준|출품기준|출품규격|규격',r'연락두절|연락이되지|연락이안')
def cues(s):
    s=re.sub('[ㆍ·∙․]','',tight(s))
    return {i for i,pattern in enumerate(_CUE)if re.search(pattern,s)}
_SUSPECT=re.compile('예시|사례|예정|가능성|제안|추진|계획|검토|협의|예고|가정|추후|개별판단|원칙적으로|상황에따라|권고|재량|이의신청|제한될수|경우에따라')
_PRED=re.compile(r'(?P<action>미선정|탈락|실격|(?:합격|입학|채용|선발|선정|수상|등록|당첨|지원|참가|신청|접수|자격)(?:이|가)?\s*취소|선정되지\s*않)(?P<mode>될\s*수\s*있|할\s*수\s*있|을\s*수\s*있|돼|됐|해|아|아요|되며|되니|됩니다|됩니다만|처리돼|합니다|습니다|하고|되고)(?P<tail>어요|습니다|고|으니|으며|요|다|지만|)(?=$|[,.!?\s])')
def key(m):
    k=tight(m['action'])
    if k=='선정되지않':return '미선정'
    return re.sub(r'[이가]취소$','취소',k)
def source_pattern(k):
    if k=='미선정':return re.compile(r'미선정(?:처리)?(?:\([^()]{1,55}\))?')
    if k in ('탈락','실격'):return re.compile(k+'(?:처리)?')
    return re.compile(k[:-2]+'(?:이|가|을|를)?취소(?:처리)?')
def stated(k,quote,claim):
    s=tight(quote)
    if not cues(claim):return
    proof=[]
    for m in source_pattern(k).finditer(s):
        fragment=re.split(r'[•■□▷▶※○]|(?<=[다음함])\.',s[:m.start()])[-1][-210:]
        right=s[m.end():]
        if _SUSPECT.search(fragment[-75:]) or not _COND.search(fragment):return
        same=cues(claim)&cues(fragment)
        if not same or cues(claim)-cues(fragment):return
        enclosed=re.search(r'\((.*?)\)',m[0])
        if enclosed and not re.match(r'(?:이미)?선정(?:된)?(?:이후|후|뒤)',enclosed[1]):return
        if re.search(r'될수|할수|가능|검토|정도|협의|예정|중하나|또는|거나|등|여부|바람|제외|예외',m[0]):return
        if re.match(r'(?:될수있|할수있|가능(?:함|합니다)?(?:[,.]|$))',right):
            value='possible'
        elif re.match(r'(?:및|또는|하고자|거나|할경우|하더라도|요청|안내|되지않|불가|여부|가능|제외|후|시|예정|검토|대상|일수)',right):return
        elif re.match(_BOUND,right):
            if re.match(r'(?:함|한다|되며|됩니다|됨|처리)',right) and re.match(r'.{0,7}(?:않|없|아니|예정|불가|할수|될수)',right):return
            value='definite'
        else:return
        proof.append((value,same))
    if not proof or len(set(w for w,a in proof))!=1:return
    return proof[0][0],set.intersection(*(a for w,a in proof))
def forms(m):
    # Only full finite predicates. These alternatives do not include
    # "may NOT", "would", future speech, lists or indirect quotation.
    k=key(m);stem=m['action'];ending=tight(m['mode']+m['tail'])
    if ending in ('될수있어요','할수있어요','을수있어요','될수있고','할수있고','을수있고'):
        if k=='미선정':return ('possible','선정되지 않'+('고' if ending.endswith('고')else'아요'))
        verb=k in ('탈락','실격')
        if ending.endswith('고'):return ('possible',stem+('하고' if verb else '되고'))
        return ('possible',stem+('해요' if verb else '돼요'))
    if ending in ('돼요','해요','아요','됩니다','합니다','습니다','처리돼요','하고','되고','되며'):
        if k=='미선정':return ('definite','선정되지 않을 수 있어요')
        verb=k in ('탈락','실격')
        return ('definite',stem+('할' if verb else '될')+' 수 있어요')
def votes(line,keys,units):
    # Index only complete, verified and directly addressed readings.
    out=defaultdict(list)
    for item in line.get('items',[]):
        for c in item.get('clauses',[]):
            if c.get('state')!='generated'or not c.get('unit_evidence')or any(c.get(k) for k in
                   ('context_ids','missing_explanation','coverage_warning','confirmation','checks','typed','meaning_uncertainty','verification_failed','uncertain')):continue
            ids=c.get('fact_ids',[])
            if not ids or not all(i in units for i in ids):continue
            body=c.get('text','')
            for m in _PRED.finditer(body):
                if not (vote:=forms(m)):continue
                for i in ids:
                    if i not in keys or not plain(units[i]) or units[i].get('source')not in c.get('sources',[]):continue
                    if not source_pattern(key(m)).search(tight(units[i]['text'])):continue
                    if tight(units[i]['text']) not in tight(c['unit_evidence']):continue
                    start=re.split(r'[.!?]\s+|\n',body[:m.start()])[-1]
                    out[(i,key(m))].append((vote[0],cues(start)))
    return out
def visible_fragments(refs,units):
    # A line-wrapped heading beside a physical table cell is not a second
    # assertion of that cell. Require an isolated, byte-equivalent occurrence
    # in a boxed bullet, with one following header token and a new bullet.
    cells=[v for v in refs if units[v['id']].get('kind')=='layout_cell'and
            units[v['id']].get('bbox')and tight(v['quote'])in
            [tight(x)for x in re.split(r'(?=[•◆▷○])',units[v['id']]['text'])] and
            re.match(r'^\s*[•◆▷○]',v['quote']) and len(tight(v['quote']))>=11]
    if not cells:return refs
    def isolated(v):
        if units[v['id']].get('kind')!='text':return False
        body=tight(v['quote'])
        for w in cells:
            if (w['page'],w['ref'])!=(v['page'],v['ref']):continue
            sub=tight(w['quote'])
            if body.count(sub)!=1 or not re.search(re.escape(sub)+r'(?:사항|유의사항|비고|기준|내용|안내)?[•◆▷○]',body):continue
            if _PRED.search(body.replace(sub,'')) or re.search('취소|탈락|제외|미선정|실격|가능|예외|경우|불가|다만|제한',body.replace(sub,'')):continue
            return True
        return False
    return [v for v in refs if not isolated(v)]

def proposal(t,refs,support):
    options=[]
    for m in _PRED.finditer(t):
        if not (checked:=forms(m)):continue
        current,target=checked;k=key(m)
        if current=='definite' and not tight(m[0]).endswith(('해요','돼요','아요')):continue
        claim=re.split(r'[!?]\s*|\.\s+|\n',t[:m.start()])[-1][-190:]
        if not re.search(r'면|때|경우|확인|적발|발견',claim) or _SUSPECT.search(tight(claim)):continue
        if re.search(r'거나\s*$|또는\s*$|중 하나',claim[-14:])or re.search(r'(?:(?:취소|탈락|실격|미선정|제외|정지)(?:되)?거나|미선정되지|수 있|않을 수도|[‘「“])',claim):continue
        if re.match(r'\s*(?:등|라고|다면|따라|한|지만|수 있|수도|아니)',t[m.end():]):continue
        wanted='definite' if current=='possible'else'possible'
        agreeable=[]
        for z in refs:
            if not source_pattern(k).search(tight(z['quote'])):continue
            found=stated(k,z['quote'],claim)
            if not found or found[0]!=wanted:break
            testimony=support.get((z['id'],k),[])
            if not testimony or any(v!=wanted for v,_ in testimony)or not any(a&found[1]for _,a in testimony):break
            agreeable.append(z['id'])
        else:
            if agreeable:options.append((m,target,wanted,k,agreeable))
    if len(options)==1:
        m,target,wanted,k,ids=options[0]
        return t[:m.start()]+target+t[m.end():],dict(action=k,degree=wanted,witnesses=ids)
def apply(result,rows,units,keys,core):
    if not any(_PRED.search(x.get('text','')) for x in rows):return []
    witnesses=votes(result,set(keys),units)
    idx={k:i for i,k in enumerate(keys,1)};log=[]
    for row in rows:
        sp=row.get('spans')
        if not sp or any(row.get(k)for k in ('scope_disputed','subject_key','subject','printed_request','typed_fields','time_bands','table_rows','field_witness')):continue
        if any(z['id']not in idx or z.get('reading_origin')or not plain(units[z['id']]) for z in sp):continue
        old=row['text'];prop=proposal(old,visible_fragments(sp,units),witnesses)
        if not prop:continue
        new,meta=prop
        revised,reasons=core.inspect(dict(t=new,role=row['role'],support=[dict(i=idx[z['id']],q=z['quote'])for z in sp]),keys,units)
        if reasons or not revised or revised['text']!=new or revised['role']!=row['role']:continue
        if revised['spans']!=sp:continue
        row['text']=new
        log.append(dict(before=old,after=new,**meta))
    return log
