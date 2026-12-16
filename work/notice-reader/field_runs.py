"""Read repeated outer labels printed as bullets in non-Unicode fonts.

Use the physical source, including marker and any internal sub-list.
Never infer a value, convert font symbols to facts or separate a qualifier.
"""
import re
from collections import Counter
outer=re.compile(r'(?m)^[ \t]*([◯◦⦁●‣▷◉Ÿ\ue000-\uf8ff\U000f0000-\U000f00ffmvú])[ \t]+(?=\S)')
label=re.compile(r'^[가-힣][가-힣A-Za-z0-9 \t()ㆍ·･,/-]{0,27}[：:]')
link=re.compile(r'^(?:(?:단|다만|또는|및|그리고|이때|만약|이에따라|또한|그밖에|다음중|또하나|그경우|따라서|다음각|이경우)(?:[ ,.:：)]|$)|[①-⑳])')
end=re.compile(r'(?:한해|모두|해당하는|제외한|이거나|하거나|이면서|그리고|인경우|또는|대상으로|대상은|하며|경우에만|및|아래와같이|아래와같은|[,;→…~～～/])$')
def slim(s):return ''.join(s.split())
def balanced(t):
    return all(t.count(a)==t.count(b)for a,b in [('(',')'),('[',']'),('「','」'),('（','）'),('【','】')])
def split(text):
    if len(text)<56 or '\n'not in text:return
    marks=list(outer.finditer(text))
    by=Counter(m[1]for m in marks if label.match(text[m.end():]))
    if not by:return
    marker,n=by.most_common(1)[0]
    if n<2 or n>24 or sum(c>=2 for c in by.values())!=1:return
    marks=[m for m in marks if m[1]==marker]
    if len(marks)!=n:return
    lead=text[:marks[0].start()].strip()
    if lead and (not balanced(lead)or end.search(slim(lead)) or
        re.search('중하나|하나이상|각호|모두충족|요건중|일때만|선택하여|해당하면|다음과같|아래중|해당하는자|해당하는경우|요건을갖춘',slim(lead))):return
    names=set();chunks=[]
    for j,m in enumerate(marks):
        z=marks[j+1].start() if j+1<len(marks)else len(text)
        body=text[m.end():z].strip()
        if link.search(body):return
        h=label.match(body)
        if not h or not balanced(body)or len(slim(body[h.end():]))<2 or end.search(slim(body)):return
        name=slim(h[0][:-1])
        if len(name)<2 or name in names or re.search(r'^(?:조건|요건|다음|예외|또는|선택)(?:[0-9가나다]|\([0-9가나다]\))$',name):return
        names.add(name);chunks.append(text[m.start():z].strip())
    # A separate preceding sentence may qualify an earlier statement,
    # especially across a page break. Preserve its row and text unchanged.
    if lead:
        if (len(slim(lead))>36 or re.match(r'^[(（]?(?:단[, ]|다만|예외|제외|※)',lead)
            or re.search(r'☎|☏|담당자|문의처',lead)):
            chunks.insert(0,lead)
        else:chunks[0]=text[:marks[1].start()].strip()
    if slim(text)==''.join(slim(q)for q in chunks):return chunks

def read(chunks,passage):
    if any(passage.get(k)for k in ('table_context','layout_quality','ocr','unresolved_columns',
          'column','ambiguous_panel','unreadable_page','extraction_warnings','grid_ref','layout_cells')):
        yield from chunks
        return
    for c in chunks:
        parts=split(c)
        if parts and passage.get('layout_evidence'):
            # A column spanning several rows can look like a sequence of
            # fields. A separate label to their left belongs to the group.
            lines=[v for v in passage['layout_evidence'] if v.get('bbox') and v.get('text') and slim(v['text'])in slim(c)]
            heads=[v for v in lines if outer.match(v['text']) and label.match(v['text'][outer.match(v['text']).end():])]
            if heads:
                left=min(v['bbox'][0]for v in heads)
                top=min(v['bbox'][1]for v in heads);end=max(v['bbox'][3]for v in heads)
                if (max(v['bbox'][0]for v in heads)-left>15 or
                    any(top<=v['bbox'][1]<=end+3 and v['bbox'][2]<left-4 for v in lines)):
                    parts=None
        yield from parts or related_parts(c,passage) or [c]

