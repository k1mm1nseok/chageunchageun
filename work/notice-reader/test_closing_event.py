import unittest
import closing_event as ce
class EndEvent(unittest.TestCase):
    rule='※ 신청마감일 16:20까지 도착분에 한함(접수여부 전화확인 필수)'
    def test_same_event(self):
        t='신청 마감일 오후 4시 20분까지 사무실에 도착해야 해요.'
        self.assertFalse(ce.proved(self.rule,t))
        result=ce.restore(self.rule,t)
        self.assertTrue(ce.proved(self.rule,result))
        self.assertEqual(ce.restore(self.rule,result),result)
        self.assertEqual(result.count('전화'),1)
    def test_changes_or_incomplete_are_not_equivalent(self):
        t='신청 마감일 오후 4시 20분까지 서류가 도착해야 해요. 꼭 전화로 확인하세요.'
        self.assertTrue(ce.proved(self.rule,t))
        for rule,text in [(self.rule,t.replace('도착해야','보내야')),(self.rule,t.replace('오후','오전')),
            (self.rule,t.replace('20분','10분')),(self.rule,t.replace('서류가 도착해야','도착해야 해요. 늦어도 괜찮은 서류가 도착해야')),
            (self.rule,t.replace('서류가 도착해야','도착하지 않아도')),(self.rule,t.replace('까지','이후에')),
            (self.rule,t.replace('서류가 도착해야','도착해야').replace('신청','납부')),
            ('온라인으로만 신청할 수 있음. 단, 우편은 '+self.rule,t.replace('서류가 도착해야','도착해야')),
            ('지방의 경우에만\n'+self.rule,t.replace('서류가 도착해야','도착해야'))]:
            with self.subTest(text=text):self.assertFalse(ce.proved(rule,text))
    def test_clock_and_matching_action(self):
        for tag in ['신청','입금','수신','등록','결제','접수','제출','도착']:
            for tm in ('09:30','12:00','18:15','23:59'):
                src='최종일 '+tm+'까지 '+tag+'분에 한함'
                t=ce.literal(dict(kind='text',text=src))
                self.assertTrue(ce.proved(src,t[1]))
                self.assertFalse(ce.proved(src,t[1].replace('최종일','마감일')))
    def test_no_risky_extra_scope(self):
        for flag in ('source_quality','ocr','unresolved_columns','table_cells','layout_quality'):
            self.assertIsNone(ce.literal(dict(kind='text',text=self.rule,**{flag:True})))
        for extra in ('단,','우편은 ','접수기간에만 ','홈페이지에 한하여 '):
            self.assertIsNone(ce.literal(dict(kind='text',text=extra+self.rule)))
