"""Confirm a subject and its qualifiers with literal source spans.

Support non-leading titles only on the same printed leaf or in a matching
contents entry. Never use a filename, an unrelated year, an example number
or an inferred expanded name. Preserve separate offsets around distractions.
"""
import re
from functools import lru_cache
def norm(x):return re.sub(r'\s+','',x)
def clean(t):return ' '.join(t.split())
def eligible(u):
    return u.get('kind','text')=='text' and not any(u.get(n) for n in ('ocr','parent_id','unresolved_columns','source_quality','unreadable_page','diagram_context','table_cells'))

@lru_cache(1)
def _banner_re():
    return re.compile(r'((?:19|20)\d{2})\s*\n([가-힣]{1,5}(?:\s*\n\s*[가-힣]{1,5}){0,4})\s*\n([0-9][0-9 \t-]{7,52}[0-9])\s*\n\s*([가-힣]{1,6})')
def split_banner(text):
    if len(text)>91 or '\n' not in text:return
    m=_banner_re().fullmatch(text.strip())
    if not m:return
    if not re.fullmatch(r'(?:\d{3,4}-){2,3}\d{3,4}',norm(m[3])):return
    head=norm(m[2]);end=m[4]
    if len(head)+len(end)<4 or end in ('일자','번호','일시','안내','예시','기관','성명'):return
    return m[1],head,end
def find_banner(keys,units):
    # Only one coherent, repeated name is accepted. Neither the display nor
    # its evidence ever includes the number printed on the example image.
    opts=[]
    for i,k in enumerate(keys[:80]):
        u=units[k]
        if u['page']!=1:break
        if not eligible(u) or not (parts:=split_banner(u['text'])):continue
        yr,left,right=parts;name=left+right
        other=[v for v in keys[:80] if v!=k and units[v]['page']==1 and eligible(units[v]) and name in norm(units[v]['text'])]
        if len(other)<2 or not any(re.search(r'\b'+name+r'(?:은|는|이|가|를|을|의|로|에서|\s|$)',clean(units[t]['text'])) for t in other):continue
        refs=[(i+1,yr+' '+left),(i+1,right)]
        y=yr+' '+name
        if i+1<len(keys):
            tag=units[keys[i+1]];subtitle=clean(tag['text'])
            if (eligible(tag) and tag['page']==1 and 6<=len(subtitle)<=43 and norm(subtitle).endswith(right)
                and not re.search(r'[\d□※:：]|문의|대상자|신청|예시|매장|까지|대표',subtitle)):
                refs.append((i+2,subtitle));y+=' '+subtitle
        opts.append((refs,y,i))
    if len(opts)==1:return opts[0]
def printed_programme_year(t,spans,keys,units):
    """Attach year only to the exact name it modifies. Do not borrow a
    programme's year to invent the year of a transaction or eligibility test."""
    if not re.match(r'^(?:19|20)\d{2}년[ ]*[가-힣]',t) or not spans or {s['page'] for s in spans}!={1}:return []
    year=t[:4]
    if any(year in s['quote']for s in spans):return []
    found=find_banner(keys,units)
    if not found:return []
    refs,y,i=found
    name=refs[0][1].split()[-1]+refs[1][1]
    if year!=y[:4] or not re.match('^'+year+'년'+name+'(?:은|는|을|이|가|의|을|를|로|와|과|에서)',norm(t)):return []
    if not any(i<keys.index(s['id'])<=i+8 for s in spans):return []
    if any(re.match(year+r'년\s*\d',m.group())for m in re.finditer(year+r'년\s*\d',t)):return []
    return [dict(i=j,q=q)for j,q in refs[:2]]
def post_index(keys,units):
    # A page title may occur only after a cover page and a table of contents.
    # Use the subject from the TOC if it is printed again at the stated
    # page with an explicit posting boundary. Not a chapter of a manual.
    tops={};matches=[]
    for ix,k in enumerate(keys[:28],1):
        u=units[k];p=u['page']
        if p>5:break
        if not eligible(u):continue
        text=u['text']
        if p<=2 and re.search(r'(?m)^\s*목\s*차(?:\s+\d+)?\s*$',text):
            for line in text.splitlines():
                m=re.fullmatch(r'\s*((?:\[\s*(?:\d{6}|\d{8})\s*\]\s*)?([가-힣a-zA-Z0-9][^:\n>]{3,84}?))\s{2,}([2-5])\s*',line)
                if m and norm(m[2])!='목차' and int(m[3])>p:
                    tops.setdefault((int(m[3]),norm(m[1])),[]).append((ix,clean(m[2])))
        elif tops:
            head,_,part=text.lstrip().partition('\n')
            entry=tops.get((p,norm(head)))
            if not entry or len(entry)>1:continue
            if re.search(r'\b(?:19|20)\d\d[./-]\s*\d{1,2}[./-]\s*\d{1,2}',part[:110]) and re.search('조회수|등록자|작성자|게시일|등록일|작성일',norm(part[:200])):
                matches.append(entry[0])
    if len(matches)==1:return [matches[0]]
def full_title(keyed,candidate,tested,keys,units):
    title=candidate and candidate.get('text')or ''
    if not title:
        if (found:=find_banner(keys,units)):
            refs,subject,i=found;r=tested(refs)
            if r and norm(subject)==norm(r['text']):return dict(r,text=subject)
        if (refs:=post_index(keys,units)):return tested(refs)
        return
    if len(candidate.get('spans',[]))!=1:return
    span=candidate['spans'][0];k=span['id']
    if k not in keys[:10] or not eligible(units[k])or span['page']!=1:return
    u=units[k];full=clean(u['text'])
    if norm(title)==norm(full):return
    ident=keys.index(k)+1
    if (norm(full).startswith(norm(title)) and len(norm(title))>=6 and re.search('시간표|운행|노선|변경|교통|통제|구간|셔틀',title)
        and re.fullmatch(re.escape(norm(title))+r'[(（][가-힣A-Za-z0-9]{1,22}(?:→|↔|➝|➡|⇔|~|∼)[가-힣A-Za-z0-9]{1,22}[)）]',norm(full))):
        return tested([(ident,full)])
    if (len(norm(title))>=12 and norm(full).endswith(norm(title)) and len(full)<=120 and 2<=len(u['text'].splitlines())<=7
        and re.search(r'(?:합니다|됩니다|습니다|입니다|드립니다|다)[.!?]$',full)
        and not re.search(r'http|[■□○◎※◈●▲►]|\b[가-힣]{1,8}(?:는|은)\s*(?:오늘|\d+월)|[다요][.]\s|[：:;]|담당자|연락처|보도시점|배포일|참고자료',full)
        and any(re.search('보도(?:참고)?자료',norm(v['text'])) for _,v in keyed[:ident-1])):
        return tested([(ident,full)])
