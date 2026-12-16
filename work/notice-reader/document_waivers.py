"""Directed links between a printed requirement and its printed waiver.

A waiver can live in a later row. Use a closed reading of a named document
in the same form and column. No implied rule from another program or RAG.
Keep unknown cases for normal semantic review.
"""
import re
from collections import defaultdict
def flat(t):return ''.join(t.split())
_GROUP=re.compile(r'(?P<parent>.*?:t\d+)r\d+$')
_COMMON=re.compile(r'(?:전체|공통|기본|필수|공통필수|신청자공통|모두|전원)(?:항목|서류|제출|사항|제출서류)?')
_NAME=re.compile(r'^[가-힣A-Za-z0-9 ]{1,23}?(?:확인서|증명서|신청서|내역서|사본|초본|등본|명세서|등록증|진단서|증명원|신고서|동의서|인증서|계약서|확인원|통지서|영수증|증서|증명)(?:\s*\([가-힣 ]{1,8}\))?$')
_EXTRA=re.compile(r'^(?:해당(?:하[는실])?자|해당자만|해당시|선택|추가|대체|조건부|해당하는경우)(?:만|서류|제출|시|제출서류)?$')
_MARK=re.compile(r'^(?:[①-⑳]|\d+[.)]|[가-하][.)]|[-○■□✔])\s*')
_TAIL=r'(?:제출(?:을)?(?:하지않음|불요|불필요|생략(?:가능)?|면제|하지않아도(?:됨|됩니다)|할필요(?:가)?없음)|제출(?:은|을)?생략할수있(?:음|습니다)|제출대상에서제외)[.]?$'
_CLAUSE=re.compile(r'^(?P<by>해당(?:서류|증명서)|이(?:서류|증명서)|상기서류|[가-힣()]{2,28}?)?(?:를|을)?제출(?:시|한경우|하면|할경우|했을때)(?:에는|에|,|는)?(?P<which>.+?)'+_TAIL)
_ITEM_END=re.compile(r'(?:을|를|은|는)$')
def _title(cell):
    lines=[v.strip()for v in cell.splitlines()if v.strip()]
    if not lines:return
    if len(lines)>1 and not all(re.fullmatch(r'[(（][^()0-9a-zA-Z]{2,27}[)）]',s)for s in lines[1:]):return
    s=' '.join(_MARK.sub('',lines[0]).split())
    if _NAME.fullmatch(s) and not re.search(r'또는|제외|불가|없|할경우|선택|미제출|한정|및',flat(s)):return s
def extract(units):
    clusters=defaultdict(list)
    for k,item in units.items():
        if item.get('kind')!='table_row' or any(item.get(w)for w in ('parent_id','source_quality','unresolved_columns','ocr')):continue
        col=item.get('table_cells')or{}
        values=col.get('cells')or[]
        headings=col.get('columns')or[]
        m=_GROUP.fullmatch(k)
        if not m or len(headings)!=len(values) or len(values)!=3:continue
        if any(not isinstance(v,str)for v in [*values,*headings]):continue
        if not any(re.search('서류|목록|증빙|준비물|제출물|첨부물|구비',flat(h))for h in headings):continue
        if not 1<=len(item['text'])<=360 or any(not flat(c) or flat(c)not in flat(item['text'])for c in values):continue
        if not re.search(r'비고|제출|발급|확인|참고|유의|안내|내용|사항|설명',flat(headings[-1])):continue
        clusters[(m['parent'],item['page'],item['source'],tuple(headings))].append((k,values))
    for group in clusters.values():
        names=defaultdict(list);extras=[]
        for k,c in group:
            d=flat(c[0]);common=_COMMON.fullmatch(d)
            if not (common or _EXTRA.fullmatch(d)):continue
            label=_title(c[1])
            if not label:continue
            if common:names[flat(label)].append((k,label))
            else:extras.append((k,label,c[2:]))
        for k,label,comments in extras:
            statements=[]
            if any(re.search(r'경우만|한함|한하여|한해서|단,|다만|제외|한정|불가|아니|대상자만|때만|의경우|유효기간',flat(c))for c in comments):continue
            for column in comments:
                for part in re.split(r'※|[●○■*]|(?<=\.)\s+',column):
                    m=_CLAUSE.fullmatch(flat(part))
                    if m:statements.append(m)
            if len(statements)!=1:continue
            m=statements[0]
            if not m['by'] or m['by']not in ('해당서류','해당증명서','이서류','이증명서','상기서류',flat(label)):continue
            listed=_ITEM_END.sub('',m['which'])
            # Match only if the ENTIRE remainder is a list of exact labels.
            candidates={a:q[0]for a,q in names.items()if len(q)==1}
            todo=[(listed,[])]
            solutions=[]
            while todo and len(todo)<28:
                rest,chosen=todo.pop()
                if len(chosen)>4:continue
                if rest in candidates and rest not in chosen:solutions.append(chosen+[rest])
                for name in candidates:
                    if not rest.startswith(name)or name in chosen:continue
                    sep=re.match(r'(?:과|와|,|및|ㆍ|·|하고|그리고)',rest[len(name):])
                    if sep:todo.append((rest[len(name)+sep.end():],chosen+[name]))
            if len(solutions)==1 and not todo:
                vals=solutions[0]
                if flat(label) not in vals:yield (k,label,[candidates[x]for x in vals])
