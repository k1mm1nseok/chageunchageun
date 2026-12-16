import unittest
from value_evidence import *
import reading_map as rm, general_reader as reader, fact_checks as facts

class Prices(unittest.TestCase):
    def test_exact_notation(self):
        for a,b in [('50,000원','5만원'),('30천원','3만 원'),('3,000원','3천원'),('1,500천 원','1,500,000원'),('4,500원','4500원'),('1억 원','10,000만원')]:
            for raw,out in [(a,b),(b,a)]:
                self.assertFalse(facts.check_facts('이용료는 시간당 '+out,'이용금액 : 시간당 '+raw),(out,raw))
                self.assertFalse(reader.missing_anchors('시간당 '+raw,'시간당 '+out,''))
                self.assertFalse(rm.numeric_crosscheck('한 시간에 '+out,'시간당 '+raw))
    def test_rate_and_multiplier(self):
        for a,b in [('3천원','3원'),('5천원','50000원'),('한 명당 2,000원','가구당 2천원'),('하루에 2천 원','1시간당 2000원'),('시간당 2,000원','1회당 2천원'),('이자 3.3만원','이자 3만원'),('5억 3만원','3만원'),('3천원 이하','3,000원 미만')]:
            self.assertTrue(facts.check_facts(b,a) or rm.numeric_crosscheck(b,a),(a,b))
    def test_not_free_floating(self):
        for a,b in [('2천원','2,000원이고 2,000개예요.'),('1~4천원','4,000원'),('5천원/ha','5만원'),('12만 5천원','5000원'),('3.3천원','3천원'),('2천원','원본 2000부를 내세요.')]:
            self.assertTrue(facts.check_facts(b,a)or rm.numeric_crosscheck(b,a),(a,b))

class Boundaries(unittest.TestCase):
    def test_same_age(self):
        for src,out in [('생후 5개월 ~ 2세 미만','생후 5개월 이상 2세 미만'),('해당 지역에 거주하는 8개월 ~ 4세 이하 유아','8개월 이상 4세 이하'),('만 22세 ~ 만 39세 이하','만 22세 이상 만 39세 이하')]:
            self.assertFalse(rm.numeric_crosscheck(out,src),(src,out))
    def test_reject_wrong_interval(self):
        for src,out in [('가입기간 4개월 ~ 9세 이하 어린이','4개월 이상 9세 이하'),('아이 6개월~7세 미만','6개월 이상'),('생후 11개월~3세 이하','11개월 초과 3세 이하'),('만 10세 ~ 19세 이하','10세 이상 19세 이하'),('생후 15개월~1세 이하','15개월 이상 1세 이하'),('18세~35세 미만','18세 이상 35세 이하')]:
            self.assertTrue(rm.numeric_crosscheck(out,src),(src,out))

class Association(unittest.TestCase):
    def test_compound(self):
        self.assertEqual(expand_won('영수증 1억 7천만 원'),'영수증 170000000원')
        self.assertEqual(expand_won('4만 3천원씩'),'43000원씩')
        self.assertNotEqual(expand_won('8억 3.1백만 원'),'3100000원')
        self.assertTrue(facts.check_facts('4만 원만 내요.','주택 보증금은 1억 4만원'))
        self.assertFalse(facts.check_facts('15,000원','1만 5천 원'))
        self.assertTrue(facts.check_facts('3원','3만 원'))
        self.assertTrue(facts.check_facts('9,000원','9억 원'))
    def test_distinct_fares(self):
        src='버스 요금 어린이 3000원, 어른 5000원'
        self.assertTrue(facts.check_facts('어린이는 5천 원이고 어른은 3천 원이에요.',src))
        self.assertTrue(facts.check_facts('어른은 3000원이에요.',src))
        self.assertFalse(facts.check_facts('어린이는 3천 원이고 어른은 5천 원이에요.',src))
    def test_age_month(self):
        self.assertFalse(rm.numeric_crosscheck('생후 9개월 이상','생후 9개월령 이상'))
        self.assertTrue(rm.numeric_crosscheck('생후 9개월 초과','생후 9개월령 이상'))

class PrintedLargeUnits(unittest.TestCase):
    def test_amount_display(self):
        for original, readable in [('50천원','5만 원'),('1,200천원','120만 원'),('1,285천 원','128만 5,000원'),('225백만원','2억 2,500만 원'),('30,000천원','3,000만 원')]:
            line='단체당 '+original+' 이내예요.'
            self.assertEqual(readable_won(line,'단체당 지원 상한 '+original),line.replace(original,readable))
            self.assertFalse(facts.check_facts('단체당 '+readable+' 이내예요.',line))
            self.assertEqual(readable_won(line,'금액은 1천원, 예산은 2억 원'),line)
    def test_non_identifiers(self):
        for source in ['3천 원','2억 1,200천원','300 ~ 400천원','3.20천원','1만원(단위 : 300천원)','월 220천원~','‘40천원’','https://signup.co.kr/50천원','20천원본','[예산 40천원]','한도 30천원 × 2건','급여 4만 50천원']:
            self.assertEqual(readable_won(source,source),source)
    def test_cost_boundary(self):
        src='50천원 초과 시 본인부담'
        self.assertTrue(any(e['code']=='excess_basis' for e in facts.check_facts('5만 원을 넘으면 초과분만 내야 해요.',src)))
        self.assertFalse(excess_misread(src,'5만 원을 넘으면 본인도 돈을 내야 해요.'))
        self.assertFalse(excess_misread(src+'(초과분만 자부담)','5만 원을 넘으면 초과분을 본인이 내요.'))
