"""Recognize a citation convention accidentally repeated across a single
structured response. Do not edit original text, lose an address or remove
any number in the substantive sentence. All ordinary checks still apply.
"""
import copy
import re

_SUFFIX=re.compile(r'(?<=[.!?])\s+\(([1-9][0-9]{0,3}(?:\s*[~∼–,]\s*[1-9]\d{0,3})*)\)\s*$')
def _key(t,ids,labels):
    if (not isinstance(t,str) or not isinstance(ids,list) or not ids or len(ids)>45
        or not all(type(i) is int and i in labels for i in ids)):
        return
    m=_SUFFIX.search(t)
    if not m or m.start()<9:return
    cite=re.sub(r'\s','',m[1])
    if re.search(r'[~∼–]',cite):
        p=re.split('[~∼–]',cite)
        if len(p)!=2 or not all(n.isdigit()for n in p)or int(p[0])>=int(p[1]):return
        if ids!=list(range(int(p[0]),int(p[1])+1)):return
    elif ids!=[int(k)for k in cite.split(',')]:return
    short=t[:m.start()]
    if not re.search(r'(?:(?:요|니다|시오|세요|게요|니다)[.!?])$',short):return
    printed=re.sub(r'\s','','\n'.join(labels[i]for i in ids))
    printed_key=re.sub('[–∼]','~',printed)
    citation=re.sub('[–∼]','~',cite)
    if (re.search(r'(?<!\d)'+re.escape(citation)+r'(?!\d)',printed_key) or re.search('(?:근거|붙임|조항|법령|별지|별표|예시|서식|참고|각주|사례|항목|별첨|각호|조문|번호|연령|번지|쪽수|각목)[가-힣]*[.!?]$',short)
        or re.search(r'[0-9]+[\]）)]?\s*[.!?]$',short)):return
    return short,cite

def review(v,targets,labels):
    if not isinstance(v,dict):return v,[]
    ids={a['n']:a['line']['ids'] for a in targets}
    pending=[]
    # Inspect only confirmed rewrites and their stated addresses, not a
    # rejected claim, a document or a cached screenshot.
    for kind in ('edits','corrections'):
        for j,item in enumerate(v.get(kind)or[]):
            n=item.get('n')
            x=item if kind=='edits'else item.get('line')
            if n not in ids or not isinstance(x,dict):continue
            proof=x.get('ids')if kind=='corrections'else ids[n]
            m=_key(x.get('t'),proof,labels)
            if m:pending.append((kind,j,n,m))
    if len({x[3][1]for x in pending})<3:return v,[]
    out=copy.deepcopy(v);log=[]
    for kind,j,n,(text,cite)in pending:
        row=out[kind][j]
        (row if kind=='edits'else row['line'])['t']=text
        log.append(dict(n=n,kind=kind,source_ids=cite))
    return out,log
