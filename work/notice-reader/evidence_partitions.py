"""Partition independently headed cells and list items, keeping dependencies.

A partition is an address, not permission to discard text. An independent
choice must be supported by the printed row name. If there is evidence of
an unresolved dependency we keep the original, possibly lengthy, span.
"""
import re

def _flat(x):
    return re.sub(r'[\s\u200b\u00ad\ufeff\x00\x01]','',x)
def intact(vs,s):
    flat=_flat(s)
    return (len(vs)>1 and ''.join(_flat(v)for v in vs)==flat
            and all(_flat(v) and flat.count(_flat(v))==1 for v in vs))

_MARK=re.compile(r'(?m)^[ \t]*(?=[∙‣▪•·●◈‐–‧○◆▸◦❍➤▶►ú][ \t]+[가-힣])')
_JOIN=re.compile(r'^(?:다만|단,|단，|단서|이때|이상|위의|전항|해당자|상기|그외|아래와|그중|그밖|전술|이경우|이는|위에|이에|이와|그경우|아울러|이를|또는|및|혹은|예외|본문에|그당시|따라서|이중|같은|또한|없음|가능|불가|선택|하면|한하여|후에|제외|다음|주[0-9])')
_PREVIOUS=re.compile(r'(?:다음중|아래|다음|경우|위해|하는|또는|같은|때는|한하여|한해|의|및|다음과같이|만약|이중|해당하면|할때|선택|하나|지참|조건|준비물|서류|면제대상|필수|해당시|와|에는|일경우|[：:/,])$')
_SIGNAL=re.compile('방문|수령|제출|신청|지급|납부|이동|준비|운영|사용|이용|운행|교통|이체|기한|유의|주의|정원|예약|절차|안내|개장|채용|동의|주의|등록|가입|신분|마감|취소|대상|기간|접수|변경|제한|일정|점검|기준|허가|요금|금지|환불|결제|안전|신고|발급|지참|저장')
def bullets(vs,s):
    """Only create addresses; retain source unit and order."""
    out=[]
    if (re.search('제외(?:대상|기관|단체|서류|자|목록|사항|사유)|제한사유|신청(?:불가|제한)|불인정대상|다음(?:에해당|각호|중)|할수없는경우|지원하지않|면제(?:대상|사유)|공통(?:사항|조건|요건)|제출할서류|택일|모두해당',_flat(s))
        or re.search(r'(?m)^[ \t]*[가-힣][가-힣 ]{1,23}[ \t]{2,}[∙‣▪•·●◈‐–‧○◆▸◦❍➤▶►ú][ \t]',s)):
        return vs
    for v in vs:
        if len(_flat(v))<36:
            out.append(v);continue
        parts=[x.strip()for x in _MARK.split(v)if x.strip()]
        if len(parts)<2 or len(parts)>10 or not intact(parts,v):
            out.append(v);continue
        def closed(x):
            return (x.count('(')==x.count(')') and x.count('[')==x.count(']') and x.count('“')==x.count('”')and x.count('"')%2==0)
        if not all(closed(p) for p in parts):
            out.append(v);continue
        group=[parts[0]]
        for part in parts[1:]:
            p=_flat(part)[1:];last=_flat(group[-1])
            if (_JOIN.search(p) or _PREVIOUS.search(last) or len(last)<14 or len(p)<11
                or not _SIGNAL.search(p) or not _SIGNAL.search(last)
                or re.search('예외|제외사항|적용사례|아래와같|참조사항',last[:16])
                or re.search('(?:은|는|만|까지|부터|대상|이하|초과|미만|이상)$',last)
                or re.match(r'(?:경우|이후|그다음|그러나|통보후|신청시|방문시|제출시|일부|공통|모두|반드시|첨부|예시|앞서)',p)):
                group[-1]+='\n'+part
            else:group.append(part)
        out.extend(group)
    if len(out)>15 or not intact(out,s):return vs
    return out

