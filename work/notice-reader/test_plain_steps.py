import unittest
from everyday import rewrite as edit
import plain_steps,reading_map as rm
class PlainSteps(unittest.TestCase):
    def test_scope(self):
        fixtures=[
         ('입수를 자제하고 다음 안내를 따라요.','수영장 입수 자제','되도록 물에 들어가는 것을 피하고'),
         ('회의실을 대관하려면 미리 연락하세요.','시설의 회의실 대관 신청','회의실을 빌려 쓰려면'),
         ('거치기간 없이 36개월 동안 원금을 갚아요.','대출금 상환, 거치기간 없음','원금 갚는 일을 뒤로 미루지 않고'),
         ('시설을 빌리는 계약은 2년마다 재계약해요.','임대시설 계약기간과 재계약','2년마다 다시 계약'),
         ('신청은 연중 가능해요.','연중 신청 가능','한 해 내내'),
         ('채무자가 소재불명이고 연락두절인 경우예요.','채무자 소재불명 및 연락두절','어디에 있는지 알 수 없고 연락이 끊긴'),
         ('물을 조금과 함께 복용해요.','소량의 물로 복용','적은 양의 물과 함께'),
         ('채용 결격사유가 있으면 합격을 취소해요.','채용 결격사유','채용될 수 없는 이유가')]
        for t,s,answer in fixtures:
            with self.subTest(t=t):
                after=edit(t,s)
                self.assertIn(answer,after)
                self.assertEqual(edit(after,s),after)
    def test_not_this_meaning(self):
        for s in ('해수욕장 통계 자료 입수를 자제하세요.','정보 입수를 자제하세요.','자료는 연중무휴로 제공해요.','물의 양을 알아보세요.', '‘센터 대관’ 메뉴를 누르세요.', '재계약서에 서명하세요.', '연락두절인 부재자라는 뜻이 아니라는 문구를 확인하세요.', '바닷가에서 입수 자세를 교육해요.', '다른 사람의 보증 계약을 변경하세요.'):
            self.assertEqual(edit(s,s),s)
    def test_unaltered_proof(self):
        s='일년 내내 모집, 연중 신청 가능'
        u=dict(x=dict(text=s,page=1,source='p1.2',kind='text'))
        r,bad=rm.inspect(dict(support=[dict(i=1,q=s)],role='기간',t='신청은 연중 가능해요.'),['x'],u)
        self.assertFalse(bad)
        self.assertFalse(plain_steps.finish([dict(r,calendar_rows=['날짜'])],['x'],u,rm))
        self.assertFalse(plain_steps.finish([r],['x'],dict(x=dict(u['x'],ocr=True)),rm))
        self.assertTrue(plain_steps.finish([r],['x'],u,rm))
        self.assertEqual(r['text'],'신청은 한 해 내내 가능해요.')
        self.assertEqual(r['spans'][0]['quote'],s)
