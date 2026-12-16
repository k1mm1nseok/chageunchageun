import unittest,os,sys,subprocess,tempfile
from pathlib import Path
from types import SimpleNamespace as Cell
import physical_edges as pe

class PrintedEdges(unittest.TestCase):
    def test_joins_drawn_segments(self):
        e=[dict(orientation='h',x0=a,x1=b,top=3.1) for a,b in ((0,28),(28.1,42),(42,99))]
        self.assertEqual(pe.coverage(e,0,99,3),2)
        self.assertEqual(pe.coverage(e[1:],0,99,3),1)
        self.assertEqual(pe.coverage(e,0,99,5),0)
    def test_no_partial_divider(self):
        e=[dict(orientation='h',x0=0,x1=6,top=8.1)]
        self.assertEqual(pe.coverage(e,0,99,8),1)
    def test_no_guess_if_only_paragraph(self):
        self.assertEqual(pe.repair(Cell(edges=[]),['paragraph']),['paragraph'])
    def test_open_top_and_outer_shared(self):
        # Same shapes with broken dividers, titleless or single fields are
        # counterexamples. Use the production interpreter and real PDF glyphs.
        py=os.getenv('NOTICE_PDF_PYTHON',str(Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3'))
        box=r"""
import io,pdfplumber,physical_edges as pe,pdf_tables
from pdfplumber.table import Table
from reportlab.pdfgen import canvas
def make(side=False,broke=False):
 b=io.BytesIO();c=canvas.Canvas(b,pagesize=(360,200));c.setFont('Helvetica',8)
 for j,h in enumerate(('Level','Date','Limit')):c.drawCentredString(60+j*100,163,h)
 for i in range(3):
  c.drawCentredString(60,143-i*20,str(i+1)+'0.00')
  c.drawCentredString(160,143-i*20,str(i+2)+'0.00')
  if not side:c.drawCentredString(260,143-i*20,'C')
 if side:c.drawCentredString(260,128,'SHARED')
 for x in (110,210):
  c.line(x,90,x,170 if not broke or x==110 else 151)
 for j in range(5):c.line(10,170-j*20,(210 if side and j in (2,3) else 310),170-j*20)
 if side and broke:c.line(210,130,226,130)
 c.showPage();c.save();b.seek(0)
 page=pdfplumber.open(b).pages[0]
 boxes=[(10+i*100,30+j*20,110+i*100,50+j*20)for i in range(3) for j in range(4)
        if (side and (not j or i==1)) or (not side and j)]
 tab=Table(page,boxes);found=pe.repair(page,[tab])[0]
 return tab,found,page
t,q,p=make()
assert q is not t and len(q.rows)==4
v=pdf_tables.table_records(p,q,1)[0]
assert len(v['rows'])==3 and v['columns']==['Level','Date','Limit']
for side in (True,False):
 t,q,p=make(side,True);assert q is t
t,q,p=make(True);assert q is not t
v=pdf_tables.table_records(p,q,1)[0]
assert [a[-1]for a in v['rows']]==['SHARED']*3
assert len(set(tuple(x[-1])for x in v['cell_boxes']))==1
"""
        res=subprocess.run([py,'-c',box],cwd=Path(__file__).parent,capture_output=True,text=True,timeout=20)
        self.assertEqual(res.returncode,0,res.stderr[-200:])
