import unittest
import qualifying_events as q
class Logic(unittest.TestCase):
    def test_absence_with_cause(self):
        s='예약 후 특별한 사유 없이 3회 이상 불참하는 경우 사용 제한'
        t='3번 이상 불참하면 이용이 제한돼요.'
        self.assertTrue(q.checks(s,t))
        u=q.edits(s,t,[{}])
        self.assertIn('예약 후 특별한 이유 없이',u)
        self.assertFalse(q.checks(s,u))
        self.assertEqual(q.edits(s,t,[{'ocr':True}]),t)
        self.assertEqual(q.edits(s,'1회 이상 불참하면 이용이 제한돼요.',[{}]),'1회 이상 불참하면 이용이 제한돼요.')
        self.assertFalse(q.checks(s,'예약 후 특별한 이유 없이 3회 이상 불참하면 이용이 제한돼요.'))
        self.assertFalse(q.checks(s,'3회 이상 지각하면 대회 참가가 제한돼요.'))
    def test_other_conditions(self):
        s='정당한 이유 없이 거부한 경우 과태료 부과'
        self.assertTrue(q.checks(s,'정당한 이유가 있어도 거부하면 과태료를 내야 해요.'))
        self.assertFalse(q.checks(s,'정당한 이유가 없으면 거부할 수 없어요.'))
        self.assertEqual(q.edits(s,'거부하지 않으면 과태료를 내지 않아요.',[{}]),'거부하지 않으면 과태료를 내지 않아요.')
    def test_collective(self):
        s='동일 단체 3인 이상이 응모하여 1명이라도 수상할 경우 전원 무효'
        t='같은 단체에서 중복 수상하면 모두 무효예요.'
        self.assertIn('한 명이라도',q.edits(s,t,[{}]))
        self.assertEqual(q.edits(s.replace('1명이라도','전원이'),t,[{}]),t)
        s=s.replace('수상할 경우','수상한 경우')
        u=q.edits(s,t,[{}])
        self.assertIn('세 명 이상이 응모하고 한 명이라도 수상하면',u)
        self.assertFalse(q.checks(s,u))
        for v in ['같은 기관에서 중복 수상하면 모두 무효예요.','같은 단체에서 두 명이 참가해도 돼요.','중복 수상하면 다른 사람을 추첨해요.']:
            self.assertEqual(q.edits(s,v,[{}]),v)
        s='한 팀에서 두 명 이상이 지원해 한 명이라도 선정되면 모두 제외'
        v='같은 팀에서 중복 선정되면 모두 제외돼요.'
        self.assertIn('한 명이라도 선정되면',q.edits(s,v,[{}]))
    def test_separate_exception(self):
        s='같은 팀 2인 이상이 신청하여 1명이라도 합격되면 전원 탈락. 다만 선수는 중복 신청할 수 있다.'
        x='같은 팀에서 선수가 아닌 사람까지 중복 합격되면 모두 탈락해요.'
        self.assertEqual(q.edits(s,x,[{}]),x)
        self.assertTrue(q.checks(s,x))
        full=x+' 선수는 중복 신청할 수 있어요.'
        self.assertIn('다만 선수',q.edits(s,full,[{}]))
        alt='선수 외 팀원이 중복합격된 경우 모두 탈락'
        self.assertFalse(q.checks(s+'같은 종목 '+alt,'선수 외 팀원이 같은 종목에 중복 합격되면 모두 탈락해요.'))
        self.assertTrue(q.checks(s+'같은 종목 '+alt,'선수 외 팀원이 다른 종목에 중복 합격되면 모두 탈락해요.'))
        self.assertFalse(q.checks(s+alt,'선수가 아닌 팀원이 중복 합격되면 모두 탈락해요.'))
