"""Title and neighbouring scope boundaries. All printed words are re-located."""
import re
from collections import defaultdict

def tight(t):return ''.join(t.split())
def space(t):return ' '.join(t.split())

OWNER=re.compile(r'^[가-힣A-Za-z ()·]{3,50}(?:센터|본부|부|과|지사|지부|원|회|공단|재단|관리단|교육청|기관|도서관|대학교|학교|연구소|구청|도청|시청|시|도|군|구|청)$')
HEADING=re.compile(r'(?:모집공고|채용공고|직원채용|근로자모집|수강생모집|채용안내|참여자모집공고|정기회원모집|채용계획공고|입주자모집공고)$')
SMALL=re.compile(r'^(?:제출서류|대상품목|대상자|붙임\d*|신청방법|신청기간|시간표|신청일시|문의처|관련서식|이용방법|신청대상|지원대상|목차|제출방법|접수방법|첨부서류|지원내용|사업내용|사업개요|유의사항|주의사항|신청절차|주요내용|기타안내|참고사항|안내문?|공고문?|보도자료|일정|접수기간|이용시간|확인사항|준비물|계속)$')
FORM_END=re.compile(r'(?:신청서|동의서|위임장|확약서|신고서|증명서|서약서|청구서|신청양식|확인서|작성예시)$')
def good(u):
    return u.get('page')==1 and not any(u.get(k)for k in ('table_cells','ocr','unresolved_columns','source_quality','diagram_context','ambiguous_panel'))
ROUTE_ID=re.compile(r'(?<![가-힣A-Za-z0-9\-])([가-힣A-Za-z]{0,5}\d{1,5}(?:-\d{1,4})?번\s*(?:버스|노선))(?=[가이는은을를의에와과,\s()]|$)')
def unique_transport(keys,units):
    found={}
    for i,k in enumerate(keys,1):
        u=units[k]
        if u.get('page')!=1 or u.get('source_quality') or u.get('diagram_context'):continue
        for m in ROUTE_ID.finditer(u['text']):
            found.setdefault(tight(m[1]),[]).append((i,m[1],u))
    if len(found)==1:
        group=next(iter(found.values()))
        for i,q,u in group:
            if (i<=5 and good(u) and len(u['text'])<=260 and
                re.search('운행|운영|노선|우회|정차|교통통제|버스이용',tight(u['text']))):
                return i,q