def prompt(data,units,index,active):
    hints=[]
    for k,name,rel in extract(units):
        if k not in active or not index.get(k):continue
        targets=[index[i] for i,title in rel if i in active and index.get(i)]
        if len(targets)==len(rel):
            hints.append(dict(대신내는서류=index[k],내지않는서류=targets))
    if hints:data['공통서류의예외']=dict(근거=hints,유의='공통 제출 목록에도 내지 않아도 되는 예외가 있다. 어떤 서류를 내면 무엇을 내지 않아도 되는지 첫 안내와 한곳에 쓴다. 모두 내야 한다고 단정하지 않는다.')
_ALL=re.compile(r'^(?:모든|전체|모든\s*해당)\s*(?:신청인|신청자|사람|접수자|지원자|참여자|가구|학생|이용자|대상자)(?:는|은|가|이)(?:\s*모두)?\s*|^(?:누구나|신청자\s*모두|모두가|모두)\s+')
def tail(name,hard,soft):
    last=re.sub(r'\([^()]*\)$','',name).rstrip()[-1]
    return hard if (ord(last)-ord('가'))%28 else soft
def subjects(targets):
    return ''.join(x+(tail(x,'과 ','와 ') if j+1<len(targets) else tail(x,'은','는'))for j,x in enumerate(targets))
def _except_phrase(doc,targets):
    return doc+tail(doc,'을','를')+' 내면 '+subjects(targets)+' 내지 않아도 돼요.'
def _proof(conditions,initial):
    for sentence in re.split(r'(?<=[.?!])\s+|\n',initial):
        s=flat(sentence)
        for k,name,rel in conditions:
            if (flat(name) in s and all(flat(t)in s for _,t in rel)
                and re.search(r'내면|제출하면|낼때|냈으면|내는경우|제출할경우',s)
                and re.search(r'내지않아도|필요(?:가)?없|제출하지않아도|면제돼|안내도돼|안내셔도',s)):
                yield k
def reconcile(lines,units,keys,core):
    links=list(extract(units))
    if not links:return
    ix={k:i for i,k in enumerate(keys,1)}
    for j,v in enumerate(lines):
        if not v.get('text')or any(v.get(t)for t in ('nav_table','table','links','when_needed','safety_banner')):continue
        original=v['text']
        ids={r['id']for r in v['spans']}
        req=[q for q in links if q[0]not in ids and any(k in ids and flat(s)in flat(original) for k,s in q[2])]
        if not req or len(req)>4:continue
        if not re.search(r'내야|준비|제출|챙기|가져오',original):continue
        if re.search(r'다만|빼고|제외|면제|생략|내지않|대신|안내도|제출하지않|제출할필요없|필요하지않',flat(original)):continue
        if not all(k in ids and flat(s)in flat(original) for q in req for k,s in q[2]):continue
        if any(k not in ix for k in ids|{q[0]for q in req}):continue
        seen=set()
        for other in lines:
            seen.update(set(_proof(req,other['text']))&{a['id']for a in other['spans']})
        if any(flat(ref)in flat(original) and not any(key in ids for key,title in rel) for k,ref,rel in links if k in ids):continue
        def subject(m):
            v=m[0].strip()
            if v in ('누구나','모두','모두가'):return ''
            if v.endswith('모두') and v.startswith('신청자'):return '신청자는 '
            return re.sub(r'^(?:모든|전체)\s*|\s*모두$','',v)+' '
        prepared=_ALL.sub(subject,original)
        if prepared==original and len(seen)==len(req):continue
        if re.search('반드시|누구나|무조건|전부|모든신청|신청자모두',flat(prepared)):continue
        support=[dict(i=ix[a['id']],q=a['quote'])for a in v['spans']]+[dict(i=ix[k],q='@')for k,_,_ in req]
        clauses=[_except_phrase(doc,[s for _,s in rel])for k,doc,rel in req if k not in seen]
        if len(clauses)==len(req):
            new='기본적으로 '+prepared.rstrip()+' 다만 '+' '.join(clauses)
        elif len(seen)==len(req)and prepared!=original:
            # Statements already displayed with their own anchors. Do not
            # copy them or imply every reader must prepare a waived paper.
            base=re.sub(r'^(\S+(?:는|은|이|가) )?',lambda m:(m[0]or '')+'보통 ',prepared,count=1)
            docs=list(dict.fromkeys(name for _,_,r in req for key,name in r))
            split=re.search(r'(?<=[가-힣])[.](?=\s|$)',base)
            if not split or not all(flat(n) in flat(base[:split.end()])for n in docs):continue
            new=base[:split.end()]+' 이 중 '+subjects(docs)+' 경우에 따라 내지 않아도 돼요.'+base[split.end():]
        else:continue
        ref,errors=core.inspect(dict(t=new,role=v['role'],support=support),keys,units)
        if not errors and ref and ids.issubset({a['id']for a in ref['spans']}) and all(
                k in {a['id']for a in ref['spans']}for k,_,_ in req):
            lines[j]=dict(v,**ref,waiver_sources=[k for k,_,_ in req])

