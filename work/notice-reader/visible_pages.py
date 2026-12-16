"""Use a private, flattened input for potentially obscuring PDF annotations.

Only the source viewer receives the uploaded PDF. The layout reader, first
page preview, OCR, native text and every later numerical cross check read
the SAME temporary file. An opaque annotation over a text run must never
be bypassed by another reader. This is not a general PDF redaction tool.
"""
import re, sys, io, subprocess
from pathlib import Path

SHAPES={'/Square','/Redact','/Circle','/Polygon','/Ink','/Stamp','/Screen',
        '/Watermark','/FreeText','/PolyLine','/RichMedia','/Caret','/Line'}
def risky(page):
    refs=page.get('/Annots')
    if not refs:return []
    ann=refs.get_object() if hasattr(refs,'get_object') else refs
    result=[]
    for obj in ann or []:
        a=obj.get_object() if hasattr(obj,'get_object') else obj
        if not a:continue
        kind=str(a.get('/Subtype'))
        if kind in SHAPES or (kind=='/Widget'and a.get('/AP') and a.get('/V')):result.append(a)
    return result

def prepare(path,count,python):
    # /Annots can also be stored inside a compressed PDF object stream.
    with path.open('rb') as f:
        if not re.search(rb'/(?:Annots|Ann#|A#|ObjStm|Obj#|#41nnot)',f.read()):return path
    from pypdf import PdfReader
    src=PdfReader(path,strict=False)
    if len(src.pages)!=count:raise ValueError('page mismatch')
    indices=[]
    for i,page in enumerate(src.pages):
        flags=risky(page)
        # A proposed redaction can be a transparent outline. Rendering that
        # page may leave the original data readable. Require an applied copy.
        if any(str(a.get('/Subtype'))=='/Redact' for a in flags):
            raise ValueError('unapplied redaction')
        if flags:indices.append(str(i))
    if not indices:return path
    dest=path.with_name('visible.pdf')
    subprocess.run([python,str(Path(__file__)),str(path),str(dest),*indices],
                   capture_output=True,timeout=min(110,20+len(indices)*10),check=True)
    if not dest.is_file()or not dest.stat().st_size:raise ValueError('no projected pages')
    return dest

def picture(path,n):
    from PIL import Image
    cmd=['pdftoppm','-f',str(n),'-l',str(n),'-scale-to','2600','-singlefile','-png']
    b=subprocess.run(cmd+[str(path)],capture_output=True,check=True,timeout=20).stdout
    im=Image.open(io.BytesIO(b));im.load()
    if im.width*im.height>7000000:raise ValueError('oversized')
    return im.convert('RGB')

def flatten(path,dest,indices):
    from pypdf import PdfReader,PdfWriter
    from reportlab.pdfgen import canvas
    from reportlab.lib.utils import ImageReader
    import pdfplumber,visible_text
    source=PdfReader(path,strict=False);writer=PdfWriter()
    native=pdfplumber.open(path);projected={}
    for i,p in enumerate(source.pages):
        if i not in indices:writer.add_page(p);continue
        buf=io.BytesIO();image=picture(path,i+1)
        w,h=float(p.mediabox.width),float(p.mediabox.height)
        if p.rotation%180:w,h=h,w
        c=canvas.Canvas(buf,pagesize=(w,h),pageCompression=1)
        c.drawImage(ImageReader(image),0,0,w,h)
        c.showPage();c.save()
        buf.seek(0);flat=PdfReader(buf).pages[0]
        try:
            glyphs=visible_text.layer(native.pages[i],risky(p),flat)
            if glyphs:projected[i]=glyphs
        except (TypeError,KeyError,IndexError,ValueError,ArithmeticError,AttributeError):
            buf.seek(0);flat=PdfReader(buf).pages[0]
        writer.add_page(flat)
    with dest.open('wb')as out:writer.write(out)
    native.close()
    if projected:
        # Every recovered glyph must remain at its own page and location.
        # Verify the second reader independently before handing it to OCR.
        from collections import Counter
        with pdfplumber.open(dest)as proof:
            for i,glyphs in projected.items():
                got=proof.pages[i].chars
                if len(glyphs)!=len(got) or any(a['text']!=b['text'] or any(
                   abs(a[k]-b[k])>0.0001 for k in ('x0','x1','top','bottom'))
                   for a,b in zip(glyphs,got)):raise ValueError('location')
                s=subprocess.run(['pdftotext','-layout','-f',str(i+1),'-l',str(i+1),str(dest),'-'],
                                 capture_output=True,timeout=12,check=True).stdout.decode()
                if Counter(a['text'] for a in glyphs)!=Counter(''.join(s.split())):
                    raise ValueError('letter disagreement')
if __name__=='__main__':flatten(Path(sys.argv[1]),Path(sys.argv[2]),set(map(int,sys.argv[3:])))
