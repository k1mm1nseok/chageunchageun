"""Keep the classes immediately before an income or age test.
Only use a complete, affirmative printed list ending in '(으)로(서)'.
Do not infer an 'all' or an 'any' relationship among the listed groups.
"""
import re
from ko_particles import particle
def flat(s):return re.sub(r'\s+','',s)
_MEMBER=r'(?:[가-힣]{1,12}(?:수급권자|수급자|계층|부모|아동|근로자|소득자|보유자|거주자|주민|취업자|가구|가정|연령층|종사자|참가자|학생|장애인|소득층|신청자|청소년|구직자|사업자|보호자|입주자|가입자)|수급권자|수급자|저소득층|취업준비생|사업자|구직자|근로자|신청자|소득자|수급권자|한부모|주민|임차인|대학생|청년|고령자|예비창업자|장애인|아동|청소년|노인|성인|어린이|국가유공자|한부모가족)'
_REL=r'(?P<test>(?:기준\s*중위\s*소득|평균\s*소득|가구\s*소득)\s*(?:의)?\s*\d+(?:[.]\d+)?\s*%|(?:만\s*)?\d+\s*세)\s*(?P<op>이하|이상|초과|미만)'
_PREFIX=re.compile(r'(?m)^[ \t•▶-]*(?:(?:\d{1,2}[.)]|[①-⑳])\s*)?(?:(?:신청|참가|지원|선정|이용)?대상(?:자)?\s*[:：]\s*)?(?P<list>'+_MEMBER+r'(?:[ \t]*[,·ㆍ][ \t]*'+_MEMBER+r'){1,6})(?:으로|로)(?:서)?[ \t]*'+_REL+r'(?=[ \t.,\n]|$)')
def attach(src,t,related):
    if any(u.get('ocr') or u.get('source_quality') or u.get('unresolved_columns') for u in related):return t
    if not re.search(r'소득|[0-9]세',t)or not re.search('대상|신청하려|참여하려|지원받으려|선정기준',flat(t)):return t
    if not re.search('대상|신청자격|모두충족|선정기준|지원자격',flat(src)):return t
    labels=set()
    for x in _PREFIX.finditer(src):
        head=src[:x.start()].strip().splitlines()[-1:]or['']
        if re.search('제외|사례|예시|예외|일례|불가|없|우대|가점|감점|금지|한정|이외|재산|제한|경우|순위',flat(head[0])):continue
        tail=src[x.end():].split('\n',1)[0].strip()
        if tail and not re.fullmatch(r'(?:인|인자|인사람|인가구|이어야함|인분|인경우)?[.]?',flat(tail)):continue
        names=tuple(re.split(r'[\s,·ㆍ]+',x['list']))
        if len(names)!=len(set(names)) or any(re.search('만$|제외|미등록|또는|해당|아닌|그외|우선|추가|단독|기타|거주하고|중인|예시',v)for v in names):continue
        labels.add((names,flat(x['test']).replace('의','')+x['op']))
    if len(labels)!=1:return t
    names,anchor=next(iter(labels))
    if any(k in flat(t)for k in names) or re.search('초과하지|기준과함께|예를들|예시|제외|소득무관|상관없이|관계없이|별도기준|상관없|해당하지|받을수없',flat(t)):return t
    if len(re.findall(r'[0-9.]+%(?:이하|이상|미만|초과)',flat(t)))>1 and '소득' in anchor:
        if len(set(re.findall(r'[0-9.]+%(?:이하|이상|미만|초과)',flat(t))))>1:return t
    parts=re.split(r'(?<=[요다죠]\.) ',t)
    loc=next((i for i,s in enumerate(parts) if anchor in flat(s).replace('의','')),None)
    if loc is None:return t
    if not re.search(r'해야|이어야|여야|충족|갖춰야|조건|대상|기준|신청할수',flat(parts[loc])):return t
    desc=('소득' if '소득' in anchor else '나이')+' 기준과 함께 적힌 대상은 '+', '.join(names)+('이에요.'if particle(names[-1],'이')=='이'else'예요.')
    parts.insert(loc+1,desc)
    out=' '.join(parts)
    return out if len(out)<=550 else t
