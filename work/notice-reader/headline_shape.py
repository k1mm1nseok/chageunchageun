"""Repair a cut-off headline from the physical cover, never a file name.

The layout must agree with native text in the same paragraph of page 1.
Every extension passes the ordinary title and exact-span validation.
"""
from statistics import median
import re,math
def norm(t):return ''.join(t.split())
def clean(t):return ' '.join(t.split())
def physical(u,allow_panel=False,pg=1):
    col=u.get('column')
    if col and (not allow_panel or not isinstance(col,int)):return []
    if u.get('page')!=pg or any(u.get(x)for x in ('source_quality','ocr','parent_id','table_cells',
        'ambiguous_panel','unresolved_columns','reading_order_inferred','diagram_context')):return []
    out=[]
    for line in u.get('layout_evidence',[]):
        if (col or line.get('panel_number')) and col!=line.get('panel_number'):continue
        if any(line.get(f)for f in ('origin','parallel_segments','reading_order_inferred')):continue
        t=line.get('text');b=line.get('bbox')
        if not isinstance(t,str) or not norm(t) or norm(t)not in norm(u.get('text','')):continue
        if not b or len(b)!=4 or not all(isinstance(x,(int,float)) and math.isfinite(x) for x in b):continue
        if b[2]<=b[0] or b[3]-b[1]<4:continue
        out.append((clean(t),*b,b[3]-b[1]))
    return out

def share_column(a,b):
    return min(a[3],b[3])>max(a[1],b[1]) and -.18*min(a[5],b[5])<b[2]-a[4]<max(a[5],b[5])*1.36

def _complete(s,rows):
    if not rows or norm(s)!=norm(''.join(x[0]for x in rows)):return False
    if max(x[5]for x in rows)>min(x[5]for x in rows)*1.27:return False
    return all(share_column(a,b)for a,b in zip(rows,rows[1:]))

_END=re.compile(r'(?:지원금|신청서류|신청서|지원사업|안내문|안내|일정표|시간표|통행제한|공모전|사업|공모|채용|공고|모집|프로그램|운영계획|공급계획|이용수칙|행동요령|서비스|신청안내|수거|접수)$')
_OWNER=re.compile(r'(?:도서관|회관|공단|본부|지원단|체육관|문화원|사업소|센[터타]|[대학초중고]교|재단|주차장|체육시설|경기장|수련관|복지관|미술관|박물관|공연장|공원|교육관|기관|연수원|수영장|병원|관리소)$')
_ADJACENT=re.compile(r'(?:시설|대관|관람|이용|운영|신청|접수|이용자|회원|수강|이용자격|주차|대여|교육|대출)(?:안내문?|수칙|요령|계획|신청서|신청방법|방법|일정|모집|모집공고)$')
_GENERIC=re.compile('신청서|신청양식|결과안내|시간표|조회방법|안내문|이용안내|신청안내|이용수칙|보도자료|신청서류|회원모집|이용기간|제출서류|사업개요|방문수거')
def restore(candidate,keys,units,core):
    if not keys or candidate and candidate.get('multiple'):return
    improved=front(candidate,keys,units,core)
    if improved:return improved
    first=[units[k]for k in keys[:15]]
    layouts=[physical(u)for u in first]
    values=[z[-1]for a in layouts for z in a]
    if len(values)<3:return
    base=median(values)
    def test(pairs):
        check=core.title_from([dict(i=j+1,q=q)for j,q in pairs],keys,units)
        if check and norm(check['text'])==norm(''.join(q for j,q in pairs)):
            return check
    if candidate:
        spans=candidate.get('spans') or []
        if len(spans)!=1 or spans[0].get('id')not in keys[:6]:return
        i=keys.index(spans[0]['id']);rows=layouts[i]
        t=candidate['text'];name=norm(t)
        raw=clean(first[i]['text']);s=norm(raw)
        if not rows or name not in s or len(name)<5:return
        # A stand-alone year directly above a large title. It may not
        # be a year inside a transaction, running date or publication line.
        if i==1 and s==name and _END.search(name) and not re.search(r'\d|[.:]',s) and len(name)>=8:
            yr=clean(first[0]['text']);prior=layouts[0]
            if (re.fullmatch(r'(?:19|20)\d\d(?:년도|년)?',yr) and len(prior)==1 and norm(prior[0][0])==norm(yr)
                and _complete(raw,rows) and share_column(prior[0],rows[0]) and (rows[0][5]>=base*1.25 or len(values)<=4 and rows[0][5]>=30 and prior[0][5]>=18)
                and prior[0][5]>=min(base,rows[0][5]*.45) and prior[0][1]>=rows[0][1] and prior[0][3]<=rows[0][3]):
                return test([(0,yr),(1,t)])
        # An organisation alone may have lost an immediately adjacent
        # prominent subject; do not attach its body, a list or another owner.
        if i<2 and i+1<len(first) and name==s and _OWNER.search(name) and _complete(raw,rows):
            after=layouts[i+1]
            if after and _ADJACENT.fullmatch(norm(after[0][0])) and norm(first[i+1]['text']).startswith(norm(after[0][0])) and rows[0][5]>base*1.25 and after[0][5]>base*1.12:
                if 0<after[0][2]-rows[-1][4]<1.22*rows[-1][5]:
                    return test([(i,t),(i+1,after[0][0])])
        # A single large, centred, multiline headline may end in a verb.
        # All of its words must be printed, including any explicit date.
        if (len(name)>=7 and 14<=len(s)<=104 and name!=s and len(s)-len(name)>3
            and not re.fullmatch(re.escape(name)+r'[(（][A-Za-z,./&-]+[)）]',s)
            and 2<=len(rows)<=6 and _complete(raw,rows) and min(r[5]for r in rows)>base*1.22
            and re.search('됩니다|실시|변경|시행|확대|합니다|시작|도입|추진|선정|강화|운영|지급|활용|모집|제공|지원|공고|안내|신청',s)
            and not re.search(r'[\n:：☏□■●▷◈※○①▣★]|https?://|문의|(?:다|요)[.]|보도자료|별지|기자|작성요령|전화|보도시점',raw.rstrip('.'))
            and not re.search(r'[※▲▼◀▶]|[.!?]\s*[가-힣]',raw)
            and max((r[1]+r[3])/2 for r in rows)-min((r[1]+r[3])/2 for r in rows)<rows[0][5]*1.25):
            return test([(i,raw)])
        return
    # When the API failed to provide a usable title, a prominent physical
    # title may still stand alone. Never promote a generic subheading.
    choices=[]
    for i,parts in enumerate(layouts[:5]):
        if not parts:continue
        text=first[i]['text'];label=parts[0][0];k=norm(label)
        if not norm(text).startswith(k) or not 6<=len(k)<=52 or not _END.search(k) or _GENERIC.fullmatch(k):continue
        if re.search('[※■☏:：·●■▷①]|채용인원|유의사항|신청방법|제출방법|목차|제출서류|이용방법|접수기간|기타사항|담당자',k):continue
        if len(parts)>1 and (len(parts[1][0])>1 and parts[1][-1]>=parts[0][-1]*.85):continue
        if parts[0][-1]<base*1.38:continue
        choices.append((i,label))
    if len(choices)==1:return test(choices)