def improve(candidate,proposed,keys,units,core):
    """Prefer the strongest first-page title to a list of subheadings.
    No name lookup, generation or guessing a subject from the file name.
    Revalidate the verbatim spans by the same function as any headline.
    """
    first=[(i,units[k])for i,k in enumerate(keys[:12],1)if good(units[k])]
    def tested(chosen):
        try:return core.title_from([dict(i=i,q=q)for i,q in chosen],keys,units)
        except (TypeError,ValueError,IndexError):return None
    import heading_anchors
    exact=heading_anchors.full_title(first,candidate,tested,keys,units)
    if exact:return exact
    printed=printed_heading(keys,units,candidate,tested)
    if printed:return printed
    if not first:return candidate
    cover=owner_plus_subject(first,candidate,tested)
    if cover:return cover
    cover=front_matter(first,candidate,tested)
    if cover:return cover
    if not candidate:
        cover=short_cover(first,keys,units,tested)
        if cover:return cover
    covers=[(i,space(v['panel_heading'])) for i,v in first if v.get('panel_heading') and v['page']==1 and tight(v['panel_heading'])==tight(v['text'])]
    if len(covers)==1 and re.search(r'(?:매뉴얼|요령|수칙|안내|지침|안내문|신청서|공고|유의사항)$',tight(covers[0][1])):
        cover=tested(covers)
        if cover and (not candidate or tight(cover['text']) not in tight(candidate['text'])):return cover
    # A printed field label can be interleaved in the middle of its
    # multi-line value. Require the full value to occur identically inside
    # the same physical passage with JUST the label removed.
    values=[]
    for i,u in first:
        if u.get('kind')!='layout_cell' or not u.get('bbox'):continue
        q=u['text'].strip()
        if not 7<=len(q)<=118 or re.search(r'http|[\x00-\x08:：]|(?:합니다|입니다|바랍니다)\.?$',q):continue
        for j,v in first:
            if j==i or v.get('source')!=u['source'] or v.get('kind')!='text':continue
            old=v['text'];stripped=re.sub(r'(?m)^[ \t]*(?:공문\s*제목|제[ \t]*목|건[ \t]*명|문서[ \t]*명|공고[ \t]*명칭)[ \t]*[:：]?[ \t]*(?:\n|$)','',old)
            if old==stripped or tight(stripped)!=tight(q):continue
            if re.search('^(?:제목|건명|고시공고구분)$',tight(q)):continue
            title=re.sub(r'(?<=[가-힣])\s*\n\s*(?=[가-힣](?:[ ]|$))','',q)
            values.append((i,space(title)))
    if len(values)==1:
        val=tested(values)
        if val and (candidate is None or len(tight(candidate['text']))<len(tight(val['text'])) and not candidate.get('multiple')):return val
    # Bundled packages: an explicit first-line parent + one or more forms.
    source=proposed if isinstance(proposed,list) and all(isinstance(q,dict) and type(q.get('i'))==int and type(q.get('q'))==str for q in proposed) else []
    form=any(FORM_END.search(tight(s['q']))for s in source)
    if form:
        for i,u in first[:3]:
            top=space(u['text'].splitlines()[0])
            if len(top)>74 or not re.search(r'^.{3,}(?:신청서류|제출서류목록|신청양식모음|신청서식모음|구비서류안내|신청서식)(?:\([^)]{1,15}\))?$',tight(top)):continue
            if re.search(r'^\d+[.)]|[：:]|^(?:붙임|참고|별지)\s*\d+',top):continue
            docs=[(x['i'],x['q'])for x in source if i<x['i']<=8 and tight(x['q']).endswith('신청서') and len(tight(x['q']))>4]
            if len(docs)==1:
                v=tested([(i,top)]+docs)
                if v:return v
    if source and len(source)>1:
        # Distinct documents on other pages are never thrown away in
        # favour of a bare first-page title. Only generic headings go.
        remaining=[(s['i'],s['q']) for s in source if not SMALL.fullmatch(tight(s['q']))]
        if len(remaining)==1 and len(tight(remaining[0][1]))>=6:
            v=tested(remaining)
            if v and v['spans'][0]['page']==1:candidate=v
    richer=companions(first,candidate,tested)
    if richer:return richer
    if not candidate:return None
    if (not candidate.get('multiple') and len(candidate['spans'])<=3 and
            all(s['page']==1 and good(units[s['id']]) for s in candidate['spans']) and
            any(re.fullmatch(r'(?:임시)?(?:우회운행|우회안내|운행변경|운행안내|노선변경|운행중단|운행시간표|운행시간변경|단축운행)',tight(s['quote']))for s in candidate['spans'])
            and not re.search(r'\d+(?:번|호선)|버스|노선번호',candidate['text'])):
        hit=unique_transport(keys,units)
        if hit and len({s['id']for s in candidate['spans']}|{keys[hit[0]-1]})==1:
            found=tested([hit]+[(keys.index(s['id'])+1,s['quote'])for s in candidate['spans']])
            if found:return found
    if len(candidate['spans'])!=1 or candidate['spans'][0]['page']!=1:return candidate
    c=candidate['spans'][0];q=tight(c['quote'])
    p=keys.index(c['id'])+1
    container=units[c['id']]
    if not good(container):return candidate
    lines=[space(x)for x in container['text'].splitlines()if x.strip()]
    # A short label plus a complete, more specific form heading. Choose the
    # long one only when the shorter heading itself ends it verbatim.
    if FORM_END.search(q) and len(q)>=5:
        options=[(i,space(line))for i,u in first[:4] for line in u['text'].splitlines()[:2]
                 if len(q)+4<=len(tight(line))<=70 and tight(line).endswith(q) and not re.search(r'서식\d|공고\d|[【\[■:：]|주십시오|바랍니다',tight(line))]
        if len(options)==1 and options[0][0] in (p,p+1):
            i,full=options[0];prefix=tight(full)[:-len(q)]
            if len(prefix)<=36 and re.search('지원|대상|사업|사업자|참가|신청|비용|교육|사업비|서비스|모집|청구|환급|대출|등록',prefix):
                v=tested([(i,full)])
                if v:
                    readable=re.sub(r'(?<=\d)(세|년|학년)(이상|이하|미만|초과)',r'\1 \2 ',prefix)
                    readable=re.sub(r'(?<=[가-힣])(의료비|학비|교육비|지원사업|운영사업|사전신청|사업참여|참가신청|서비스신청)',r' \1',readable)
                    v['text']=space(readable+' '+candidate['text'])
                    return v
    if HEADING.search(q) and len(q)<=23:
        prev=''
        if len(lines)>1 and tight(lines[1])==q:prev=lines[0]
        if prev and OWNER.fullmatch(prev) and not re.search('위원장|공고|채용|경우|근무|접수|에서|할수|따라|모집',prev):
            v=tested([(p,prev+' '+c['quote'])])
            if v:return v
    if q in ('우회운행','임시우회운행','임시운행','운행안내','노선변경','운행변경','시간표변경','운행중단'):
        # Printed identifying route in the same paragraph. # and vehicle
        # must be a unit, not a phone number or a station code.
        route=re.findall(r'(?<![\d-])((?:[가-힣A-Za-z]{0,4})?\d{1,5}(?:-\d{1,3})?번\s*(?:버스|노선))(?=[가이가은는의을를 ]|$)',space(container['text']))
        if len(set(map(tight,route)))==1:
            v=tested([(p,route[0]),(p,c['quote'])])
            if v:return v
    return candidate

