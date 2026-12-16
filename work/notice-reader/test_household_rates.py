import unittest
import household_rates as h, fact_checks as fc,printed_subject as ps

class Household(unittest.TestCase):
    src='1인 가구 25만원 / 3인 가구 이상 개별 15만원'
    dst='1인 가구는 25만 원, 3인 이상 가구는 한 사람당 15만 원이에요.'
    def test_agreement(self):
        self.assertEqual(fc.check_facts(self.dst,self.src),[])
        self.assertIn('3명 이상 가구 1명당',h.canonical(self.src))
        self.assertIsNone(h.conflict(h.canonical(self.src),self.dst.replace('15만 원','150,000원')))
    def test_conflict(self):
        for b in [self.dst.replace('이상','초과'),self.dst.replace('한 사람당','가구당'),self.dst.replace('15만','25만'),self.dst.replace('한 사람당 ',''),self.dst.replace('이상 ','')]:
            self.assertTrue(h.conflict(h.canonical(self.src),b),b)
    def test_ambiguity(self):
        for s in ['1인 세대는 20만원, 3인 가구 이상 개별 15만원','3인 가구 이상 개별 15만원','1인 가구 25만원 / 3가구 이상 15만원','2인 이상 가구원 10만원']:
            self.assertNotIn('1명당',h.canonical(s))
    def test_marked(self):
        def title(name):
            a='■ '+name;b='【담당자: 안내팀 ☎ 666-1111】'
            return dict(kind='text',text=a+'\n'+b+'\n대상: 성인',page=1,
                  layout_evidence=[dict(bbox=[12,15,100,35],text=a),dict(bbox=[120,41,224,55],text=b),dict(bbox=[172,100,200,114],text=b)])
        units={'a':title('연습실 이용할 사람 모집'),'b':dict(text='접수 기간: 5월',page=1),
               'c':title('공연 관람 신청 안내'),'d':dict(text='접수 기간: 9월',page=1),'e':dict(text='접수 기간: 6월',page=2)}
        ps.liaison_index(units)
        self.assertEqual(units['d']['section_owner'],'c')
        self.assertEqual(units['a']['printed_subject'],'연습실 이용할 사람 모집')
        self.assertNotIn('section_owner',units['e'])
        self.assertTrue(ps.ownership_errors(['a','d'],units))
        self.assertFalse(ps.ownership_errors(['c','d'],units))
        self.assertIsNone(ps.liaison_heading(dict(title('접수 기간 변경'),ocr=True)))
        v={'a':title('교육 장소 변경 안내'),'b':dict(text='5월 모집',page=1)}
        ps.liaison_index(v)
        self.assertNotIn('printed_subject',v['a'])
