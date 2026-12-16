"""Preserve a Korean conjunction between two independently aligned phrases.

No scoring or guessed AND/OR from commas, punctuation, paraphrases or keyword
lists. A missing or conflicting anchor makes restoration unavailable. Input
must already be a cited passage without OCR quality flags. This routine never
extends its source to other occurrences of a similar rule in the same file.
"""
import re
# A verbal stem and a connector. Use the whole syllable, not '고' alone.
_JOIN=re.compile(r'([가-힣])((?:거\s*나|고|며|면\s*서))(?=[\s,，]|[가-힣])')
_STEM=re.compile(r'[가-힣\d]{4,}$')
_RIGHT=re.compile(r'^[가-힣\d]{3,}')
_IGNORE=re.compile(r'다음\s*(?:중|어느)|거나\s*(?:혹은|또는)|고\s*(?:또는|혹은)|모두|전부|하나(?:라도|만)|둘\s*중|동시|차례로|그리고|필요는?\s*없|하지\s*않|[중택]\s*[12]|하나\s*이상|바꾸|달리|여부|중에|가정|예[시제][:：]')
def flat(s):return ''.join(s.split())
def links(text):
    for m in _JOIN.finditer(text):
        a=_STEM.search(flat(text[max(0,m.start(2)-21):m.start(2)]))
        b=_RIGHT.match(re.sub(r'^[,，]','',flat(text[m.end():m.end()+23])))
        if a and b:
            yield m,(a[0][-4:],b[0][:3]),flat(m[2])
def edits(src,t):
    if '거나' not in t and '거나' not in src:return []
    if not t or len(src)>3600 or len(t)>720 or '\x00' in src:return []
    query=list(links(t))
    if not query:return []
    options={}
    for m,key,join in links(src):
        options.setdefault(key,set()).add(join)
    answer=[]
    for m,key,current in query:
        vals=options.get(key)
        if not vals or len(vals)!=1 or current in vals:continue
        # Repeated parallel phrases may refer to different subgroups. An
        # ambiguous repetition, including across a sibling exception, stays
        # with the reviewer. Don't use a separate sentence as one anchor.
        if sum(1 for _,pair,_ in links(src) if pair==key)!=1:continue
        if re.search(r'\S\s*\n(?:[ \t]*\n|\s*[-•*○□])',t[m.start():m.end()+5]):continue
        desired=next(iter(vals))
        if (current=='거나')==(desired=='거나'):continue
        if not re.fullmatch('[하되있없이적많맞넘받살낮높같작크]',m[1]):continue
        # Avoid homographs and different grammatical frames.
        if desired in ('며','면서') and m[1] in '있없적많맞받작같낮높':continue
        if re.search(r'(?:경우|각각|따로|대신)(?:이|하|되)?$',key[0]):continue
        if re.search(r'다음\s*중|택\s*일|둘\s*중|하나(?:라도|만)|중\s*(?:하나|한\s*개)|어느\s*(?:하나|한)|아니면|모두\s*(?:필요|해당|충족)|다르[게면]',src):continue
        clause=re.split(r'[.!?。\n]',t[max(0,m.start()-36):m.start()])[-1]+re.split(r'[.!?。\n]',t[m.start():m.end()+37])[0]
        if _IGNORE.search(clause) or re.search(r'중\s*하나|하나만|둘\s*다|하나라도|모두\s*필요',t):continue
        if any(flat(t[max(0,m.start(2)-24):m.start(2)]).endswith(k)for k in ('아니','불구하','대비하','관계없이','해당하지않','유의하','위하','제외하','하더라도')):continue
        if sum(1 for _,pair,_ in query if pair==key)!=1:continue
        if re.search(r'[가-힣]',t[m.end():m.end()+1]):continue
        answer.append((m.start(2),m.end(),desired,key))
    return answer
def restore(src,t):
    for i,j,desired,_ in reversed(edits(src,t)):
        t=t[:i]+desired+t[j:]
    return t
def advice(src,t):
    return [f'{left} 뒤의 연결 표현이 원문과 달라요. {right}로 이어지는 조건이 모두 필요한지, 하나만 해당해도 되는지 확인하세요.'
            for _,_,_,(left,right) in edits(src,t)]