# Short companion lines count only when both strings can be projected
# back to physical first-page headings, independently, in the original.
_BULLET_OWNER=re.compile(r'^(?P<who>[가-힣 ()·]{2,46}?(?:시|군|구|도|본부|센터|사무소|공사|공단|원|학교|대학교|청|처|부|진흥원|재단|조합|회|연구소|위원회))\s*(?:채용|일반)?\s*공고\s*제?\s*\d{2,4}\s*[-–]\s*\d+\s*호\s*$')
def companions(first,candidate,tested):
    """Identifiers around a bare heading. No names from upload paths."""
    if not first or candidate and candidate.get('multiple'):return
    early=[(k,x)for k,x in first if k<=4 and x.get('kind')in ('text','section_heading','heading',None)]
    if not early:return
    current=tight(candidate['text'])if candidate else ''
    # A separate, parenthesised place next to the title of a form.
    if candidate and len(candidate.get('spans',[]))==1 and FORM_END.search(current):
        for k,u in early:
            parts=[s.strip()for s in u['text'].strip().splitlines() if s.strip()]
            if len(parts)!=2 or tight(parts[0])!=current:continue
            if not re.fullmatch(r'[(（][가-힣]{2,16}(?:시|도|군|구|청|시청|도청|구청|교육청|지사|지부)[)）]',parts[1]):continue
            return tested([(k,space(u['text']))])
    # Local public offices often print the organisation only in the
    # notice number. Use it only beside its own short recruitment title.
    if candidate and len(candidate.get('spans',[]))==1 and len(current)<=42:
        q=re.sub(r'[(（][^()（）]{1,16}[)）]$','',current)
        if HEADING.search(q):
            for (j,x),(k,v)in zip(early,early[1:]):
                if k!=j+1 or not tight(v['text']).startswith(current):continue
                m=_BULLET_OWNER.fullmatch(space(x['text']))
                if not m or tight(m['who'])in current:continue
                if re.search('채용|직원|공고|기간제|모집',m['who']):continue
                return tested([(j,m['who']),(k,candidate['spans'][0]['quote'])])
    # Title and limited subtitle printed as adjacent physical lines.
    # Never append an effective date, warning, phone or a second document.
    if not candidate or len(current)<=22:
        for (j,x),(k,v)in zip(early,early[1:]):
            if k!=j+1:continue
            a=space(x['text']); b=v['text'].splitlines()[0].strip()
            if not 4<=len(tight(a))<=39 or not 5<=len(tight(b))<=36:continue
            if current and current not in tight(a+b):continue
            if not re.fullmatch(r'[가-힣0-9·() ]+(?:시간표|일정표|운행표|안내도|노선도|배치도|대피도)',a):continue
            m=re.fullmatch(r'[-–—●▪□]?\s*([가-힣0-9 \-]{2,28}(?:변경|조정|개편|추가|신설|중단|폐지|정차|운행|이전|임시|휴무)(?:\s*안내)?)',b)
            if not m or not re.search('번|노선|호선|정류|기점|종점|시간|시각|일정|휴관|유지|연장|경로|배차|구간|운영|기간|일자',b):continue
            return tested([(j,a),(k,m[1].strip())])
    if candidate and current.endswith(('매뉴얼','사용법','이용방법','사용방법','접수방법')):
        # A repeated running title may not distinguish tasks in two user
        # manuals. Only add an explicitly labelled screen, not a menu path.
        labels=[];titles=[]
        for i,u in first:
            q=space(u['text'])
            if tight(q)==current:titles.append((i,q))
            m=re.fullmatch(r'(?:\d{1,2}[.)]\s*)?(?:화면|화면명|단계명|업무명|메뉴명)\s*[:：–—-]\s*([가-힣 A-Za-z0-9()]{3,38})',q)
            if m and not re.search('클릭|해주세요|선택하세요|누르세요|비밀번호|아이디',m[1]):
                labels.append((i,m[1].strip()))
        if len(titles)==1 and len(labels)==1 and tight(labels[0][1])not in current:
            return tested(titles+labels)

