"""Conditions about the size and composition of a participating group.

A printed N인 ... M인 interval qualifies as a count only in a participation
frame. Align it with the same group. Distinguish individual bounds, ages,
and participation *together* from a prohibition on attending alone.
"""
import re
from collections import defaultdict
_RANGE=re.compile(r'(?<![.\d])(?P<lo>[1-9]\d{0,3})[ \t]*(?P<unit>[명인]?)[ \t]*(?:이상[ \t]*)?(?:[~∼～–]|부터|에서)[ \t]*(?:최대[ \t]*)?(?P<hi>[1-9]\d{0,3})[ \t]*(?P<end>[명인])(?!당|씩|분|칭|세트|용|지|원|당|분의|가구|세대|실|당일)')
_ROLES='보호자|보육자|법정대리인|인솔자|동반자|동행자|가족|팀원|구성원|그룹|모둠|팀|어린이|성인|유아|초등학생|중학생|고등학생|학생|어른|부모|아동|아이|청소년|자녀|환자|참여자|참가자|신청자|장애인|지도자|대학생|일반인|교사|후견인|이용자'
_CUE=re.compile('('+_ROLES+r')(?:의|한|당|별|총|전체|가|은|는|이|인|를|을|으로|마다|구성|범위|수|연령|나이|기준|인원|최소|모두|참여|인당|는각|:|：|[（(]|만\d+세(?:이상|이하|미만|초과)?|\d{4}[\-~∼～]\d{4}년생)*$')
def tight(t):return ''.join(t.split())
def read(s):
    out=defaultdict(set)
    for m in _RANGE.finditer(s):
        if m['unit'] and m['unit']!=m['end']:continue
        if m['end']=='인' and (m['unit']!='인' or not re.search('입장|등록|이용|참여|함께|신청|구성|인원|참가',s)):continue
        prefix=tight(s[max(0,m.start()-36):m.start()])
        if not (actor:=_CUE.search(prefix)):continue
        out[actor[1]].add((int(m['lo']),int(m['hi'])))
    return out
def reconcile(src,dst,missing):
    """Return only the identity-specific proof. Independent checks still apply."""
    if not _RANGE.search(src)or not _RANGE.search(dst):return missing,False
    a,b=read(src),read(dst)
    if not b:return missing,False
    equal={k for k in a.keys()&b.keys() if len(a[k])==1 and a[k]==b[k]}
    wrong=any(b[k]-a[k]for k in a.keys()&b.keys())
    for k in equal:
        lo,hi=next(iter(b[k]))
        # No credit for a bare number elsewhere: all new occurrences
        # must be endpoints of the proved named interval in this line.
        if hi>lo and (str(hi),'명')in missing:
            covered=[m for m in _RANGE.finditer(dst) if (int(m['lo']),int(m['hi']))==(lo,hi)
                     and m['end']=='명'and (q:=_CUE.search(tight(dst[max(0,m.start()-36):m.start()]))) and q[1]==k]
            count=len(re.findall(r'(?<![.\d])'+str(hi)+r'\s*명(?!칭|단)',dst))
            if len(covered)==count:missing=missing-{(str(hi),'명')}
    return missing,wrong
def joint(src,body):
    """Return additional explicit, affirmatively required *group* actions."""
    if not re.search('단독|혼자|따로',src)or not re.search('단독|혼자|따로',body):return set()
    a,b=read(src),read(body)
    if not b or any(len(v)!=1 or a[k]!=v for k,v in b.items()):return set()
    pair=re.compile('('+_ROLES+r')(?:만)?(?:또는|이나|나|혹은|와|과|또는각각)('+_ROLES+r')(?:만|끼리만|각자)?(?:따로|단독으로|단독|혼자서|혼자)(참여|참가|이용|입장|신청)(?:할수(?:는|가)?없|불가|할수는없)')
    s=tight(src);t=tight(body)
    def denied(z):return {(tuple(sorted((m[1],m[2]))),m[3])for m in pair.finditer(z)}
    same=denied(s)&denied(t)
    if len(same)!=1:return set()
    (x,y),verb=next(iter(same))
    if x==y or x not in b or y not in b:return set()
    if not any(z in b for z in ('가족','팀','그룹','모둠','구성원')):return set()
    if not re.search('(?:함께|같이)'+verb+r'(?:해야|하여야|하는|하세요)',t):return set()
    if re.search(r'(?:동반|함께|같이).{0,8}(?:불가|못|않|없|금지|안돼|안되)',t):return set()
    return {verb}