SUBJECT=re.compile('(?:구분|종류|분야|구분명|사업명|사업구분|세부사업명|과정명|지원유형|프로그램명|항목|사업유형|유형|분류|신청구분|과정|대상|면제대상|추진내용|신청유형|지원대상|지원대상자|대상자|[가-힣]{0,6}자금명)')
# Never divide a fee, limit or exception from its own unit or column name.
_OPTIONAL=re.compile('(?:참고사항|안내사항|유의사항|비고|주의사항|추가안내|참고|기타사항|참고내용)')
_SUBJECT_NOTE=re.compile(r'다만|적용제외|면제|우대|제외|중복|별도|예외|제한|단,|한정|해당자|기준일|일부|제출(?:하지|불가)|제출서류|제출처|허용|지참|원본|사본|신청불가|예약불가|신청가능|신청자는|차등|인정하지|신청방법|신청기간|접수(?:방법|기간)|선착순|지급불가|대신|환불|다른|아래|위의|상기|비례|필수서류|신청서류|추가서류|본인만|할경우에만')
def partitions(u,t):
    if (u.get('kind')!='table_row'or any(u.get(k)for k in
        ('ocr','source_quality','diagram_context','panel_heading','unresolved_columns','printed_form_fields','parent_id'))):return
    if len(_flat(t))<74:return
    raw=u.get('table_cells')or{}
    names=raw.get('columns')or[]
    values=raw.get('cells')or[]
    if not 3<=len(names)==len(values)<=9 or not all(isinstance(x,str) for x in names+values):return
    cols=[_flat(x)for x in names]
    if len(set(cols))!=len(cols) or not SUBJECT.fullmatch(cols[0]):return
    if not 2<=len(_flat(values[0]))<=26 or not re.search('[가-힣]',values[0]):return
    if re.search('공통사항|〃|위와같|상동|해당없음|다만|중하나|제외|단,|둘중|기타|기준|본인만|조건',_flat(values[0])):return
    parts=[name.strip()+': '+value.strip() for name,value in zip(names,values)]
    if not intact(parts,t) or any(not _flat(q).strip('·‣:.*/-')for q in values):return
    entry=entry_parts(cols,values,parts,t)
    if entry:return entry
    # Two independently useful blocks: a labelled process and a set of
    # numbered/printed notes. A general exception, documents required,
    # or deadline for applying joins them and therefore prevents splitting.
    notes=[j for j,k in enumerate(cols)if _OPTIONAL.fullmatch(k)]
    if len(notes)!=1:return
    j=notes[0];note=values[j]
    main=''.join(q for i,q in enumerate(cols)if i!=j)
    if not re.search('신청방법|신청장소|접수방법|제출방법|제출처|지급일|일정|준비물|제출서류|준비서류|처리기간|이용방법|발급방법',main):return
    if len(_flat(note))<34 or _SUBJECT_NOTE.search(_flat(note)):return
    if re.search('대상|조건|자격|기준|신청자|납부|지급|금액',main[len(cols[0]):]):return
    if len(re.findall(r'(?:^|\n)\s*[‣•▪∙◦▶⬝❍○※●◆*]',note))<2:return
    if re.search(r'[※*]|(?:이상|이하|미만)?인경우에한|(?:불가|금지)(?!피)',_flat(note)) and not (
        len(re.findall('불가|금지',note))==1 and re.search(r'\d+(?:일|개?월|개?학기|회|년|차|주|개|번|시간)초과불가',_flat(note))
        and not re.search(r'[※*]',note)):return
    groups=[]
    head=parts[0]
    # A single explanatory note that depends on its preceding line is
    # never split here. Keep all other cells as consecutive printed blocks.
    if j>1:groups.append('\n'.join(parts[1:j]))
    # Independent bullets in a notes cell may refer to different
    # outcomes. The table's owner remains mandatory on both. A temporal
    # consequence has to contain its own stated trigger and full predicate.
    segments=[p.strip()for p in re.split(r'(?m)\n\s*(?=[‣•▪∙◦▶⬝❍○●◆]\s*)',parts[j])if p.strip()]
    import scheduled_days
    if scheduled_days.independent(segments) and intact(segments,parts[j]):
        groups.extend(segments)
    elif (len(segments)==2 and intact(segments,parts[j])
        and 14<=len(_flat(segments[0])) and len(_flat(segments[1]))>=17
        and re.search(r'(?:초과불가|하여야함|합니다|필요|제출|해야함|이내|이하|미만|이상)$',_flat(segments[0]))
        and re.search(r'(?:부터|이후|까지|이내|이전|경과|지난|일전|일후)',_flat(segments[1]))
        and re.search(r'인정|불가|산정|처리|취소|제출|부과|발급|등록|면제|지급|신청해야|납부|가능',_flat(segments[1]))
        and not _JOIN.match(_flat(segments[1])[1:])
        and not re.search(r'[()（）[\]]|이경우|다만|한하여|제외|^단[,，]|그때|이때|같은경우|해당자|다음',_flat(segments[0]))):
        groups.extend(segments)
    else:groups.append(parts[j])
    if j+1<len(parts):groups.append('\n'.join(parts[j+1:]))
    pieces=[head]+groups
    if intact(pieces,t):return pieces

