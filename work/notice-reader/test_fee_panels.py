import unittest
import fee_panels as p

class EmbeddedCharges(unittest.TestCase):
    def test_selectors(self):
        t='· 일반\n4,000원\n· 회원\n2,000원'
        self.assertEqual(p.parse(t),[['','일반','4,000원'],['','회원','2,000원']])
        for suffix in ('\n(세금 별도)','\n학생 1,000','\n일반 100원','\n※ 9월부터', '\n장애인 면제'):
            self.assertIsNone(p.parse(t+suffix))
    def test_incomplete_amounts(self):
        for t in ['아이 2,000원\n성인 3.200원\n학생 3000원','성인 5,000~8,000원\n아이 1,000원',
                  '미정\n어른 5,000원\n청소년 1,000원','초급 5,000원\n중급 7,500원\n이상','성인 0원\n성인 500원']:
            self.assertFalse(p.parse(t),t)
    def test_age(self):
        rows=p.parse('성인 5,000원\n어린이 3,000원\n중학생이상 4,000원')
        self.assertIn('겹치',p.overlap(rows))
        self.assertFalse(p.overlap(rows[:2]))
        self.assertIn('겹치',p.overlap([['','성인','3,600원'],['','청소년 이상','4,000원']]))
    def test_standalone(self):
        t='▸이용시간 : 매주 토요일\n▸대상 : 어린이\n▸신청방법\n- 방문 접수\n▸이용요금 : 500원'
        v=p.structured(t)
        self.assertEqual(v[-1],['이용요금','500원'])
        self.assertEqual(p.plain(v)[2],['신청 방법','직접 가서 신청해요.'])
        self.assertFalse(p.structured(t.replace('500원','500원~700원')))
        self.assertFalse(p.structured(t.replace('▸대상 : 어린이\n','')))
    def test_spatial(self):
        tokens=[(1,3,7,7,'학생'),(14,3,25,7,'2,000원'),(27,3,38,7,'3,000원')]
        self.assertTrue(p.check_zone([0,0,26,10],'학생 2,000원',tokens))
        self.assertFalse(p.check_zone([0,0,26,10],'학생 3,000원',tokens))
        self.assertFalse(p.check_zone([0,0,26,10],'학생 2,000원',tokens+[(3,7,8,9,'이상')]))
        self.assertFalse(p.check_zone([0,0,22,10],'학생 2,000원',tokens))
    def test_rebind(self):
        r=dict(page=2,table=[0,1,90,99],owner='일일 강좌',owner_text='일일 강좌',owner_box=[0,0,48,12],head='이용요금',header=[5,14,22,26],text='일반 2,000원\n학생 1,200원',bbox=[5,26,22,65],method='panel_double_reading')
        a=dict(page=2,page_geometry=dict(coordinate_system='original_pdf_points_top_left',width=100,height=100),layout_evidence=[dict(text='일일 강좌',bbox=[1,2,47,11])],text='일일 강좌 이용요금 일반 2,000원 학생 1,200원')
        self.assertTrue(p.eligible(r,a))
        self.assertFalse(p.eligible(r,dict(a,page=1)))
        self.assertFalse(p.eligible(r,dict(a,ocr=True)))
        p.attach({'p2.1':a,'p2.2':a},[r]);self.assertNotIn('price_boxes',a)
        ps={'p2.1':a}
        p.attach(ps,[r]);self.assertEqual(len(p.cards(ps,[])),1)
        self.assertEqual(len(p.cards(ps,[dict(text='일일 강좌는 일반 2,000원, 학생 1,200원이에요.',spans=[dict(ref='p2.1')])])),0)
        a['text']=a['text'].replace('1,200','1,300')
        self.assertFalse(p.cards(ps,[]))
    def test_weekdays(self):
        self.assertEqual(p.category('주2회(목·토)'), '한 주에 2번, 목요일, 토요일')
        self.assertEqual(p.category('월~금'), '월~금')
        self.assertEqual(p.category('주3회(월·수)'), '주3회(월·수)')
    def test_alternating(self):
        t='주2회(화·목)\n일반 3,000원\n어린이 2,500원\n주3회(월·수·금)\n일반 4,500원\n어린이 3,500원'
        self.assertEqual(len(p.parse(t)),4)
        self.assertFalse(p.parse(t+'\n(토요일)'))
if __name__=='__main__':unittest.main()