# Preserve the parent passage. Make independent notes addressable, so an
# exception underneath a worked example does not inherit the example.
_numbered=re.compile(r'(?m)^[ \t]*(?:\((?P<label>[가-힣 ]{2,16}?)[ \t]*(?P<n>\d{1,2})\)|（(?P<wide>[가-힣 ]{2,16}?)[ \t]*(?P<wn>\d{1,2})）)[ \t]*(?=\S)')
_ticks=re.compile(r'(?m)^[ \t]*([✔✓☑√•◦])[ \t]+(?=[가-힣(（「])')
_joint=re.compile(r'(?:다음|아래|사항|항목|조건|방법|경우)(?:에서|중|의|을|를)?(?:택|어느|[0-9가-힣]?가지|모두|전부|하나|둘|한개)|택1|하나라도|다음각|(?:요건|조건)중|이상의경우|또는$')
_follow=re.compile(r'^(?:다만|단,|예외적으로|이경우|그러나|또는|해당|그리고|이에따라|위와|위의|같은|아래와|그밖에|이번|대신|추가로|앞의|기타의|후자|이중|다음에|아래중)')
def related_parts(s,p):
    if len(s)<60 or '\n'not in s or not balanced(s) or not p.get('layout_evidence'):return
    marks=list(_numbered.finditer(s))
    numbered=bool(marks)
    if numbered:
        names=[slim(m['label']or m['wide'])for m in marks]
        if (len(set(names))!=1 or not re.fullmatch(r'[가-힣]{0,10}(?:사항|안내|유의점|주의점|참고|당부|알림|준비물|필독|알아두기|주의)',names[0])
           or [int(m['n']or m['wn'])for m in marks]!=list(range(1,len(marks)+1))):return
    else:
        marks=list(_ticks.finditer(s))
        if len({m[1]for m in marks})!=1:return
        if s.count(marks[0][1])!=len(marks):return
    if not 2<=len(marks)<=10:return
    prefix=s[:marks[0].start()].strip()
    if prefix and (not balanced(prefix) or end.search(slim(prefix)) or _joint.search(slim(prefix))):return
    if prefix and not numbered:return
    if prefix and len(slim(prefix))<14:return
    parts=[prefix]if prefix else []
    physical=p['layout_evidence'];anchors=[]
    for j,m in enumerate(marks):
        tail=marks[j+1].start()if j+1<len(marks)else len(s)
        text=s[m.start():tail].strip()
        rest=slim(s[m.end():tail])
        if (len(rest)<11 or not balanced(text) or _follow.match(rest) or _joint.search(rest)
            or end.search(rest) or re.search(r'다음중|아래중|택일|(?:다음|아래)과같|다음과같|및$|또는$',rest)):return
        first=slim(text.splitlines()[0])
        where=[z['bbox']for z in physical if z.get('bbox') and not z.get('parallel_segments')
               and not z.get('reading_order_inferred')and first==slim(z['text'])]
        if len(where)!=1 or len(where[0])!=4:return
        anchors.append(where[0]);parts.append(text)
    if any(abs(x[0]-anchors[0][0])>9 for x in anchors):return
    if any(a[3]>b[1]for a,b in zip(anchors,anchors[1:])):return
    if any(anchors[0][1]-2<=z['bbox'][1]<=anchors[-1][3] and z['bbox'][2]<anchors[0][0]-4
           for z in physical if z.get('bbox')):return
    if ''.join(map(slim,parts))==slim(s):return parts

def advise(data,units,refs,active):
    """A reference to preceding bullets is not limited to the last one."""
    groups=[];prev=[]
    for k,u in units.items():
        if u.get('parent_id'):continue
        marker=_ticks.match(u.get('text',''))
        if u.get('source_quality') or not marker or not refs.get(k) or u.get('kind')!='text':
            prev=[];continue
        if prev and (units[prev[-1]]['source']!=u['source'] or marker[1]!=_ticks.match(units[prev[-1]]['text'])[1]):
            prev=[]
        prev.append(k)
        if (2<=len(prev)<=10 and active.intersection(prev) and
            re.search(r'(?m)^[ \t]*(?:⇨|→|⇒|☞|※|➤)[ \t]*(?:위|앞|이상)(?:의)?[ \t]*(?:두|세|네)?[ \t]*(?:사항|요건|조건|항목|경우)들',u['text'])):
            groups.append([refs[x]for x in prev])
    if groups:data['여러문장에이어진설명']=dict(groups=groups,rule='마지막 화살표나 주석의 위 사항들이 어느 항목까지 가리키는지 확인하세요. 각 항목의 대상과 예외, 전체에 적용되는 기준을 구분해 쓰세요. 근거도 각각 붙이세요.')

