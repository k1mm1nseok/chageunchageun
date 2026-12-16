import unittest
from fact_checks import normalize,check_facts,dates
from general_reader import missing_anchors

class YearlessPeriods(unittest.TestCase):
    def test_preserve_month(self):
        self.assertEqual(normalize('5月 8月 11月'),'5월 8월 11월')
        self.assertEqual(normalize('2019. 10월 중에'), '2019년 10월 중에')
        self.assertNotIn('월',normalize('16月'))
    def test_both_endpoints(self):
        s='납부\n시 기: 4. 11 ~ 4. 26\n해당 분: 5월 ~ 12월'
        t='4월 11일부터 4월 26일까지 내요. 5월~12월분이에요.'
        self.assertEqual(dates(normalize(s)),{(None,4,11),(None,4,26)})
        self.assertFalse(check_facts(t,s))
        self.assertFalse(missing_anchors(s,t,''))
        self.assertTrue(check_facts(t.replace('26일','29일'),s))
        self.assertTrue(check_facts('2027년 '+t,s))
        self.assertTrue(missing_anchors(s,'4월 11일까지 내요. 5월~12월분이에요.',''))
    def test_changed_dates(self):
        self.assertEqual(dates(normalize('계약기간 당초 8.5~9.24(목)에서 8.5~10.01(목)까지')),{(None,8,5),(None,9,24),(None,10,1)})
        self.assertEqual(dates(normalize('방문기간 : 11.28~1.11')),{(None,11,28),(None,1,11)})
    def test_not_amounts_decimals(self):
        for s in ['2.1~4.5','시기 1.25 ~ 1.26%', '기간: 2.30 ~ 3.1','기간 6.21~6.12','세율시기 2.20~2.21',
                  '기간 : 4.2~4.3만 원','월 2.1~4.3','분양기간: 1.28~3.1억원','6.30~9.20\\n기간','회차 5.4~7.2','지수 4.6~7.1']:
            with self.subTest(s=s):self.assertFalse(dates(normalize(s)))