_BRACKET=('「」','『』','〈〉','《》','()','（）','[]','【】','“”')
def broken(t):
    return any(t.count(a)!=t.count(b)for a,b in _BRACKET)

def front_matter(first,candidate,tested):
    """Physical heading on the cover. Never synthesize a missing bracket
    or owner: recover the entire continuous printed area and re-align it.
    """
    text=candidate.get('text','') if candidate else ''
    if candidate and not broken(text):return
    for i,u in first[:3]:
        if i>3 or u.get('kind') not in ('text','section_heading','heading',None):continue
        raw=u['text'].strip()
        if not 7<=len(raw)<=144 or raw.count('\n')>2:continue
        stripped=re.sub(r'^\s*(?:[【\[(<〈]?\s*(?:붙임|별첨|붙 임|서식|첨부|별지)\s*제?\s*\d{0,3}\s*호?\s*[】\])>〉]?)\s*(?:[:：])?[ \t]*','',raw).strip()
        t=space(stripped)
        if not 7<=len(t)<=92 or broken(t) or SMALL.fullmatch(tight(t)):continue
        if re.search(r'[:：;]|[?]|[□■]|(?:한다|세요|입니다|함|다)\s*\.|귀하|수신|발신|문의처|담당자|[가-힣]@|www[.]|[.]{3}',t):continue
        if candidate:
            if len(tight(text))<5 or tight(text) not in tight(t):continue
        else:
            if not re.search(r'(?:신청서|동의서|도움말|신고서|예방수칙|행동요령|준수사항|자율점검표|점검표|안내문|작성요령|체크리스트|매뉴얼|확인서|이용약관|예정표|운행시간표|시간표|모집공고|모집공고문|모집계획|채용공고)$',tight(t)):continue
            if i!=1 or raw!=stripped and not stripped:continue
            if raw==stripped and len(stripped.splitlines())>1:continue
        fixed=tested([(i,stripped)])
        if fixed and not broken(fixed['text']):return fixed

