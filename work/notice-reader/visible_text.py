"""Reconstruct table geometry for a flattened, overlaid page when unambiguous.

Keep only source glyphs outside solid covers. Draw a nonprinting search
layer under the raster, not on the original document. The same document
is read by Poppler and pdfplumber. For a stamp, rotated page, ambiguous
boundary or malformed text, use only the flattened image.
"""
def _kept(page,marks):
    if not marks:return
    if page.rotation or page.bbox[:2]!=(0,0) or page.cropbox!=page.mediabox:return
    covers=[]
    for a in marks:
        if str(a.get('/Subtype'))!='/Square' or not a.get('/IC') or float(a.get('/CA',1))!=1:return
        x,y,r,b=map(float,a['/Rect'])
        if not (0<=x<r<=page.width and 0<=y<b<=page.height):return
        covers.append((x,page.height-b,r,page.height-y))
    if len(covers)>60 or not (1<=len(page.chars)<=18000):return
    # OCR of a half-hidden date, account number or price is not reliable.
    for w in page.extract_words(x_tolerance=1,y_tolerance=2):
        if not any(d.isdecimal() for d in w['text']):continue
        for x,y,r,b in covers:
            dx=min(w['x1'],r)-max(w['x0'],x)
            dy=min(w['bottom'],b)-max(w['top'],y)
            if dx<=0 or dy<=0:continue
            if dx<w['width']-.25 or dy<w['height']*.59:
                raise RuntimeError('number cut through by cover')
    kept=[];masked=0
    for c in page.chars:
        t=c['text']
        if t.isspace() or t in ('\x00','\x01','\x07',''):continue
        if (len(t)!=1 or not c['upright'] or not t.isprintable() or
                any(abs(i)>.002 for i in c['matrix'][1:3]) or
                not 0.05<c['width']<160 or not 0.35<c['height']<200):return
        x,y,r,b=[c[k] for k in ('x0','top','x1','bottom')]
        hit=False
        for l,t0,right,bot in covers:
            dx=min(r,right)-max(x,l);dy=min(b,bot)-max(y,t0)
            if dx<=0 or dy<=0:continue
            if dx<c['width']*.84 or dy<c['height']*.59:return
            hit=True
        if hit:masked+=1
        else:kept.append(c)
    if not (masked and kept):return
    # A cover cutting through digits or a name cannot turn a fragment
    # into a new value. Do not preserve a partially covered token.
    for w in page.extract_words(x_tolerance=1,y_tolerance=2):
        for x,y,r,b in covers:
            if min(w['bottom'],b)<=max(w['top'],y):continue
            if w['x0']<x-.5<w['x1']-.5 or w['x0']+.5<r<w['x1']-.5:
                return
    return kept

def layer(sheet,marks,target):
    """A compact search layer using text boxes, never OCR confidence.
    CIDs are allocated only to visible glyphs. No original stream survives.
    """
    from pypdf.generic import (DictionaryObject,DecodedStreamObject,NameObject as N,
        TextStringObject as S,NumberObject as I,ArrayObject as A)
    glyphs=_kept(sheet,marks)
    if not glyphs:return False
    def obj(**attrs):
        return DictionaryObject({N('/'+k):v for k,v in attrs.items()})
    def stream(s):
        a=DecodedStreamObject();a.set_data(s.encode('ascii'));return a
    lookup={v:i+1 for i,v in enumerate(sorted(set(c['text'] for c in glyphs)))}
    lines=['/CIDInit /ProcSet findresource begin 12 dict begin begincmap',
        '/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def',
        '/CMapName /Visible-UCS def /CMapType 2 def',
        '1 begincodespacerange <0000> <FFFF> endcodespacerange']
    entries=[f'<{i:04X}> <{t.encode("utf-16-be").hex()}>' for t,i in lookup.items()]
    for k in range(0,len(entries),80):
        chunk=entries[k:k+80]
        lines.extend([str(len(chunk))+' beginbfchar',*chunk,'endbfchar'])
    lines+=['endcmap CMapName currentdict /CMap defineresource pop end end']
    fd=obj(Type=N('/FontDescriptor'),FontName=N('/Visible'),Flags=I(4),FontBBox=A(map(I,[0,-200,1000,800])),ItalicAngle=I(0),Ascent=I(800),Descent=I(-200),CapHeight=I(740),StemV=I(80))
    cid=obj(Type=N('/Font'),Subtype=N('/CIDFontType2'),BaseFont=N('/Visible'),
            FontDescriptor=fd,CIDSystemInfo=obj(Registry=S('Adobe'),Ordering=S('Identity'),Supplement=I(0)),
            DW=I(1000),CIDToGIDMap=N('/Identity'))
    font=obj(Type=N('/Font'),Subtype=N('/Type0'),BaseFont=N('/Visible'),Encoding=N('/Identity-H'),
             DescendantFonts=A([cid]),ToUnicode=stream('\n'.join(lines)))
    commands=['q','0.2 w']
    # Capture ruling lines *under* the picture. The picture is the only
    # visible layer and preserves the real, annotated appearance.
    for e in sheet.edges:
        if e['orientation'] not in ('h','v') or max(e['width'],e['height'])<1:continue
        commands.append('%.4f %.4f m %.4f %.4f l S'%(e['x0'],sheet.height-e['bottom'],e['x1'],sheet.height-e['top']))
    commands.append('BT /CleanText 1 Tf 3 Tr')
    for c in glyphs:
        commands.append('%.5f 0 0 %.5f %.5f %.5f Tm <%04X> Tj'%(
            c['width'],c['height'],c['x0'],c['y0']+c['height']*.20,lookup[c['text']]))
    commands+=['ET Q','']
    operators=stream('\n'.join(commands)+target.get_contents().get_data().decode('ascii'))
    target['/Resources']['/Font'][N('/CleanText')]=font
    target[N('/Contents')]=operators
    return glyphs
