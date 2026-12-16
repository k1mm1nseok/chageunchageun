import horizontal_span as h,unittest
from types import SimpleNamespace
from source_matrix import table_rows
head=['항목','휴일','평일']
bands=[[10,25],[25,40],[40,55]]
rows=[['시간','5','3'],['사용료','11~','~23원'],['횟수','3','7']]
xs=[0,55,115,175]
class Page:
 def __init__(self):
    self.vertical_edges=[dict(x0=55,top=0,bottom=55),dict(x0=115,top=0,bottom=25),dict(x0=115,top=40,bottom=55)]
    self.horizontal_edges=[dict(x0=0,x1=175,top=y)for y in [0,10,25,40,55]]
    self.cells=[dict(text=c,x0=96.5+7*i,x1=103.4+7*i,top=27,bottom=36)for i,c in enumerate('11~23원')]
 def crop(self,box):
    return SimpleNamespace(chars=self.cells,extract_text=lambda:'11~23원')
class Prove(unittest.TestCase):
 def test_band(self):
    p=Page();r=h.recover(p,head,rows,xs,bands)
    self.assertEqual(len(r),1)
    self.assertEqual((r[0]['text'],r[0]['row'],r[0]['bbox']),('11~23원',1,[55,25,175,40]))
    t=dict(columns=head,rows=[rows[0],['사용료','11~23원','11~23원'],rows[2]],printed_unions=r)
    u=dict(table_rows(t))
    self.assertEqual(u[1]['continuous_printed_cells'][0]['columns'],head[1:])
    d={}
    h.guidance(d,u,{1:[4],2:[5]},{1})
    self.assertEqual(d['인쇄된공통칸']['행'][0]['ids'],[4])
    self.assertFalse(u[2].get('continuous_printed_cells'))
 def test_incomplete_or_separate(self):
    for q in (dict(x0=115,top=25,bottom=40),dict(x0=115,top=32,bottom=36)):
        p=Page();p.vertical_edges.append(q)
        self.assertEqual(h.recover(p,head,rows,xs,bands),[])
    p=Page();p.horizontal_edges[2]['x1']=115
    self.assertEqual(h.recover(p,head,rows,xs,bands),[])
    self.assertEqual(h.recover(Page(),head,[rows[0],['사용료','11~','~33원'],rows[2]],xs,bands),[])
 def test_distance(self):
    p=Page()
    for z in p.cells[3:]:z['x0']+=11;z['x1']+=11
    self.assertEqual(h.recover(p,head,rows,xs,bands),[])
 def test_missing_in_all_rows(self):
    p=Page();p.vertical_edges=p.vertical_edges[:1]
    self.assertEqual(h.recover(p,head,rows,xs,bands),[])