def official_short_form(evidence,units,keys):
    """A spaced name on a formal form is a real heading even when short.
    An ordinary table header, nearby word, filename or caption is not."""
    if len(evidence)!=1:return
    z=evidence[0];k=z['id'];u=units[k];word=tight(z['quote'])
    if not re.fullmatch('[가-힣]{2}(?:장|서|증|표|서식)',word)or len(word)>3:return
    if word in ('신청서','공고장','안내서','첨부서','보고서','수신자','신청인','확인자','별지표','접수증') or not good(u):return
    if k not in keys[:5] or tight(u['text'].strip().partition('\n')[0]).strip('■□○●')!=word:return
    context=tight(' '.join(units[p]['text'] for p in keys[:32]if units[p].get('page')==1))
    if not re.search(r'별지(?:제)?[\d]+(?:호|서식)|제\d+호서식|별지서식|첨부서식',context[:111]):return
    if not re.search('서명|날인|또는인|서명인|인장',context)or not re.search('이름|성명|생년월일|신청인|신고인|위임인|주소|연락처|전화번호',context):return
    return word

def short_cover(first,keys,units,tested):
    for n,u in first[:5]:
        text=u['text'].strip().split('\n')[0].strip().strip('■□○●').strip()
        if re.fullmatch('[가-힣]{2}[장서증표]',tight(text)) and n<=5:
            if official_short_form([dict(id=keys[n-1],quote=text)],units,keys):
                v=tested([(n,text)])
                if v:return v

def owner_plus_subject(first,candidate,tested):
    """When the centre name and a printed topic are two adjacent headings,
    don't discard the topic and leave only an agency name."""
    if len(first)<2 or not candidate:return
    for (i,u),(j,v) in zip(first[:3],first[1:4]):
        if j!=i+1 or not u.get('text') or not v.get('text'):continue
        a=space(u['text']);b=space(v['text'].split('\n')[0])
        if not re.fullmatch(r'[가-힣A-Za-z 0-9]{2,35}(?:관|센터|도서관|체육관|미술관|박물관|장|공원|교육원|시설|수련원|수련관|회관|체험원|문화원|연수원|복지관|학습관|공단|학교)',a):continue
        if not re.fullmatch(r'(?:이용|강습|시설이용|예약|대관|수강신청|신청|이용자|관람|견학|참가|접수|교육|운영)(?:수칙|방법|안내|안내문|약관|유의사항)',tight(b)):continue
        if tight(candidate['text']) not in (tight(a),tight(b)):continue
        result=tested([(i,a),(j,b)])
        if result:return result

# Printed lines keep their own rectangles. A tall unit with mixed columns
# or a logo isn't by itself a headline. Use connected, native text lines
# with an explicit document type and locate every piece again in the text.
_TOP_END=re.compile(r'(?:안전수칙|수칙|안내문?|모집(?:공고)?|시간표|공고문?|신청서|사용설명서|신고서|운영계획|공지사항|변경내용|이용방법|교부신청서|회보|소식지|공보|통신문|가정통신문|지원계획|알림장|교육자료)$')
_ORG_JOIN=re.compile(r'^(?:[가-힣A-Za-z0-9]{2,33})(?:학습관|체육관|도서관|미술관|기념관|복지관|문화관|박물관|수련관|교육원|문화원|학교|대학교|센터|예술회관|전시관)$')
def display_form(text):
    if re.fullmatch(r'(?:[가-힣]\s+){2,}[가-힣]',text):return tight(text)
    return space(text)
