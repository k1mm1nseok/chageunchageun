"""A front-page title and an attachment remain different document roles.

Recover an earlier form only when its heading and qualifier are physically
aligned and together appear in one unit. No filling in a missing form year.
"""
import re
from tariff_grid import tight,clean
from heading_band import FORM,physical
from cover_proof import _certify
def heading(ps,keys,us,core,current):
    spans=current.get('spans',[])
    if not spans or min(x['page']for x in spans)<=1 or current.get('multiple'):return
    if not re.search('동의서|위임장|확인서|서약서|확약서|진술서|각서|명세서|계획서',tight(current.get('text',''))):return
    anchors=[];candidates=[]
    for p in ps.values():
        if p.get('page')!=1 or any(p.get(i)for i in ('ocr','source_quality','ambiguous_panel','unresolved_columns','incomplete_extraction','column','photo_review','article')):continue
        rows=physical(p,p)
        for item in rows:
            s,l,y,r,b,h,c,H,W=item
            if y>.24*H:continue
            if re.fullmatch(r'[\[【(<]?(?:붙임|서식|별지|별첨|양식|첨부)(?:제)?1(?:호|서식)?[\]】)>]?[가-힣]{2,20}',tight(s)):anchors.append(tight(s))
            if abs(c-.5)<.09 and h>=.012*H and r-l>.11*W:candidates.append(item)
    if len(candidates)<2:return
    found=[]
    for item in candidates:
        form,l,y,r,b,h,c,H,W=item
        if not FORM.fullmatch(tight(form)) or not re.search('신청서|신고서|청구서|요청서|의뢰서|접수서|등록서',tight(form)):continue
        if h<.018*H or h<max(j[5]for j in candidates)*.92:continue
        for name,q,t,x,z,a,o,hh,ww in candidates:
            if not -.4<=y-z<=2*a or abs(c-o)>.036 or a>h*1.12 or a<h*.56 or x-q<.28*W:continue
            if not 5<=len(tight(name))<=62 or re.search(r'[:：]|문의|공고번호|담당|기재|작성방법|유의|제출서류|안내사항|[□■※§]',name):continue
            if not any(v.endswith(tight(form))for v in anchors) and not re.search('사업|지원|참가|모집|수당|장학금|장려금|보조금|수강|서비스|기금|보상금|교육$',name):continue
            for i,k in enumerate(keys,1):
                u=us[k]
                if u.get('page')!=1 or u.get('source_quality')or u.get('ocr')or u.get('unresolved_columns'):continue
                lines=[clean(s)for s in u.get('text','').splitlines()if s.strip()]
                if len(lines)<2 or list(map(tight,lines[:2]))!=[tight(name),tight(form)]:continue
                found.append((i,name+' '+form))
    found=list(dict.fromkeys(found))
    if len(found)==1:
        value=_certify(found,keys,us,core)
        if value:return dict(value,origin='main_form_first')
def empty_period(keys,us,core,current):
    # Two copies of the same guidance sometimes differ only by a blank
    # year field in the address panel. Preserve the category in front of it.
    spans=current.get('spans',[])
    if not current.get('multiple')or len(spans)!=2 or [a.get('page')for a in spans]!=[1,2]:return
    a,b=[v['quote']for v in spans]
    m=re.fullmatch(r'\s*([가-힣A-Za-z]{2,12})[ \t]*\n[ \t]*년[ \t]*귀속[ \t]+([^\n]{7,72}안내)\s*',a)
    if not m:return
    norm=lambda x:re.sub(r'[\s·ㆍᆞ]','',x)
    if not re.fullmatch(r'[가-힣ᆞ·ㆍ ]+',m[2])or not norm(m[2]).endswith('신고안내'):return
    if norm(b)not in (norm(m[2]),norm(m[2])[:-4]+'확정신고안내'):return
    k=spans[0].get('id')
    if k not in keys or us[k].get('source_quality')or us[k].get('ocr'):return
    first=keys.index(k)+1
    v=_certify([(first,m[1]),(first,m[2])],keys,us,core)
    if v:return dict(v,origin='unfilled_year')
def select(ps,keys,us,core,current):
    if not current or not isinstance(current,dict):return
    return heading(ps,keys,us,core,current)or empty_period(keys,us,core,current)