# Look at the first lines of *each* panel. A folded leaflet and a
# two-sided information sheet can put the front next to the back.
_PERIOD=re.compile(r'^(?:19|20)\d\d(?:년(?:도)?|학년도)(?:(?:0?[1-9]|1[0-2])월|[상하]반기|\d학기)?')
_PRINT_END=re.compile(r'(?:(?:추가|변경|수정|참여|입주자|모집|시행|사업|선정|결과|참가자|지원|신청|수강생|공모|운영|접수|변경사항|이용자|참여자){0,3}(?:공고문?|모집|공모|안내문?|계획))$')
_SUB=re.compile(r'^\s*[-–―]\s*([가-힣A-Za-z0-9·ㆍ() /]{3,43}(?:요청|협조|공고|모집|안내|신청|시행|중단|변경|발급|배포|연장|운영|개최))\s*[-–―]\s*$')
_WRAP=re.compile(r'^(?:『([^』]{4,60})』|「([^」]{4,60})」|《([^》]{4,60})》|〈([^〉]{4,60})〉)\s*(\S.{1,20})$')
_ISSUER=re.compile(r'([가-힣A-Za-z0-9㈜]{3,42})공고제\d{2,4}[-–]\d+호')
def _front_rows(keys,units):
    for j,k in enumerate(keys):
        u=units[k];p=u.get('page')
        if p not in (1,2):continue
        parts=physical(u,True,p)
        if not parts:continue
        r=parts[0]
        if not norm(u['text']).startswith(norm(r[0])):continue
        yield j,p,u.get('column'),r
