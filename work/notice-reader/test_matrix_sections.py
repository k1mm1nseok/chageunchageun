from unittest import TestCase
import matrix_sections as ms
import progressive as pg,reading_map as rm
from reading_sources import AddressBook
from copy import deepcopy
def fee(y,n,owner):
    top=['대상','이용\n요금']
    values=[['회원',str(n)+'원'],['일반',str(n+10)+'원']]
    marks=lambda y:[[10,y,55,y+12],[55,y,130,y+12]]
    return dict(page=1,bbox=[10,y,130,y+36],columns=['대상','이용 요금'],rows=values,cell_boxes=[marks(y+12),marks(y+24)],
        method='merged_cell_rectangles_and_header_paths',header_boxes=marks(y),physical_text=top+values[0]+values[1])
def notice():
    tables=[fee(30,350,'동쪽'),fee(160,780,'서쪽')]
    def p(head,y,txt):return dict(page=1,text=head+'\n'+txt,layout_evidence=[dict(text=head,bbox=[11,y,90,y+11])])
    a=p('가. 동쪽 창구',15,'   이용\n대상   요금\n회원   350원\n일반   360원')
    b=p('나. 서쪽 창구',145,'   이용\n대상   요금\n회원   780원\n일반   790원')
    a['table_context']=tables
    return {'p1.1':a,'p1.2':b}
class PrintedSubjects(TestCase):
    def test_repeated(self):
        p=notice()
        self.assertEqual(ms.assign(p),[('p1.1','p1.2',(1,5))])
        self.assertEqual(len(p['p1.1']['table_context']),1)
        self.assertEqual(len(p['p1.2']['table_context']),1)
        u=pg.prepare(p)[0]
        item=u['p1.2:t0r1']
        self.assertEqual(item['matrix_heading'],'p1.2:u1')
        self.assertIn('790원',item['text'])
        self.assertTrue(ms.check([item],'동쪽 창구의 회원 요금이에요.'))
        self.assertFalse(ms.check([item],'서쪽 창구의 회원 요금이에요.'))
        keys,body=rm.sources(u)
        b=AddressBook(u,keys,body,[])
        self.assertIn('이름이같은표',b.payload)
        spans=rm.original_spans([dict(i=keys.index('p1.2:t0r1')+1,q='@')],keys,u)
        ext=ms.attach(spans,keys,u,rm)
        self.assertEqual(ext[-1]['quote'],'나. 서쪽 창구')
    def test_missing_ordinals_and_placement(self):
        p=notice();p['p1.2']['layout_evidence'][0]['bbox']=[11,114,80,126]
        self.assertTrue(ms.assign(p))
        self.assertFalse(p['p1.2']['table_context'][0].get('printed_caption'))
    def test_identical(self):
        p=notice();p['p1.3']=deepcopy(p['p1.2'])
        self.assertFalse(ms.assign(p))
    def test_rearranged_digits(self):
        p=notice();p['p1.2']['text']=p['p1.2']['text'].replace('780원','870원')
        self.assertFalse(ms.assign(p))
        self.assertIn('870원',pg.unique_table_input(p)['p1.2']['text'])
    def test_prevent_ambiguous(self):
        p=notice();p['p1.2']['ocr']=True
        self.assertFalse(ms.assign(p))
