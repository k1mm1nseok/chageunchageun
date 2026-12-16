"""Fictional examples for aligned labels and disjoint cover headings."""
import unittest,copy
import fold_head as fh, fold_panels as fp, layout_evidence as le
class Columns(unittest.TestCase):
    def test_caption_not_definition(self):
        def b(s,x,y):return dict(text=s,bbox=[x,y,x+26,y+10],panel_number=1,parallel_segments=True)
        first=[b('짐',10,40),b('보관함',10,52)]
        second=[b('택배',112,40),b('보관함',112,52)]
        plan=dict(panels=[first+second,[b('소식',350,10)],[b('인쇄소',720,10)]],
                  height=500,exterior_parts=[dict(labels=[first,second])])
        rows=fp.parts(plan);self.assertEqual(len(rows),4)
        p={i:dict(page=1,text=t,**m) for i,(t,m) in enumerate(rows)}
        le.attach(p,[dict(page=1,kind='layout_lines',width=900,height=500,lines=first+second,column_plan=dict(fold_count=3))])
        self.assertEqual(p[1]['text'],'짐 보관함')
        self.assertEqual(p[2]['text'],'택배 보관함')
        self.assertEqual(p[1]['layout_evidence'],first)
        self.assertEqual(p[2]['layout_evidence'],second)
    def test_gap(self):
        def result(y=250):
            rows=[dict(text=t,bbox=[390,b,530,b+15])for t,b in [('생활을 지키는',88),('함께 준비해요',y)]]
            return dict(printed_title=dict(text='생활을 지키는 함께 준비해요',spans=[dict(ref='x',page=1,quote=v['text']) for v in rows]),
                        passages={'x':dict(page=1,text='생활을 지키는\n함께 준비해요',layout_evidence=rows,page_geometry=dict(width=600,height=470))})
        label=dict(text='생활을 지키는 생활 안내서',origin='folded_heading',readings=[dict(text='생활을 지키는',box=[.6,.2,.25,.065])])
        self.assertTrue(fh.worth_reading(result()))
        self.assertTrue(fh.preferred(result(),label))
        self.assertFalse(fh.worth_reading(result(112)))
        self.assertFalse(fh.preferred(result(),dict(label,topic_label=True)))
        self.assertFalse(fh.preferred(result(),dict(label,readings=[dict(text='다른 책',box=[.6,.2,.25,.055])])))
        for key in ['ocr','table_context','unreadable_page','photo_review']:
            z=result();z['passages']['x'][key]=True;self.assertFalse(fh.worth_reading(z),key)
        z=result();z['printed_title']['multiple']=True;self.assertFalse(fh.worth_reading(z))
