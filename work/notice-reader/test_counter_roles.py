import unittest
from fact_checks import normalize,check_facts,quantities,thresholds
from counter_roles import mismatches

class WordAndDigitCount(unittest.TestCase):
    def test_children_as_condition(self):
        s='1가구 1명 지급. 4자녀 이상 가구는 1가구당 3명까지 지급.'
        t='한 가구에서 한 명만 받아요. 자녀가 4명 이상이면 한 가구에서 세 명까지 받을 수 있어요.'
        self.assertEqual(quantities(s),quantities(t))
        self.assertFalse(check_facts(t,s))
        self.assertEqual(thresholds(normalize(s)),thresholds(normalize(t)))
        self.assertTrue(check_facts(t.replace('4명 이상','4명 이하'),s))
        self.assertTrue(check_facts(t.replace('세 명','네 명'),s))
        self.assertTrue(check_facts(t.replace('4명 이상','3명 이상'),s))
    def test_might_be_approximately(self):
        self.assertFalse(check_facts('약 1,200명분의 재료예요.','1,200여 명분 지급'))
        for t in ('약 1,200명이 참여해요.','1,200명분을 나눠요.','약 1,300명분'):
            self.assertTrue(check_facts(t,'1,200여 명분 지급'))
        self.assertTrue(check_facts('약 250명에게 지급해요.','지급 인원 250명'))
    def test_separate_count_and_unit(self):
        self.assertFalse(check_facts('한 사람당 2작품까지 내세요.','1인 2작품'))
        self.assertTrue(check_facts('1인당 2작품을 내요.','총 제출 2작품, 접수 1일'))
        self.assertTrue(check_facts('1인당 3작품을 내요.','3월까지 1인 2작품'))
        self.assertTrue(check_facts('1가구당 3명까지 받아요.','3자녀 이상 가구'))
    def test_no_prefix_rewrite(self):
        for s in ['제2자녀 이상', '제2자녀 지원금','둘째 자녀','세 명칭','두 명단','한 명분','여명','한 명령','연 1인 가구']:
            self.assertNotIn('자녀 2명',normalize(s))
            self.assertNotIn('2명',normalize(s))
        self.assertEqual(normalize('한 명이 받을 수 있어요.'),'1명이 받을 수 있어요.')

    def test_existence_not_a_quota(self):
        self.assertFalse(check_facts('참여자 중 누구든 포기하면 취소돼요.','참여자 중 한명이라도 포기하면 취소'))
        self.assertTrue(check_facts('참여자 중 누구든 포기하면 취소돼요.','참여자 중 두 명이 포기하면 취소'))
        self.assertEqual(quantities('팀원 중 누구든 잘못하면 제외돼요.'),{('1','명')})
        self.assertNotIn('명',normalize('교육생 중 누구든 신청할 수 있어요.'))

class UnitInColumn(unittest.TestCase):
    def test_group_with_limit(self):
        self.assertFalse(check_facts('팀은 4명까지 모여요.','팀 참여 가능(4인 이내)'))
        self.assertTrue(check_facts('팀은 5명까지 모여요.','팀 참여 가능(4인 이내)'))
        self.assertFalse(check_facts('1인당 최대 3작품까지 내세요.','비고: 1인 최대\n3작품'))
        self.assertTrue(check_facts('1인당 최대 2작품까지 내세요.','비고: 1인 최대\n3작품'))

class CountUnits(unittest.TestCase):
    def test_people_multipliers(self):
        self.assertFalse(check_facts('5,000명은 이미 마감됐어요.','선착순 5천 명 마감'))
        self.assertTrue(check_facts('500명','5천 명'))
        self.assertTrue(check_facts('5,000명 접수해요.','5천여 명'))
        self.assertFalse(check_facts('약 5,000명이 와요.','5천여 명'))
        self.assertFalse(check_facts('인구 50만 명 이상이면 25%예요.','인구\n  50만 이상의 시 25%'))
        self.assertTrue(check_facts('5,000명','1만 5천 명'))
        self.assertTrue(check_facts('5,000명','1~5천 명'))
        self.assertTrue(check_facts('5,000명','5.5천 명'))
        self.assertTrue(check_facts('5,000명','제5천 명칭'))
        self.assertTrue(check_facts('5,000명이 와요.','5천 명분 준비'))
    def test_same_group(self):
        raw='보호자 1인 동반할인(동일 종목)'
        self.assertFalse(check_facts('보호자 1명도 같은 종목에 등록하면 할인받아요.',raw))
        self.assertTrue(check_facts('보호자 1명도 할인받아요.',raw))
        self.assertTrue(check_facts('보호자 2명도 같은 종목에 등록하면 할인받아요.',raw))
        self.assertTrue(check_facts('보호자 1명은 같은 종목이 아니어도 할인받아요.',raw))
    def test_quota(self):
        self.assertFalse(check_facts('1인당 1개만 내요.','신청은 1인 1개만 가능'))
        self.assertTrue(check_facts('1인당 1개만 써요.','총 1개, 1인 가구'))
        self.assertTrue(check_facts('1인당 1개','1인 1개월'))
        self.assertTrue(check_facts('2명 할인','2인실 할인'))