# In an entries table a character/size count has different owners from
# channel and entrant quotas. The specification stays intact and can be
# cited itself. Keep the quota, permissions and submission sequence joined.
_FORMAT=re.compile(r'(?:출품작|출품|응모|작품|제출물|자료|제출|파일|신청서|서식|공모작|사진|영상)?(?:크기|규격|제작규격|분량|형식|제출형식|사양|크기및형식)')
_CHANNEL=re.compile(r'(?:접수|신청|제출|출품|공모|참여|응모)(?:방법|방식|경로|절차|요령|처)')
_QUOTA=re.compile(r'(?:기타|비고|(?:제한|출품|참여|응모|제출|신청|접수)?(?:편수|건수|인원|점수|수량|가능수량|작품수|한도))')
def entry_kind(u):
    raw=u.get('table_cells')or{}
    cols=[_flat(x) for x in raw.get('columns',[]) if isinstance(x,str)]
    if not 3<=len(cols)<=4 or not SUBJECT.fullmatch(cols[0]):return
    spec=[i for i,x in enumerate(cols) if _FORMAT.fullmatch(x)]
    how=[i for i,x in enumerate(cols) if _CHANNEL.fullmatch(x)]
    if len(spec)==len(how)==1 and all(i in (spec[0],how[0]) or _QUOTA.fullmatch(s)for i,s in enumerate(cols)if i):
        return spec[0],how[0]
def entry_parts(cols,values,parts,t):
    kind=entry_kind({'table_cells':{'columns':cols}})
    if not kind:return
    index,method=kind
    spec=_flat(values[index]);status=_flat(values[method])
    if not re.search(r'(?:\d|해상도|파일|양식|바이트|크기|픽셀|용량|가로|세로|글자|사진|글꼴)',spec):return
    if not re.search(r'우편|온라인|홈페이지|방문|메일|사이트|업로드|팩스|신청|등록|제출|입력|접수|인터넷|시스템',status):return
    # A specification containing a rule about the entrant, channel,
    # sequential obligations, footnote references or date is not independent.
    safe_size=re.sub(r'(?:띄어쓰기|줄바꿈|공백|공백문자|제목|문장부호|여백|특수기호)(?:는|은)?제외','',spec)
    if re.search(r'(?:신청|접수|모집|응모|지원|참가|참여|출품|우편|인편|방문|링크|주소|메일|누리집|홈페이지|누리망|제출(?:처|방법|자)|제외|불가|금지|대리|예외|팀|인당|인별|단체|개인|공통|한하|대상|자격|미만의사람|기한|부터|까지|이후|이전|한함|에만|참고|위의|아래|해당자|다만|일경우|인경우|단[,，]|별표|선택시|※|[0-9]월\d)',safe_size):return
    if not all(spec.count(a)==spec.count(b) for a,b in ('()','[]','（）')):return
    for i,v in enumerate(values):
        if i and i!=index and re.search(r'※|다만|제외|한정|위와|규격|상동|아래|위에|위의|동일|해당자|앞의|다음과|이경우|절차참조|예외',_flat(v)):return
    # To avoid noncontiguous spans, the specification must abut an edge
    # of the cells following the owner. No gaps or changes in reading order.
    if index==1:chunks=[parts[0],parts[1],'\n'.join(parts[2:])]
    elif index==len(parts)-1:chunks=[parts[0],'\n'.join(parts[1:index]),parts[index]]
    else:return
    if intact(chunks,t):return chunks