# Section headings are part of a claim too. A later exception row can
# qualify "everyone" even when the row itself has a heading of "common".
_BROAD_TITLE=re.compile(r'(?:모든(?:신청인|신청자|사람|접수자|지원자|참여자|학생|이용자|대상자)|전체(?:신청인|신청자|지원자|대상자)|(?:신청자|신청인|지원자|대상자)?(?:모두|전원)|누구나)(?:는|가|이|에게)?(?:필요한|내는|내야하는|준비해야하는|제출해야하는|제출하는|제출|공통|필수|구비)?서류$')
_DIRECT=re.compile(r'(?<!필요)(?:내야\s*(?:해요|합니다|돼요)|제출해야\s*(?:해요|합니다|돼요)|내세요|제출하세요|준비하세요|준비해야\s*(?:해요|합니다|돼요))[.]$')
def detail(rows,units):
    """Pair a single obligation with every *explicit*, same-table substitute.

    A reference used as context does not earn coverage for its row.
    Run this before compiling the ordinary source, fact and display checks.
    """
    exceptions=defaultdict(list);names={}
    for waiver,name,rel in extract(units):
        for key,target in rel:
            exceptions[key].append((waiver,name));names[key]=target
    if not exceptions:return []
    edits=[];rename=set()
    for row in rows:
        if len(row['ids'])!=1 or (key:=row['ids'][0]) not in exceptions:continue
        if row.get('details')or row.get('scope') or row.get('relation','plain')!='plain':continue
        links=exceptions[key];docs=[s for _,s in links]
        if len(set(map(flat,docs)))!=len(docs)or len(docs)>3:continue
        original=row['body']
        split=re.search(r'(?<=[가-힣])\.(?=\s|$)',original)
        if not split:continue
        first=original[:split.end()]
        if not _DIRECT.search(first)or flat(names[key])not in flat(first):continue
        if re.search(r'다만|예외|면제|않|생략|불필요|대신|사람만|경우|해야만|아닌|반드시|무조건|모두제출|이미|빼고|내면|오직|만내세요|제외|해당자',flat(original)):continue
        if any(flat(x) in flat(original)for x in docs):continue
        new=_ALL.sub('',first)
        new=re.sub('^(?:신청자|신청인|지원자|접수자)(?:는|은|이|가) +','',new)
        if re.search(r'전원|누구나|모든|신청자모두|모두가|담당자|대리인|(?:때|분|사람|만)은|[면시]에는',flat(new)):continue
        choice=(' 또는 '.join(docs) if len(docs)==1 else ', '.join(docs)+' 중 하나')
        sentence='다만 '+choice+tail(choice,'을','를')+' 내면 이 서류는 내지 않아도 돼요.'
        klist=[k for k,_ in links]
        body=('' if new.startswith(('기본적으로 ','보통 '))else '보통 ')+new+' '+sentence+original[split.end():]
        # Each supporting unit has the same page and the same original
        # passage. No waiver can be borrowed from a neighbouring programme.
        row['body']=body
        row['context']=list(dict.fromkeys([*row.get('context',[]),*klist]))
        edits.append(dict(target=key,except_if=klist))
        if _BROAD_TITLE.fullmatch(flat(row['heading'])):
            rename.add((row['heading'],units[key]['source']))
    for row in rows:
        if row['ids'] and all((row['heading'],units[k]['source']) in rename for k in row['ids']):
            row['heading']='기본 서류와 내지 않아도 되는 경우'
    return edits