def front(candidate,keys,units,core):
    if not keys or candidate and (candidate.get('multiple') or any(s['page']!=1 for s in candidate.get('spans',[]))):return
    name=norm((candidate or {}).get('text',''))
    def accept(pairs):
        v=core.title_from([dict(i=j+1,q=q)for j,q in pairs],keys,units)
        if not v or len(v['spans'])!=len(pairs):return
        if norm(v['text'])==name or norm(v['text'])!=norm(''.join(s[1]for s in pairs)):return
        if any(q['id']!=keys[j] or q['page']!=1 or norm(q['quote'])!=norm(s)for (j,s),q in zip(pairs,v['spans'])):return
        return v
    rows=list(_front_rows(keys,units))
    first={j:r for j,p,col,r in rows if p==1}
    if not first:return
    heights=[v[5]for k in keys if units[k].get('page')==1 for v in physical(units[k],True)]
    if len(heights)<3:return
    base=median(heights)
    def aligned(j,k):
        if k not in first or j not in first:return False
        r=first[j];s=first[k]
        return (units[keys[k]].get('column')==units[keys[j]].get('column')
            and share_column(r,s) and abs(r[1]+r[3]-s[1]-s[3])<1.8*min(r[5],s[5])
            and .77*r[5]<=s[5]<=1.28*r[5])
    for j,r in first.items():
        if j>=4 or r[2]>155:continue
        t=norm(r[0]);name_match=bool(name and name==t)
        # The functional suffix outside quotation marks matters: an
        # application notice and its programme have different purposes.
        wrap=_WRAP.fullmatch(r[0])
        if wrap and r[5]>1.15*base:
            subject=next(x for x in wrap.groups()if x)
            tail=wrap.group(5)
            if _PRINT_END.fullmatch(norm(tail)) and (not name or name in (norm(subject),t[:-len(norm(tail))])):
                return accept([(j,subject),(j,tail)])
        # Match the issuing line against its printed notice number. Neither
        # an author signature nor the date line can become a subject.
        if j and j-1 in first and j+1 in first and aligned(j,j+1):
            issuer=_ISSUER.fullmatch(norm(first[j-1][0]))
            after=first[j+1];plain=norm(after[0])
            if (issuer and t==issuer[1] and units[keys[j-1]].get('column')==units[keys[j]].get('column')
                 and r[5]>=1.2*base and r[5]>=1.22*first[j-1][5] and len(plain)<=46
                 and re.fullmatch(r'[가-힣A-Za-z0-9()·]{2,41}공고문?',plain)
                 and (not name or name in (t,plain,norm(first[j-1][0])))):
                return accept([(j,r[0]),(j+1,after[0])])
        if j+1 in first and (name_match or not name) and aligned(j,j+1):
            sub=_SUB.fullmatch(first[j+1][0])
            if (sub and len(t)>=6 and _END.search(t) and r[5]>=1.14*base and first[j+1][5]>=base
                and not re.search(r'[:：△●○■※]|\d{4}[./-]',t) and norm(sub[1])not in t):
                return accept([(j,r[0]),(j+1,sub[1])])
    covers={}
    for j,p,col,r in rows:
        if not col or r[2]>120:continue
        key=(p,col);line=(r[2],j,r)
        if key not in covers or line<covers[key]:covers[key]=line
    # A dated front next to an undated back must name the same facility
    # or programme. Never join headings of unrelated panels.
    dated=[]
    for (p,col),(_,j,r) in covers.items():
        if p!=1:continue
        t=norm(r[0]);period=_PERIOD.match(t)
        if not period or r[5]<1.45*base or not 9<=len(t)<=58:continue
        stem=re.fullmatch(r'(.{4,36}?)(?:프로그램|강좌|수강생|접수|참여자|시설|회원|이용)?(?:모집|이용안내|안내문?|모집공고)',t[period.end():])
        if not stem or not _OWNER.search(stem[1]):continue
        for (pg,c),(_,k,a)in covers.items():
            if pg!=1 or c==col or a[5]*1.12>r[5]:continue
            if not re.fullmatch(re.escape(stem[1])+r'(?:이용|수강|등록|접수|시설|회원)?안내문?',norm(a[0])):continue
            if name and name not in (norm(a[0]),t[period.end():],stem[1]):continue
            dated.append((j,r[0]))
    if len(dated)==1:return accept(dated)
    # When artwork hides the name, two independent, conspicuous subject
    # headers and an audience line must agree. No invented leaflet titles.
    if len({col for pg,col in covers if pg==1})<2:return
    subjects={}; expl=set();guides=[]
    for (p,col),(_,j,r)in covers.items():
        if p==1:
            m=re.fullmatch(r'([가-힣a-zA-Z0-9() ]{5,38}?)\s+(?:Q\s*&\s*A|자주\s*묻는\s*질문|문답)',r[0],re.I)
            if m and r[5]>=1.3*base:subjects[norm(m[1])]=(j,m[1],col)
            m=re.search(r'(?:^|\s)((?:[가-힣]{2,8}용)\s*(?:이용)?안내(?:자료|문|서)?)$',r[0])
            if m:guides.append((j,m[1],col))
        if p==2:
            m=re.fullmatch(r'(.{4,40}?)(?:이란|란|이란무엇인가요|란무엇인가요)[?？]',norm(r[0]))
            if m and r[5]>=base*1.28:expl.add(m[1])
    if len(subjects)==len(guides)==1:
        term=next(iter(subjects));j,s,c=subjects[term];k,label,col=guides[0]
        if (term in expl and c!=col and name in ('',term,norm(first[j][0]),norm(label))
            and any(units[v].get('page')==1 and units[v].get('column')==col and term in norm(units[v]['text'])for v in keys)):
            return accept([(j,s),(k,label)])
