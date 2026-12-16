import unittest
from decision_guard import polarity_errors as errors
class ModeProof(unittest.TestCase):
    def test_particles_do_not_flip_action(self):
        src='입장권 구매 후 입장 가능. 우선 입장 불가.'
        self.assertFalse(errors(src,'표를 사면 입장할 수 있어요. 먼저 입장할 수는 없어요.'))
        self.assertTrue(errors('입장 불가','입장할 수는 있어요.'))
        self.assertTrue(errors('납부 가능','돈을 낼 수가 없어요.'))
        self.assertFalse(errors('납부 가능 시간 외 납부 불가','납부할 수 있는 시간 밖에는 낼 수 없어요.'))
    def test_computer_and_phone(self):
        src='학생만 등록 가능. 등록 방법 (PC O / 모바일 X)'
        self.assertFalse(errors(src,'학생만 등록할 수 있어요. 모바일로는 등록할 수 없어요.'))
        self.assertTrue(errors(src,'모바일로 등록할 수 있어요.'))
        self.assertTrue(errors(src,'PC로 등록할 수 없어요.'))
        self.assertTrue(errors('휴대폰으로 접수 불가, PC 접수 가능','휴대폰으로 접수할 수 있어요. PC로 접수할 수 없어요.'))
    def test_both_modes_with_correct_nouns(self):
        src='이용 가능 시설: 전시실, 도구반납가능\n이용 불가 시설: 체험실'
        self.assertFalse(errors(src,'체험실은 이용할 수 없어요. 도구는 도구반납기로 반납할 수 있어요.'))
        self.assertTrue(errors(src,'전시실은 이용할 수 없어요. 체험실은 이용할 수 있어요.'))
        self.assertTrue(errors(src,'시설을 이용할 수 없어요.'))
    def test_prior_support(self):
        s='신청자격\n기준일에 살고 있는 주민만 신청 가능\n- 교육비 타지원이나 자녀교육급여를 받은 경우 제외'
        good='기준일에 사는 주민이 신청할 수 있어요. 교육비 다른 지원이나 자녀교육급여를 받았다면 신청할 수 없어요.'
        self.assertFalse(errors(s,good))
        self.assertTrue(errors(s,good.replace('자녀교육급여','의료비지원')))