_TEAM=re.compile(r'(?<![가-힣])팀(?:이|은|을|과|별|당|[)）]|\s|$)|\d+팀|팀(?:으로|응모|참가|단위|신청|출품|도가능|을이뤄|을이루|을꾸려|별로|구성)')
def entry_checks(units,t,source=None):
    """Refuse promoting a team option into a blanket rule. Require the
    named row for a shared number whenever distinguishable permissions differ.
    This never concludes from silence that an individual may not apply."""
    if not _TEAM.search(t) and not re.search('작품|출품작',t):return []
    mode={};quotas={}
    def amounts(s):
        return set(re.findall(r'(?<![.\d])([1-9]\d{0,2})(?:개(?:의)?)?(?:작품|출품작)',_flat(s)))
    for u in units:
        if not entry_kind(u) or u.get('source_quality')or u.get('unresolved_columns'):continue
        c=u['table_cells'].get('cells')or[]
        if len(c)<3 or not all(isinstance(x,str)for x in c):continue
        owner=_flat(c[0]);data=' '.join(c[1:])
        if len(owner)<2 or not re.search('[가-힣]',owner):continue
        mode.setdefault(owner,set()).add(bool(_TEAM.search(data)))
        quotas.setdefault(owner,set()).update(amounts(data))
    if not mode:return []
    if source is not None and _TEAM.search(t) and not _TEAM.search(source):
        return ['팀으로 참가할 수 있는지 적힌 칸이 근거에 필요해요.']
    team_check=(not all(s=={True}for s in mode.values())
        and not (len(mode)==1 and any(not entry_kind(u)and _TEAM.search(u.get('text',''))for u in units)))
    # Reset ownership at punctuation and explicit changes in the subject,
    # not at coordinators ("A, B 및 C는" are a group).
    label='|'.join(map(re.escape,sorted(mode,key=len,reverse=True)))
    pat=re.compile(label)
    for sentence in re.split(r'[!?。]|\.(?!\d)|\n',t):
        mentions=[(m.start(),None)for m in _TEAM.finditer(sentence)if team_check]
        mentions.extend((m.start(),m[1])for m in re.finditer(r'(?<![.\d])([1-9]\d{0,2})\s*(?:개(?:의)?\s*)?(?:작품|출품작)',sentence))
        for pos,num in mentions:
            left=_flat(sentence[:pos])
            hit=list(pat.finditer(left))
            if not hit and len(mode)==1:owners=set(mode)
            elif not hit:owners=set()
            else:
                owners={hit[-1][0]};prev=hit[-1]
                for m in reversed(hit[:-1]):
                    between=left[m.end():prev.start()]
                    if not re.fullmatch(r'(?:[·ㆍ,/와과]|및|또는|하고|이나|나|랑|이랑|그리고|부문|분야|부분|&|등)*',between):break
                    owners.add(m[0]);prev=m
            if num is None and (not owners or any(mode[o]!={True}for o in owners)):
                return ['팀으로 참가할 수 있는 분야와 인원 제한을 해당 행에서 따로 확인하세요.']
            if num is not None and any(quotas.values()) and (not owners or any(num not in quotas[o]for o in owners)):
                return ['분야마다 몇 작품까지 낼 수 있는지 해당 행과 비교하세요.']
    return []
