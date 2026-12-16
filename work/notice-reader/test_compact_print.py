import unittest
from compact_print import years,days,cross,named_counts
from fact_checks import restore_source_year_notation,normalize,check_facts
class CompactFacts(unittest.TestCase):
    def test_year_series(self):
        for y in (17,87,90):
            src='경비를 낸 해(’%02d, ’%02d, ’%02d년)'%(y,y+1,y+2)
            rendered,changes=restore_source_year_notation('20%d년, 20%d년, 20%d년에 냈어요.'%(y,y+1,y+2),src)
            self.assertEqual(len(changes),3)
            self.assertNotIn('20'+str(y),rendered)
            self.assertFalse(check_facts(rendered,src))
            self.assertTrue(check_facts(rendered+' 2012년도예요.',src))
    def test_year_does_not_borrow_a_unit(self):
        for src in ("3, 5년","’01, 03년","’01, ’03개월","110’32, ’60년","’48\n’50년","’30, ’31년간","’12, ’12년","2년, ’07, ’08년"):
            self.assertEqual(years(src),src)
        self.assertEqual(restore_source_year_notation("2031년","’31, ’32년 및 2031년")[0],"2031년")
    def test_calendar_windows(self):
        src='○ 방학 중 운영 기간 : 2/4~3/14,  5/11~5/30 (휴관 가능)'
        self.assertFalse(check_facts('2월 4일부터 3월 14일까지, 5월 11일부터 5월 30일까지예요.',src))
        for t in ['2월 4일부터 5월 30일까지예요.','2월 4일부터 3월 13일까지예요.','5월 30일부터 5월 11일까지예요.','2024년 5월 11일부터 5월 30일까지예요.']:
            self.assertTrue(check_facts(t,src),t)
    def test_not_a_calendar(self):
        for raw in ['가격: 2/3~5/6','기간: 2/3~5/6','면제 비율: 2/3~7/30','시간: 7/11~3/7','할인 기간: 1/3~1/21','분기: 1/4~3/4','이용 기간: 2/30~3/1','접수 기간: 12/25~1/3','접수 기간: 1/2~1/4, 2/31~3/1','휴관일: 3/3~3/9%']:
            self.assertEqual(days(raw),raw)
    def test_per_person_not_inferred(self):
        src='- 앞자리(3인), 뒷자리(5인)'
        good='앞자리는 3명이 앉고, 뒷자리는 5명이 앉아요.'
        self.assertFalse(check_facts(good,src))
        for t in ['앞자리는 5명이 앉고, 뒷자리는 3명이 앉아요.','앞자리와 뒷자리는 각각 3명이 타요.','다른 곳은 3명까지예요.','앞자리는 3명당 지급해요.','앞자리는 3명, 운전자는 5명이에요.','앞자리는 3명이 아니에요.','5명이에요.','앞자리는 3명이 앉고 3명이 서요.']:
            self.assertTrue(check_facts(t,src),t)
    def test_one_shared_subject(self):
        src='가반(4인), 나반(4인)'
        self.assertFalse(check_facts('가반과 나반은 각각 4명이에요.',src))
        for other in ['가반(4인실), 나반(4인실)','가반(4인당), 나반(4인당)','가반(4인), 나반(4인 이상)','가반(4인), 나반(3인)','가반(4인), 나반(4인용)','법령 제4인','가반(4인), 가반(4인)']:
            self.assertTrue(check_facts('가반과 나반은 각각 4명이에요.',other),other)
    def test_count_in_addition_to_named_person(self):
        src='수강생 대표 외 12인'
        self.assertFalse(check_facts('수강생 대표 외 12명이에요.',src))
        for t in ('부대표 외 12명이에요.','수강생 대표 외 12명이 아니에요.','수강생 대표 외 12명도 아니에요.','총 12명이에요.','수강생 대표와 학생 12명이에요.','교수 외 12명이에요.','수강생 대표 외 12명과 12명이에요.'):
            self.assertTrue(check_facts(t,src))
