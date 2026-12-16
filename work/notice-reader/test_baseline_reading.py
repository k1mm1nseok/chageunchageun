from unittest import TestCase
from collections import Counter
import baseline_reading as b
import progressive as pg, reading_map as rm
def example():
    pairs=[
       ('도서 대출과 반납 안내','도서 대출과 반납 안내'),
       ('ㅇ 한 사람마다 어른은 권 어린이는 권을       3 , 6','ㅇ 한 사람마다 어른은 3권, 어린이는 6권을'),
       ('    빌릴 수 있어요.','빌릴 수 있어요.'),
       ('ㅇ 평일 대출은 시 분까지입니다    \n      13  40     .','ㅇ 평일 대출은 13시 40분까지입니다.')]
    p={f'p1.{i}':dict(page=1,text=s)for i,(s,a)in enumerate(pairs,1)}
    rows=[dict(text=a,bbox=[x,y,r,y+14])for (_,a),(x,y,r)in zip(pairs,[(77,40,486),(62,100,485),(81,121,236),(62,160,362)])]
    return p,[dict(kind='layout_lines',width=595,height=843,lines=rows,page=1),
              dict(kind='reading_lines',lines=[a for _,a in pairs],page=1)]
class Alignment(TestCase):
    def test_checks_each_number_in_order(self):
        q='ㅇ 지역별 지원액은 △동부 억 만원 △서부 만원      3 1200 8300'
        ok='ㅇ 지역별 지원액은 △동부 3억 1200만원 △서부 8300만원'
        self.assertTrue(b.eligible(q,ok))
        for t in [ok.replace('3억','4억'),ok.replace('1200','8300').replace('서부 8300','서부 1200'),
             ok.replace('서부','남부'),ok.replace('3억','3 억').replace('8300만원','만원8300'),ok+' 초과']:
            self.assertFalse(b.eligible(q,t),t)
    def test_quantity_locations(self):
        p,objects=example();passed=b.restore(p,objects)
        self.assertEqual(list(passed),['p1.1','p1.2','p1.4'])
        self.assertIn('어른은 3권, 어린이는 6권을\n    빌릴 수 있어요.',passed['p1.2']['text'])
        self.assertEqual(passed['p1.2']['native_baselines']['parts'][0]['raw'],p['p1.2']['text'])
        def chars(g):return Counter(''.join(b.flat(h['text']) for h in g.values()))
        self.assertEqual(chars(p),chars(passed))
        u,_=pg.prepare(passed);keys=list(u)
        i=next(i for i,k in enumerate(keys,1)if '13시' in u[k]['text'])
        proof=rm.original_spans([dict(i=i,q='13시 40분까지')],keys,u)
        self.assertEqual(proof[0]['ref'],'p1.4')
    def test_disagreement(self):
        for c in ['ocr','column','mismatch','moved','missing','table','panel','overlap','one']:
            p,r=example()
            if c=='ocr':p['p1.1']['ocr']=True
            if c=='column':r[0]['column_plan']={'split':296}
            if c=='mismatch':r[1]['lines'][-1]+=' 유의'
            if c=='moved':p['p1.2']['text']=p['p1.2']['text'].replace('3 , 6','6 , 3')
            if c=='missing':p['p1.2']['text']+='년'
            if c=='table':r.append(dict(page=1,kind='cell_grid'))
            if c=='panel':r[0]['embedded_panels']=[[.05,.04,.90,.65]]
            if c=='overlap':r[0]['lines'][1]['bbox'][-1]=123+12
            if c=='one':p['p1.2']['text']=r[1]['lines'][1]
            self.assertEqual(b.restore(p,r),p,c)
    def test_do_not_merge_bullets(self):
        p,r=example()
        r[0]['lines'][3]['bbox']=[64,141,423,155]
        p['p1.3']['text']=r[1]['lines'][2]=r[0]['lines'][2]['text']='□ 추가 서류'
        p['p1.3']['extraction_warnings']=['확인 필요']
        passed=b.restore(p,r)
        self.assertIn('p1.3',passed)
        self.assertEqual(passed['p1.3'],p['p1.3'])
