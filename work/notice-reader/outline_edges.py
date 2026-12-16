"""Keep the tail of one rule out of the next list.

Operate on physically measured lines before the local roles and evidence
addresses are composed. All glyphs, including repeated bullet characters,
stay in the original print order. A repeated ordinal in two columns does
not mean that the two unrelated entries continue one another.
"""
import re
from clause_links import caption_type
def tight(t):return ''.join(t.split())
def compatible(v):
    if any(v.get(k)for k in ('table_cells','photo_review','source_quality','list_ref','parent_id','section_owner','form_owner','unresolved_columns','source_missing','ocr','diagram_context','layout_quality','article','printed_changes','coordinate_reading_lines')):return
    if v.get('kind')!='text' or not v.get('text'):return
    lines=v.get('layout_evidence',[])
    if not lines or any(len(z.get('bbox',[]))!=4 or z.get('origin')or z.get('parallel_segments')or z.get('reading_order_inferred')for z in lines):return
    if tight(''.join(z['text']for z in lines))!=tight(v['text']):return
    return lines
def next_bullet(t):return re.match(r'^\s*(?:[①-⑳■●▪○•]|[-‐–]\s|\d{1,2}[)])',t)
def split(u,v):
    a,b=compatible(u),compatible(v)
    if not a or not b or len(a)<2 or not next_bullet(v['text']):return
    head,sep,tail=u['text'].rstrip().rpartition('\n')
    if not (sep and 5<=len(tight(head))<=300 and tight(a[-1]['text'])==tight(tail)):return
    if caption_type(tail)not in ('excluded','exempt','common','conditional'):return
    if tight(tail)in ('해당','공통')or len(tight(tail))<4:return
    if len({e.get('panel_number')for e in a+b})!=1:return
    if u['page']!=v['page']or u.get('column')!=v.get('column'):return
    l,y,r,d=a[-1]['bbox'];B=b[0]['bbox'];before=a[-2]['bbox']
    if not 0<r-l or not 0<d-y<70 or y-before[1]<=max(1,.48*(d-y)):return
    if not y<B[1] or B[1]-d>max(28,3.2*(d-y)):return
    if min(r,B[2])<=max(l,B[0])or abs(l-B[0])>max(36,2*(d-y)):return
    if not re.search(r'^[■▪①②○●□※•]|^(?:다만|단[,，]|그중|해당|이때)|[.다요자명구인]$',head.strip()) and not any(w in tight(head)for w in ('자격','대상','요건','조건','예외','해당','신청','가능','필수')):return
    return dict(u,text=head,layout_evidence=a[:-1]),dict(u,text=tail,layout_evidence=a[-1:],kind='section_heading')
def joined(a,b):
    l,r=compatible(a),compatible(b)
    if not l or not r or a['source']!=b['source']or a['page']!=b['page']or a.get('column')!=b.get('column'):return
    if any(e.get('panel_number')!=l[0].get('panel_number')for e in l+r):return
    s=a['text'].strip();t=b['text'].strip()
    if not (5<len(s)<=130 and 3<len(t)<=130 and re.fullmatch('[①-⑳]',s[0])and t[0]==s[0]):return
    # Incomplete constructions only. A clause ending in its own noun or
    # action is deliberately not glued to the next one.
    if not re.search(r'(?:중(?:에서)?|중의|에\s*따른|인\s*경우의|대상으로\s*하는|제공하는|해당하는|따라\s*정한|다음의)$',s):return
    if re.search('^[①-⑳]\\s*(?:주의|다음|이외|별도|[0-9]|다만|공통|참고)',t)or not re.search(r'(?:이용자|수혜자|신청자|사람|받는 분|학생|주민|기관|가구|신청서|지원금|서류|단체|사업|시설|장애인|지원자|대상자|자격증|종사자|회원|법인|협회|개인|인원|참여자|관계자|근로자|증명서|수급자|계층|대상|학교|청소년|아동|노인|청년)$',t):return
    x,y,w,d=l[-1]['bbox'];X,Y,W,D=r[0]['bbox']
    if not 0<Y-y or not abs(X-x)<=2.5 or not 0<d-y or not .85<=(D-Y)/(d-y)<=1.18 or Y-d>max(2.8,(d-y)*.52):return
    return dict(a,text=s+'\n'+t,layout_evidence=l+r,printed_continuation=True)
def separate(units,passages):
    keys=list(units);i=0;out={};caption=None
    while i<len(keys):
        k=keys[i];u=units[k];p=passages.get(u.get('source'),{})
        if caption and (u.get('source')!=out[caption]['source']or not next_bullet(u.get('text',''))):caption=None
        if caption and (u.get('text')or'').strip().startswith('■')and compatible(u):
            u=dict(u,caption_sibling=caption)
        if (i+1<len(keys) and k+':caption'not in units and u.get('source') in passages
              and (re.search(r'\n[^\n]{2,24}$',u.get('text',''))or caption and re.match('[①-⑳]',u.get('text','')))):
            v=units[keys[i+1]]
            if (u.get('source')==v.get('source') and not any(p.get(a)for a in ('ocr','source_quality','unreadable_page','printed_changes','table_context','unresolved_columns')) and
                 tight(u.get('text','')+v.get('text',''))in tight(p.get('text',''))):
                parts=split(u,v)
                if parts:
                    caption=k+':caption';out[k],out[caption]=parts
                    i+=1;continue
                if caption and re.match('[①-⑳]',u.get('text','')):
                    if item:=joined(u,v):
                        out[k]=item;i+=2;continue
        out[k]=u;i+=1
    if tuple(out)==tuple(units) and all(out[k]is units[k]for k in out):return units
    if tight(''.join(z.get('text','')for z in units.values()))!=tight(''.join(z.get('text','')for z in out.values())):return units
    return out