def printed_heading(keys,units,candidate,tested):
    if candidate and candidate.get('multiple'):return
    refs=[]
    for i,k in enumerate(keys[:20],1):
        u=units[k]
        if u.get('page')!=1 or any(u.get(z)for z in ('column','table_cells','unresolved_columns','diagram_context','ambiguous_panel')):continue
        for v in u.get('layout_evidence',[]):
            if v.get('origin') or v.get('reading_order_inferred') or v.get('parallel_segments'):continue
            b=v.get('bbox');q=v.get('text')
            if not b or len(b)!=4 or not isinstance(q,str) or not q.strip() or not all(isinstance(z,(int,float))for z in b):continue
            if tight(q) not in tight(u['text']):continue
            if u.get('source_quality')and 'origin' in v:continue
            if b[3]<=b[1] or b[2]<=b[0]:continue
            refs.append((i,space(q),*b,b[3]-b[1]))
    if not refs:return
    # Repeated coordinates are overlap between extraction windows,
    # not multiple printed copies. Prefer the earliest complete anchor.
    blocks={}
    for row in refs:blocks.setdefault(tuple(row[1:]),row)
    refs=list(blocks.values())
    old=tight(candidate['text']) if candidate else ''
    # A native headline with page number / title number below it can be
    # missed when the generated quote also contains the subheading.
    ranks=sorted(v[-1] for v in refs)
    high=ranks[-1]
    if high<11:return
    rows=sorted([v for v in refs if v[-1]>=high*.52],key=lambda v:(v[3],v[2]))
    heads=[]
    for j,r in enumerate(rows):
        i,text,l,t,right,b,h=r
        plain=tight(text)
        if h<high*.82 or not _TOP_END.search(plain) or SMALL.fullmatch(plain) or broken(plain):continue
        if not 4<=len(plain)<=57 or re.search(r'[:：]|^(?:\d{1,2}[.)]|담당|관련법|별표)',plain):continue
        if j and any(t-v[3]>high*3.6 and v[-1]>=high*.82 for v in rows[:j]):continue
        if old and old not in plain and plain not in old:continue
        if j and h<15 and high<ranks[len(ranks)//2]*1.15:continue
        parts=[(i,display_form(text))]
        last=r
        for prev in reversed(rows[max(0,j-2):j]):
            left,top,height=prev[2],prev[3],prev[-1]
            aligned=abs(last[2]-left)<height*.92 or abs(last[2]+last[4]-left-prev[4])<1.45*height
            if not aligned or last[3]-prev[5]>height*.72 or last[3]-prev[5]<-height*.19:break
            v=tight(prev[1])
            if re.fullmatch(r'(?:19|20)\d\d(?:년|학년도)?',v):
                parts.insert(0,(prev[0],prev[1]));break
            if not re.fullmatch(r'[가-힣A-Za-z0-9]{2,16}',v) or height<high*.82 or SMALL.fullmatch(v)or _TOP_END.search(v) or re.search('년도|부터|까지|[니다요]$',v):break
            last=prev;parts.insert(0,(prev[0],display_form(prev[1])))
        # Issuing facility separated by a slogan below the dates. Require
        # a short title plus exactly one independent prominent facility.
        if len(parts)==1 and re.fullmatch(r'(?:(?:19|20)\d\d(?:년|학년도)?(?:[상하]반기)?|제?\d+기|제?\d+차|제?\d+학기|[봄여름가을겨울]학기|정기|신규|[상하]반기)+(?:수강생|교육생|참가자|회원|강사|이용자)모집',plain):
            org=[a for a in rows if _ORG_JOIN.fullmatch(tight(a[1])) and a[-1]>=high*.74 and a[0]<=6 and a[2]<right and a[4]>l]
            if len(org)==1:parts.insert(0,(org[0][0],display_form(org[0][1])))
        if re.search(r'회보|소식지|공보|통신문',plain)and len(parts)==1 and len(refs)<=8:
            site=[a for a in rows if 3<=len(tight(a[1]))<=8 and re.fullmatch(r'[가-힣]{2,7}(?:동|읍|면|군|구|리|시)',tight(a[1])) and a[3]>b]
            dates=[a for a in refs if re.fullmatch(r'20\d\d\.(?:0?[1-9]|1[012])\.(?:0?[1-9]|[12]\d|3[01])\.(?:\([월화수목금토일]\))?',tight(a[1]))]
            if len(site)==1 and len(dates)==1:
                parts=[(site[0][0],display_form(site[0][1]))]+parts+[(dates[0][0],dates[0][1])]
        if old and (len(old)>=len(tight(' '.join(a[1]for a in parts))) or len(parts)==1):continue
        if old and not all(x.get('page')==1 for x in candidate['spans']):continue
        if not old and not (high>=ranks[len(ranks)//2]*1.30 or (len(parts)>=2 and high>=20)):continue
        heads.append(parts)
    if len(heads)==1:
        v=tested(heads[0])
        if v:return v
