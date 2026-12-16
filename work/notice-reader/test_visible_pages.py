import os,sys,tempfile,subprocess,unittest,json
from pathlib import Path
from unittest.mock import Mock
import visible_pages as vp,visible_text as vt

class AnnotationTests(unittest.TestCase):
    def test_highlight_url_and_comment_are_not_opaque_masks(self):
        for kind in ('/Text','/Popup','/Link','/Highlight','/Underline'):
            self.assertFalse(vp.risky({'/Annots':[{'/Subtype':kind}]}))
        self.assertTrue(vp.risky({'/Annots':[{'/Subtype':'/Square'}]}))
    def test_partial_number_never_reinterpreted(self):
        p=Mock(rotation=0,bbox=(0,0,150,200),cropbox=[0],mediabox=[0],width=150,height=200,chars=[{}])
        p.extract_words.return_value=[dict(x0=5,x1=30,top=50,bottom=60,text='123.45',width=25,height=10)]
        with self.assertRaisesRegex(RuntimeError,'number'):
            vt._kept(p,[{'/Subtype':'/Square','/IC':[1,1,1],'/Rect':[10,140,40,150]}])
    def test_rotation_and_text_stamps_use_visible_image(self):
        p=Mock(rotation=90)
        self.assertIsNone(vt._kept(p,[{}]))
        p=Mock(rotation=0,bbox=(0,0,150,200),cropbox=[0],mediabox=[0])
        self.assertIsNone(vt._kept(p,[{'/Subtype':'/FreeText'}]))
    def test_roundtrip_and_copy(self):
        py=os.getenv('NOTICE_PDF_PYTHON',str(Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3'))
        import pypdf
        from pypdf.generic import ArrayObject as A,NumberObject as I,NameObject as N,DictionaryObject as D
        from pypdf import PdfReader,PdfWriter
        with tempfile.TemporaryDirectory()as t:
            f=Path(t)/'book.pdf';g=Path(t)/'draft.pdf'
            subprocess.run([py,'-c',"""
from reportlab.pdfgen import canvas
import sys
p=canvas.Canvas(sys.argv[1],pagesize=(300,300))
for i in range(3):
 p.drawString(15,225,'OPEN PAGE %d'%i)
 if i==1:p.drawString(115,100,'PRIVATE')
 p.showPage()
p.save()
""",str(g)],check=True,capture_output=True)
            w=PdfWriter()
            for p in PdfReader(g).pages:w.add_page(p)
            a=D({N('/Subtype'):N('/Square'),N('/Rect'):A(map(I,[110,93,197,114])),
                 N('/IC'):A(map(I,[1,1,1])),N('/C'):A(map(I,[1,1,1])),N('/F'):I(4),N('/Type'):N('/Annot')})
            w.add_annotation(1,a)
            with f.open('wb')as fp:w.write(fp)
            before=f.read_bytes();dst=vp.prepare(f,3,py)
            self.assertNotEqual(dst,f)
            txt=subprocess.check_output(['pdftotext','-layout',str(dst),'-']).decode().split('\f')
            self.assertEqual([''.join(s.split())for s in txt[:3]],['OPENPAGE0','OPENPAGE1','OPENPAGE2'])
            self.assertEqual(before,f.read_bytes())
            self.assertIn('PRIVATE',PdfReader(f).pages[1].extract_text())
            self.assertEqual(vp.prepare(g,3,py),g)
            w.pages[1]['/Annots'][0].get_object()[N('/Subtype')]=N('/Redact')
            h=Path(t)/'redact.pdf'
            with h.open('wb')as fp:w.write(fp)
            with self.assertRaisesRegex(ValueError,'unapplied'):vp.prepare(h,3,py)
