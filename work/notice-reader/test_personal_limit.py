import unittest
from fact_checks import normalize,quantities,check_facts,course_limits
class AllowedCounts(unittest.TestCase):
    def test_legal_forms(self):
        for t in ('1인 1프로그램에 한함','1인당 1개 강좌까지만','한 사람은 강좌를 1개까지', '한사람당 수업을 1개', '1명당 1개 프로그램'):
            with self.subTest(t=t):
                self.assertEqual(course_limits(normalize(t)),{'1'})
                self.assertIn(('1','명당'),quantities(normalize(t)))
    def test_double_claim(self):
        s='신청은 1인 2프로그램까지이며 3과목이 열립니다.'
        self.assertIn('personal_limit',[z['code']for z in check_facts('1인당 3개 강좌까지 신청할 수 있어요.',s)])
        self.assertFalse(check_facts('한 사람은 강좌를 2개까지 신청할 수 있어요.',s))
    def test_collective_stays_collective(self):
        for t in ('1인 가구는 3개 강좌를 함께 들어요.', '2인 4개 프로그램을 배정해요.','개인 수업은 2개예요.', '총 1명, 3개 프로그램을 맡아요.', '10인 1강좌', '1명은 강의를 2개월 들어요.'):
            self.assertFalse(course_limits(normalize(t)),t)
